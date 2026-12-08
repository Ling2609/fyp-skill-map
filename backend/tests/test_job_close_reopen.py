"""Closing and reopening a job (exploratory testing round 3, 7 Dec 2026): the job row counts those hired through
SkillMap (X21), and reopening puts back only the applicants the close turned down (X22). Findings:
skillmap-design/report-updates/exploratory-testing/findings.md."""
from conftest import sql


def _apply(client, users, student, job):
    r = client.post("/applications", headers=users.h(student), json={"job_id": job["job_ref"]})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_job_row_counts_the_accepted(client, users, post_job):
    employer = users.employer()
    job = post_job(employer)
    a = _apply(client, users, users.student(), job)
    h = users.h(employer)
    row = next(j for j in client.get("/employer/jobs", headers=h).json() if j["id"] == job["id"])
    assert row["accepted"] == 0
    client.patch(f"/employer/applications/{a}", headers=h, json={"status": "accepted"})
    row = next(j for j in client.get("/employer/jobs", headers=h).json() if j["id"] == job["id"])
    assert row["accepted"] == 1


def test_reopening_puts_back_only_those_the_close_turned_down(client, users, post_job, db):
    employer = users.employer()
    job = post_job(employer)
    h = users.h(employer)
    waiting, listed, turned_down = (_apply(client, users, users.student(), job) for _ in range(3))
    client.patch(f"/employer/applications/{listed}", headers=h, json={"status": "shortlisted"})
    r = client.patch(f"/employer/applications/{turned_down}", headers=h,
                     json={"status": "rejected", "reason": "other", "note": "We chose someone with more experience."})
    assert r.status_code == 200, r.text
    url = f"/employer/jobs/{job['id']}"
    assert client.patch(url, headers=h, json={"closed": True, "reason": "filled_other"}).status_code == 200
    status = dict(sql(db, "select id, status from applications where job_id=:j", j=job["id"]).all())
    assert set(status.values()) == {"rejected"}
    r = client.patch(url, headers=h, json={"closed": False})
    assert r.status_code == 200 and r.json()["restored"] == 2
    status = dict(sql(db, "select id, status from applications where job_id=:j", j=job["id"]).all())
    assert status[waiting] in ("applied", "viewed") and status[listed] == "shortlisted"
    assert status[turned_down] == "rejected"                              # the employer's own decision stays
    reasons = dict(sql(db, "select id, reason from applications where job_id=:j", j=job["id"]).all())
    assert reasons[waiting] is None and reasons[listed] is None


