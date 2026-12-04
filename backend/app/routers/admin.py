"""
Admin = the university's career office (7 Oct; roadmap "Admin + Employer: COMPLETE flows"). Batch 1: the
dashboard (layout D: to-do first, then counts and two panels) and user management. Every endpoint is admin-only.

Dashboard panels (references.md, "Admin layout"): only totals, never one student's data.
  - to-do: employers waiting for approval, modules whose extracted skills nobody has reviewed yet
  - most common skill gaps (/admin/skill-gaps, its own call): for each student with a profile, their own "skills to learn next" (the same
    recommend_jobs call the Dashboard uses), counted over students. Cached for a few minutes: it runs the
    matching once per student
  - student profiles: grades entered, a project or certificate added, visible to employers

Admin accounts are made with scripts/tools/create_admin.py (admin can't be chosen at sign-up).
"""
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, inspect, or_
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine, get_db
from app.models.job import Job
from app.models.module import Module
from app.models.profile import UserCertification, UserProject
from app.models.programme import AdminAction
from app.models.user import User, UserRole
from app.models.user_module import UserModule
from app.auth.guards import require_admin   # 2 Dec (code audit): the one shared copy of the role check

router = APIRouter(prefix="/admin", tags=["admin"])

GAPS_CACHE_SECONDS = 300
GAPS_TOP = 8
# 29 Nov (her report: "Loading the skill gaps…" for a long time): working the gaps out runs job matching for every
# student, so the last result is served at once and refreshed in the background when it is older than
# GAPS_CACHE_SECONDS or marked stale ("at" = 0 after a change), the way live job ads are tidied ahead of time. Only a
# server that has never worked it out (just started) makes a request wait; warm_gaps() does that at start-up.
_gaps_cache = {"at": 0.0, "value": None}
_gaps_busy = threading.Lock()


def check_admin_schema():
    """Start-up check: the 7 Oct tables and columns must exist (migrations/migrate_admin_structure.py)."""
    tables = set(inspect(engine).get_table_names())
    columns = {c["name"] for c in inspect(engine).get_columns("users")}
    if not {"programmes", "intakes", "programme_modules"} <= tables or "employer_status" not in columns:
        raise RuntimeError("Database not updated: run  python migrations/migrate_admin_structure.py  "
                           "from the backend folder, then start the backend again.")
    if "admin_actions" not in tables:
        raise RuntimeError("Database not updated: run  python migrations/migrate_admin_actions.py  "
                           "from the backend folder, then start the backend again.")
    if "other_links" not in columns:     # 20 Nov
        raise RuntimeError("Database not updated: run  python migrations/migrate_other_links.py  "
                           "from the backend folder, then start the backend again.")
    if "kind" not in {c["name"] for c in inspect(engine).get_columns("programme_modules")}:     # 10 Oct
        raise RuntimeError("Database not updated: run  python migrations/migrate_all_programmes.py  "
                           "from the backend folder, then start the backend again.")
    if "company_ssm" not in columns:                                                            # 20 Nov
        raise RuntimeError("Database not updated: run  python migrations/migrate_employer_details.py  "
                           "from the backend folder, then start the backend again.")
    if "other_codes" not in {c["name"] for c in inspect(engine).get_columns("intakes")}:       # 10 Oct, intakes
        raise RuntimeError("Database not updated: run  python migrations/migrate_intake_modules.py  "
                           "from the backend folder, then start the backend again.")


def _last_actions(db: Session, user_ids: list[int]) -> dict[int, dict]:
    """The newest admin decision on each of these accounts (what the Users list shows under the status)."""
    if not user_ids:
        return {}
    rows = (db.query(AdminAction, User.first_name, User.last_name)
            .outerjoin(User, User.id == AdminAction.admin_id)
            .filter(AdminAction.target_user_id.in_(user_ids))
            .order_by(AdminAction.target_user_id, AdminAction.created_at.desc(), AdminAction.id.desc()))
    latest = {}
    for a, first, last in rows:
        latest.setdefault(a.target_user_id, {"action": a.action, "reason": a.reason, "at": a.created_at,
                                             "by": f"{first or ''} {last or ''}".strip() or "a former admin"})
    return latest


