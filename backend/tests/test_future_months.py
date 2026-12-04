"""4 Dec: experience and awards can't be dated in the future (the month picker stops at this month, and the server
refuses it too, so a direct API call can't get round it). This month is allowed. Months are worked out from today's
date, so the test never goes stale."""
from datetime import date

from tests.test_more_evidence import INTERN

TODAY = date.today()
THIS_MONTH = TODAY.strftime("%Y-%m")
NEXT_MONTH = (date(TODAY.year + 1, 1, 1) if TODAY.month == 12 else date(TODAY.year, TODAY.month + 1, 1)).strftime("%Y-%m")
AWARD = {"title": "Dean's List", "issuer": "APU", "description": "", "skills": []}


def test_experience_cannot_start_or_end_in_the_future(client, users):
    h = users.h(users.student())
    r = client.post("/profile/experiences", headers=h, json={**INTERN, "start_month": NEXT_MONTH, "end_month": None, "skills": []})
    assert r.status_code == 400 and "already started" in r.json()["detail"], r.text
    r = client.post("/profile/experiences", headers=h, json={**INTERN, "end_month": NEXT_MONTH, "skills": []})
    assert r.status_code == 400 and "I still do this" in r.json()["detail"], r.text
    # this month is fine, and so is "still doing it"
    r = client.post("/profile/experiences", headers=h, json={**INTERN, "end_month": THIS_MONTH, "skills": []})
    assert r.status_code == 201, r.text
    # the same rule on edit
    r2 = client.put(f"/profile/experiences/{r.json()['id']}", headers=h, json={**INTERN, "end_month": NEXT_MONTH, "skills": []})
    assert r2.status_code == 400 and "I still do this" in r2.json()["detail"], r2.text


def test_award_date_cannot_be_in_the_future(client, users):
    h = users.h(users.student())
    r = client.post("/profile/awards", headers=h, json={**AWARD, "award_date": NEXT_MONTH})
    assert r.status_code == 400 and "already started" in r.json()["detail"], r.text
    assert client.post("/profile/awards", headers=h, json={**AWARD, "award_date": THIS_MONTH}).status_code == 201
    assert client.post("/profile/awards", headers=h, json={**AWARD, "title": "Hackathon winner", "award_date": None}).status_code == 201
