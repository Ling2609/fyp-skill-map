"""
Seed data in EVERY state, for all three roles, with volume (1 Dec 2026, her request: "seed data with different
variants, different volume, in different states for three roles"). It complements seed_demo.py (a small realistic set):
this one exists to show and test each screen's states, empty, typical and long.

  Career office  2 admins (so scripts/tools/remove_admin.py can be shown: it refuses the last one) and a decision
                 history: approve, reject (with a reason), deactivate, reactivate, delete an employer
  Employers      Seri Teknologi   approved, website + SSM; 6 jobs, one in each state:
                                    open with many applicants · paused (no new applications) · decision date moved
                                    once · decision date passed · filled on SkillMap · closed without filling, after
                                    hiring one
                 Rimba Data       approved, an older sign-up (no website or SSM); filled another way · closed without
                                    filling, no one hired · one open job
                 Awan Labs        approved, no jobs yet (the empty screens)
                 Cendana Soft     waiting for approval
                 Quick Hire       not approved, with the reason
                 Pelangi Apps     approved with a job, then deactivated (its job is hidden from students)
                 Sutera Systems   had applicants (one accepted), then left SkillMap: its account was deleted
  Students       8 named ones, each showing particular states (see NAMED), plus --students N generated ones
                 (default 30): most visible, some with empty profiles, many applying to one job (a long list) and
                 more than 10 "graduates who fit" another (the Dashboard's "best 10 of N")

Like seed_demo.py, everything goes through SkillMap's own API with the skills given (no AI calls, no Groq tokens),
except what only time can do (an old application, a passed decision date), which is moved back in the database.
Your modules, programmes and live jobs are used as they are; nothing of yours is changed. Every account's email ends
in @skillmap-seed.example.com (reserved for examples, never a real mailbox); --remove deletes them all, including
the employer that "left" (found through the seed admins' decision history).

Run from backend/ with the venv on (your usual DATABASE_URL in backend/.env; MongoDB may be on or off):
    python scripts/tools/seed_states.py                 add everything (30 generated students)
    python scripts/tools/seed_states.py --students 60   more volume
    python scripts/tools/seed_states.py --remove        delete every seed account and what belongs to it
Then restart your backend so the new jobs are in its job list. All seed accounts use the password SEED_PASSWORD
(or your own, given in the SEED_PASSWORD environment variable: required on the live server).
"""
import argparse
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)
# No AI is needed (every skill is given) and no email is sent (the addresses are not real mailboxes)
os.environ.update(GROQ_API_KEY="", GEMINI_API_KEY="", COHERE_API_KEY="", MISTRAL_API_KEY="",
                  SMTP_USER="", SMTP_PASSWORD="", E2E_OUTBOX="0", IP_LIMIT_MULTIPLIER="1000")

DOMAIN = "skillmap-seed.example.com"
PUBLISHED_PASSWORD = "Coral-Ferry-73"   # nosec B105: a published demo password for example.com accounts, not a secret

# 7 Dec: the password above is published (this file is on GitHub), so it is for laptops only. On the live server
# (PRODUCTION=1) anyone who reads this file could sign in to these accounts, so the script refuses there unless you
# give a password of your own in SEED_PASSWORD. With one given, the start-up check is skipped for this one process only
# (it sends no email: SMTP is cleared above); the running backend keeps PRODUCTION=1.
SEED_PASSWORD = os.environ.get("SEED_PASSWORD") or PUBLISHED_PASSWORD
if os.environ.get("PRODUCTION", "").strip().lower() in ("1", "true", "yes", "on") and "--remove" not in sys.argv:
    if SEED_PASSWORD == PUBLISHED_PASSWORD:
        sys.exit("\nThis is the live server (PRODUCTION=1) and SEED_PASSWORD is not set, so these accounts would use the "
                 "password published on GitHub. Choose one of your own first:\n"
                 "  read -s -p 'Password for the seed accounts: ' SEED_PASSWORD; echo; export SEED_PASSWORD\n"
                 "  docker compose -f docker-compose.prod.yml exec -e SEED_PASSWORD=\"$SEED_PASSWORD\" backend "
                 "python scripts/tools/seed_states.py\n")
    os.environ["PRODUCTION"] = "0"

