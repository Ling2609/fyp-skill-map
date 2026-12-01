"""
Remove an Admin (career office) account. 1 Dec 2026 (her review): no screen deletes or deactivates an admin (Users
refuses), and admins are made on the server with create_admin.py, so this is the matching way out.

Like deleting an employer (admin.py delete_employer), the row stays and its personal details are replaced: the
decisions this admin made (admin_actions) still show who made them as "Deleted admin", instead of vanishing.
Refused when it would leave SkillMap with no admin who can sign in.

Usage (from backend/, venv active):  python scripts/tools/remove_admin.py
"""
import secrets
import sys
from datetime import datetime, timezone

sys.path.append(".")


def remove_admin(db, username: str) -> str:
    """Replaces the admin's personal details so the account can never sign in. Returns what happened; raises
    ValueError (nothing changed) when the account isn't an admin, is already removed, or is the last active admin."""
    from sqlalchemy import func

    from app.models.login_throttle import LoginThrottle
    from app.models.user import User, UserRole
    from app.routers.auth import delete_usage_counts

    name = username.strip().lower()
    user = db.query(User).filter(func.lower(User.username) == name).first()
    if not user or user.role != UserRole.admin:
        raise ValueError(f"No admin account is called '{name}'")
    others = (db.query(User).filter(User.role == UserRole.admin, User.id != user.id, User.is_active.is_(True),
                                    User.email_verified_at.isnot(None)).count())
    if others == 0:
        raise ValueError("This is the only admin who can sign in. Create another with create_admin.py first")

    old_names = [x.lower() for x in (user.username, user.email) if x]
    now = datetime.now(timezone.utc)
    tag = f"deleted-{user.id}"
    user.username, user.email = tag, f"{tag}@deleted.invalid"
    user.first_name, user.last_name = "Deleted", "admin"
    user.hashed_password = "!" + secrets.token_hex(16)      # not a bcrypt hash: no password can ever match
    user.notification_prefs = {}
    user.is_active, user.email_verified_at = False, None
    user.password_changed_at = now                           # ends any session still open
    delete_usage_counts(user.id, db)
    db.query(LoginThrottle).filter(LoginThrottle.identifier.in_(old_names)).delete(synchronize_session=False)
    db.commit()
    return (f"Admin account '{name}' removed: its name, email, username and password are gone and it can't sign in. "
            f"{others} other admin{'s' if others != 1 else ''} can still sign in.")


def main():
    from app.database import SessionLocal

    username = input("Username of the admin to remove: ").strip()
    if input(f"This can't be undone. Type '{username}' again to confirm: ").strip() != username:
        raise SystemExit("The two usernames differ: nothing removed.")
    db = SessionLocal()
    try:
        print(remove_admin(db, username))
    except ValueError as problem:
        raise SystemExit(f"{problem}: nothing removed.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
