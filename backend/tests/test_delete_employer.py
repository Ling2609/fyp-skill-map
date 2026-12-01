"""
30 Nov 2026 (audit): deleting an employer's account, and the daily tidy of security records.

An employer can't delete their own account (their jobs and decisions are part of students' records); they ask the
career office, and an admin deletes it in Users. Their personal details go; the company name and students' records stay.
"""
from datetime import datetime, timedelta, timezone

import pytest

from conftest import PASSWORD, sql


@pytest.fixture
def chats(monkeypatch):
    """Chat history (MongoDB) stood in for, as in test_delete_account.py: deleting an account deletes chats too."""
    import app.mongo

    class Fake:
        def delete_many(self, query):
            return type("R", (), {"deleted_count": 0})()
    monkeypatch.setattr(app.mongo, "chat_sessions", lambda: Fake())


def _apply(client, users, student, job):
    r = client.post("/applications", headers=users.h(student), json={"job_id": job["job_ref"]})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_admin_deletes_an_employer_and_students_are_told(client, users, post_job, db):
    admin, employer, student = users.admin(), users.employer(), users.student()
    emp_id = users.ids[employer]
    job = post_job(employer, title="QA Tester")
    app_id = _apply(client, users, student, job)

    # a reason is required, as for deactivating
    assert client.post(f"/admin/users/{emp_id}/delete-employer", headers=users.h(admin), json={"reason": ""}).status_code in (400, 422)
    r = client.post(f"/admin/users/{emp_id}/delete-employer", headers=users.h(admin), json={"reason": "Asked by email"})
    assert r.status_code == 200, r.text

    # personal details gone, the company name kept; sign-in impossible
    row = sql(db, "select username, email, first_name, company_name, company_ssm, company_website, is_active, "
                  "email_verified_at, employer_status from users where id=:i", i=emp_id).one()
    assert row.username == f"deleted-{emp_id}" and row.email.endswith("@deleted.invalid") and row.first_name == "Deleted"
    assert row.company_name == "Kayu Digital Sdn Bhd" and row.company_ssm is None and row.company_website is None
    assert row.is_active is False and row.email_verified_at is None and row.employer_status == "deleted"
    assert client.post("/auth/login", json={"email": employer, "password": PASSWORD}).status_code in (400, 401, 403)

    # the job closed; the student still waiting is told why
    closed = sql(db, "select closed_at, close_reason from jobs where job_id=:j", j=job["job_ref"]).one()
    assert closed.closed_at is not None and closed.close_reason == "employer_left"
    mine = next(a for a in client.get("/applications/mine", headers=users.h(student)).json() if a["id"] == app_id)
    assert mine["status"] == "rejected" and mine["employer_left"] is True and mine["job_closed"] is True

    # the account leaves the Users list; the decision stays in its history
    assert all(u["id"] != emp_id for u in client.get("/admin/users", headers=users.h(admin)).json())
    assert sql(db, "select action from admin_actions where target_user_id=:i order by id desc limit 1", i=emp_id).scalar() == "delete"


def test_students_are_told_whether_someone_was_already_accepted(client, users, post_job, db):
    """1 Dec (her review): "No one was selected" is only true when no one was accepted. My Applications chooses its
    words from job_stats.accepted; an accepted student keeps their offer."""
    admin, employer = users.admin(), users.employer()
    hired, waiting = users.student(), users.student()
    job = post_job(employer, title="Data Analyst")
    hired_id, waiting_id = _apply(client, users, hired, job), _apply(client, users, waiting, job)
    sql(db, "update applications set status='accepted' where id=:i", i=hired_id)
    db.commit()

    r = client.post(f"/admin/users/{users.ids[employer]}/delete-employer", headers=users.h(admin), json={"reason": "Asked by email"})
    assert r.status_code == 200, r.text
    told = next(a for a in client.get("/applications/mine", headers=users.h(waiting)).json() if a["id"] == waiting_id)
    assert told["status"] == "rejected" and told["reason"] == "employer_left" and told["job_stats"]["accepted"] == 1
    kept = next(a for a in client.get("/applications/mine", headers=users.h(hired)).json() if a["id"] == hired_id)
    assert kept["status"] == "accepted" and kept["employer_left"] is True