# 20 Nov: public mailbox providers; an employer signing up with one of these isn't using a company address
FREE_MAIL = {"gmail.com", "googlemail.com", "yahoo.com", "ymail.com", "hotmail.com", "outlook.com", "live.com",
             "icloud.com", "me.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com", "yahoo.com.my"}


def _company_checks(u: User) -> dict:
    """What helps the career office decide: the website and SSM number given, and whether the email is a company one."""
    domain = (u.email or "").rsplit("@", 1)[-1].lower()
    site = (u.company_website or "").lower().split("//", 1)[-1].split("/", 1)[0].removeprefix("www.")
    return {"company_website": u.company_website, "company_ssm": u.company_ssm, "free_email": domain in FREE_MAIL,
            "email_matches_site": bool(site) and (domain == site or domain.endswith("." + site))}


def _user_row(u: User, last: dict | None = None) -> dict:
    row = {"last_action": last, "id": u.id, "username": u.username, "name": f"{u.first_name} {u.last_name}".strip(), "email": u.email,
           "role": u.role.value if hasattr(u.role, "value") else u.role, "is_active": u.is_active,
           "company_name": u.company_name, "employer_status": u.employer_status, "created_at": u.created_at}
    if row["role"] == "employer":
        row.update(_company_checks(u))
    return row


# 23 Nov (registration email verification): an account that hasn't verified its email is not shown or counted on
# the admin pages, and every admin action refuses it (_target), so no decision can be recorded against it.
VERIFIED = User.email_verified_at.isnot(None)


def common_skill_gaps(db: Session) -> list[dict]:
    """Skills most often in students' own "skills to learn next", counted over students (top 8 shown), most students first."""
    last, at = _gaps_cache["value"], _gaps_cache["at"]
    if last is not None:
        if time.time() - at >= GAPS_CACHE_SECONDS:
            _refresh_gaps_later()
        return last
    with _gaps_busy:                     # first request after a start: work it out once, others wait for the same result
        if _gaps_cache["value"] is None:
            _work_out_gaps(db)
    return _gaps_cache["value"]


def _refresh_gaps_later() -> None:
    """Work the gaps out again in a background thread (one at a time), with its own database session."""
    if not _gaps_busy.acquire(blocking=False):
        return
    def run():
        db = SessionLocal()
        try:
            _work_out_gaps(db)
        except Exception as e:           # a failed refresh keeps the last result; the next request tries again
            print(f"[admin] skill gaps not refreshed: {type(e).__name__}")
        finally:
            db.close()
            _gaps_busy.release()
    threading.Thread(target=run, name="skill-gaps-refresh", daemon=True).start()


def warm_gaps() -> None:
    """Start-up (app/main.py): work the gaps out once, so the first career-office visit doesn't wait."""
    if _gaps_cache["value"] is None:
        _refresh_gaps_later()


def _work_out_gaps(db: Session) -> None:
    from app.routers.recommend import RecommendRequest, recommend_jobs
    now = time.time()
    counts, names, students = Counter(), {}, 0
    for student in db.query(User).filter(User.role == UserRole.student, User.is_active.is_(True), VERIFIED):
        try:
            result = recommend_jobs(RecommendRequest(top_n=0), db, student)
        except HTTPException:          # empty profile: nothing to count
            continue
        students += 1
        for item in result["skills_to_learn"]:
            key = item["skill"].strip().lower()
            counts[key] += 1
            names.setdefault(key, item["skill"])
    value = [{"skill": names[k], "students": n, "of_students": students} for k, n in counts.most_common(GAPS_TOP)]
    _gaps_cache.update(at=now, value=value)
    _snapshot(value)