# ── Employers and their jobs ───────────────────────────────────────────────────────────────────────────────────────
# state: what happens to the account; each job's "then" says what happens to the job after applications are in
EMPLOYERS = [
    dict(key="seri", first="Hana", last="Yusof", company="Seri Teknologi Sdn Bhd", website="seri-teknologi.example",
         ssm="202001017764", state="approved", jobs=[
        dict(key="backend", title="Graduate Backend Developer", category=("Developers", "Software"), decide=45,
             required=("Python", "SQL", "REST API", "Git"), nice=("Docker", "PostgreSQL"),
             qualification="bachelor", field="Computer Science, Software Engineering or a related field",
             languages=["English", "Malay"],
             text="Build and maintain REST APIs in Python for our booking platform. You will write SQL against "
                  "PostgreSQL, review code in Git and deploy with Docker. Fresh graduates are welcome."),
        dict(key="frontend", title="Junior Frontend Developer", category=("Developers", "Software"), decide=30,
             required=("JavaScript", "React", "HTML", "CSS"), nice=("TypeScript",), then="paused",
             text="Build user interfaces in React with JavaScript, HTML and CSS. TypeScript is a plus."),
        dict(key="support", title="IT Support Associate", category=("Support", "Help Desk", "Network"), decide=30,
             required=("Troubleshooting", "Networking", "Windows"), nice=("Linux",), then="moved",
             qualification="diploma", languages=["English", "Malay", "Mandarin"],
             text="Help staff with laptops, Windows, printers and networking. Some Linux is useful."),
        dict(key="qa", title="Graduate QA Engineer", category=("Testing", "Quality", "Developers"), decide=14,
             required=("Software Testing", "SQL"), nice=("Selenium",), then="date_passed",
             text="Plan and run tests for our web apps, check data with SQL and automate tests with Selenium."),
        dict(key="devops", title="Junior DevOps Engineer", category=("Network", "System", "Cloud"), decide=30,
             required=("Linux", "Docker", "Git"), nice=("AWS",), then="filled_skillmap",
             text="Keep our services running on Linux servers with Docker, Git and AWS."),
        dict(key="datasupport", title="Data Support Analyst", category=("Data", "Database"), decide=30,
             required=("SQL", "Excel"), nice=("Power BI",), then="not_filling_after_hire",
             text="Answer data requests with SQL and Excel; build simple Power BI reports."),
    ]),
    dict(key="rimba", first="Ravi", last="Kumar", company="Rimba Data Sdn Bhd", website=None, ssm=None,
         state="approved_old", jobs=[
        dict(key="analyst", title="Junior Data Analyst", category=("Data", "Database", "Business"), decide=30,
             required=("SQL", "Python"), nice=("Tableau",), then="filled_other",
             text="Analyse sales data with SQL and Python and present it in Tableau."),
        dict(key="trainee", title="Systems Trainee", category=("Network", "System", "Support"), decide=30,
             required=("Linux", "Networking"), nice=(), then="not_filling",
             text="Learn to run our Linux servers and office network."),
        dict(key="network", title="Junior Network Technician", category=("Network", "System", "Support"), decide=30,
             required=("Networking", "Troubleshooting"), nice=("Linux",),
             text="Install and fix our clients' office networks; Linux is a plus."),
    ]),
    dict(key="awan", first="Daniel", last="Teo", company="Awan Labs Sdn Bhd", website="awan-labs.example",
         ssm="202401002251", state="approved", jobs=[]),
    dict(key="cendana", first="Nora", last="Ismail", company="Cendana Soft Sdn Bhd", website="cendana-soft.example",
         ssm="202301025573", state="waiting", jobs=[]),
    dict(key="quickhire", first="Alex", last="Wong", company="Quick Hire Agency", website="quickhire.example",
         ssm="202101009918", state="rejected", jobs=[]),
    dict(key="pelangi", first="Siva", last="Raman", company="Pelangi Apps Sdn Bhd", website="pelangi-apps.example",
         ssm="201901007745", state="deactivated", jobs=[
        dict(key="mobile", title="Junior Mobile Developer", category=("Developers", "Software"), decide=30,
             required=("Kotlin", "Android"), nice=("Firebase",),
             text="Build Android apps in Kotlin with Firebase."),
    ]),
    dict(key="sutera", first="Lily", last="Chan", company="Sutera Systems Sdn Bhd", website="sutera-systems.example",
         ssm="201801030021", state="left", jobs=[
        dict(key="appdev", title="Graduate Application Developer", category=("Developers", "Software"), decide=30,
             required=("Java", "SQL"), nice=("Spring Boot",),
             text="Build business applications in Java with SQL databases; Spring Boot is a plus."),
        dict(key="intern", title="IT Intern", category=("Support", "Network", "Developers"), decide=30,
             required=("Troubleshooting",), nice=(),
             text="Six months helping our IT team with support tickets and small scripts."),
    ]),
]

