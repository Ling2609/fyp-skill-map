from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.database import SessionLocal, get_db
from app.models.module import Module, ModuleSkill
from app.models.job import Job, JobSkill
from app.nlp.embedder import get_embedder
from app.routers.auth import get_current_user
from app.models.user import User
from app.services.job_titles import SENIORITY_RANK, job_level
from app.services.employer_availability import owner_available_clause, decision_open_clause
from app.services.job_search import TITLE, names_company_or_place, search_match, title_boost
from app.services.skill_names import canonical_key
from app.services.job_requirements import BONUS_WEIGHT, FIT_MIN, job_skill_items, score_job, unit_name
from app.services.skill_profile import (
    EMPTY_PROFILE_MESSAGE, build_skill_profile, count_modules, match_matrix, matched_mask, normalise_rows,
    prefetch_relations, profile_spellings,
)
import math
import threading
import time
from datetime import datetime, timezone
from collections import Counter

import numpy as np

# Senior roles are ranked lower, never hidden (A7): the level is shown on each card instead
PENALTY_PER_STEP = 0.12   # taken off the ranking score per level above entry level
TO_LEARN_FROM_TOP = 20    # "skills to learn next" = skills missing most often in the student's top 20 matches


UNSTATED_LEVEL_STEPS = 0.5   # a title that states no level is about as likely entry as mid level (3 Oct, was 1 step;
                              # Indeed Hiring Lab 2026: 46% entry / 40% mid / 14% senior, and senior roles say so)


def card_skills(items, sc: dict, search_skill: str = "", n: int = 5) -> list[str]:
    """Skill chips on a Job Matches card (5 Oct). A list entry should help predict what the job is about
    (NN/g, "The Anatomy of a List Entry"; "Information Scent"), so: the searched skill, then the skills the
    % counts (required, or the fallback basis), then nice-to-have, then other hard skills; never soft skills.
    Which ones the student has is explained on Job Detail, not on the card (as LinkedIn's "How you match")."""
    order = [items[i].name for u in sc["core_units"] for i in u] + \
            [items[i].name for u in sc["bonus_units"] for i in u] + \
            [it.name for it in items if it.tier not in ("soft",)]
    out = [search_skill] if search_skill else []
    for name in order:
        if name not in out:
            out.append(name)
    return out[:n]


MAX_AGE_DAYS = 45       # live jobs posted longer ago are not recommended (F8): most postings stay up ~30 days
                         # (Indeed) and may stay up after the role is filled; 45 gives a margin. references.md
WILSON_Z = 1.96          # 95%: ranking uses the lower bound of the coverage, not the raw % (Evan Miller)


def coverage_confidence(matched: int, total: int) -> float:
    """Lower bound of the Wilson score interval for matched / total (Evan Miller, "How Not To Sort By Average
    Rating"). 1 of 1 = 0.21, 5 of 5 = 0.57, 9 of 10 = 0.60: a job that asks for one skill no longer ranks above
    one where you have 9 of 10 (5 Oct: Meta, 1 of 1 required, was first). Ranking only; the card shows "1/1"."""
    if total <= 0:
        return 0.0
    p, z = matched / total, WILSON_Z
    return (p + z * z / (2 * total) - z * math.sqrt((p * (1 - p) + z * z / (4 * total)) / total)) / (1 + z * z / total)


def age_days(listing_date) -> int | None:
    if not listing_date:
        return None
    if listing_date.tzinfo is None:
        listing_date = listing_date.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - listing_date).days


def seniority_penalty(level: str) -> float:
    """Graduates are entry level, so each level above that costs PENALTY_PER_STEP; an unstated level half a step."""
    steps = UNSTATED_LEVEL_STEPS if level == "unspecified" else SENIORITY_RANK.get(level, 1)
    return steps * PENALTY_PER_STEP


def is_current(c: dict) -> bool:
    """A job students can apply to now: a live JSearch job or a SkillMap employer's post (11 Oct). Gone, closed and
    hidden jobs never reach the cache (_sync_job_cache)."""
    return c.get("source") in ("live", "employer")


