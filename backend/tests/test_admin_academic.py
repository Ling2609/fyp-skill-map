"""2 Dec (code audit item 3): the career office's Academics routes (app/routers/admin_academic.py) had no tests. They
change what every student is matched on (module list -> module skills -> profile -> matches and gaps), and three of
them delete or overwrite. Each test works on its own new intake, so it touches no other test's data."""
import uuid

import pytest
from conftest import sql


@pytest.fixture(autouse=True)
def tidy(db):
    """Leaves the database as it found it: other tests count the modules and intakes of a new install
    (test_install.py expects exactly the 198 modules the migrations add)."""
    yield
    test_modules = "select id from modules where code like 'TT-L1-%'"
    test_intakes = "select id from intakes where code like 'APU1F99%TT'"
    sql(db, "delete from user_modules where module_code like 'TT-L1-%'")
    sql(db, f"update users set intake_id = null where intake_id in ({test_intakes})")
    sql(db, f"delete from intake_modules where intake_id in ({test_intakes}) or module_id in ({test_modules})")
    sql(db, f"delete from programme_modules where module_id in ({test_modules})")
    sql(db, f"delete from module_skills where module_id in ({test_modules})")
    sql(db, "delete from modules where code like 'TT-L1-%'")
    sql(db, "delete from intakes where code like 'APU1F99%TT'")


def _se(db):
    return sql(db, "select id from programmes where code = 'SE'").scalar()


def _new_intake(client, db, h):
    """A throwaway intake of the SE programme (its list starts as a copy of the latest intake's)."""
    code = "APU1F99" + uuid.uuid4().hex[:4].upper() + "TT"
    r = client.post("/admin/intakes", headers=h, json={"programme_id": _se(db), "code": code, "start_date": "2099-01-05"})
    assert r.status_code == 200, r.text
    return r.json()["added"]


def _new_module(client, h, intake_id, name="Testing Practice"):
    code = "TT-L1-" + uuid.uuid4().hex[:5].upper()
    r = client.post("/admin/modules", headers=h, json={
        "intake_id": intake_id, "code": code, "name": name, "year": 1, "type": "elective",
        "description": "Students write unit and integration tests for a web application and automate them.",
        "skills": [{"name": "Unit Testing", "added_by_admin": True}, {"name": "Python"}]})   # checked: no AI call
    assert r.status_code == 200, r.text
    return r.json()


def test_add_edit_and_remove_a_module(client, users, db):
    h = users.h(users.admin())
    intake = _new_intake(client, db, h)
    mod = _new_module(client, h, intake)
    assert mod["reviewed_at"] is not None                     # skills checked before adding = Reviewed
    assert {s["name"] for s in mod["skills"]} == {"Unit Testing", "Python"}
    assert sql(db, "select count(*) from intake_modules where intake_id = :i and module_id = :m",
               i=intake, m=mod["id"]).scalar() == 1

    # edit: the name everywhere, the year and type in this intake's list only
    r = client.put(f"/admin/modules/{mod['id']}", headers=h,
                   json={"intake_id": intake, "name": "Software Testing Practice", "year": 2, "type": "common"})
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Software Testing Practice"
    assert sql(db, "select year || kind from intake_modules where intake_id = :i and module_id = :m",
               i=intake, m=mod["id"]).scalar() == "2common"

    # remove: in no other list and nobody has a grade, so the module and its skills are deleted too
    r = client.delete(f"/admin/modules/{mod['id']}", headers=h, params={"intake_id": intake})
    assert r.status_code == 200, r.text
    assert r.json() == {"removed": mod["code"], "deleted": True}
    assert sql(db, "select count(*) from modules where id = :m", m=mod["id"]).scalar() == 0
    assert sql(db, "select count(*) from module_skills where module_id = :m", m=mod["id"]).scalar() == 0


def test_a_module_a_student_has_graded_cannot_be_removed(client, users, db):
    h = users.h(users.admin())
    intake = _new_intake(client, db, h)
    mod = _new_module(client, h, intake)
    student = users.register("student")
    sid = users.ids[student]
    sql(db, "update users set programme_id = :p, intake_id = :i where id = :u", p=_se(db), i=intake, u=sid)
    sql(db, "insert into user_modules (user_id, module_code, grade) values (:u, :c, 3.7)", u=sid, c=mod["code"])

    r = client.delete(f"/admin/modules/{mod['id']}", headers=h, params={"intake_id": intake})
    assert r.status_code == 400
    assert "1 student has entered a grade" in r.json()["detail"]
    assert sql(db, "select count(*) from intake_modules where intake_id = :i and module_id = :m",
               i=intake, m=mod["id"]).scalar() == 1           # still in the list: her skills keep their evidence


def test_an_intake_students_picked_cannot_be_deleted(client, users, db):
    h = users.h(users.admin())
    intake = _new_intake(client, db, h)
    copied = sql(db, "select count(*) from intake_modules where intake_id = :i", i=intake).scalar()
    student = users.register("student")
    sql(db, "update users set programme_id = :p, intake_id = :i where id = :u", p=_se(db), i=intake, u=users.ids[student])

    r = client.delete(f"/admin/intakes/{intake}", headers=h)
    assert r.status_code == 400
    assert "Students have picked this intake" in r.json()["detail"]

    # once nobody has it (a typo the office made), it goes, with its module list
    sql(db, "update users set intake_id = null where id = :u", u=users.ids[student])
    r = client.delete(f"/admin/intakes/{intake}", headers=h)
    assert r.status_code == 200, r.text
    assert sql(db, "select count(*) from intakes where id = :i", i=intake).scalar() == 0
    assert sql(db, "select count(*) from intake_modules where intake_id = :i", i=intake).scalar() == 0
    assert copied > 0                                          # it really had a list to delete


def test_academic_changes_are_for_the_career_office_only(client, users, db):
    admin_h = users.h(users.admin())
    intake = _new_intake(client, db, admin_h)
    mod = _new_module(client, admin_h, intake)
    for who in (users.student(skills=()), users.employer()):
        h = users.h(who)
        assert client.get("/admin/academic", headers=h).status_code == 403
        assert client.put(f"/admin/modules/{mod['id']}", headers=h,
                          json={"intake_id": intake, "name": "Hacked", "year": 1, "type": "common"}).status_code == 403
        assert client.delete(f"/admin/modules/{mod['id']}", headers=h, params={"intake_id": intake}).status_code == 403
        assert client.delete(f"/admin/intakes/{intake}", headers=h).status_code == 403
    assert sql(db, "select name from modules where id = :m", m=mod["id"]).scalar() == "Testing Practice"
