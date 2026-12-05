import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import PlainTextResponse
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, Field
import jwt
from jwt import PyJWTError as JWTError   # PyJWT (22 Oct, security audit: replaced python-jose)
from sqlalchemy import func, inspect, or_, text
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, get_db
from app.models.login_throttle import LoginThrottle
from app.models.password_reset import PasswordResetOTP
from app.models.user import User, UserRole
from app.schemas.user import (EmailChange, EmailCodeIn, ForgotPasswordIn, NameUpdate, PasswordChange, ResetPasswordIn,
                              TicketIn, Token, UserLogin, UserOut, UserRegister, VerifyCodeIn, VerifyEmailIn)
from app.auth.utils import hash_password, verify_password, create_access_token, decode_token
from app.config import settings
from app.services import account_emails, email_verification
from app.services.rate_limit import ip_limit
from app.services.mailer import send_email
from app.services.password_policy import common_passwords, password_problem

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

# 5 Dec (audit: the sign-in token sat in localStorage, where any script on the page can read it): the browser now keeps
# it in an httpOnly cookie, which page scripts cannot read. Sign-in, the signed-in code check and a password change set
# it; /auth/logout removes it. SameSite=Strict: the browser never sends it with a request started by another site.
# Secure on the real server (HTTPS). The Authorization header still works (tests, scripts), so the token is also
# returned in the answer as before; the app no longer stores it.
# Forged requests: a change (anything but GET/HEAD/OPTIONS) signed in by the cookie must also carry the X-SkillMap
# header. A page on another site cannot add that header without the browser asking this server first (CORS), and
# CORS_ORIGINS only allows SkillMap's own address, so such a request is refused even where SameSite would not stop it
# (other *.sslip.io names count as the same site).
SESSION_COOKIE = "skillmap_session"
CSRF_HEADER = "x-skillmap"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def set_session(response: Response, token: str) -> None:
    response.set_cookie(SESSION_COOKIE, token, max_age=settings.access_token_expire_minutes * 60, httponly=True,
                        secure=settings.production, samesite="strict", path="/")


def clear_session(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=settings.production, samesite="strict", path="/")

# Reserved usernames that cannot be registered
RESERVED_USERNAMES = {
    'admin', 'administrator', 'support', 'help', 'root', 'system',
    'moderator', 'mod', 'staff', 'official', 'skillmap', 'api',
    'login', 'register', 'logout', 'dashboard', 'profile', 'settings',
    'null', 'undefined', 'anonymous', 'guest', 'user', 'test',
}

USERNAME_REGEX = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9._]{1,28}[a-zA-Z0-9]$')
EMAIL_SHAPE = re.compile(r'^[^\s@]+@[^\s@]+\.[^\s@]+$')   # something@something.something


def validate_username_format(username: str) -> tuple[bool, str]:
    """Validate username format. Returns (is_valid, error_message)."""
    if len(username) < 3:
        return False, "Username must be at least 3 characters"
    if len(username) > 30:
        return False, "Username must be under 30 characters"
    if not re.match(r'^[a-zA-Z0-9]', username):
        return False, "Username must start with a letter or number"
    if not re.match(r'.*[a-zA-Z0-9]$', username):
        return False, "Username must end with a letter or number"
    if not re.match(r'^[a-zA-Z0-9._]+$', username):
        return False, "Username can only contain letters, numbers, dots and underscores"
    if username.lower() in RESERVED_USERNAMES:
        return False, "This username is reserved"
    return True, ""


# Signing out other devices after a password change or reset (4 Oct). Every sign-in token carries a stamp of the
# password it was issued under ("pwd" = users.password_changed_at in microseconds, 0 if never changed). A change
# moves the stamp, so older tokens no longer match and are refused. An exact match instead of comparing the token's
# issue time (iat, whole seconds) with the change time: no rounding window where an old token from the same second
# still works or a new one is refused. The device that made the change gets a fresh token with the new stamp.
SIGNED_OUT = "Your password was changed. Please sign in again."
DEACTIVATED = "This account has been deactivated. Contact the career office."


def _pw_stamp(user: User) -> int:
    changed = user.password_changed_at
    return int(changed.timestamp() * 1_000_000) if changed else 0


def _login_token(user: User) -> str:
    return create_access_token({"sub": str(user.id), "role": user.role, "pwd": _pw_stamp(user)})


def _password_changed(user: User):
    """Call after setting a new password hash, before commit."""
    user.password_changed_at = datetime.now(timezone.utc)