# ── Named students: each shows particular states ──────────────────────────────────────────────────────────────────
# skills: given as a project (no AI); grades: how many of the intake's modules get a grade
NAMED = [
    dict(key="nadia", first="Nadia", last="Hassan", grades=12, visible=True, goal=("Developers", "Software"),
         skills=("Python", "SQL", "REST API", "Git", "Docker"), headline="Backend developer in the making",
         cert=("AWS Certified Cloud Practitioner", "Amazon Web Services", ["AWS", "Cloud Computing"]),
         experience=dict(kind="work", category="internship", role="Software Engineering Intern",
                         organisation="Seri Teknologi Sdn Bhd", start_month="2026-03", end_month="2026-08",
                         description="Wrote Python tests and SQL reports for the booking team.",
                         skills=["Python", "SQL", "Unit Testing"]),
         note="every section of the profile filled; applications at several stages; 3 on other sites"),
    dict(key="haris", first="Haris", last="Ibrahim", grades=10, visible=True, goal=("Testing", "Quality", "Developers"),
         skills=("SQL", "Software Testing", "Linux", "Networking", "Excel", "Python", "Docker", "Git"),
         headline="Tester who likes data", note="every closed-job outcome: filled, filled another way, closed with "
         "and without a hire, no decision by the promised date"),
    dict(key="sofia", first="Sofia", last="Tan", grades=10, visible=True, goal=("Developers", "Software"),
         skills=("Python", "SQL", "Troubleshooting", "Networking"), headline="",
         note="invitations: one open, one declined with a reason, one with no reply"),
    dict(key="ryan", first="Ryan", last="Lee", grades=8, visible=True, goal="no_live_jobs",
         skills=("Java", "SQL"), headline="", note="a career goal that has no live jobs right now"),
    dict(key="mei", first="Mei Ling", last="Goh", grades=6, visible=False, goal=None,
         skills=("HTML", "CSS"), headline="", note="hidden from employers, no goal (open to all ICT roles)"),
    dict(key="aisyah", first="Aisyah", last="Rahim", grades=10, visible=True, goal=("Developers", "Software"),
         skills=("Java", "SQL", "Spring Boot"), headline="", note="accepted by an employer that then left SkillMap"),
    dict(key="kumar", first="Kumar", last="Selvam", grades=8, visible=True, goal=("Developers", "Software"),
         skills=("Java", "SQL"), headline="", note="waiting when the employer left, after it had accepted someone"),
    dict(key="lina", first="Lina", last="Mohd", grades=6, visible=True, goal=("Support", "Network"),
         skills=("Troubleshooting",), headline="", note="waiting when the employer left, no one accepted"),
    dict(key="adam", first="Adam", last="Zulkifli", grades=6, visible=True, goal=None,
         skills=("Python",), headline="", note="deactivated by the career office"),
]

FIRST = ["Aiman", "Amirah", "Bryan", "Chloe", "Danish", "Elaine", "Faiz", "Grace", "Hafiz", "Iris", "Jun Wei", "Kavitha",
         "Luqman", "Melissa", "Nabil", "Olivia", "Prakash", "Qistina", "Rachel", "Syafiq", "Theresa", "Umar", "Vanessa",
         "Wei Ming", "Xin Yi", "Yusuf", "Zara", "Arif", "Bella", "Chandran"]
