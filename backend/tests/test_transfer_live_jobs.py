"""2 Dec: scripts/tools/transfer_live_jobs.py copies finished live ads (with their checked skills) between databases,
so the server doesn't spend AI tokens extracting them again. Only live JSearch ads move; employer posts never do."""
import json
import os
import sys
import uuid

from conftest import sql

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "scripts", "tools"))
import transfer_live_jobs as t  # noqa: E402


def _live(db, title, company="Kayu Digital Sdn Bhd", location="Kuala Lumpur", skills=("Python", "SQL", "Git")):
    ref = "live_test_" + uuid.uuid4().hex[:10]
    jid = sql(db, "insert into jobs (job_id, job_title, company, location, subcategory, description, source, country) "
                  "values (:r, :t, :c, :l, 'Developers/Programmers', 'An ad.', 'live', 'MY') returning id",
              r=ref, t=title, c=company, l=location).scalar()
    for s in skills:
        sql(db, "insert into job_skills (job_id, job_ref, skill_name, evidence_quote, level, skill_type) "
                "values (:j, :r, :s, :q, 'required', 'hard')", j=jid, r=ref, s=s, q=f"experience with {s}")
    return jid, ref


def _remove(db, refs):
    for r in refs:
        sql(db, "delete from job_skills where job_ref = :r", r=r)
        sql(db, "delete from jobs where job_id = :r", r=r)


def test_export_then_import_brings_back_the_ads_with_their_skills(client, db, tmp_path):
    a_id, a = _live(db, "Transfer Test Developer A")
    b_id, b = _live(db, "Transfer Test Developer B", skills=("Java", "Spring", "Docker", "Teamwork"))
    half_id, half = _live(db, "Transfer Test Half Done", skills=("Python",))
    f = tmp_path / "export.json"
    s = t.export_jobs(db, str(f))
    data = json.loads(f.read_text(encoding="utf-8"))
    refs = {j["job_id"] for j in data["jobs"]}
    assert {a, b} <= refs and half not in refs and s["skipped_unfinished"] >= 1
    item = next(j for j in data["jobs"] if j["job_id"] == b)
    assert [x["skill_name"] for x in item["skills"]] == ["Java", "Spring", "Docker", "Teamwork"]
    assert item["skills"][0]["evidence_quote"] == "experience with Java" and "email" not in json.dumps(item).lower()

    _remove(db, [a, b, half])                         # "the other database" doesn't have them
    dry = t.import_jobs(db, str(f), dry_run=True)
    assert dry["added"] >= 2 and sql(db, "select count(*) from jobs where job_id = :r", r=a).scalar() == 0
    done = t.import_jobs(db, str(f))
    assert done["added"] == dry["added"]
    assert sql(db, "select count(*) from job_skills where job_ref = :r", r=b).scalar() == 4
    assert sql(db, "select source from jobs where job_id = :r", r=a).scalar() == "live"

    again = t.import_jobs(db, str(f))                 # running it twice adds nothing
    assert again["added"] == 0 and again["already_there"] >= 2
    _remove(db, [a, b])


def test_the_same_ad_under_another_id_is_not_added_twice(client, db, tmp_path):
    _, a = _live(db, "Front-End Developer (Transfer Test)", company="Rimba Data", location="Penang")
    f = tmp_path / "export.json"
    t.export_jobs(db, str(f))
    data = json.loads(f.read_text(encoding="utf-8"))
    for j in data["jobs"]:
        if j["job_id"] == a:
            j["job_id"] = "live_other_id_" + uuid.uuid4().hex[:6]     # JSearch gave the same ad a new id
            j["job_title"] = "Frontend Developer (Transfer Test)"     # spelled without the hyphen
    f.write_text(json.dumps(data), encoding="utf-8")
    s = t.import_jobs(db, str(f))
    assert s["same_job_other_id"] >= 1
    assert sql(db, "select count(*) from jobs where job_title like '%(Transfer Test)' and company = 'Rimba Data'").scalar() == 1
    _remove(db, [a])


def test_hide_missing_hides_only_live_ads_and_shows_returning_ones(client, db, users, tmp_path):
    keep_id, keep = _live(db, "Transfer Test Kept")
    gone_id, gone = _live(db, "Transfer Test Not In File")
    back_id, back = _live(db, "Transfer Test Comes Back")
    f = tmp_path / "export.json"
    t.export_jobs(db, str(f))
    data = json.loads(f.read_text(encoding="utf-8"))
    data["jobs"] = [j for j in data["jobs"] if j["job_id"] != gone]
    f.write_text(json.dumps(data), encoding="utf-8")
    sql(db, "update jobs set gone_at = now() where job_id = :r", r=back)
    employer_posts = sql(db, "select count(*) from jobs where posted_by_user_id is not null and gone_at is null").scalar()

    s = t.import_jobs(db, str(f), hide_missing=True)
    assert s["hidden_missing"] >= 1 and s["shown_again"] >= 1
    assert sql(db, "select gone_at is not null from jobs where job_id = :r", r=gone).scalar() is True
    assert sql(db, "select gone_at is null from jobs where job_id = :r", r=back).scalar() is True
    assert sql(db, "select gone_at is null from jobs where job_id = :r", r=keep).scalar() is True
    assert sql(db, "select count(*) from jobs where posted_by_user_id is not null and gone_at is null").scalar() == employer_posts
    assert sql(db, "select count(*) from job_skills where job_ref = :r", r=gone).scalar() == 3    # hidden, not deleted
    _remove(db, [keep, gone, back])


def test_a_file_from_elsewhere_is_refused(client, db, tmp_path):
    f = tmp_path / "other.json"
    f.write_text(json.dumps({"jobs": []}), encoding="utf-8")
    try:
        t.import_jobs(db, str(f))
    except SystemExit as e:
        assert "not a file made by this script" in str(e)
    else:
        raise AssertionError("a file without the export's format should be refused")
