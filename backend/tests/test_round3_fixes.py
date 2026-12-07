"""Exploratory testing round 3 (7 Dec 2026): the AI assistant's CV points and quotes (X17, X18), the plan's last
step written in bold (X19), the close dialog's "hired through SkillMap" (X21), reopening a closed job (X22) and a
device read as a skill (note). Findings: skillmap-design/report-updates/exploratory-testing/findings.md."""
from conftest import sql

from app.routers.chatbot import cv_lines, ensure_profile_step
from app.services.job_skill_store import check_job_skills
from app.services.job_skill_tidy import is_device
from app.services.reply_check import cv_note, looks_like_cv, unlisted_tools, unquote_unverified

NAMES = {n.lower(): n for n in ("Flask", "MySQL", "Swagger", "Python", "REST API", "Docker", "Git", "Develop")}

# Aiman's real reply in round 3 (shortened): his project is a Python REST API with Docker and Git, nothing more
INVENTED = """**Shop API**
- Developed a RESTful API in Python with Flask and MySQL, serving [number?] requests a day
- Documented every endpoint with Swagger for the front-end team
- Packaged the service with Docker and kept the code in Git

Skills not to claim yet: Kubernetes, AWS (missing from your profile)."""
HIS = "Shop API: An online shop backend. Skills: Python, REST API, Docker, Git"


def test_cv_points_name_only_tools_on_the_profile():
    assert looks_like_cv(INVENTED, "help me with my resume")
    tools = unlisted_tools(INVENTED, HIS, NAMES)
    assert tools == ["Flask", "MySQL", "Swagger"]        # Python, REST(ful) API, Docker and Git are his
    note = cv_note(tools)
    assert "Flask, MySQL and Swagger are not in your SkillMap profile" in note
    assert cv_note([]) == ""


def test_the_not_to_claim_line_and_the_verb_are_not_flagged():
    reply = "- Develop a Python script\n- Missing for this job: Flask, MySQL"
    assert unlisted_tools(reply, "Python", NAMES) == []


def test_a_quote_not_in_the_ad_loses_its_quote_marks():
    ad = "We use Docker and Kubernetes to ship services. Experience with CI/CD pipelines is a plus."
    made_up = 'The ad says "containerise every microservice with Docker Compose".'
    real = 'The ad says "Experience with CI/CD pipelines is a plus".'
    assert '"' not in unquote_unverified(made_up, ad)
    assert unquote_unverified(real, ad) == real
    other = 'Your notes say "Docker basics done".'                     # not about the ad: left alone
    assert unquote_unverified(other, ad) == other


def test_a_bold_last_step_is_not_added_twice():
    plan = ("### Learning plan: Docker\n\n| Step | What to do | Time | Done when |\n|---|---|---|---|\n"
            "| 1 | Install Docker | 1 h | It runs |\n"
            "| **Add it to SkillMap** | Add the project to My Profile | 10 min | Docker shows on My Profile |")
    out = ensure_profile_step(plan)
    assert out.lower().count("add it to skillmap") == 1


def test_a_project_with_few_details_is_marked(users, db):
    from app.models.user import User
    student = users.student(skills=("Python",))       # "An online shop backend with a database." and no role
    user = db.get(User, users.ids[student])
    assert any("Shop API" in line and "(few details)" in line for line in cv_lines(user, db))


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


def test_a_device_is_not_a_skill():
    assert is_device("Laptops") and is_device("printer") and is_device("Mobile phones")
    assert not is_device("Printer support") and not is_device("Desktop Support") and not is_device("Routers")
    ad = "Help staff with laptops, Windows, printers and networking. Some Linux is useful."
    mentions = [{"skill": s, "evidence_quote": "Help staff with laptops, Windows, printers and networking",
                 "type": "hard", "level": "required"} for s in ("Laptop", "Windows", "Printer", "Networking")]
    checked = check_job_skills(mentions, ad)
    assert sorted(k["skill"] for k in checked.kept) == ["Networking", "Windows"]
    assert {r["skill"] for r in checked.rejected} >= {"Laptop", "Printer"}
    assert checked.tidy["device"] == 2
