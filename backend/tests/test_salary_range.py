"""A salary range written high to low is refused on publish and on edit (7 Dec, AI-assisted exploratory testing X04:
"RM 9,000 - 2,000" was saved as typed). Other free-text salaries are kept as written."""


def _body(client, users, employer, salary):
    cats = client.get("/jobs/subcategories", params={"include_past": True}, headers=users.h(employer)).json()
    return {"title": "Junior Data Analyst", "location": "Kuala Lumpur", "salary": salary,
            "category": cats[0] if cats else "Developers/Programmers",
            "description": "Clean data in SQL and Excel and build dashboards in Power BI for the team. " * 2,
            "skills": [{"name": "SQL", "level": "required", "quote": "", "group": ""}], "soft": []}


def test_reversed_salary_is_refused(client, users):
    employer = users.employer()
    r = client.post("/employer/jobs", headers=users.h(employer), json=_body(client, users, employer, "RM 9,000 - 2,000"))
    assert r.status_code == 400
    assert "low to high" in r.json()["detail"]


def test_other_salaries_are_kept(client, users):
    employer = users.employer()
    for salary in ("", "RM 3,500 - 4,500", "RM 4,000", "4k - 3500", "RM 3,500 - 4,500, 13th month"):
        r = client.post("/employer/jobs", headers=users.h(employer), json=_body(client, users, employer, salary))
        assert r.status_code == 200, (salary, r.text)


def test_reversed_salary_is_refused_on_edit(client, users, post_job):
    employer = users.employer()
    job = post_job(employer)
    edit = {"description": "Build REST APIs in Python and write SQL every day. " * 3, "salary": "RM 5,000 - 3,000",
            "skills": [{"name": "Python", "level": "required", "quote": "", "group": ""}], "soft": []}
    r = client.put(f"/employer/jobs/{job['id']}", headers=users.h(employer), json=edit)
    assert r.status_code == 400


def test_only_a_dash_or_to_makes_a_range(client, users):
    """8 Dec (exploratory testing P3): two numbers that are not joined by a dash or "to" are not a range."""
    employer = users.employer()
    for salary in ("RM 5000 (approx USD 1100)", "RM 3,500 - 4,500", "4k - 3500", "RM 3000, 9-6 Mon-Fri",
                   "Working 10-7, RM 2800"):
        r = client.post("/employer/jobs", headers=users.h(employer), json=_body(client, users, employer, salary))
        assert r.status_code == 200, (salary, r.text)
    for salary in ("RM 5000 to 3000", "5k - 4k", "RM 4,500 – RM 3,500"):
        r = client.post("/employer/jobs", headers=users.h(employer), json=_body(client, users, employer, salary))
        assert r.status_code == 400, (salary, r.text)