def get_current_user(request: Request, token: str | None = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    # Only a bad/expired token is a 401. A database error must NOT look like
    # "session expired", or the frontend would log the user out for a server problem.
    if not token:                                   # 5 Dec: the browser's httpOnly cookie
        token = request.cookies.get(SESSION_COOKIE)
        if not token:
            raise HTTPException(status_code=401, detail="Not authenticated", headers={"WWW-Authenticate": "Bearer"})
        if request.method not in SAFE_METHODS and request.headers.get(CSRF_HEADER) != "1":
            raise HTTPException(status_code=403, detail="This request was refused. Please reload the page and try again.")
    try:
        payload = decode_token(token)
        user_id = int(payload.get("sub"))
        stamp = int(payload.get("pwd", 0))   # tokens from before 4 Oct have none: valid until the first change
    except (JWTError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    if stamp != _pw_stamp(user):
        raise HTTPException(status_code=401, detail=SIGNED_OUT)
    if not user.is_active:   # deactivated by Admin (7 Oct): signed out on the next request
        raise HTTPException(status_code=401, detail=DEACTIVATED)
    return user


def check_account_schema():
    """Start-up check: the 4 Oct columns must exist, otherwise every sign-in would fail with a database error."""
    columns = {c["name"] for c in inspect(engine).get_columns("users")}
    otp_columns = {c["name"] for c in inspect(engine).get_columns("password_reset_otps")}
    if "password_changed_at" not in columns or "purpose" not in otp_columns:
        raise RuntimeError("Database not updated: run  python migrations/migrate_account_security.py  "
                           "from the backend folder, then start the backend again.")
    # 23 Nov: registration email verification (column, send records and their index)
    tables = set(inspect(engine).get_table_names())
    indexes = ({i["name"] for i in inspect(engine).get_indexes("email_code_sends")}
               if "email_code_sends" in tables else set())
    if ("email_verified_at" not in columns or "email_code_sends" not in tables
            or "ix_email_code_sends_user_purpose_sent" not in indexes):
        raise RuntimeError("Database not updated: run  python migrations/migrate_email_verified.py  "
                           "from the backend folder, then start the backend again.")
    if "request_counts" not in tables:   # 24 Nov: usage limits (deployment audit item 3)
        raise RuntimeError("Database not updated: run  python migrations/migrate_request_counts.py  "
                           "from the backend folder, then start the backend again.")


def delete_old_codes():
    """Tidy, at start-up and then once a day while running (30 Nov audit: start-up only meant a server that stays up
    kept everything): used or expired codes are never needed again; send records older than 48 h neither (only the
    last 24 h count towards the daily limit); failed sign-in rows older than a day with no pause running; usage-limit
    windows older than 2 days. The privacy notice's retention lines describe exactly these rules."""
    from app.models.email_code_send import EmailCodeSend
    db = SessionLocal()
    try:
        # older databases: the column that dates a failed sign-in (30 Nov); IF NOT EXISTS makes this a no-op after once.
        # 30 Nov review: if the database user may not change tables, a column that is already there is fine; a missing one
        # stops the start-up with the one line to run (as the other schema checks do), instead of failing at a sign-in.
        try:
            db.execute(text("ALTER TABLE login_attempts ADD COLUMN IF NOT EXISTS last_failed_at TIMESTAMPTZ"))
            db.commit()
            has_age = True
        except Exception as e:   # noqa: BLE001 — no right to ALTER: a column already there is enough
            db.rollback()
            has_age = "last_failed_at" in {c["name"] for c in inspect(db.get_bind()).get_columns("login_attempts")}
            if not has_age:   # sign-in writes this column, so starting without it would only fail later, less clearly
                raise RuntimeError("Database not updated: as the database owner run  ALTER TABLE login_attempts ADD COLUMN "
                                   "IF NOT EXISTS last_failed_at TIMESTAMPTZ;  then start the backend again.") from e
        now = datetime.now(timezone.utc)
        if has_age:
            db.query(LoginThrottle).filter(
                or_(LoginThrottle.last_failed_at.is_(None), LoginThrottle.last_failed_at < now - timedelta(days=1)),
                or_(LoginThrottle.locked_until.is_(None), LoginThrottle.locked_until < now)).delete(synchronize_session=False)
        db.query(PasswordResetOTP).filter(or_(PasswordResetOTP.used.is_(True),
                                              PasswordResetOTP.expires_at < datetime.now(timezone.utc))) \
            .delete(synchronize_session=False)
        db.query(EmailCodeSend).filter(EmailCodeSend.sent_at < datetime.now(timezone.utc) - timedelta(hours=48)) \
            .delete(synchronize_session=False)
        from app.services.rate_limit import delete_old_counts
        delete_old_counts(db)   # 24 Nov: usage-limit windows older than 2 days
        db.commit()
    finally:
        db.close()


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role == "student" or getattr(current_user.role, "value", None) == "student":
        from app.models.programme import Intake
        current_user.needs_study = (not current_user.programme_id) or (
            not current_user.intake_id
            and db.query(Intake).filter(Intake.programme_id == current_user.programme_id).first() is not None)
    return current_user


class PrivacyAgreeIn(BaseModel):
    version: str


@router.post("/me/privacy", response_model=UserOut)
def agree_to_privacy_notice(payload: PrivacyAgreeIn, db: Session = Depends(get_db),
                            current_user: User = Depends(get_current_user)):
    """21 Oct (her pick, references.md "Telling users the privacy notice changed"): someone who agreed to an older
    notice sees what changed and clicks "I agree". Only the newest version can be agreed to (the page sends the one it
    showed, so an out-of-date page can't record a version the person didn't see)."""
    if payload.version != PRIVACY_VERSION:
        raise HTTPException(status_code=409, detail="The privacy notice has changed again. Please reload the page.")
    current_user.privacy_version = PRIVACY_VERSION
    current_user.privacy_accepted_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(current_user)
    return get_me(current_user, db)


# ── Account settings (4 Oct) ──────────────────────────────────────────────────
# A wrong current password is a 400, not a 401: the frontend logs the user out on any 401 (api.js).
# Username is not changeable (it is the login name). Changing the email needs the current password AND a code sent
# to the new address; the email only changes once the code is entered, then the old address gets a notice
# (OWASP: confirm a new email before using it; notify the old one).

def _check_new_password(password: str, username: str, email: str):
    """One rule for Register, Account settings and Forgot password (app/services/password_policy.py)."""
    problem = password_problem(password, username, email)
    if problem:
        raise HTTPException(status_code=400, detail=problem)


def _check_current_password(user: User, password: str):
    if not verify_password(password, user.hashed_password):
        raise HTTPException(status_code=400, detail="The current password is incorrect.")


@router.patch("/me", response_model=UserOut)
def update_name(payload: NameUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    current_user.first_name = payload.first_name
    current_user.last_name = payload.last_name
    db.commit()
    db.refresh(current_user)
    return current_user


def _email_taken(email: str, user: User, db: Session) -> bool:
    return db.query(User).filter(func.lower(User.email) == email, User.id != user.id).first() is not None


@router.put("/me/email")
def change_email(payload: EmailChange, background: BackgroundTasks, db: Session = Depends(get_db),
                 current_user: User = Depends(get_current_user)):
    """Step 1: checks the password and the new address, then emails a code to the NEW address. Nothing changes yet."""
    _check_current_password(current_user, payload.current_password)
    email = payload.new_email.strip().lower()   # stored in lower case, as at register (F13)
    if email == (current_user.email or "").lower():
        raise HTTPException(status_code=400, detail="This is already your email address.")
    if _email_taken(email, current_user, db):
        raise HTTPException(status_code=400, detail="This email address is already registered.")
    code = _issue_code(current_user, "email", db, new_email=email)
    if code is None:   # signed in, so saying why is safe
        raise HTTPException(status_code=429, detail="A code was just sent. Wait a minute before asking for another.")
    background.add_task(send_email, email, *account_emails.email_code(
        current_user.first_name, current_user.username, code, RESET_CODE_MINUTES))
    return {"message": "Code sent", "new_email": email}


@router.post("/me/email/verify", response_model=UserOut)
def verify_email_change(payload: EmailCodeIn, background: BackgroundTasks, db: Session = Depends(get_db),
                        current_user: User = Depends(get_current_user)):
    """Step 2: the right code moves the account to the new address and tells the old one."""
    otp = _check_code(current_user, "email", payload.code, db)
    if _email_taken(otp.new_email, current_user, db):   # someone registered it in the meantime
        otp.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="This email address is already registered.")
    old_email = current_user.email
    current_user.email = otp.new_email
    otp.used = True
    db.commit()
    db.refresh(current_user)
    background.add_task(send_email, old_email, *account_emails.email_changed(
        current_user.first_name, current_user.username, current_user.email))
    return current_user


@router.put("/me/password", response_model=Token)
def change_password(payload: PasswordChange, background: BackgroundTasks, response: Response,
                    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Signs out every other device (their tokens carry the old stamp); this one gets a new token."""
    _check_current_password(current_user, payload.current_password)
    if verify_password(payload.new_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="The new password must be different from the current password.")
    _check_new_password(payload.new_password, current_user.username, current_user.email)
    current_user.hashed_password = hash_password(payload.new_password)
    _password_changed(current_user)
    db.commit()
    db.refresh(current_user)
    background.add_task(send_email, current_user.email, *account_emails.password_changed(
        current_user.first_name, current_user.username))
    token = _login_token(current_user)
    set_session(response, token)                    # 5 Dec: this device stays signed in with the new stamp
    # Bandit B105: reviewed, the OAuth2 token type, not a password
    return {"access_token": token, "token_type": "bearer"}  # "bearer" is the OAuth token type, not a secret  # nosec B105


# The privacy notice a new user accepts: the date of the newest entry in frontend/src/pages/privacyText.js VERSIONS
# (tests/test_audit_fixes.py checks the two agree). Change both when the notice changes.
PRIVACY_VERSION = "2026-12-05"   # 5 Dec: the server's technical log of requests (30 Nov: employer deletion, record times)
# (27 Nov: hosting (Google Cloud, Singapore), Brevo, SSM, IP address)


# ── Delete my account (13 Oct; audit: grades and profiles are personal data, Malaysia's PDPA 2010) ─────────────────
class DeleteAccountIn(BaseModel):
    password: str = Field(max_length=200)


def delete_student_data(user: User, db: Session):
    """Every row about this student, child rows first. Written out table by table (not left to ON DELETE CASCADE),
    because databases made by older migrations may not have every cascade rule. Jobs, modules and other students'
    data are untouched. Commits nothing: the caller does, after MongoDB."""
    from app.models.application import Application, ApplicationEvent, JobInvitation, OutsideApplication
    from app.models.profile import GithubAccount, UserAward, UserCertification, UserExperience, UserProject
    from app.models.programme import AdminAction
    from app.models.user_module import UserModule
    app_ids = [a for (a,) in db.query(Application.id).filter(Application.student_id == user.id)]
    if app_ids:
        db.query(ApplicationEvent).filter(ApplicationEvent.application_id.in_(app_ids)).delete(synchronize_session=False)
    for model, column in ((Application, Application.student_id), (JobInvitation, JobInvitation.student_id),
                          (OutsideApplication, OutsideApplication.student_id),
                          (UserProject, UserProject.user_id), (UserCertification, UserCertification.user_id),
                          (UserAward, UserAward.user_id), (UserExperience, UserExperience.user_id), (UserModule, UserModule.user_id),
                          (PasswordResetOTP, PasswordResetOTP.user_id), (AdminAction, AdminAction.target_user_id),
                          (GithubAccount, GithubAccount.user_id)):
        db.query(model).filter(column == user.id).delete(synchronize_session=False)
    names = [x.lower() for x in (user.username, user.email) if x]
    db.query(LoginThrottle).filter(LoginThrottle.identifier.in_(names)).delete(synchronize_session=False)
    delete_usage_counts(user.id, db)
    db.delete(user)


def delete_usage_counts(user_id: int, db: Session) -> None:
    """30 Nov (audit): the per-user AI usage windows ("ai:hour:user:7", "ai:day:user:7") and any AI slot still held
    ("ai:inflight:user:7:<slot>", 30 Nov review) go with the account."""
    from app.models.request_count import RequestCount
    db.query(RequestCount).filter(or_(RequestCount.key == f"ai:hour:user:{user_id}",
                                      RequestCount.key == f"ai:day:user:{user_id}",
                                      RequestCount.key.like(f"ai:inflight:user:{user_id}:%"))).delete(synchronize_session=False)


def _plain(row, skip=()) -> dict:
    """Every column of one row as a plain dict (dates as ISO text), except the columns in `skip`."""
    d = {}
    for c in row.__table__.columns:
        if c.name in skip:
            continue
        v = getattr(row, c.name)
        d[c.name] = v.isoformat() if hasattr(v, "isoformat") else getattr(v, "value", v)
    return d


def _rows(model, column, user_id, db, skip=("user_id",)):
    """Every row of one table for this user, as plain dicts (dates as ISO text)."""
    return [_plain(row, skip) for row in db.query(model).filter(column == user_id).all()]


def _iso(v):
    """MongoDB values as JSON: dates as ISO text, inside lists and dicts too."""
    if hasattr(v, "isoformat"):
        return v.isoformat()
    if isinstance(v, dict):
        return {k: _iso(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_iso(x) for x in v]
    return v


# Left out of the export on purpose (14 Oct): the password hash (security data) and the row ids that only link
# tables together. Everything else in these tables is exported, so a column added later is included without
# changing this code (tests/test_personal_data.py compares the export with the tables' columns).
EXPORT_SKIP = {"users": ("hashed_password",), "applications": ("student_id",), "job_invitations": ("student_id",),
               "outside_applications": ("student_id",),
               "application_events": ("application_id",)}


@router.get("/me/export")
def export_my_data(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Download my data (14 Oct; PDPA 2010 access principle and the 2024 data-portability change): everything
    SkillMap holds about the signed-in user, as one JSON file. The password hash, reset codes and sign-in counters are
    security data and are left out. Chats come from MongoDB; if it can't be reached the file says so."""
    from app.models.application import Application, ApplicationEvent, JobInvitation
    from app.models.job import Job
    from app.models.profile import GithubAccount, UserAward, UserCertification, UserExperience, UserProject
    from app.models.user_module import UserModule
    from app.models.programme import AdminAction
    u = current_user
    account = _plain(u, EXPORT_SKIP["users"])
    applications = []
    for a, job in (db.query(Application, Job).join(Job, Job.id == Application.job_id)
                   .filter(Application.student_id == u.id).order_by(Application.id)):
        events = [_plain(e, EXPORT_SKIP["application_events"])
                  for e in db.query(ApplicationEvent).filter(ApplicationEvent.application_id == a.id)
                  .order_by(ApplicationEvent.id)]
        applications.append({"job": job.job_title, "company": job.company,
                             **_plain(a, EXPORT_SKIP["applications"]), "events": events})
    from app.models.application import OutsideApplication
    outside = [{"job": job.job_title, "company": job.company, "site": job.publisher,
                **_plain(o, EXPORT_SKIP["outside_applications"])}
               for o, job in db.query(OutsideApplication, Job).join(Job, Job.id == OutsideApplication.job_id)
               .filter(OutsideApplication.student_id == u.id).order_by(OutsideApplication.id)]
    invitations = [{"job": job.job_title, "company": job.company, **_plain(i, EXPORT_SKIP["job_invitations"])}
                   for i, job in db.query(JobInvitation, Job).join(Job, Job.id == JobInvitation.job_id)
                   .filter(JobInvitation.student_id == u.id).order_by(JobInvitation.id)]
    # decisions the career office made about this account (approve / deactivate ... with the reason given);
    # which staff member made them is left out (their personal data, not the student's)
    office = [{"action": x.action, "reason": x.reason, "at": x.created_at.isoformat() if x.created_at else None}
              for x in db.query(AdminAction).filter(AdminAction.target_user_id == u.id).order_by(AdminAction.id)]
    from pymongo.errors import PyMongoError
    from app.mongo import chat_sessions
    try:
        # every field of each conversation (title, mode, context, dates, messages) except the internal ids
        chats = [_iso({k: v for k, v in d.items() if k not in ("_id", "user_id")})
                 for d in chat_sessions().find({"user_id": u.id}).sort("created_at", 1)]
    except PyMongoError:
        chats = "Chat history could not be reached when this file was made. Please try again later."
    from app.services.extraction_records import for_user
    try:                    # what the AI suggested for her projects, what the checks dropped, what she kept (14 Oct)
        suggestions = [_iso(d) for d in for_user(u.id)]
    except PyMongoError:
        suggestions = "These records could not be reached when this file was made. Please try again later."
    data = {
        "about": "Everything SkillMap holds about you, as of the date below. Security data (your password hash, "
                 "reset codes, sign-in counters) is not included.",
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "account": account,
        "module_grades": _rows(UserModule, UserModule.user_id, u.id, db),
        "projects": _rows(UserProject, UserProject.user_id, u.id, db),
        "certifications": _rows(UserCertification, UserCertification.user_id, u.id, db),
        "awards": _rows(UserAward, UserAward.user_id, u.id, db),
        "work_experience_and_activities": _rows(UserExperience, UserExperience.user_id, u.id, db),
        "github_accounts": _rows(GithubAccount, GithubAccount.user_id, u.id, db),
        "applications": applications,
        "invitations": invitations,
        "applications_on_other_sites": outside,
        "career_office_decisions": office,
        "ai_assistant_chats": chats,
        "project_skill_suggestions": suggestions,
    }
    return Response(content=json.dumps(data, indent=2, ensure_ascii=False, default=str),
                    media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="skillmap-data-{u.username}.json"'})


@router.post("/me/delete", status_code=204)
def delete_my_account(payload: DeleteAccountIn, response: Response, db: Session = Depends(get_db),
                      current_user: User = Depends(get_current_user)):
    """A student deletes their account and everything in it: profile, grades, projects, certificates, awards,
    applications, invitations and AI Assistant chats. The password is asked again; it can't be undone.
    Employers and admins ask the career office (their jobs and decisions are shared with others)."""
    if current_user.role != UserRole.student:
        raise HTTPException(status_code=403, detail="Only student accounts can be deleted here. Contact the career office.")
    _check_current_password(current_user, payload.password)
    from pymongo.errors import PyMongoError
    from app.mongo import chat_sessions
    try:
        # MongoDB first (chats, then the AI's skill suggestions for her projects): if it can't be reached, nothing is
        # deleted, so no half-deleted account is left behind
        from app.services.extraction_records import delete_for_user
        chat_sessions().delete_many({"user_id": current_user.id})
        delete_for_user(current_user.id)
    except PyMongoError:
        raise HTTPException(status_code=503, detail="Your chat history cannot be reached right now, so nothing was "
                                                    "deleted. Please try again later.")
    # 14 Oct audit: the two databases can't be deleted from in one transaction. Chats go first (above); if PostgreSQL
    # then fails, nothing in it is deleted (rollback) and the student is told to try again, which finishes the job
    # (deleting chats that are already gone does nothing). So the worst case is "chats gone, account still there".
    try:
        delete_student_data(current_user, db)
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(status_code=500, detail="Your AI Assistant chats were deleted, but the rest of your account "
                                                    "could not be. Please try again.")
    clear_session(response)                         # 5 Dec: the account is gone, so is its cookie


@router.get("/common-passwords", response_class=PlainTextResponse)
def get_common_passwords():
    """The public blocklist (SecLists top 10,000), so the meter can say "too common" while typing without the
    password ever leaving the browser before Save. The server still checks on save."""
    return PlainTextResponse("\n".join(sorted(common_passwords())), headers={"Cache-Control": "public, max-age=86400"})


@router.get("/check-username/{username}")
def check_username(username: str, db: Session = Depends(get_db)):
    """
    Check if a username is available and valid.
    Returns { available: bool, message: str }
    """
    # Validate format first
    is_valid, error = validate_username_format(username)
    if not is_valid:
        return {"available": False, "message": error}

    # Check uniqueness (case-insensitive)
    existing = db.query(User).filter(
        User.username == username.lower()
    ).first()
    if existing:
        return {"available": False, "message": "This username is already taken."}

    return {"available": True, "message": "This username is available."}


@router.post("/register", status_code=201)
def register(request: Request, payload: UserRegister, db: Session = Depends(get_db)):
    """Creates the account UNVERIFIED (23 Nov) and emails a 6-digit code. The reply carries a verification ticket
    for the Check your email page (not a sign-in token) and what that page shows. If the email couldn't be sent the
    account still exists; the page offers Send again (and signing in later brings the owner back there)."""
    ip_limit(request, "register")   # 24 Nov: per-address limit (deployment audit item 3)
    user = _create_account(payload, db)
    state = email_verification.request_code(db, user, explicit=False)
    return {**UserOut.model_validate(user).model_dump(mode="json"),
            "ticket": email_verification.make_ticket(user), "verification": state}


def _create_account(payload: UserRegister, db: Session) -> User:
    if not payload.accept_privacy:
        raise HTTPException(status_code=400, detail="Read and accept the privacy notice to create an account.")
    # Validate username format
    is_valid, error = validate_username_format(payload.username)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error)

    # Check first name and last name
    if len(payload.first_name.strip()) < 1:
        raise HTTPException(status_code=400, detail="Enter your first name.")
    if len(payload.last_name.strip()) < 1:
        raise HTTPException(status_code=400, detail="Enter your last name.")

    # Check uniqueness. Emails are stored and compared in lower case: the email validator already lowercases the
    # domain, so "Ann@Example.com" was stored as "Ann@example.com" and could not log in with what she typed (F13)
    email = payload.email.strip().lower()
    if db.query(User).filter(func.lower(User.email) == email).first():
        raise HTTPException(status_code=400, detail="This email address is already registered.")
    if db.query(User).filter(User.username == payload.username.lower()).first():
        raise HTTPException(status_code=400, detail="This username is already taken.")
    _check_new_password(payload.password, payload.username, email)

    user = User(
        username=payload.username.lower(),  # store lowercase
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=email,
        hashed_password=hash_password(payload.password),
        role=UserRole(payload.role),
        privacy_accepted_at=datetime.now(timezone.utc),
        privacy_version=PRIVACY_VERSION,
    )
    if payload.role == "employer":   # Admin approves employers before they can post jobs (7 Oct)
        user.employer_status = "pending"
        user.company_name = (payload.company_name or "").strip() or None
        user.company_website = payload.company_website
        user.company_ssm = payload.company_ssm
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# Failed sign-ins (4 Oct; NIST SP 800-63B: limit failed attempts; OWASP Authentication Cheat Sheet): counted per
# (what was typed, IP address). 10 wrong passwords -> that pair paused for 15 minutes, even with the right password;
# a password reset lifts it. Unknown names are counted and answered exactly like real accounts, and the password is
# checked against a dummy hash so both take the same time: the replies reveal nothing about which accounts exist.
# Per IP, so someone guessing from their own machine doesn't pause the owner's sign-in from hers. Limit: an
# attacker with many IP addresses can still guess 10 per address (reduces, doesn't remove, guessing and lock-outs).
MAX_FAILED_LOGINS = 10
LOCK_MINUTES = 15
_DUMMY_HASH = hash_password("not-a-real-password-just-for-timing")


def _count_failed_login(db: Session, key: str, ip: str, now: datetime) -> None:
    """24 Nov (deployment audit, item 4): one atomic statement, so simultaneous wrong passwords can't overwrite each
    other's count (the old read, add 1 in Python, write could lose counts), and two requests creating the first row
    at once can't collide: INSERT ... ON CONFLICT DO UPDATE SET failed_count = failed_count + 1, reading back the new
    count. Reaching the limit pauses the pair; the WHERE makes only one request do that."""
    stmt = (pg_insert(LoginThrottle).values(identifier=key, ip=ip, failed_count=1, last_failed_at=func.now())
            .on_conflict_do_update(index_elements=[LoginThrottle.identifier, LoginThrottle.ip],
                                   set_={"failed_count": LoginThrottle.failed_count + 1, "last_failed_at": func.now()})
            .returning(LoginThrottle.failed_count))
    count = db.execute(stmt).scalar_one()
    if count >= MAX_FAILED_LOGINS:
        db.query(LoginThrottle).filter(LoginThrottle.identifier == key, LoginThrottle.ip == ip,
                                       LoginThrottle.failed_count >= MAX_FAILED_LOGINS)             .update({"failed_count": 0, "locked_until": now + timedelta(minutes=LOCK_MINUTES)}, synchronize_session=False)
    db.commit()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"   # not X-Forwarded-For: anyone can fake that


@router.post("/login", response_model=Token)
def login(payload: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    ip_limit(request, "login")   # 24 Nov: per-address limit (deployment audit item 3)
    # Try email first, then username; both case-insensitive (usernames are stored in lower case, emails compared
    # with lower() so accounts saved before this fix still match)
    ident = payload.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == ident).first()
    if not user:
        user = db.query(User).filter(User.username == ident).first()
    now = datetime.now(timezone.utc)
    key = user.username if user else ident   # username and email of one account share one count
    throttle = db.get(LoginThrottle, (key, _client_ip(request)))
    if throttle and throttle.locked_until and throttle.locked_until > now:
        minutes = max(1, -(-int((throttle.locked_until - now).total_seconds()) // 60))
        raise HTTPException(status_code=429, detail=f"Too many failed sign-ins. Please try again in {minutes} "
                            f"minute{'s' if minutes != 1 else ''}, or reset your password.")
    password_ok = verify_password(payload.password, user.hashed_password if user else _DUMMY_HASH)
    if not user or not password_ok:
        _count_failed_login(db, key, _client_ip(request), now)
        raise HTTPException(status_code=401, detail="The username or password is incorrect.")
    if throttle:   # a successful sign-in clears the count
        db.query(LoginThrottle).filter(LoginThrottle.identifier == key, LoginThrottle.ip == _client_ip(request))             .delete(synchronize_session=False)
        db.commit()
    if not user.is_active:   # told only after the right password, so it reveals nothing to a guesser
        raise HTTPException(status_code=403, detail=DEACTIVATED)
    if user.email_verified_at is None:
        # 23 Nov: no session until the email is verified. Also only after the right password, so a wrong one is
        # answered exactly as before. Signing in is the way back: a usable code is reused, otherwise a new one is
        # sent if the limits allow (email_verification.request_code).
        state = email_verification.request_code(db, user, explicit=False)
        raise HTTPException(status_code=403, detail={"code": "email_not_verified",
                                                     "ticket": email_verification.make_ticket(
                                                         user, via="login", pwd=_pw_stamp(user)),
                                                     "verification": jsonable_encoder(state)})
    token = _login_token(user)
    set_session(response, token)                    # 5 Dec: kept by the browser as an httpOnly cookie
    # Bandit B105: reviewed, the OAuth2 token type, not a password
    return {"access_token": token, "token_type": "bearer"}  # "bearer" is the OAuth token type, not a secret  # nosec B105


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response):
    """5 Dec: signing out removes the httpOnly cookie (page scripts cannot). Needs no sign-in: it only clears.
    Same forged-request rule as every other change (audit 5 Dec): with the cookie, the X-SkillMap header too, so
    another site cannot sign a student out."""
    if request.cookies.get(SESSION_COOKIE) and request.headers.get(CSRF_HEADER) != "1":
        raise HTTPException(status_code=403, detail="This request was refused. Please reload the page and try again.")
    clear_session(response)


# ── Registration email verification (23 Nov) ─────────────────────────────────────────────────────────────────────

@router.post("/verify-email")
def verify_email(payload: VerifyEmailIn, response: Response, db: Session = Depends(get_db)):
    """The right code verifies the account.
    After Create account: no session; the page sends the owner to Sign in (one sign-in, as for anyone new).
    24 Nov (her review: password, code, then the password AGAIN felt wrong): when the ticket came from Sign in, the
    right password was checked moments before, so the right code also signs the owner in, as that sign-in would
    have. Only if the password hasn't changed since (stamp in the ticket) and the account is still active; then the
    usual rules apply (study set-up for students, approval for employers)."""
    user, claims = email_verification.read_ticket(payload.ticket, db)
    if not user:
        raise HTTPException(status_code=400, detail=email_verification.TICKET_EXPIRED)
    code = "".join(ch for ch in payload.code if ch.isdigit())   # a pasted "123 456" or "123-456" works
    try:
        otp = _check_code(user, email_verification.PURPOSE, code, db)
    except HTTPException as e:
        db.rollback()
        if db.get(User, user.id).email_verified_at is not None:   # a second, simultaneous correct submission
            raise HTTPException(status_code=409, detail="This email is already verified. Sign in to continue.")
        # the page says how many tries this code has left (0 = send a new code); the message is the shared one
        left = email_verification.usable_code(db, user.id)
        raise HTTPException(status_code=e.status_code, detail={
            "message": e.detail, "tries_left": email_verification.MAX_WRONG - left.attempt_count if left else 0})
    otp.used = True
    user.email_verified_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    out = {"verified": True, "role": user.role.value}
    if claims.get("via") == "login" and claims.get("pwd") == _pw_stamp(user) and user.is_active:
        token = _login_token(user)
        set_session(response, token)                # 5 Dec: the httpOnly cookie, as for Sign in
        out.update(access_token=token, token_type="bearer")  # "bearer" is the token type, not a password  # nosec B106
    return out


@router.post("/verify-email/resend")
def resend_verification(request: Request, payload: TicketIn, db: Session = Depends(get_db)):
    """Send again: replaces the current code, within the cooldown and the daily limit."""
    ip_limit(request, "resend")   # 24 Nov: per-address limit (deployment audit item 3)
    user, _ = email_verification.read_ticket(payload.ticket, db)
    if not user:
        raise HTTPException(status_code=400, detail=email_verification.TICKET_EXPIRED)
    return jsonable_encoder(email_verification.request_code(db, user, explicit=True))


# ── Forgot password (4 Oct; OWASP Forgot Password Cheat Sheet, references.md) ──────────────────────────────────
# A 6-digit code is emailed to the account's address. Same reply whether or not the account exists (no user
# enumeration); the email is sent in the background so both cases take the same time. Code: from `secrets`,
# stored only as an HMAC (keyed with SECRET_KEY, so a leaked table can't be brute-forced offline), valid 15 min,
# single use, 5 wrong tries max, at most one new code a minute per account. Three steps (her request, 4 Oct): the code
# is checked first (/verify-reset-code) and returns a 10-minute reset pass; only then is the new password set.
# The pass is a JWT signed with a DIFFERENT key from login tokens, so it can never be used to log in, and it dies
# when its code is used. A reset signs out every device (password stamp, see get_current_user).
# The same code rules confirm a new email address (purpose "email", Account settings).
RESET_CODE_MINUTES = 15
RESET_MAX_ATTEMPTS = 5
RESET_RESEND_SECONDS = 60
FORGOT_REPLY = {"message": "If an account exists, a 6-digit code has been sent to its email address."}
INVALID_CODE = "Wrong or expired code."
RESET_PASS_MINUTES = 10
# Bandit B105: reviewed, a message to the user, not a password
EXPIRED_PASS = "This reset has expired. Start again."  # a message shown to the user, not a password  # nosec B105


def _reset_key() -> str:
    return settings.secret_key + "|password-reset"   # not the login-token key


def _code_hash(user_id: int, code: str, purpose: str) -> str:
    # purpose in the hash: a password-reset code can never confirm an email change, or the other way round
    return hmac.new(settings.secret_key.encode(), f"{purpose}:{user_id}:{code}".encode(), hashlib.sha256).hexdigest()


def _issue_code(user: User, purpose: str, db: Session, new_email: str | None = None,
                minutes: int = RESET_CODE_MINUTES) -> str | None:
    """New 6-digit code for this user and purpose; None if one was sent less than a minute ago.
    Older codes of the same purpose are deleted: only the newest works, and old rows don't pile up.
    (Registration codes have their own sender with send limits: app/services/email_verification.py.)"""
    # 24 Nov (deployment audit, item 5): the account row is locked first, so two simultaneous requests can't both
    # pass the one-a-minute check and send competing codes; the second waits, then sees the first code
    db.query(User).filter(User.id == user.id).with_for_update().one()
    now = datetime.now(timezone.utc)
    mine = db.query(PasswordResetOTP).filter(PasswordResetOTP.user_id == user.id, PasswordResetOTP.purpose == purpose)
    latest = mine.order_by(PasswordResetOTP.created_at.desc()).first()
    if latest and latest.created_at and now - latest.created_at < timedelta(seconds=RESET_RESEND_SECONDS):
        db.commit()   # releases the lock
        return None
    mine.delete(synchronize_session=False)
    code = f"{secrets.randbelow(1_000_000):06d}"
    db.add(PasswordResetOTP(user_id=user.id, purpose=purpose, new_email=new_email,
                            otp_hash=_code_hash(user.id, code, purpose),
                            expires_at=now + timedelta(minutes=minutes)))
    db.commit()
    return code


def _check_code(user: User, purpose: str, code: str, db: Session) -> PasswordResetOTP:
    """The user's current code for this purpose if `code` matches it; otherwise 400 (wrong tries are counted).
    23 Nov: the code row is locked (SELECT ... FOR UPDATE) for the whole check, so simultaneous wrong submissions
    are counted one after another (never more than 5 tries), and a correct code returned still locked: the caller
    marks it used and commits, so two simultaneous correct submissions use it once."""
    otp = (db.query(PasswordResetOTP)
           .filter(PasswordResetOTP.user_id == user.id, PasswordResetOTP.purpose == purpose,
                   PasswordResetOTP.used.is_(False), PasswordResetOTP.expires_at > datetime.now(timezone.utc))
           .order_by(PasswordResetOTP.created_at.desc()).with_for_update().first())
    if not otp:
        raise HTTPException(status_code=400, detail=INVALID_CODE)
    if otp.attempt_count >= RESET_MAX_ATTEMPTS:
        otp.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="Too many wrong tries. Resend a new code.")
    if not hmac.compare_digest(otp.otp_hash, _code_hash(user.id, code.strip(), purpose)):
        otp.attempt_count += 1
        db.commit()
        raise HTTPException(status_code=400, detail=INVALID_CODE)
    return otp


def _find_user(identifier: str, db: Session) -> User | None:
    ident = identifier.strip().lower()   # username or email, any case (as at login)
    return (db.query(User).filter(func.lower(User.email) == ident).first()
            or db.query(User).filter(User.username == ident).first())


@router.post("/forgot-password")
def forgot_password(request: Request, payload: ForgotPasswordIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    ip_limit(request, "forgot")   # 24 Nov: per-address limit (deployment audit item 3)
    # Format only (4 Oct): reveals nothing about which accounts exist, but stops typos like "qwertyjkl;"
    ident = payload.identifier.strip()
    if not (EMAIL_SHAPE.match(ident) or USERNAME_REGEX.match(ident)):
        raise HTTPException(status_code=400, detail="Enter a valid username or email address.")
    user = _find_user(ident, db)
    if not user:
        return FORGOT_REPLY
    code = _issue_code(user, "reset", db)
    if code is None:
        return FORGOT_REPLY   # asked again within a minute: no new email (stops inbox flooding)
    background.add_task(send_email, user.email, *account_emails.reset_code(
        user.first_name, user.username, code, RESET_CODE_MINUTES))
    return FORGOT_REPLY


@router.post("/verify-reset-code")
def verify_reset_code(payload: VerifyCodeIn, db: Session = Depends(get_db)):
    user = _find_user(payload.identifier, db)
    if not user:
        raise HTTPException(status_code=400, detail=INVALID_CODE)
    otp = _check_code(user, "reset", payload.code, db)
    reset_pass = jwt.encode({"sub": str(user.id), "otp": otp.id,
                             "exp": datetime.now(timezone.utc) + timedelta(minutes=RESET_PASS_MINUTES)},
                            _reset_key(), algorithm=settings.algorithm)
    return {"reset_token": reset_pass}


@router.post("/reset-password", status_code=204)
def reset_password(payload: ResetPasswordIn, background: BackgroundTasks, db: Session = Depends(get_db)):
    try:
        claims = jwt.decode(payload.reset_token, _reset_key(), algorithms=[settings.algorithm])
        user_id, otp_id = int(claims["sub"]), int(claims["otp"])
    except (JWTError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=400, detail=EXPIRED_PASS)
    # 23 Nov: locked, so two simultaneous resets with the same pass can't both go through
    otp = db.query(PasswordResetOTP).filter(PasswordResetOTP.id == otp_id).with_for_update().first()
    user = db.query(User).filter(User.id == user_id).first()
    if (not otp or not user or otp.user_id != user.id or otp.purpose != "reset"
            or otp.used):   # used = already reset; a newer code deletes this row
        raise HTTPException(status_code=400, detail=EXPIRED_PASS)
    _check_new_password(payload.new_password, user.username, user.email)
    user.hashed_password = hash_password(payload.new_password)
    _password_changed(user)   # signs out every device
    otp.used = True
    if user.email_verified_at is None:
        # 23 Nov: the whole reset succeeded with a code sent to this address, so the owner controls it. Only here:
        # asking for or checking a reset code changes nothing. Employer approval stays a separate step.
        user.email_verified_at = datetime.now(timezone.utc)
    # owner proved access: lift sign-in pauses on her account, from any IP
    db.query(LoginThrottle).filter(LoginThrottle.identifier == user.username).delete(synchronize_session=False)
    db.commit()
    background.add_task(send_email, user.email, *account_emails.password_changed(user.first_name, user.username))
