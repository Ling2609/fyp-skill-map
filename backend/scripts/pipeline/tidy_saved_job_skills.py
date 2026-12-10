"""
Run the tidy rules (app/services/job_skill_tidy.py, 5 Oct) over job skills ALREADY saved by the evidence
extractor, so jobs saved before the rules existed get the same result as jobs saved after. No Groq calls:
the rules only need each skill's quote, level and the ad text. Running it twice changes nothing.

Dry run by default: prints every change per job and a total. --save writes the tidied skills (same
extracted_by version, so the bulk run still counts these jobs as done). The rows before tidying are copied once
to job_skills_pre_tidy; --undo puts them back. Restart uvicorn afterwards.

--soft-check (8 Dec) also asks the AI check (job_skill_store.soft_skill_check, NON_SKILL_CHECK, default groq) which
"hard" names are soft skills or spoken languages and moves them to soft. One model call per job, so only jobs students
can see (live and employer posts that are not gone or closed).

Usage (from backend/, venv active):
  python scripts/pipeline/tidy_saved_job_skills.py            # show what would change
  python scripts/pipeline/tidy_saved_job_skills.py --save     # write it
  python scripts/pipeline/tidy_saved_job_skills.py --soft-check             # also soft skills saved as hard
  python scripts/pipeline/tidy_saved_job_skills.py --sections # also the AI sentence labels (10 Dec; open jobs only)
  python scripts/pipeline/tidy_saved_job_skills.py --undo     # put the rows from before tidying back
"""
import argparse
import sys
import time

sys.path.append(".")
sys.path.append("scripts/pipeline")

from sqlalchemy import text as sql  # noqa: E402

from app.database import SessionLocal  # noqa: E402
from app.models.job import Job, JobSkill  # noqa: E402
from app.nlp.skill_extractor import JOB_EVIDENCE_VERSION  # noqa: E402
from app.services.evidence import cue_level  # noqa: E402
from app.services.job_skill_store import MIN_HARD, replace_job_skills, soft_skill_check, tidy_skills  # noqa: E402
from extract_job_skills_v2 import full_text_live  # noqa: E402

BACKUP = "job_skills_pre_tidy"
# 9 Dec: every evidence version (v8 ads not re-read yet and v9), not only the current one: the tidy rules are the
# same for both, and a re-read can stop part-way at the AI's daily limit.
EVIDENCE_PREFIX = JOB_EVIDENCE_VERSION.split("-v")[0] + "-v"


def row_items(rows, ad_text: str) -> list[dict]:
    return [{"skill": r.skill_name, "evidence_quote": r.evidence_quote or "", "level": r.level, "type": r.skill_type,
             "alternative_group": r.alternative_group or "", "match_score": r.match_score,
             "level_cue": cue_level(ad_text, r.evidence_quote or "")} for r in rows]


def describe(before: list[dict], after: list[dict], unnamed: list[dict], changes: dict) -> list[str]:
    lines = [f"  REJECT {u['skill']}: {u.get('reason', 'quote does not name the skill')} (\"{u['evidence_quote'][:70]}\")"
             for u in unnamed]
    old = {b["skill"]: b for b in before}
    for a in after:
        b = old.get(a["skill"], {})
        if a.get("level") != b.get("level"):
            lines.append(f"  LEVEL  {a['skill']}: {b.get('level')} -> {a['level']} (\"{a['evidence_quote'][:70]}\")")
        if (a.get("alternative_group") or "") != (b.get("alternative_group") or ""):
            lines.append(f"  GROUP  {a['skill']} [{a['alternative_group']}]" if a.get("alternative_group")
                         else f"  UNGROUP {a['skill']} (was [{b.get('alternative_group')}]): all wanted")
    lines += [f"  SOFT   {a['skill']}: {a.get('tidy', 'hard -> soft')}" for a in after
              if a.get("type") == "soft" and old.get(a["skill"], {}).get("type") not in (None, "soft")]
    lines += [f"  MERGE  {gone} -> {kept}" for gone, kept in changes["merged"]]
    lines += [f"  DROP   {name}: only an option in [{group}]; {by or 'another option'} is asked for on its own"
              for name, group, by in changes["covered"]]
    return lines


