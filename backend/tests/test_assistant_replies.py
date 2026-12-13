"""The AI Assistant's replies (exploratory testing round 3, 7 Dec 2026): CV points name only tools on the student's
profile (X17), a quote not in the job ad loses its quote marks (X18), a bold last plan step is not added twice (X19),
and a project with few details is marked for the assistant. Findings:
skillmap-design/report-updates/exploratory-testing/findings.md."""
from app.routers.chatbot import cv_lines, ensure_profile_step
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




# 14 Dec (testing D5): the student asked for CV points, the assistant asked for details, the student said "Just write the
# bullets"; the reply (her real one, shortened) named Flask, Django, MySQL, AWS and GCP and was not checked, because
# only the last message was read for "CV" and the gap mark was "[percentage?]", not "[number?]"
REAL = """* Developed a full-stack room-booking web application using Python (Flask/Django) for the back-end
* Designed and optimized the database schema (e.g., PostgreSQL/MySQL), reducing query latency by [percentage?]
* Deployed the app on a cloud platform (e.g., AWS/GCP) and managed version control with Git"""


def test_a_cv_request_in_an_earlier_message_is_still_checked():
    asked = "Write 3 CV bullet points for my final year project.\nI did the full stack. Just write the bullets."
    assert looks_like_cv("- Built it with Flask", asked)                 # "CV" in an earlier message
    assert looks_like_cv(REAL, "Just write the bullets.")              # any [ …? ] gap mark
    names = {n.lower(): n for n in ("Python", "Flask", "Django", "PostgreSQL", "MySQL", "AWS", "GCP", "Git")}
    assert unlisted_tools(REAL, "Skills: Python, PostgreSQL, Git", names) == ["Flask", "Django", "MySQL", "AWS", "GCP"]