def test_the_form_shows_the_real_effects_and_the_deletion_does_exactly_that(client, users, post_job, db):
    """1 Dec (her review: no fixed sentences): the preview counts what will change for THIS employer, changes nothing,
    and the deletion returns the same counts."""
    admin, employer = users.admin(), users.employer()
    emp_id = users.ids[employer]
    open_job, closed_job = post_job(employer, title="Open role"), post_job(employer, title="Old role")
    waiting_id = _apply(client, users, users.student(), open_job)
    hired_id = _apply(client, users, users.student(), closed_job)
    sql(db, "update applications set status='accepted' where id=:i", i=hired_id)
    sql(db, "update jobs set closed_at=now(), close_reason='filled_skillmap' where job_id=:j", j=closed_job["job_ref"])
    db.commit()

    url = f"/admin/users/{emp_id}/delete-employer"
    preview = client.get(url, headers=users.h(admin))
    assert preview.status_code == 200, preview.text
    p = preview.json()
    assert (p["jobs"], p["open_jobs"], p["waiting"], p["decided"], p["invitations"]) == (2, 1, 1, 1, 0)
    assert sql(db, "select status from applications where id=:i", i=waiting_id).scalar() == "applied"   # nothing changed

    done = client.post(url, headers=users.h(admin), json={"reason": "Asked by email"}).json()
    assert {k: done[k] for k in ("jobs", "open_jobs", "waiting", "decided", "invitations")} == \
        {k: p[k] for k in ("jobs", "open_jobs", "waiting", "decided", "invitations")}
    assert sql(db, "select status from applications where id=:i", i=waiting_id).scalar() == "rejected"
    assert client.get(f"/admin/users/{users.ids[users.student()]}/delete-employer", headers=users.h(admin)).status_code == 400


def test_only_employers_are_deleted_by_an_admin(client, users):
    admin, student = users.admin(), users.student()
    r = client.post(f"/admin/users/{users.ids[student]}/delete-employer", headers=users.h(admin), json={"reason": "test"})
    assert r.status_code == 400


def test_an_employer_cannot_delete_their_own_account(client, users):
    employer = users.employer()
    r = client.post("/auth/me/delete", headers=users.h(employer), json={"password": PASSWORD})
    assert r.status_code == 403


def test_deleting_a_student_removes_their_ai_usage_counts(client, users, db, chats):
    student = users.student(skills=())
    sid = users.ids[student]
    now = datetime.now(timezone.utc)
    for key in (f"ai:hour:user:{sid}", f"ai:day:user:{sid}", f"ai:inflight:user:{sid}:abc123"):
        sql(db, "insert into request_counts (key, window_start, count) values (:k, :w, 3)", k=key, w=now)
    assert client.post("/auth/me/delete", headers=users.h(student), json={"password": PASSWORD}).status_code == 204
    left = sql(db, "select count(*) from request_counts where key like :k", k=f"ai:%:user:{sid}%").scalar()
    assert left == 0


def test_the_tidy_deletes_old_failed_sign_ins_but_keeps_recent_and_paused_ones(db):
    from app.routers.auth import delete_old_codes
    now = datetime.now(timezone.utc)
    sql(db, "delete from login_attempts where identifier like 'tidy-%'")
    rows = [("tidy-old", now - timedelta(days=2), None), ("tidy-new", now - timedelta(hours=2), None),
            ("tidy-paused", now - timedelta(days=2), now + timedelta(minutes=10)), ("tidy-undated", None, None)]
    for ident, at, locked in rows:
        sql(db, "insert into login_attempts (identifier, ip, failed_count, last_failed_at, locked_until) "
                "values (:i, '1.2.3.4', 3, :a, :l)", i=ident, a=at, l=locked)
    delete_old_codes()
    kept = {r[0] for r in sql(db, "select identifier from login_attempts where identifier like 'tidy-%'")}
    assert kept == {"tidy-new", "tidy-paused"}
