"""
Check every live job ad before a demo or user test (5 Dec 2026, her request after reviewing two live ads)
=======================================================================================================
Two things can be wrong with an ad students can see, and neither is fixed by visiting it:

1. Skills: job sites join an ad's lines without a space ("PythonC# / .NETDatabase"), and before 5 Dec the skill check
   then rejected skills the ad really asks for (C#, .NET). Skills are found once, when the ad is saved, so this
   checks them again with the current rule (app/services/job_skill_tidy.py, glued words).
     - The skill reader's original proposals are kept in MongoDB (extraction_records). When they are there, they are
       simply checked again: no AI call.
     - When they are not (e.g. ads copied to the server by transfer_live_jobs.py), the ad is read again by the AI,
       but only if it has a glued word holding a known skill name ("PythonC#" holds C#).
2. The tidy version (Job Detail): anything added that the ad doesn't say, the role's summary or half the ad left
   out, one block of text, no sections (app/routers/jobs.py cached_bullets). A bad one is made again by the AI,
   exactly as Job Detail would; if the AI's new version still fails, the ad's own text is laid out by rules.

Usage (backend/, venv on; the database in DATABASE_URL). Report first, then fix:
  python scripts/tools/check_live_ads.py                 # report only: changes nothing, no AI call
  python scripts/tools/check_live_ads.py --fix           # fix what the report found
  python scripts/tools/check_live_ads.py --fix --pause 10   # slower, if the AI says "too many requests"
  python scripts/tools/check_live_ads.py --mark-read     # no AI: mark the glued-word ads as already read again
                                                          # (for ads a --fix run read before the mark existed)
If the AI's daily limit is reached, --fix stops, saves what it finished and says so: run it again the next day.
On the server:
  docker compose -f docker-compose.prod.yml exec backend python scripts/tools/check_live_ads.py
  docker compose -f docker-compose.prod.yml exec backend python scripts/tools/check_live_ads.py --fix
After --fix changed any skills: restart the backend (docker compose -f docker-compose.prod.yml restart backend), so
Job Matches loads the new skills (it keeps each ad's skills in memory).
"""
import argparse
import sys
import time

sys.path.append(".")
sys.stdout.reconfigure(errors="replace")   # a title with a character the console cannot show

from app.database import SessionLocal  # noqa: E402
from app.models.job import Job, JobSkill  # noqa: E402
from app.routers.jobs import cached_bullets, current_jobs_filter, description_of, format_description_rules  # noqa: E402
from app.services.job_skill_store import check_job_skills, replace_job_skills, skill_key  # noqa: E402
from app.services.job_skill_tidy import _known_names, _unglued  # noqa: E402

UNNAMED = "quote does not name the skill"
FOUND = [0]                                        # ads whose proposals were found in MongoDB
# An ad read again by --fix is marked in job_skills.extracted_by, so the next report knows it is done (the glued word
# is still in the ad, so without the mark it would be reported again every time).
REREAD = " +reread-5dec"


def _latest_record(job_id: str):
    """The skill reader's last proposals for this ad (MongoDB), or None (not kept, or MongoDB unreachable)."""
    try:
        from app.services.extraction_records import _col
        return _col().find_one({"kind": "job_ad", "source": job_id}, sort=[("at", -1)])
    except Exception:
        return None


def _mentions(record: dict) -> list[dict]:
    """The record's proposals back in the form the check takes (it stores the quote as "quote")."""
    out = []
    for p in record.get("proposed") or []:
        m = {k: v for k, v in p.items() if k != "quote"}
        if p.get("quote"):
            m["evidence_quote"] = p["quote"]
        out.append(m)
    return out


def _glued_skill(text: str) -> bool:
    """Does the ad have a glued word holding a known skill name ("PythonC#" holds C#)?"""
    known = _known_names()
    return any(part in known for part in _unglued(text))


class AIStopped(Exception):
    """The AI refused (daily limit reached, or not reachable): stop here, keep what is done."""


def _mark(rows) -> None:
    for r in rows:
        if not (r.extracted_by or "").endswith(REREAD):
            r.extracted_by = (r.extracted_by or "")[:200] + REREAD