def undo(db):
    if not db.execute(sql("SELECT to_regclass(:t)"), {"t": BACKUP}).scalar():
        print("Nothing to undo: no backup table")
        return
    ids = [i for (i,) in db.execute(sql(f"SELECT DISTINCT job_id FROM {BACKUP}"))]
    for i in ids:
        db.query(JobSkill).filter(JobSkill.job_id == i).delete()
        db.execute(sql(f"INSERT INTO job_skills SELECT * FROM {BACKUP} WHERE job_id = :j"), {"j": i})
    db.execute(sql(f"DROP TABLE {BACKUP}"))
    db.commit()
    print(f"Restored the rows from before tidying for {len(ids)} jobs")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", action="store_true", help="write the tidied skills")
    ap.add_argument("--soft-check", action="store_true", help="also move soft skills saved as hard to soft (AI)")
    ap.add_argument("--sections", action="store_true",
                    help="also label each ad sentence with the AI (duty, requirement, nice to have ...) and use it for levels")
    ap.add_argument("--ids", default="", help="only these job ids, comma-separated (for a dry run on judged jobs)")
    ap.add_argument("--undo", action="store_true", help="restore the rows from before tidying")
    args = ap.parse_args()
    db = SessionLocal()
    try:
        if args.undo:
            undo(db)
            return
        # 8 Dec server spot check: ads read again by check_live_ads.py --fix are saved as "<version> +reread-5dec"
        # (761 skills on the server); "==" skipped them, so their lists were never tidied (Manatal, "such as React,
        # Angular, VueJS, etc." stayed 3 required skills).
        ids = [i for (i,) in db.query(JobSkill.job_id)
               .filter(JobSkill.extracted_by.startswith(EVIDENCE_PREFIX)).distinct()]
        if args.ids:
            ids = [i for i in ids if str(i) in set(args.ids.split(","))]
        q = db.query(Job).filter(Job.id.in_(ids))
        if args.sections and not args.soft_check:     # one model call per ad: only jobs students can see
            q = q.filter(Job.source != "dataset", Job.gone_at.is_(None), Job.closed_at.is_(None))
        if args.soft_check:
            from app.config import settings
            from app.services.skill_checker import app_ask
            ask = app_ask(settings.non_skill_check or "groq")
            q = q.filter(Job.source != "dataset", Job.gone_at.is_(None), Job.closed_at.is_(None))
        jobs = q.order_by(Job.id).all()
        full = full_text_live()
        print(f"Jobs saved with {EVIDENCE_PREFIX}*: {len(jobs)}; full ad text from the live cache: "
              f"{'yes' if full else 'NO (using the stored first 6,000 characters)'}")
        totals = {"jobs": 0, "changed": 0, "unnamed": 0, "device": 0, "quality": 0, "duty": 0, "optional": 0, "cue": 0, "grouped": 0, "merged": 0, "covered": 0,
                  "to_soft": 0, "skipped": 0, "skills": 0,
                  "section": 0, "unlabelled": 0}
        for job in jobs:
            ad = full.get(job.job_id) or job.description or ""
            rows = db.query(JobSkill).filter(JobSkill.job_id == job.id).order_by(JobSkill.id).all()
            before = row_items(rows, ad)
            labelled = None
            if args.sections:
                from app.services.ad_sections import label_sentences
                for wait in (0, 20, 60):                 # Groq's per-minute limit: wait and ask again
                    time.sleep(wait or 2)
                    labelled = label_sentences(ad)
                    if labelled:
                        break
                totals["unlabelled"] += labelled is None
            after, unnamed, changes = tidy_skills(before, ad, labelled)
            if args.soft_check:
                for wait in (0, 20, 60):                 # Groq's per-minute limit: wait and ask again
                    time.sleep(wait or 3)
                    tried, soft = soft_skill_check(job.job_title, after, ask=ask)
                    if not soft.get("skipped"):
                        break
                after = tried
                totals["to_soft"] += soft.get("to_soft", 0)
                totals["skipped"] += soft.get("skipped", 0)
            lines = describe(before, after, unnamed, changes)
            totals["jobs"] += 1
            totals["skills"] += len(before)
            for k in ("unnamed", "device", "quality", "duty", "optional", "cue", "section", "grouped"):
                totals[k] += changes[k]
            totals["merged"] += len(changes["merged"])
            totals["covered"] += len(changes["covered"])
            if not lines:
                continue
            totals["changed"] += 1
            print(f"\n=== {job.job_title} ({job.company})")
            print("\n".join(lines))
            if args.save:
                if sum(1 for a in after if a.get("type") == "hard") < MIN_HARD:
                    print(f"  NOT SAVED: fewer than {MIN_HARD} hard skills would be left")
                    continue
                db.execute(sql(f"CREATE TABLE IF NOT EXISTS {BACKUP} AS TABLE job_skills WITH NO DATA"))
                db.execute(sql(f"INSERT INTO {BACKUP} SELECT * FROM job_skills WHERE job_id = :j "
                               f"AND NOT EXISTS (SELECT 1 FROM {BACKUP} WHERE job_id = :j)"), {"j": job.id})
                replace_job_skills(db, job, after, rows[0].extracted_by or JOB_EVIDENCE_VERSION)   # keeps "+reread-5dec"
                db.commit()
                print(f"  SAVED {len(after)} skills (was {len(before)})")
        print(f"\n{totals['jobs']} jobs, {totals['skills']} skills checked; {totals['changed']} jobs change: "
              f"{totals['unnamed']} quotes not naming their skill, {totals['device']} devices, {totals['quality']} qualities, {totals['duty']} duties required -> unspecified, "
              f"{totals['optional']} required -> preferred (welcome, not needed), "
              f"{totals['cue']} levels taken from the heading, "
              f"{totals['section']} levels taken from the sentence labels ({totals['unlabelled']} ads not labelled), "
              f"{totals['grouped']} listed options grouped or ungrouped, {totals['merged']} names merged, "
              f"{totals['covered']} options dropped (choice already asked for on its own)"
              + (f", {totals['to_soft']} soft skills or languages moved from hard to soft"
                 f" ({totals['skipped']} jobs not checked: the AI could not be reached; run again)." if args.soft_check else "."))
        if not args.save and totals["changed"]:
            print("Dry run: nothing written. Add --save to write it.")
        elif args.save:
            print("Restart uvicorn to see the changes.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