def _week(d: datetime) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def _snapshot(gaps: list[dict]) -> None:
    """Keep the first count of each week in MongoDB (20 Nov, her pick). MongoDB off: nothing is kept, nothing breaks."""
    if not gaps:
        return
    from pymongo.errors import PyMongoError
    from app.mongo import gap_snapshots
    now = datetime.now(timezone.utc)
    try:
        gap_snapshots().update_one({"_id": _week(now)}, {"$setOnInsert": {
            "at": now, "of_students": gaps[0]["of_students"],
            "gaps": [{"skill": g["skill"], "students": g["students"]} for g in gaps]}}, upsert=True)
    except PyMongoError as e:
        print(f"[admin] gap snapshot not saved: {type(e).__name__}")


def gap_history(n: int = 8) -> list[dict]:
    """The last n weekly snapshots, oldest first; [] when MongoDB is off."""
    from pymongo.errors import PyMongoError
    from app.mongo import gap_snapshots
    try:
        rows = list(gap_snapshots().find().sort("_id", -1).limit(n))
    except PyMongoError:
        return []
    return [{"week": r["_id"], "at": r["at"], "of_students": r["of_students"], "gaps": r["gaps"]} for r in reversed(rows)]


RECENT_DAYS = 30     # the same window as the header's "new in 30 days"


def _recent(db: Session, n: int = 8) -> list[dict]:
    """The newest n events of the last RECENT_DAYS days: sign-ups (students, employers) and admin decisions."""
    since = datetime.now(timezone.utc) - timedelta(days=RECENT_DAYS)
    joined = (db.query(User).filter(User.role != UserRole.admin, User.created_at >= since, VERIFIED)
              .order_by(User.created_at.desc()).limit(n).all())
    events = [{"kind": "joined", "at": u.created_at, "name": u.company_name if u.role == UserRole.employer and u.company_name
               else " ".join(filter(None, [u.first_name, u.last_name])) or u.username, "role": u.role.value} for u in joined]
    for act, target in (db.query(AdminAction, User).join(User, User.id == AdminAction.target_user_id)
                        .filter(AdminAction.created_at >= since).order_by(AdminAction.created_at.desc()).limit(n).all()):
        events.append({"kind": act.action, "at": act.created_at, "role": target.role.value,
                       "name": target.company_name if target.role == UserRole.employer and target.company_name
                       else " ".join(filter(None, [target.first_name, target.last_name])) or target.username})
    events.sort(key=lambda e: e["at"] or datetime.min.replace(tzinfo=timezone.utc), reverse=True)
    return events[:n]


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    pending = (db.query(User).filter(User.role == UserRole.employer, User.employer_status == "pending", VERIFIED)
               .order_by(User.created_at).all())
    unreviewed = db.query(Module).filter(Module.skills_reviewed_at.is_(None)).order_by(Module.level, Module.code)
    live = db.query(Job).filter(Job.source == "live", Job.gone_at.is_(None), Job.hidden_by_admin_at.is_(None))

    student_ids = db.query(User.id).filter(User.role == UserRole.student, User.is_active.is_(True), VERIFIED)
    with_grades = db.query(func.count(func.distinct(UserModule.user_id))).filter(
        UserModule.user_id.in_(student_ids)).scalar()
    with_extra = len({uid for (uid,) in db.query(UserProject.user_id).filter(UserProject.user_id.in_(student_ids))}
                     | {uid for (uid,) in db.query(UserCertification.user_id)
                        .filter(UserCertification.user_id.in_(student_ids))})
    students = student_ids.count()
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)
    return {
        "todo": {
            "pending_employers": [_user_row(u) for u in pending],
            "modules_to_review": unreviewed.count(),
            "modules_to_review_sample": [{"code": m.code, "name": m.name} for m in unreviewed.limit(3)],
        },
        "counts": {
            "students": students,
            "employers": db.query(User).filter(User.role == UserRole.employer, VERIFIED,
                                               User.employer_status == "approved").count(),
            "live_jobs": live.count(),
            "students_new_30d": db.query(User).filter(User.role == UserRole.student, User.is_active.is_(True), VERIFIED,
                                                      User.created_at >= month_ago).count(),
            "employers_pending": len(pending),
            "modules": db.query(Module).count(),
            "modules_reviewed": db.query(Module).filter(Module.skills_reviewed_at.isnot(None)).count(),
            "newest_live_job_at": db.query(func.max(Job.created_at)).filter(Job.source == "live").scalar(),
        },
        # 20 Nov (her review: a card of what happened lately): the newest sign-ups and the latest admin decisions, one list
        "recent": _recent(db),
        "profiles": {"students": students, "with_grades": with_grades, "with_project_or_cert": with_extra,
                     "visible_to_employers": db.query(User).filter(User.role == UserRole.student, VERIFIED,
                                                                   User.is_active.is_(True),
                                                                   User.is_visible_to_employers.is_(True)).count()},
    }


