"""
1 Dec 2026 (her review): no screen removes an admin, so scripts/tools/remove_admin.py does it on the server. The row
stays with its details replaced, so the decisions it made still have an author; the last admin can't be removed.
"""
import importlib.util
from pathlib import Path

import pytest

from conftest import PASSWORD, sql

_spec = importlib.util.spec_from_file_location(
    "remove_admin", Path(__file__).resolve().parents[1] / "scripts" / "tools" / "remove_admin.py")
remove_admin = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(remove_admin)


def _username(db, email):
    return sql(db, "select username from users where email=:e", e=email).scalar()


def test_an_admin_is_removed_and_their_decisions_keep_an_author(client, users, db):
    leaving, staying = users.admin(), users.admin()
    student = users.student()
    leaving_id = users.ids[leaving]
    r = client.post(f"/admin/users/{users.ids[student]}/deactivate", headers=users.h(leaving), json={"reason": "Duplicate"})
    assert r.status_code == 200, r.text
    token = users.h(leaving)

    said = remove_admin.remove_admin(db, _username(db, leaving))
    assert "can't sign in" in said

    row = sql(db, "select username, email, first_name, is_active, email_verified_at from users where id=:i", i=leaving_id).one()
    assert row.username == f"deleted-{leaving_id}" and row.email.endswith("@deleted.invalid") and row.first_name == "Deleted"
    assert row.is_active is False and row.email_verified_at is None
    assert client.post("/auth/login", json={"email": leaving, "password": PASSWORD}).status_code in (400, 401, 403)
    assert client.get("/admin/users", headers=token).status_code in (401, 403)          # an open session ends too
    assert sql(db, "select count(*) from admin_actions where admin_id=:i", i=leaving_id).scalar() == 1
    assert client.get("/admin/users", headers=users.h(staying)).status_code == 200


def test_the_last_admin_who_can_sign_in_is_not_removed(users, db):
    only = users.admin()
    sql(db, "update users set is_active=false where role='admin' and id<>:i", i=users.ids[only])
    db.commit()
    with pytest.raises(ValueError, match="only admin"):
        remove_admin.remove_admin(db, _username(db, only))
    assert sql(db, "select is_active from users where id=:i", i=users.ids[only]).scalar() is True


def test_only_admin_accounts_are_removed(users, db):
    users.admin()
    student = users.student()
    with pytest.raises(ValueError, match="No admin account"):
        remove_admin.remove_admin(db, _username(db, student))
    assert sql(db, "select role from users where id=:i", i=users.ids[student]).scalar() == "student"
