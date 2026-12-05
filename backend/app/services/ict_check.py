"""
Is a fetched job an IT job? A second opinion for the titles the title rule rejects (5 Dec 2026)
================================================================================================
The title rule (app/services/job_titles.py is_ict_title) is free and decides most titles, but it is a word list, so it
rejected real IT jobs in the 5 Dec fetch: "Senior DevSecOps Engineer", "Server Administrator", "Senior Oracle DB Admin",
"Platform Reliability Engineer", "Mid-Senior .NET (C#) DeveloperSetia Alam" (glued to the place name) and Java jobs
with Chinese titles. Here, only the titles the rule rejects are shown to the AI (Gemini), with the start of the
advert, in batches of up to BATCH per call, and it answers yes or no for each.

  - The rule's "yes" is never asked again: the AI only adds jobs, so a missing or failed AI answer gives exactly the
    old behaviour (the title is dropped).
  - Answers are kept in data/ict_title_decisions.json (title -> true/false), so a title is asked about once, a run
    with --use-cache costs nothing, and scripts/tools/remove_non_ict_jobs.py keeps the jobs the AI let in.
  - Measured on the 59 titles the rule dropped in the 5 Dec fetch (first prompt): all 8 real IT jobs came back yes and
    every office, finance, safety and sales job no; about 6 hardware jobs (electrical validation, CCTV, cabling) were
    also yes, so the prompt now says such work is not IT. Every job let in still has to pass the fetcher's other
    checks (trusted source, description length, at least 3 hard skills).
"""
import json
import os
from typing import Callable

from app.services.job_titles import is_ict_title

DECISIONS_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "ict_title_decisions.json")
BATCH = 20
ADVERT_CHARS = 700

SYSTEM = (
    "You sort job adverts for a job site for computing graduates (software engineering, computer science, "
    "information technology). For each numbered advert, answer \"yes\" only if the job itself is a computing or IT "
    "role: building, testing, running or supporting software, applications, data, databases, networks, cloud, IT "
    "systems or IT security. Answer \"no\" for any other job, including: jobs that only use computers or software as "
    "a tool; jobs that are merely in a technology company (sales, finance, HR, admin, operations, project or account "
    "management); and hardware, electrical, electronic, manufacturing, quality inspection, facilities, CCTV, "
    "cabling or equipment repair work. Reply with a JSON array of \"yes\"/\"no\" strings, one per advert, in the same "
    "order, and nothing else."
)


def load_decisions(path: str = DECISIONS_FILE) -> dict[str, bool]:
    try:
        with open(path, encoding="utf8") as f:
            data = json.load(f)
        return {str(k): bool(v) for k, v in data.items()} if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_decisions(decisions: dict[str, bool], path: str = DECISIONS_FILE) -> None:
    with open(path, "w", encoding="utf8") as f:
        json.dump(dict(sorted(decisions.items())), f, ensure_ascii=False, indent=1)


def is_ict(title: str, decisions: dict[str, bool]) -> bool:
    """The title rule, or the AI's saved yes for a title the rule rejects."""
    return is_ict_title(title) or decisions.get(title or "", False)


def gemini_ask(system: str, prompt: str) -> list[str]:
    """One Gemini call (the model Job Detail's tidy step uses); [] when there is no key or the call fails."""
    from app.nlp.skill_extractor import GEMINI_MODEL, _gemini, extract_json_array
    from app.services.rate_limit import ai_generate
    gemini = _gemini()
    if gemini is None:
        print("  GEMINI_API_KEY not set: titles the rule rejects stay dropped")
        return []
    try:
        from google.genai import types
        response = ai_generate(gemini, model=GEMINI_MODEL, contents=prompt, config=types.GenerateContentConfig(
            system_instruction=system, automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True)))
        return [str(s) for s in extract_json_array((response.text or "").strip())]
    except Exception as e:                       # a limit or a network fault: the titles stay dropped this run
        print(f"  ! AI title check failed ({type(e).__name__}): titles the rule rejects stay dropped this run")
        return []


def ask_about(jobs: list[dict], decisions: dict[str, bool], ask: Callable[[str, str], list[str]]) -> list[str]:
    """Ask the AI about the jobs whose title the rule rejects and that were never asked about; the answers go into
    decisions (changed in place). ask(system, prompt) returns the AI's JSON array ([] on failure).
    Returns the titles the AI let in on this call."""
    todo, titles = [], set()
    for j in jobs:
        t = j.get("job_title") or ""
        if t and t not in titles and t not in decisions and not is_ict_title(t):
            titles.add(t)
            todo.append(j)
    let_in = []
    for start in range(0, len(todo), BATCH):
        batch = todo[start:start + BATCH]
        prompt = "\n\n".join(f"{i + 1}. Title: {j['job_title']}\nAdvert: {(j.get('job_description') or '')[:ADVERT_CHARS]}"
                             for i, j in enumerate(batch))
        answers = [str(a).strip().lower() for a in ask(SYSTEM, prompt)]
        if len(answers) != len(batch) or any(a not in ("yes", "no") for a in answers):
            continue                    # no answer, or not one per advert: not saved, asked again next run
        for j, a in zip(batch, answers):
            decisions[j["job_title"]] = a == "yes"
            if a == "yes":
                let_in.append(j["job_title"])
    return let_in