LAST = ["Abdullah", "Lim", "Ng", "Wong", "Rahman", "Krishnan", "Chua", "Hamid", "Teh", "Nair", "Ooi", "Yap", "Ismail",
        "Lau", "Othman"]
# skill sets for generated students (varied, so fits differ): the first ones match the backend job well
POOLS = [("Python", "SQL", "REST API", "Git"), ("Python", "SQL", "Git"), ("Python", "Docker"), ("SQL", "Excel"),
         ("JavaScript", "React", "HTML", "CSS"), ("Java", "SQL", "Git"), ("Linux", "Networking", "Troubleshooting"),
         ("Python", "REST API", "PostgreSQL"), ("SQL", "Git", "Docker"), ("Python", "SQL", "REST API")]
REJECT_REASONS = [("missing_skills", None), ("position_filled", None), ("experience", None),
                  ("other", "We chose someone who can start in January.")]


def email(key):
    return f"{key}@{DOMAIN}"


def first_match(options, words):
    for w in words:
        for o in options:
            if w.lower() in o.lower():
                return o
    return None


def remove():
    from sqlalchemy import or_
    from app.database import SessionLocal
    from app.models.application import Application, ApplicationEvent, JobInvitation, OutsideApplication
    from app.models.job import Job, JobSkill
    from app.models.programme import AdminAction
    from app.models.user import User, UserRole
    from app.routers.auth import delete_student_data
    db = SessionLocal()
    users = db.query(User).filter(User.email.like(f"%@{DOMAIN}")).all()
    admin_ids = [u.id for u in users if u.role == UserRole.admin]
    # the employer that "left" has no seed email any more (its details were replaced): found through the seed
    # admins' decisions, and only if it is a deleted employer
    if admin_ids:
        gone = [t for (t,) in db.query(AdminAction.target_user_id).filter(AdminAction.admin_id.in_(admin_ids),
                                                                         AdminAction.action == "delete")]
        users += db.query(User).filter(User.id.in_(gone), User.employer_status == "deleted").all()
    if not users:
        print("No seed accounts found: nothing to remove.")
        return
    ids = [u.id for u in users]
    db.query(AdminAction).filter(or_(AdminAction.admin_id.in_(ids), AdminAction.target_user_id.in_(ids))) \
        .delete(synchronize_session=False)
    job_ids = [j for (j,) in db.query(Job.id).filter(Job.posted_by_user_id.in_(ids))]
    if job_ids:
        app_ids = [a for (a,) in db.query(Application.id).filter(Application.job_id.in_(job_ids))]
        if app_ids:
            db.query(ApplicationEvent).filter(ApplicationEvent.application_id.in_(app_ids)).delete(synchronize_session=False)
        for model in (Application, JobInvitation, OutsideApplication):
            db.query(model).filter(model.job_id.in_(job_ids)).delete(synchronize_session=False)
        db.query(JobSkill).filter(JobSkill.job_id.in_(job_ids)).delete(synchronize_session=False)
        db.query(Job).filter(Job.id.in_(job_ids)).delete(synchronize_session=False)
    for u in users:
        try:                                   # MongoDB: none is made here; tidy anyway
            from app.mongo import chat_sessions
            from app.services.extraction_records import delete_for_user
            chat_sessions().delete_many({"user_id": u.id})
            delete_for_user(u.id)
        except Exception:  # noqa: BLE001  (MongoDB off: nothing of the seed is there)
            pass  # nosec B110
        delete_student_data(u, db)
    db.commit()
    db.close()
    print(f"Removed {len(users)} seed accounts and {len(job_ids)} seed jobs (with their applications and invitations).")


