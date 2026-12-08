"""An employer's decision on an applicant (exploratory testing round 2, 7 Dec 2026). X08: "Missing required skills"
can't be the reason for an applicant who has every required skill (refused for one; dropped, not refused, in a bulk
change). X09: the status change answers whether the employer has now opened the application, so the row's "Not viewed
yet" goes away at once."""
from test_transparency import _apply, _mine, _post


def test_missing_skills_reason_refused_for_a_full_match(client, users):
    employer, student = users.employer(), users.student(skills=("Python", "SQL"))
    job = _post(client, users, employer).json()
    app_id = _apply(client, users, student, job)
    url, h = f"/employer/applications/{app_id}", users.h(employer)
    r = client.patch(url, headers=h, json={"status": "rejected", "reason": "missing_skills"})
    assert r.status_code == 400 and "every required skill" in r.text
    assert _mine(client, users, student, app_id)["status_label"] == "Applied"      # nothing changed
    assert client.patch(url, headers=h, json={"status": "rejected", "reason": "position_filled"}).status_code == 200


def test_bulk_missing_skills_reason_dropped_for_a_full_match(client, users):
    employer = users.employer()
    full, part = users.student(skills=("Python", "SQL")), users.student(skills=("Python",))
    job = _post(client, users, employer).json()
    a_full, a_part = _apply(client, users, full, job), _apply(client, users, part, job)
    r = client.post("/employer/applications/bulk", headers=users.h(employer),
                    json={"ids": [a_full, a_part], "status": "rejected", "reason": "missing_skills"})
    assert r.status_code == 200, r.text
    m_full, m_part = _mine(client, users, full, a_full), _mine(client, users, part, a_part)
    assert m_full["status_label"] == m_part["status_label"] == "Not selected"
    assert m_full["reason"] is None and m_full["reason_skills"] == []
    assert m_part["reason"] == "missing_skills" and m_part["reason_skills"] == ["SQL"]


def test_status_change_says_the_application_is_now_opened(client, users):
    employer, student = users.employer(), users.student(skills=("Python",))
    job = _post(client, users, employer).json()
    app_id = _apply(client, users, student, job)
    r = client.patch(f"/employer/applications/{app_id}", headers=users.h(employer), json={"status": "shortlisted"})
    assert r.status_code == 200 and r.json()["opened"] is True