def too_old(c: dict) -> bool:
    """A live job listed more than MAX_AGE_DAYS ago. An employer's post stays until they close it."""
    return c.get("source") == "live" and (age_days(c.get("listing_date")) or 0) > MAX_AGE_DAYS


router = APIRouter(prefix="/recommend", tags=["recommend"])

embedder = get_embedder()   # shared with skillgap.py; vectors cached on disk

_job_cache = {}
_cache_lock = threading.Lock()   # requests run in parallel threads; one cache update at a time


def build_job_cache():
    """Keep the in-memory job cache in sync with the database.
    First call (at startup) embeds every job. Later calls (each /recommend request)
    only embed jobs added since, e.g. by fetch_live_jobs.py, and drop deleted ones,
    so new live jobs appear without restarting uvicorn."""
    with _cache_lock:
        _sync_job_cache()


def forget_job(job_id: int):
    """A job's skills changed (an employer edited the post, 13 Oct): drop it, so the next search rebuilds it."""
    with _cache_lock:
        _job_cache.pop(job_id, None)


def _sync_job_cache():
    db = SessionLocal()
    try:
        # Jobs that have skills (a job's skills are committed together, so this is safe mid-fetch)
        db_ids = {row[0] for row in db.query(JobSkill.job_id).distinct()}
        # Live jobs the latest search results no longer return are left out (fetch_live_jobs.py sync); checked on
        # every request, so a sync shows without restarting uvicorn
        # The same for posts their employer closed or Admin hid (11 Oct)
        db_ids -= {row[0] for row in db.query(Job.id).filter(
            Job.gone_at.isnot(None) | Job.closed_at.isnot(None) | Job.hidden_by_admin_at.isnot(None)
            | Job.applications_stopped_at.isnot(None) | ~owner_available_clause() | ~decision_open_clause())}       # 14 Oct: "Stop new applications" leaves Job Matches
        for gone in set(_job_cache) - db_ids:
            del _job_cache[gone]
        new_ids = db_ids - set(_job_cache)
        if not new_ids:
            return
        print(f"Adding {len(new_ids)} jobs to the job embedding cache...")

        rows_by_job = {}
        for s in db.query(JobSkill).filter(JobSkill.job_id.in_(new_ids)).order_by(JobSkill.id).all():
            rows_by_job.setdefault(s.job_id, []).append(s)
        # One entry per canonical skill: "Python" + "Python programming" is one requirement (A8),
        # with its level / type / either-or group (Stage 3A; empty for skills extracted before Stage 1)
        items_by_job = {j: job_skill_items(rows) for j, rows in rows_by_job.items()}
        skills_by_job = {j: [it.name for it in items] for j, items in items_by_job.items()}

        new_jobs = [j for j in db.query(Job).filter(Job.id.in_(new_ids)).all() if skills_by_job.get(j.id)]

        # Embed everything the new jobs need in ONE call: each skill name + each job's joined skill text.
        # Skill names repeat a lot across jobs ("SQL", "Python"), and vectors are saved to disk,
        # so after the first run only genuinely new text goes through the model.
        texts = []
        for job in new_jobs:
            texts.extend(skills_by_job[job.id])
            texts.append(" ".join(skills_by_job[job.id]))
        vec_of = dict(zip(texts, embedder.embed_cached(texts))) if texts else {}

        for job in new_jobs:
            skill_names = skills_by_job[job.id]
            vec = vec_of[" ".join(skill_names)]
            # Pre-normalise job skill vectors once per job
            skill_vecs = np.stack([vec_of[n] for n in skill_names])
            skill_vecs = normalise_rows(skill_vecs)
            _job_cache[job.id] = {
                "vec": vec,
                "job_id": job.job_id,
                "job_title": job.job_title,
                "company": job.company,
                "location": job.location,
                "subcategory": job.subcategory,
                "salary": job.salary,
                "source": job.source,
                "publisher": job.publisher,       # 19 Oct: the card says where to apply ("Apply on LinkedIn")
                "country": job.country,
                "level": job_level(job.job_title, job.description or ""),   # title, else years asked for
                "listing_date": job.listing_date,
                "skills": skill_names,
                "items": items_by_job[job.id],
                "skill_keys": [it.key for it in items_by_job[job.id]],
                "skill_vecs": skill_vecs,
            }
        print(f"Job cache ready: {len(_job_cache)} jobs with pre-computed skill vectors")
    finally:
        db.close()