@router.get("/skill-gaps")
def skill_gaps(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Its own call: it runs the matching for every student, so the dashboard opens first and this panel fills in.
    4 Dec: `full` is the long name of a short form ("DNS" -> "Domain Name System"), else null (skill_names.long_name)."""
    from app.services.skill_names import long_name
    return [{**g, "full": long_name(g["skill"])} for g in common_skill_gaps(db)]


@router.get("/skill-gaps/history")
def skill_gap_history(admin: User = Depends(require_admin)):
    """The weekly copies of the skill gaps (20 Nov), oldest first, so the dashboard can show the change since last time."""
    return gap_history()


@router.get("/counts")
def counts(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """The sidebar's badges: two small counts, cheap enough to ask on every page."""
    return {"pending_employers": db.query(User).filter(User.role == UserRole.employer, VERIFIED,
                                                       User.employer_status == "pending").count(),
            "modules_to_review": db.query(Module).filter(Module.skills_reviewed_at.is_(None)).count()}


def _search(query, q: str):
    """Part of a name, username, email or company."""
    if not q.strip():
        return query
    like = f"%{q.strip().lower()}%"
    return query.filter(or_(func.lower(User.username).like(like), func.lower(User.email).like(like),
                            func.lower(User.first_name + " " + User.last_name).like(like),
                            func.lower(func.coalesce(User.company_name, "")).like(like)))


@router.get("/users/counts")
def user_counts(q: str = "", db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """The numbers on the Users filter buttons (7 Oct), for the current search text."""
    base = _search(db.query(User).filter(VERIFIED), q)
    return {"all": base.count(),
            "students": base.filter(User.role == UserRole.student).count(),
            "employers": base.filter(User.role == UserRole.employer).count(),
            "waiting": base.filter(User.role == UserRole.employer, User.employer_status == "pending").count(),
            # 20 Nov (her question: where are rejected employers?): their own filter; reasons are in View history
            "not_approved": base.filter(User.role == UserRole.employer, User.employer_status == "rejected").count(),
            "deactivated": base.filter(User.is_active.is_(False)).count()}


@router.get("/users")
def list_users(role: str = "", status: str = "", q: str = "", db: Session = Depends(get_db),
               admin: User = Depends(require_admin)):
    """All accounts, newest first. role: student / employer / admin; status: pending / approved / rejected /
    inactive; q: part of a name, username, email or company. Unverified accounts are left out (23 Nov)."""
    query = db.query(User).filter(VERIFIED)
    if role:
        if role not in {r.value for r in UserRole}:
            raise HTTPException(status_code=400, detail="Unknown role.")
        query = query.filter(User.role == UserRole(role))
    if status == "inactive":
        query = query.filter(User.is_active.is_(False))
    elif status:
        query = query.filter(User.employer_status == status)
    users = _search(query, q).order_by(User.created_at.desc()).limit(500).all()
    latest = _last_actions(db, [u.id for u in users])
    return [_user_row(u, latest.get(u.id)) for u in users]


@router.get("/users/{user_id}/history")
def user_history(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """Every admin decision on one account, newest first."""
    if not db.get(User, user_id):
        raise HTTPException(status_code=404, detail="User not found.")
    rows = (db.query(AdminAction, User.first_name, User.last_name).outerjoin(User, User.id == AdminAction.admin_id)
            .filter(AdminAction.target_user_id == user_id)
            .order_by(AdminAction.created_at.desc(), AdminAction.id.desc()))
    return [{"action": a.action, "reason": a.reason, "at": a.created_at,
             "by": f"{first or ''} {last or ''}".strip() or "a former admin"} for a, first, last in rows]


class Reason(BaseModel):
    reason: str = Field(default="", max_length=300)


REASON_NEEDED = "Please give a short reason (it is kept in the account's history)."


def _reason(body: Reason | None, required: bool) -> str | None:
    text = " ".join(((body.reason if body else "") or "").split())
    if required and len(text) < 3:
        raise HTTPException(status_code=400, detail=REASON_NEEDED)
    return text or None


def _record(db: Session, admin: User, user: User, action: str, reason: str | None) -> dict:
    db.add(AdminAction(admin_id=admin.id, target_user_id=user.id, action=action, reason=reason))
    db.commit()
    return _user_row(user, _last_actions(db, [user.id]).get(user.id))


def _target(user_id: int, db: Session, admin: User) -> User:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="You can't change your own account here.")
    if user.email_verified_at is None:   # 23 Nov: the rule itself, not just a hidden row (a direct request too)
        raise HTTPException(status_code=409, detail="This account hasn't verified its email yet.")
    return user


# Every decision is written to admin_actions (who, when, what, why). A reason is required to deactivate AND to
# reactivate (GitHub's rule), optional to reject (later shown to the employer), not asked to approve.

@router.post("/users/{user_id}/approve")
def approve_employer(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    return _set_employer_status(user_id, "approved", None, db, admin)


@router.post("/users/{user_id}/reject")
def reject_employer(user_id: int, body: Reason | None = None, db: Session = Depends(get_db),
                    admin: User = Depends(require_admin)):
    return _set_employer_status(user_id, "rejected", _reason(body, required=False), db, admin)


def _set_employer_status(user_id: int, status: str, reason: str | None, db: Session, admin: User) -> dict:
    user = _target(user_id, db, admin)
    if user.role != UserRole.employer:
        raise HTTPException(status_code=400, detail="Only employer accounts are approved or rejected.")
    if user.employer_status == status:
        raise HTTPException(status_code=400, detail=f"This employer is already {status}.")
    user.employer_status = status
    return _record(db, admin, user, "approve" if status == "approved" else "reject", reason)


@router.post("/users/{user_id}/deactivate")
def deactivate_user(user_id: int, body: Reason | None = None, db: Session = Depends(get_db),
                    admin: User = Depends(require_admin)):
    """Signs the user out on their next request and blocks sign-in; nothing is deleted."""
    user = _target(user_id, db, admin)
    if user.role == UserRole.admin:
        raise HTTPException(status_code=400, detail="Admin accounts can't be deactivated here.")
    if not user.is_active:
        raise HTTPException(status_code=400, detail="This account is already deactivated.")
    reason = _reason(body, required=True)
    user.is_active = False
    _gaps_cache["at"] = 0.0          # stale: refreshed in the background on the next visit
    return _record(db, admin, user, "deactivate", reason)


def _employer_effects(user: User, db: Session) -> dict:
    """1 Dec (her review: no fixed sentences; the form must say what WILL happen to THIS employer). Counted with the
    same rules delete_employer applies, so the numbers in the form are the numbers changed."""
    from app.models.application import Application, JobInvitation
    from app.services.transparency import WAITING, DECIDED
    jobs = db.query(Job).filter(Job.posted_by_user_id == user.id).all()
    ids = [j.id for j in jobs]
    apps = db.query(Application.status).filter(Application.job_id.in_(ids)).all() if ids else []
    return {"jobs": len(jobs), "open_jobs": sum(1 for j in jobs if not j.closed_at),
            "waiting": sum(1 for (st,) in apps if st in WAITING),
            "decided": sum(1 for (st,) in apps if st in DECIDED),
            "invitations": db.query(JobInvitation).filter(JobInvitation.job_id.in_(ids),
                                                          JobInvitation.dismissed_at.is_(None)).count() if ids else 0,
            "has_website": bool(user.company_website), "has_ssm": bool(user.company_ssm)}


@router.get("/users/{user_id}/delete-employer")
def delete_employer_preview(user_id: int, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    """What deleting this employer would change, for the confirmation form (nothing is changed here)."""
    user = _target(user_id, db, admin)
    if user.role != UserRole.employer:
        raise HTTPException(status_code=400, detail="Only employer accounts are deleted here. Students delete their own.")
    return _employer_effects(user, db)


@router.post("/users/{user_id}/delete-employer")
def delete_employer(user_id: int, body: Reason | None = None, db: Session = Depends(get_db),
                    admin: User = Depends(require_admin)):
    """30 Nov (audit: an employer could not delete their account at all). Employers ask the career office; an admin
    deletes it here. Their personal data goes; what students' records point at stays (PDPA s.10 retention, and
    anonymising instead of removing rows, ICO "right to erasure" guidance on shared records):
      - name, email, username, password, website and SSM number are replaced; sign-in is impossible;
      - the company name stays, because it is on job ads students applied to (a business, not a person);
      - every open job is closed ("employer_left"); applicants still waiting are told, as with any close;
      - unanswered invitations are withdrawn;
      - decided applications (Accepted / Not selected) stay, so a student's history still makes sense.
    The account then leaves the Users list (its email is no longer verified). The decision stays in admin_actions."""
    from app.models.application import Application, ApplicationEvent, JobInvitation
    from app.routers.auth import delete_usage_counts
    from app.services.transparency import WAITING
    import secrets
    user = _target(user_id, db, admin)
    if user.role != UserRole.employer:
        raise HTTPException(status_code=400, detail="Only employer accounts are deleted here. Students delete their own.")
    reason = _reason(body, required=True)
    effects = _employer_effects(user, db)     # what is about to change, returned so the admin is told exactly that
    now = datetime.now(timezone.utc)
    for job in db.query(Job).filter(Job.posted_by_user_id == user.id):
        if not job.closed_at:
            job.closed_at, job.close_reason = now, "employer_left"
        for a in db.query(Application).filter(Application.job_id == job.id, Application.status.in_(WAITING)):
            a.status, a.status_changed_at, a.reason = "rejected", now, "employer_left"
            db.add(ApplicationEvent(application_id=a.id, kind="status", status="rejected", created_at=now))
        db.query(JobInvitation).filter(JobInvitation.job_id == job.id, JobInvitation.dismissed_at.is_(None))             .delete(synchronize_session=False)
    old_names = [x.lower() for x in (user.username, user.email) if x]
    tag = f"deleted-{user.id}"
    user.username, user.email = tag, f"{tag}@deleted.invalid"
    user.first_name, user.last_name = "Deleted", "employer"
    user.hashed_password = "!" + secrets.token_hex(16)      # not a bcrypt hash: no password can ever match
    user.company_website = user.company_ssm = None
    user.notification_prefs = {}
    user.is_active, user.email_verified_at, user.employer_status = False, None, "deleted"
    user.password_changed_at = now                           # ends any session still open
    delete_usage_counts(user.id, db)
    from app.models.login_throttle import LoginThrottle
    db.query(LoginThrottle).filter(LoginThrottle.identifier.in_(old_names)).delete(synchronize_session=False)
    db.add(AdminAction(admin_id=admin.id, target_user_id=user.id, action="delete", reason=reason))
    db.commit()
    return {"deleted": user.id, **effects}


@router.post("/users/{user_id}/reactivate")
def reactivate_user(user_id: int, body: Reason | None = None, db: Session = Depends(get_db),
                    admin: User = Depends(require_admin)):
    user = _target(user_id, db, admin)
    if user.is_active:
        raise HTTPException(status_code=400, detail="This account is already active.")
    reason = _reason(body, required=True)
    user.is_active = True
    _gaps_cache["at"] = 0.0          # stale: refreshed in the background on the next visit
    return _record(db, admin, user, "reactivate", reason)
