"""
Copy live job ads WITH their checked skills from one SkillMap database to another (2 Dec): the laptop has fetched and
extracted ads the server doesn't have, and running fetch_live_jobs.py on the server would spend Groq tokens on them
again. This moves the finished work instead: 0 JSearch credits, no AI call.

What is copied: live JSearch ads (source "live") that are currently shown (not gone, not hidden), with their skill rows
(quote, level, hard/soft, either-or group). Never copied: employer posts, the 2024 dataset, accounts, applications,
grades or anything else about a person (an ad is a public posting).

  1. On the laptop, from backend/ with the venv on:
       python scripts/tools/transfer_live_jobs.py export data/live_jobs_export.json
  2. Put the file in backend/data/ on the server (the folder is /app/data inside the backend container).
  3. On the server, from the project folder:
       docker compose -f docker-compose.prod.yml exec backend python scripts/tools/transfer_live_jobs.py import data/live_jobs_export.json --dry-run
       docker compose -f docker-compose.prod.yml exec backend python scripts/tools/transfer_live_jobs.py import data/live_jobs_export.json

Import adds an ad only if the database doesn't have it yet: the same id, or the same title, company and location
(app/services/job_keys.py, the rule fetch_live_jobs.py uses). An ad the file has that the database hides as gone is
shown again. Each ad is saved together with its skills, so a stopped run never leaves an ad without skills.
--hide-missing also hides (jobs.gone_at, nothing deleted) the database's live ads that the file doesn't have, so Job
Matches shows the same snapshot as the laptop; employer posts are never touched.
Job Matches picks the new ads up on its next search (recommend.build_job_cache), no restart needed.
"""
import argparse
import json
import sys
from datetime import datetime, timezone

sys.path.append(".")

from app.database import SessionLocal  # noqa: E402
from app.models.job import Job, JobSkill  # noqa: E402
from app.services.job_keys import job_key  # noqa: E402

FORMAT = "skillmap-live-jobs/1"
MIN_SKILLS = 3                     # as fetch_live_jobs.py: fewer rows = an ad left half-done by an old run
JOB_FIELDS = ("job_id", "job_title", "company", "location", "category", "subcategory", "salary", "description",
              "formatted_description", "source_url", "publisher", "country")
SKILL_FIELDS = ("skill_name", "extracted_by", "evidence_quote", "level", "skill_type", "match_score",
                "alternative_group")


def _shown_live(db):
    return (db.query(Job).filter(Job.source == "live", Job.posted_by_user_id.is_(None), Job.gone_at.is_(None),
                                 Job.hidden_by_admin_at.is_(None)).order_by(Job.id))


def export_jobs(db, path: str) -> dict:
    jobs, skipped = [], 0
    for job in _shown_live(db):
        rows = db.query(JobSkill).filter(JobSkill.job_id == job.id).order_by(JobSkill.id).all()
        if len(rows) < MIN_SKILLS:
            skipped += 1
            continue
        item = {f: getattr(job, f) for f in JOB_FIELDS}
        item["listing_date"] = job.listing_date.isoformat() if job.listing_date else None
        item["skills"] = [{f: getattr(r, f) for f in SKILL_FIELDS} for r in rows]
        jobs.append(item)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"format": FORMAT, "exported_at": datetime.now(timezone.utc).isoformat(), "jobs": jobs}, f,
                  ensure_ascii=False, indent=1)
    return {"exported": len(jobs), "skipped_unfinished": skipped,
            "skills": sum(len(j["skills"]) for j in jobs)}


def import_jobs(db, path: str, dry_run: bool = False, hide_missing: bool = False) -> dict:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if data.get("format") != FORMAT:
        raise SystemExit(f"{path} is not a file made by this script's export (format {data.get('format')!r}).")
    stats = {"added": 0, "skills_added": 0, "already_there": 0, "shown_again": 0, "same_job_other_id": 0,
             "too_few_skills": 0, "hidden_missing": 0}
    live = db.query(Job).filter(Job.source == "live", Job.posted_by_user_id.is_(None)).all()
    by_id = {j.job_id: j for j in live}
    by_key = {job_key(j.job_title, j.company, j.location): j for j in live}
    in_file = set()
    now = datetime.now(timezone.utc)
    for item in data["jobs"]:
        in_file.add(item["job_id"])
        if len(item.get("skills") or []) < MIN_SKILLS:
            stats["too_few_skills"] += 1
            continue
        existing = by_id.get(item["job_id"])
        if existing is None:
            same = by_key.get(job_key(item["job_title"], item["company"], item["location"]))
            if same is not None:                     # the same ad saved here under another JSearch id
                stats["same_job_other_id"] += 1
                in_file.add(same.job_id)
                if same.gone_at is not None:
                    stats["shown_again"] += 1
                    if not dry_run:
                        same.gone_at = None
                continue
        if existing is not None:
            stats["already_there"] += 1
            if existing.gone_at is not None:
                stats["shown_again"] += 1
                if not dry_run:
                    existing.gone_at = None
            continue
        stats["added"] += 1
        stats["skills_added"] += len(item["skills"])
        if dry_run:
            continue
        job = Job(**{f: item.get(f) for f in JOB_FIELDS}, source="live",
                  listing_date=datetime.fromisoformat(item["listing_date"]) if item.get("listing_date") else None)
        db.add(job)
        db.flush()                                   # its id, for the skill rows; saved together below
        for s in item["skills"]:
            db.add(JobSkill(job_id=job.id, job_ref=job.job_id, **{f: s.get(f) for f in SKILL_FIELDS}))
        db.commit()
        key = job_key(job.job_title, job.company, job.location)
        by_id[job.job_id] = by_key[key] = job
    if hide_missing:
        for job in live:
            if job.job_id not in in_file and job.gone_at is None:
                stats["hidden_missing"] += 1
                if not dry_run:
                    job.gone_at = now
    if not dry_run:
        db.commit()
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="write the shown live ads and their skills to a JSON file")
    e.add_argument("file")
    i = sub.add_parser("import", help="add the file's ads this database doesn't have yet")
    i.add_argument("file")
    i.add_argument("--dry-run", action="store_true", help="only count what would change")
    i.add_argument("--hide-missing", action="store_true",
                   help="also hide this database's live ads that the file doesn't have (nothing deleted)")
    a = ap.parse_args(argv)
    db = SessionLocal()
    try:
        if a.cmd == "export":
            s = export_jobs(db, a.file)
            print(f"Exported {s['exported']} live ads with {s['skills']} skills to {a.file}"
                  + (f" ({s['skipped_unfinished']} unfinished ads left out)" if s["skipped_unfinished"] else "") + ".")
        else:
            s = import_jobs(db, a.file, dry_run=a.dry_run, hide_missing=a.hide_missing)
            print(("DRY RUN, nothing saved. " if a.dry_run else "")
                  + f"Added {s['added']} ads ({s['skills_added']} skills); {s['already_there']} already here, "
                  f"{s['same_job_other_id']} the same ad under another id, {s['shown_again']} shown again"
                  + (f", {s['too_few_skills']} left out (fewer than {MIN_SKILLS} skills)" if s["too_few_skills"] else "")
                  + (f", {s['hidden_missing']} hidden (not in the file)" if a.hide_missing else "") + ".")
    finally:
        db.close()


if __name__ == "__main__":
    main()