def add(n_generated):
    from fastapi.testclient import TestClient
    from sqlalchemy import text
    from app.auth.utils import hash_password
    from app.database import SessionLocal
    from app.main import app
    from app.models.job import Job
    from app.models.module import Module, ModuleSkill
    from app.models.user import User, UserRole
    from app.routers.modules import module_codes_for

    db = SessionLocal()
    if db.query(User).filter(User.email.like(f"%@{DOMAIN}")).first():
        print("Seed accounts are already there. Run with --remove first to start again.")
        return
    now = datetime.now(timezone.utc)

    def sql(q, **kw):
        r = db.execute(text(q), kw)
        db.commit()
        return r

    with TestClient(app) as client:
        def ok(r, *codes):
            if r.status_code not in (codes or (200, 201, 204)):
                sys.exit(f"\n{r.request.method} {r.request.url.path} -> {r.status_code}: {r.text}\n")
            return r.json() if r.content else None

        def login(key):
            t = ok(client.post("/auth/login", json={"email": email(key), "password": SEED_PASSWORD}))["access_token"]
            return {"Authorization": f"Bearer {t}"}

        def uid(key):
            return sql("select id from users where email=:e", e=email(key)).scalar()

        def register(key, role, first, last, company=None, website=None, ssm=None):
            body = {"username": f"seed_{key}", "first_name": first, "last_name": last, "email": email(key),
                    "password": SEED_PASSWORD, "role": role, "accept_privacy": True}
            if company:
                body.update(company_name=company, company_website=website, company_ssm=ssm or "")
            ok(client.post("/auth/register", json=body))
            sql("update users set email_verified_at = now() where email = :e", e=email(key))   # not real mailboxes

        # ── Career office: two admins (made directly, as create_admin.py does: admin can't be chosen at sign-up) ──
        for key, first in (("office", "Career"), ("office2", "Placement")):
            db.add(User(username=f"seed_{key}", email=email(key), first_name=first, last_name="Office",
                        hashed_password=hash_password(SEED_PASSWORD), role=UserRole.admin, email_verified_at=now))
        db.commit()
        admin = login("office")

        # ── Employers ──
        cats = ok(client.get("/jobs/subcategories", params={"include_past": True}))
        live_cats = ok(client.get("/jobs/subcategories"))
        jobs, emp_h = {}, {}
        for e in EMPLOYERS:
            website = None if e["state"] == "approved_old" else e["website"]
            ssm = None if e["state"] == "approved_old" else e["ssm"]
            # an older sign-up had no website or SSM (both became required on 20 Nov): registered with them, then
            # cleared, as older accounts are
            register(e["key"], "employer", e["first"], e["last"], company=e["company"],
                     website=website or "older-signup.example", ssm=ssm or "201501000001")
            if e["state"] == "approved_old":
                sql("update users set company_website=null, company_ssm=null where email=:e", e=email(e["key"]))
            if e["state"] == "waiting":
                continue
            if e["state"] == "rejected":
                ok(client.post(f"/admin/users/{uid(e['key'])}/reject", headers=admin,
                               json={"reason": "Not an ICT employer: a recruitment agency posting for other companies."}))
                continue
            ok(client.post(f"/admin/users/{uid(e['key'])}/approve", headers=admin))
            emp_h[e["key"]] = h = login(e["key"])
            for j in e["jobs"]:
                skills = ([{"name": s, "level": "required", "quote": "", "group": ""} for s in j["required"]]
                          + [{"name": s, "level": "preferred", "quote": "", "group": ""} for s in j["nice"]])
                posted = ok(client.post("/employer/jobs", headers=h, json={
                    "title": j["title"], "location": "Kuala Lumpur", "salary": "RM 3,000 - 4,200",
                    "category": first_match(cats, j["category"]) or (cats[0] if cats else "Developers/Programmers"),
                    "description": j["text"] if len(j["text"]) >= 80   # Post a Job asks for 80+ characters
                    else j["text"] + " You will join a small, friendly team in Kuala Lumpur.", "skills": skills, "soft": [], "decide_days": j["decide"],
                    "min_qualification": j.get("qualification", ""), "study_field": j.get("field", ""),
                    "languages": j.get("languages", [])}))
                jobs[j["key"]] = {**posted, "emp": e["key"], "then": j.get("then")}

        # ── Students ──
        stu_h, stu_id = {}, {}
        programmes = None

        def make_student(key, first, last, n_grades, skills, visible, headline="", goal=None, idx=0, extra=None):
            nonlocal programmes
            register(key, "student", first, last)
            h = stu_h[key] = login(key)
            stu_id[key] = uid(key)
            study = ok(client.get("/profile/study", headers=h))
            programmes = programmes or study["programmes"]
            if not programmes:
                sys.exit("\nNo programmes in this database yet: add one in the career office's Academics page first.\n")
            prog = programmes[idx % len(programmes)]
            intake = prog["intakes"][0]["id"] if prog.get("intakes") else None
            ok(client.put("/profile/study", headers=h, json={"programme_id": prog["id"], "intake_id": intake}))
            if n_grades:
                codes = module_codes_for(db, prog["id"], intake) or set()
                with_skills = sorted({c for (c,) in db.query(Module.code).join(ModuleSkill, ModuleSkill.module_id == Module.id)
                                      .filter(Module.code.in_(codes))})
                grades = (4.0, 3.7, 3.3, 3.0, 2.7, 3.7)
                picked = with_skills[:n_grades]
                if picked:
                    ok(client.post("/profile/modules", headers=h, json={"grades": [
                        {"module_code": c, "grade": grades[(i + idx) % len(grades)]} for i, c in enumerate(picked)]}))
            if skills:
                ok(client.post("/profile/projects", headers=h, json={
                    "name": f"{skills[0]} project", "description": f"A project built with {', '.join(skills)}.",
                    "skills": {s: s for s in skills}}))
            if extra and extra.get("cert"):
                name, issuer, cs = extra["cert"]
                ok(client.post("/profile/certifications", headers=h,
                               json={"cert_name": name, "issuer": issuer, "skills": cs, "suggested": False}))
            if extra and extra.get("experience"):
                x = extra["experience"]
                ok(client.post("/profile/experiences", headers=h, json={**x, "added": x["skills"]}))
            ok(client.put("/profile/about", headers=h, json={
                "headline": headline, "visible_to_employers": visible, "show_grades_to_employers": visible,
                "city": "Kuala Lumpur" if visible else "", "available_from": "2027-01",
                "languages": [{"language": "English", "level": "full_professional"},
                              {"language": "Malay", "level": "native"}]}))
            if goal == "no_live_jobs":
                # a goal whose category has no live jobs right now (the Dashboard's third state): PUT /profile/goal
                # refuses such a category, so it is set as a goal saved earlier whose jobs have since gone
                past_only = [c for c in cats if c not in live_cats]
                sql("update users set target_category=:c where id=:i",
                    c=past_only[0] if past_only else "Telecommunications", i=stu_id[key])
            elif goal:
                g = first_match(live_cats, goal)
                if g:
                    ok(client.put("/profile/goal", headers=h, json={"category": g}))

        for i, s in enumerate(NAMED):
            make_student(s["key"], s["first"], s["last"], s["grades"], s["skills"], s["visible"], s["headline"],
                         s["goal"], idx=i, extra=s)
        gen = []
        for i in range(n_generated):
            key = f"student{i + 1:02d}"
            empty = i % 6 == 5                               # every 6th: signed up, nothing added yet
            make_student(key, FIRST[i % len(FIRST)], LAST[(i * 7) % len(LAST)], 0 if empty else 6 + i % 7,
                         () if empty else POOLS[i % len(POOLS)], visible=(i % 5 != 4) and not empty,
                         goal=None if empty else ("Developers", "Software"), idx=i)
            gen.append((key, empty))

        # ── Applications ──
        def apply(who, job, days_ago=None):
            ok(client.post("/applications", headers=stu_h[who], json={"job_id": jobs[job]["job_ref"]}))
            app_id = sql("select id from applications where job_id=:j and student_id=:s",
                         j=jobs[job]["id"], s=stu_id[who]).scalar()
            if days_ago:
                when = now - timedelta(days=days_ago)
                sql("update applications set created_at=:w, sent_at=:w where id=:a", w=when, a=app_id)
                sql("update application_events set created_at=:w where application_id=:a", w=when, a=app_id)
            return app_id

        def view(job, app_id):
            ok(client.get(f"/employer/applications/{app_id}", headers=emp_h[jobs[job]["emp"]]))

        def status(job, app_id, st, reason=None, note=None):
            body = {"status": st, **({"reason": reason} if reason else {}), **({"note": note} if note else {})}
            ok(client.patch(f"/employer/applications/{app_id}", headers=emp_h[jobs[job]["emp"]], json=body))

        # volume: generated students on the backend job, in every status; the rest are "graduates who fit" it
        applicants = [k for k, empty in gen if not empty]
        on_backend = applicants[:max(0, len(applicants) - 12)]
        # a fixed pattern, so every status and every "Not selected" reason appears in the list
        pattern = ["applied", "viewed", "shortlisted", "rejected", "viewed", "rejected", "shortlisted", "rejected",
                   "accepted", "rejected", "applied", "viewed", "shortlisted"]
        rejected = 0
        for n, who in enumerate(on_backend):
            a = apply(who, "backend", days_ago=1 + n % 9)
            st = pattern[n % len(pattern)]
            if st != "applied":
                view("backend", a)
            if st in ("shortlisted", "accepted"):
                status("backend", a, st)
            elif st == "rejected":
                reason, note = REJECT_REASONS[rejected % len(REJECT_REASONS)]
                rejected += 1
                status("backend", a, "rejected", reason, note)
        # the named students
        a = apply("nadia", "backend", days_ago=5)
        view("backend", a)
        status("backend", a, "shortlisted")
        apply("nadia", "frontend", days_ago=4)                    # then the job stops taking applications
        apply("nadia", "support", days_ago=16)                    # quiet for 16 days
        for job in ("qa", "devops", "datasupport", "analyst", "trainee"):
            apply("haris", job, days_ago=6)
        if len(applicants) > 1:                                    # hires that close jobs as "filled"
            status("devops", apply(applicants[0], "devops"), "accepted")
            status("datasupport", apply(applicants[1], "datasupport"), "accepted")
        status("appdev", apply("aisyah", "appdev", days_ago=10), "accepted")
        apply("kumar", "appdev", days_ago=8)
        apply("lina", "intern", days_ago=7)
        apply("sofia", "network", days_ago=2)
        apply("adam", "backend", days_ago=3)

        # ── What happens to each job afterwards ──
        for key, j in jobs.items():
            then, h = j["then"], emp_h[j["emp"]]
            if then == "paused":
                ok(client.patch(f"/employer/jobs/{j['id']}", headers=h, json={"stopped": True}))
            elif then == "moved":
                ok(client.post(f"/employer/jobs/{j['id']}/extend", headers=h,
                               json={"days": 7, "reason": "Interviews are taking longer than planned."}))
            elif then == "date_passed":
                sql("update jobs set listing_date=:p, decide_by=:d where id=:i",
                    p=now - timedelta(days=20), d=now - timedelta(days=6), i=j["id"])
            elif then == "filled_skillmap":
                ok(client.patch(f"/employer/jobs/{j['id']}", headers=h, json={"closed": True, "reason": "filled_skillmap"}))
            elif then == "filled_other":
                ok(client.patch(f"/employer/jobs/{j['id']}", headers=h, json={"closed": True, "reason": "filled_other"}))
            elif then in ("not_filling", "not_filling_after_hire"):
                ok(client.patch(f"/employer/jobs/{j['id']}", headers=h, json={"closed": True, "reason": "not_filling"}))

        # ── Invitations: sofia has one open and one declined with a reason; ryan one with no reply for 15 days ──
        for job, outcome in (("backend", "open"), ("support", "declined")):
            inv = ok(client.post("/employer/invitations", headers=emp_h[jobs[job]["emp"]],
                                 json={"job_id": jobs[job]["id"], "student_id": stu_id["sofia"]}))
            if outcome == "declined":
                ok(client.patch(f"/applications/invitations/{inv['id']}", headers=stu_h["sofia"],
                                json={"dismissed": True, "reason": "wrong_role"}))
        inv = ok(client.post("/employer/invitations", headers=emp_h["rimba"],
                             json={"job_id": jobs["network"]["id"], "student_id": stu_id["ryan"]}))
        sql("update job_invitations set created_at = now() - interval '15 days' where id=:i", i=inv["id"])

        # ── Dates in order (7 Dec, round 3 note): jobs are posted "now" but the applications and invitations above are
        # back-dated, so a job read "posted 7 Dec" with an applicant "applied 21 Nov". Each job is moved back to one
        # day before its first application or invitation; its decision date moves back by the same days, kept at
        # least 3 days ahead so a job meant to be open does not turn into "date passed".
        for j in jobs.values():
            sql("""
                with first as (
                  select least((select min(created_at) from applications where job_id = :i),
                               (select min(created_at) from job_invitations where job_id = :i)) as at)
                update jobs set
                  listing_date = first.at - interval '1 day',
                  decide_by = case when decide_by is null then null
                                   else greatest(decide_by - (listing_date - (first.at - interval '1 day')),
                                                 now() + interval '3 days') end
                from first
                where jobs.id = :i and first.at is not null and first.at - interval '1 day' < jobs.listing_date
                  and jobs.decide_by > now()""", i=j["id"])

        # ── Other sites (nadia): applied, interviewing, offer ──
        live = [r for (r,) in db.query(Job.job_id).filter(Job.source == "live").order_by(Job.id.desc()).limit(3)]
        for ref, st in zip(live, ("applied", "interviewing", "offer")):
            o = ok(client.post("/applications/outside", headers=stu_h["nadia"], json={"job_id": ref}))
            if st != "applied" and o and o.get("id"):
                ok(client.patch(f"/applications/outside/{o['id']}", headers=stu_h["nadia"], json={"status": st}))

        # ── Career office decisions: deactivate, deactivate + reactivate, deactivate an employer, delete one ──
        ok(client.post(f"/admin/users/{stu_id['adam']}/deactivate", headers=admin,
                       json={"reason": "Duplicate account: the student uses another one."}))
        if applicants:
            back = stu_id[applicants[-1]]
            ok(client.post(f"/admin/users/{back}/deactivate", headers=admin, json={"reason": "Reported by an employer."}))
            ok(client.post(f"/admin/users/{back}/reactivate", headers=admin, json={"reason": "Checked: the report was a mistake."}))
        ok(client.post(f"/admin/users/{uid('pelangi')}/deactivate", headers=admin,
                       json={"reason": "Company closed down; asked us to stop the account."}))
        ok(client.post(f"/admin/users/{uid('sutera')}/delete-employer", headers=admin,
                       json={"reason": "Employer asked by email to delete the account."}))
    db.close()

    print(f"""
Seed data added: 2 admins, {len(EMPLOYERS)} employers ({len(jobs)} jobs in every state), {len(NAMED)} named students
and {n_generated} generated ones. Password for every account: {SEED_PASSWORD if SEED_PASSWORD == PUBLISHED_PASSWORD else 'the SEED_PASSWORD you gave'}

  career office  {email('office')}  (second admin: {email('office2')})
  employers      {email('seri')}      jobs in every state; a long applicant list on Graduate Backend Developer
                 {email('rimba')}     older sign-up: no website or SSM
                 {email('awan')}      approved, no jobs yet (empty screens)
                 {email('cendana')}   waiting for approval · {email('quickhire')} not approved
                 {email('pelangi')}   deactivated · Sutera Systems: left SkillMap (account deleted)
  students       {email('nadia')}     full profile; applications at several stages; 3 on other sites
                 {email('haris')}     every closed-job outcome
                 {email('sofia')}     invitations: open and declined · {email('ryan')} goal with no live jobs; no reply
                 {email('mei')}       hidden, no goal · {email('adam')} deactivated
                 {email('aisyah')} / {email('kumar')} / {email('lina')}   the employer left
                 student01..{n_generated:02d}@{DOMAIN}   volume (every 6th: nothing added yet)
Restart your backend so the new jobs show in Job Matches. Remove it all with:  python scripts/tools/seed_states.py --remove
""")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=f"Add or remove SkillMap seed data in every state (accounts @{DOMAIN})")
    ap.add_argument("--remove", action="store_true", help="delete every seed account and what belongs to it")
    ap.add_argument("--students", type=int, default=30, help="how many generated students (default 30)")
    args = ap.parse_args()
    remove() if args.remove else add(max(0, args.students))