class RecommendRequest(BaseModel):
    top_n: int = 10
    role_filter: str = ""        # typed search (title, skill, company or location)
    category: str = ""           # category chip; combines with the typed search (both apply)
    include_past: bool = False   # False = live jobs only (you can apply). Past 2024 postings are data
                                 # for Career Paths / market stats, not recommendations


@router.post("/")
def recommend_jobs(
    payload: RecommendRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    started = time.perf_counter()
    # One shared Graduate Skill Profile (modules + grades, projects, certifications)
    profile = build_skill_profile(current_user.id, db)
    if not profile:
        raise HTTPException(status_code=400, detail=EMPTY_PROFILE_MESSAGE)
    # Every spelling is embedded; canonical keys decide "same skill" (A8). Never embed the keys.
    spellings, spelling_keys, owner = profile_spellings(profile)
    skill_weights = {ev.name: ev.weight for ev in profile.values()}

    build_job_cache()

    # ── Build SBERT profile vector ─────────────────────────────────────────────
    profile_skills = []
    for skill, weight in sorted(skill_weights.items(), key=lambda x: -x[1]):
        repeats = 3 if weight >= 0.9 else 2 if weight >= 0.7 else 1
        profile_skills.extend([skill] * repeats)

    profile_text = " ".join(profile_skills)
    profile_vec = embedder.embed(profile_text)

    # Older callers sent the category chip as role_filter; treat a role_filter that IS a category name as the chip
    query = payload.role_filter.strip()
    category = payload.category.strip()
    known_subcategories = {cached["subcategory"] for cached in list(_job_cache.values()) if cached.get("subcategory")}
    if query in known_subcategories and not category:
        query, category = "", query
    query_key = canonical_key(query) if query else ""   # "LLM" finds Large Language Models (A8)

    # Search relevance of every eligible job, BEFORE any shortlist, so a job matching the query is never cut by
    # top_n (external audit, 3 Oct). Tier 0 / "" for everyone without a typed query.
    eligible = [(job_id, cached) for job_id, cached in list(_job_cache.items())
                if (payload.include_past or is_current(cached))
                and not too_old(cached)
                and (not category or cached.get("subcategory") == category)]
    search = {job_id: search_match(query, cached["job_title"], cached["company"], cached["location"],
                                   cached["skills"], cached["skill_keys"], query_key) if query else (0, "")
              for job_id, cached in eligible}

    # A company or place search ("Penang") only selects jobs; mixing the word "Penang" into the profile vector would
    # make the order inside that group noise. It counts as a company/place only if it is NOT also a job word: no job
    # has it in its title or skills (else a company named "... Data ..." would turn "data" into a company search).
    is_job_word = any(tier == TITLE or skill for tier, skill in search.values())
    names_place = bool(query) and not is_job_word and any(
        names_company_or_place(query, c["company"], c["location"]) for _, c in eligible)
    mix_text = query if query and not names_place else category   # the chip keeps its old mix when nothing is typed
    if mix_text:
        role_vec = embedder.embed(mix_text)
        profile_vec = 0.6 * profile_vec + 0.4 * role_vec
        profile_vec = profile_vec / (np.linalg.norm(profile_vec) + 1e-8)

    # ── Grad skill embeddings — embed once, normalise once ─────────────────────
    if spellings:
        grad_embeddings = normalise_rows(embedder.embed_cached(spellings))
    else:
        grad_embeddings = np.array([])

    # ── SBERT ranking over all jobs ────────────────────────────────────────────
    sbert_scores = []
    for job_id, cached in eligible:
        job_vec = cached["vec"]
        score = float(np.dot(profile_vec, job_vec) / (
            np.linalg.norm(profile_vec) * np.linalg.norm(job_vec) + 1e-8
        ))

        # Title boost (whole words, same rule as the search tiers)
        if query:
            score = min(score + title_boost(query, cached["job_title"]), 1.0)

        sbert_scores.append((job_id, score))

    # Shortlist for coverage: the same level penalty, so a senior role doesn't take an entry-level role's place
    # Jobs matching the typed query first (relevance, then fit), as in the final order below
    sbert_scores.sort(key=lambda x: (-search[x[0]][0], -(x[1] - seniority_penalty(_job_cache[x[0]]["level"]))))
    top_candidates = sbert_scores if payload.top_n <= 0 else sbert_scores[:payload.top_n]

    # The relationship model scores every new pair of every job in ONE batch first; the loop below then reads them
    # from the cache (8 Oct: one model call per request instead of one per job)
    prefetch_relations(grad_embeddings, spellings, spelling_keys,
                       [(c["skill_vecs"], c["skill_keys"], c["skills"])
                        for c in (_job_cache.get(job_id) for job_id, _ in top_candidates) if c])

    # ── Coverage on top candidates only — uses pre-computed + pre-normalised vecs ──
    results = []
    for job_id, sbert_score in top_candidates:
        cached = _job_cache.get(job_id)
        if cached is None:   # removed by a cache update from another request meanwhile
            continue
        items = cached["items"]
        has = matched_mask(grad_embeddings, cached["skill_vecs"], spelling_keys, owner, cached["skill_keys"],
                           spellings, cached["skills"])
        # Stage 3A: coverage = required skills held (either-or group = 1); preferred = small ranking bonus
        sc = score_job(items, has)
        matched, total, coverage = sc["matched"], sc["total"], sc["coverage"]
        if total == 0:
            continue    # the ad names no skill SkillMap can compare (e.g. degree and CGPA only): nothing to explain

        # Ranking score ("best fit"): skill coverage + whole-profile similarity (+ title boost) + a small
        # bonus for nice-to-have skills, minus the level penalty. Used for ORDER only. What the student SEES
        # is skill coverage (X of N required), the same number Job Detail shows, plus the job's level as a tag.
        level = cached["level"]
        confidence = coverage_confidence(matched, total)
        hybrid = max(0.0, 0.5 * sbert_score + 0.5 * confidence + BONUS_WEIGHT * sc["bonus_ratio"]
                     - seniority_penalty(level))
        hybrid_percent = round(hybrid * 100, 1)
        # Typed search: how well title / company / location match the query (3 = phrase ... 0 = none,
        # app/services/job_search.py); 0 for everyone without a typed query (category chip or plain list)
        search_tier, search_skill = search[job_id]
        results.append({
            "job_id": cached["job_id"],
            "job_title": cached["job_title"],
            "company": cached["company"],
            "location": cached["location"],
            "subcategory": cached["subcategory"],
            "salary": cached["salary"],
            "source": cached["source"],
            "publisher": cached.get("publisher"),
            "country": cached["country"],
            "match_score": hybrid,
            "match_percent": hybrid_percent,      # ranking score (kept for sorting / debugging)
            "search_match": search_tier,           # typed search only: jobs matching the query come first
            "search_skill": search_skill,          # the job skill the query matched (shown first on the card)
            "coverage_percent": coverage,          # shown to the student
            "coverage_confidence": round(confidence, 3),   # ranking only ("Most skills matched" sorts by it)
            "posted_days_ago": age_days(cached.get("listing_date")),
            "level": level,                        # junior / unspecified / senior / lead / manager
            "skills_matched": matched,
            "skills_total": total,
            "coverage_basis": sc["basis"],                 # "required", or "preferred" when nothing is required
            "bonus_matched": sum(sc["bonus_met"]),
            "bonus_total": len(sc["bonus_units"]),
            # the searched skill first, so the card shows why the job matched (Hearst 2009: query-biased results);
            # then what the job asks for, not the stored order (which could start with a duty or a soft skill)
            "top_job_skills": card_skills(items, sc, search_skill),
            # Missing required skills (an either-or group is one, named "C# or Python")
            "_to_learn": [("|".join(sorted(items[i].key for i in u)), unit_name(items, u))
                          for u, ok in zip(sc["core_units"], sc["core_met"]) if not ok],
        })

    # Relevance first, then fit: with a typed query, matching jobs come first and best fit orders each group
    results.sort(key=lambda x: (-x["search_match"], -x["match_percent"]))

    # Skills to learn next: the skills the student lacks, counted over their top matches (Dashboard card)
    to_learn, names = Counter(), {}
    for r in results[:TO_LEARN_FROM_TOP]:
        for key, name in r["_to_learn"]:
            to_learn[key] += 1
            names.setdefault(key, name)
    for r in results:
        del r["_to_learn"]
    # One line per request in the backend window, to see where a slow page comes from (8 Oct)
    print(f"[recommend] {time.perf_counter() - started:.2f} s: {len(results)} jobs for user {current_user.id}")

    return {
        "graduate_profile": {
            "modules_count": count_modules(current_user.id, db),
            "unique_skills": len(skill_weights),
            "top_skills": list(skill_weights.keys())[:10],
            "profile_skills_included": sum(1 for ev in profile.values() if ev.source != "module"),
        },
        "role_filter": payload.role_filter,
        "recommendations": results,
        "skills_to_learn": [{"skill": names[k], "jobs": n, "of_top": min(TO_LEARN_FROM_TOP, len(results))}
                            for k, n in to_learn.most_common(5)],
        "total_jobs_compared": sum(
            1 for c in list(_job_cache.values()) if (payload.include_past or is_current(c)) and not too_old(c)
        ),
    }


# ── Career goal (9 Oct) ────────────────────────────────────────────────────────
# The Dashboard's goal card. A goal is one of the ICT job categories every job ad carries (JobStreet's
# subcategories, e.g. "Developers/Programmers"); none = "Open to all ICT roles". Every "has it" below uses the same
# rule as Job Matches and Skill Gap (match_matrix: same skill, else SBERT >= 0.55 and the relationship model).
# Research: references.md "Dashboard redesign and career goal" (goal-gradient effect; Handshake onboarding).

GOAL_TOP = 10              # "You have 7 of the 10 skills these jobs ask for most"
WANTED_SHOWN = 10          # "Your skills employers want most" (the card shows what fits, the rest scroll)
BEST_FIT_SHOWN = 5         # no goal: radios for the 5 best fits (at most ~6 radios; the goal drop-down has the rest)
MIN_CATEGORY_JOBS = 3      # a category needs a few live jobs before it is offered as a best fit
ASKED_TIERS = ("core", "bonus")   # required and preferred skills; not soft, "trained on the job" or plain duties


def live_jobs() -> list[tuple[int, dict]]:
    """The jobs Job Matches recommends: live (posted within MAX_AGE_DAYS) or posted on SkillMap, not gone / closed."""
    return [(job_id, c) for job_id, c in list(_job_cache.items()) if is_current(c) and not too_old(c)]


def goal_categories() -> list[dict]:
    """Every category with live jobs, most jobs first: [{name, jobs}]."""
    counts = Counter(c["subcategory"] for _, c in live_jobs() if c.get("subcategory"))
    return [{"name": name, "jobs": n} for name, n in sorted(counts.items(), key=lambda x: (-x[1], x[0]))]


def _asked(jobs):
    """canonical key -> number of jobs asking for it (required or preferred), its name, and one vector for it."""
    count, name, vec = Counter(), {}, {}
    for _, c in jobs:
        seen = set()
        for i, it in enumerate(c["items"]):
            if it.tier not in ASKED_TIERS or it.key in seen:
                continue
            seen.add(it.key)
            count[it.key] += 1
            name.setdefault(it.key, it.name)
            if it.key not in vec:
                vec[it.key] = c["skill_vecs"][i]
    return count, name, vec


def _readiness(jobs, grad, spellings, spelling_keys, owner):
    """The GOAL_TOP skills these jobs ask for most, each with has / share of jobs."""
    count, name, vec = _asked(jobs)
    top = count.most_common(GOAL_TOP)
    if not top or not len(grad):
        return []
    keys = [k for k, _ in top]
    names = [name[k] for k in keys]
    vecs = np.stack([vec[k] for k in keys])
    prefetch_relations(grad, spellings, spelling_keys, [(vecs, keys, names)])
    has = matched_mask(grad, vecs, spelling_keys, owner, keys, spellings, names)
    return [{"skill": names[i], "has": bool(has[i]), "share": round(n / len(jobs), 3), "_key": keys[i], "_vec": vecs[i]}
            for i, (_, n) in enumerate(top)]


OPENS_SHOWN = 10           # jobs listed under "What opens up" per skill


def _opens(jobs, missing, grad, spellings, spelling_keys, owner) -> dict[str, list]:
    """The small what-if (13 Oct; references.md "What-if simulator"): for each missing goal skill, the goal jobs the
    student would newly fit (half or more of the required skills, FIT_MIN) if that ONE skill were on their profile.
    Exact, not an estimate of the rule: the same matched_mask and score_job as Job Matches, with the skill added as
    one more profile skill (a profile's skills are separate columns, so adding one = has_now OR has_with_it).
    Jobs the student already fits are not counted: they are not new."""
    if not missing:
        return {}
    add_vecs = np.stack([m["_vec"] for m in missing])
    add_names, add_keys = [m["skill"] for m in missing], [m["_key"] for m in missing]
    picked = [(c["skill_vecs"], c["skill_keys"], c["skills"]) for _, c in jobs if len(c["skill_vecs"])]
    prefetch_relations(grad, spellings, spelling_keys, picked)
    prefetch_relations(add_vecs, add_names, add_keys, picked)          # one batch for every added skill
    out = {k: [] for k in add_keys}
    for _, c in jobs:
        if not len(c["skill_vecs"]):
            continue
        items = c["items"]
        now = matched_mask(grad, c["skill_vecs"], spelling_keys, owner, c["skill_keys"], spellings, c["skills"])
        before = score_job(items, now)
        if not before["total"] or before["matched"] / before["total"] >= FIT_MIN:
            continue                                                # nothing to compare, or already a fit
        for j, key in enumerate(add_keys):
            with_it = matched_mask(add_vecs[j:j + 1], c["skill_vecs"], [key], [0], c["skill_keys"], [add_names[j]],
                                   c["skills"])
            after = score_job(items, now | with_it)
            if after["matched"] / after["total"] >= FIT_MIN:
                out[key].append({"job_ref": c["job_id"], "title": c["job_title"], "company": c["company"],
                                 "before": before["matched"], "after": after["matched"], "total": before["total"]})
    return out


def _wanted(jobs, profile, grad, spellings, spelling_keys, owner):
    """The skills these jobs ask for that the student has, most asked first: share of jobs asking for each.
    Counted by the employers' skill (canonical key), once per job (9 Oct, her review): counting her own skill names
    let one requirement show up several times ("Java Programming", "Advanced Java Programming", "Enterprise Java
    Development" all covering the same "Java" ads). Same names and rule as the goal card above it."""
    if not jobs or not len(grad):
        return []
    picked = []
    for _, c in jobs:
        idx = [i for i, it in enumerate(c["items"]) if it.tier in ASKED_TIERS]
        if idx:
            picked.append((c["skill_vecs"][idx], [c["skill_keys"][i] for i in idx], [c["skills"][i] for i in idx]))
    prefetch_relations(grad, spellings, spelling_keys, picked)
    count, spelling = Counter(), {}
    for vecs, keys, names in picked:
        _, has = match_matrix(vecs, grad, names, keys, spellings, spelling_keys, owner)
        for key in {k for k, ok in zip(keys, has.any(axis=1)) if ok}:     # once per job
            count[key] += 1
        for k, n in zip(keys, names):
            spelling.setdefault(k, Counter())[n] += 1
    # each skill under the spelling employers use most ("Java", not "java programming")
    return [{"skill": spelling[k].most_common(1)[0][0], "share": round(n / len(jobs), 3)}
            for k, n in count.most_common(WANTED_SHOWN)]


def _best_fit(jobs, categories, grad, spellings, spelling_keys, owner) -> list[dict]:
    """How close she is to each category: of its GOAL_TOP most-asked skills, how many she has; best first. Every
    category with enough jobs (MIN_CATEGORY_JOBS), so the goal picker can list them all in this order with their fit."""
    out = []
    for cat in categories:
        if cat["jobs"] < MIN_CATEGORY_JOBS:
            continue
        ready = _readiness([(j, c) for j, c in jobs if c.get("subcategory") == cat["name"]],
                           grad, spellings, spelling_keys, owner)
        if ready:
            out.append({"category": cat["name"], "jobs": cat["jobs"],
                        "have": sum(r["has"] for r in ready), "of": len(ready)})
    out.sort(key=lambda b: (-b["have"] / b["of"], -b["jobs"]))
    return out


def _profile_vectors(user, db):
    """Her skill profile as (spellings, keys, owner, vectors), with the job cache ready; 400 if the profile is empty."""
    profile = build_skill_profile(user.id, db)
    if not profile:
        raise HTTPException(status_code=400, detail=EMPTY_PROFILE_MESSAGE)
    build_job_cache()
    spellings, spelling_keys, owner = profile_spellings(profile)
    grad = normalise_rows(embedder.embed_cached(spellings)) if spellings else np.array([])
    return profile, spellings, spelling_keys, owner, grad


@router.get("/goal")
def goal_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Everything the Dashboard's goal card needs, in one request."""
    started = time.perf_counter()
    profile, spellings, spelling_keys, owner, grad = _profile_vectors(current_user, db)
    jobs = live_jobs()
    categories = goal_categories()
    known = {c["name"] for c in categories}
    goal = current_user.target_category if current_user.target_category in known else None
    scope = [(j, c) for j, c in jobs if c.get("subcategory") == goal] if goal else jobs

    best_fit = _best_fit(jobs, categories, grad, spellings, spelling_keys, owner) if not goal else []
    readiness = _readiness(scope, grad, spellings, spelling_keys, owner) if goal else []
    opens = _opens(scope, [r for r in readiness if not r["has"]], grad, spellings, spelling_keys, owner)
    for r in readiness:
        jobs_opened = opens.get(r.pop("_key"), [])
        r.pop("_vec")
        r["opens"] = sorted(jobs_opened, key=lambda o: (-o["after"] / o["total"], o["title"]))[:OPENS_SHOWN]
        r["opens_count"] = len(jobs_opened)
    out = {
        "goal": goal,
        "goal_saved": current_user.target_category,     # differs from goal when its category has no live jobs now
        "jobs": len(scope),
        "categories": categories,
        "readiness": readiness,
        "wanted": _wanted(scope, profile, grad, spellings, spelling_keys, owner),
        "best_fit": best_fit,
        "best_fit_shown": BEST_FIT_SHOWN,
    }
    print(f"[goal] {time.perf_counter() - started:.2f} s for user {current_user.id}")
    return out


@router.get("/fit")
def career_fit(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """The goal picker's comparison (13 Oct, replaces the separate market page; references.md "Market page"): every
    career (job category) with how many of its 10 most-asked skills she has, best first. Asked for only when she
    opens the picker with a goal set, so the Dashboard doesn't get slower; with no goal, /goal already sends it."""
    started = time.perf_counter()
    _, spellings, spelling_keys, owner, grad = _profile_vectors(current_user, db)
    categories = goal_categories()
    out = {"categories": categories,
           "best_fit": _best_fit(live_jobs(), categories, grad, spellings, spelling_keys, owner)}
    print(f"[fit] {time.perf_counter() - started:.2f} s for user {current_user.id}")
    return out


@router.get("/profile/{module_code}")
def get_module_skills(module_code: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):   # 4 Dec (audit): signed-in only
    module = db.query(Module).filter(Module.code == module_code).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    skills = db.query(ModuleSkill).filter(ModuleSkill.module_id == module.id).all()
    return {
        "module_code": module_code,
        "module_name": module.name,
        "skills": [s.skill_name for s in skills]
    }