def check_skills(job: Job, db, fix: bool, mark_only: bool = False) -> tuple[str, list[str]]:
    """(what happened, the skills added back)."""
    stored = {skill_key(s.skill_name) for s in db.query(JobSkill).filter(JobSkill.job_id == job.id)}
    record = _latest_record(job.job_id)
    if record and record.get("proposed"):
        FOUND[0] += 1
        if not any(r.get("reason") == UNNAMED for r in record.get("rejected") or []):
            return "ok", []
        checked = check_job_skills(_mentions(record), job.description or "")
        new = [k["skill"] for k in checked.kept if skill_key(k["skill"]) not in stored]
        if not new:
            return "ok", []
        if fix:
            replace_job_skills(db, job, checked.kept, record.get("prompt_version") or "recheck-5dec")
            db.commit()
        return "fixed" if fix else "to fix", new
    if not _glued_skill(job.description or ""):
        return "ok", []
    rows = db.query(JobSkill).filter(JobSkill.job_id == job.id)
    if any((r.extracted_by or "").endswith(REREAD) for r in rows):
        return "ok", []                            # read again by an earlier --fix
    if mark_only:
        _mark(rows)
        db.commit()
        return "marked as read", []
    if not fix:
        return "to read again", []
    from app.nlp.skill_extractor import JOB_EVIDENCE_VERSION, SkillExtractor
    try:
        mentions = SkillExtractor().extract_job_skills_with_evidence(job.job_title, job.description)
    except Exception as e:                         # e.g. Groq 429: tokens per day used up
        raise AIStopped(str(e)[:300]) from e
    checked = check_job_skills(mentions, job.description)
    new = [k["skill"] for k in checked.kept if skill_key(k["skill"]) not in stored]
    if new and checked.hard >= 3:                  # never replace with a thinner list (as fetch_live_jobs.py)
        replace_job_skills(db, job, checked.kept, JOB_EVIDENCE_VERSION + REREAD)
        db.commit()
        return "fixed (read again)", new
    _mark(rows)                                    # nothing new: the stored skills stay, marked as checked
    db.commit()
    return "ok (read again)", []


def check_tidy(job: Job, db, fix: bool) -> str:
    if cached_bullets(job) is not None:
        return "ok"
    if not fix:
        return "to redo"
    bullets = description_of(job, db)["bullets"]
    if any(b.startswith("## ") for b in bullets) and bullets != format_description_rules(job.description or ""):
        return "redone"
    return "own text"                              # the AI's version failed a check (or no answer): the ad's own text


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--fix", action="store_true", help="fix what is found (may call the AI)")
    ap.add_argument("--pause", type=float, default=6, help="seconds between AI calls (default 6)")
    ap.add_argument("--limit", type=int, default=0, help="check only the first N ads (testing)")
    ap.add_argument("--mark-read", action="store_true",
                    help="no AI call: mark the ads with a glued skill word as already read again")
    args = ap.parse_args()

    db = SessionLocal()
    q = current_jobs_filter(db.query(Job)).filter(Job.source != "employer").order_by(Job.id)
    jobs = q.limit(args.limit).all() if args.limit else q.all()
    mode = "Fixing" if args.fix else "Marking ads already read again (no AI)" if args.mark_read else \
        "Report only (nothing changed)"
    print(f"{len(jobs)} live ads students can see now. {mode}.\n")
    counts, own, skills_changed, stopped = {}, [], False, None
    for i, job in enumerate(jobs, 1):
        try:
            s, added = check_skills(job, db, args.fix, args.mark_read)
            t = "ok" if args.mark_read and cached_bullets(job) is not None else check_tidy(job, db, args.fix)
        except AIStopped as e:
            db.rollback()
            stopped = (i, e)
            break
        for key in (f"skills: {s}", f"tidy: {t}"):
            counts[key] = counts.get(key, 0) + 1
        if s != "ok" or t != "ok":
            extra = f" (+ {', '.join(added)})" if added else ""
            print(f"  [{i}/{len(jobs)}] {job.job_title[:55]} | skills: {s}{extra} | tidy: {t}")
        skills_changed |= s.startswith("fixed")
        if t == "own text":
            own.append(job)
        if args.fix and (t in ("redone", "own text") or "read again" in s):
            time.sleep(args.pause)                 # one AI call at a time, inside the free tier
    if stopped:
        print(f"\nStopped at ad {stopped[0]} of {len(jobs)}: the AI refused ({stopped[1]})."
              "\nEverything before it is saved. Run --fix again later (the daily limit frees up over 24 hours).")
    print(f"\nSummary (the skill reader's proposals were found in MongoDB for {FOUND[0]} of {len(jobs)} ads):")
    for key in sorted(counts):
        print(f"  {key:28} {counts[key]}")
    if own:
        print("\nShown as the ad's own text (no sections); open these yourself before the demo:")
        for job in own:
            print(f"  {job.job_id}  {job.job_title[:70]}")
    if not args.fix and not args.mark_read and any(not k.endswith(": ok") for k in counts):
        print("\nRun again with --fix to fix them.")
    if skills_changed:
        print("\nSkills changed: restart the backend so Job Matches loads them "
              "(docker compose -f docker-compose.prod.yml restart backend).")


if __name__ == "__main__":
    main()
