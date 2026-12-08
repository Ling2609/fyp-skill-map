"""
Skill checker: a second model reviews the extractor's job skills (11 Oct, her idea after the E1b result).

The extractor (gpt-oss) already has one outside check: every skill's quote must be in the ad (evidence.check_quote).
That stops invented skills but not real words that are not skills ("Mandarin", "Speed", "Travel"), nor names that
join or blur skills ("PP/QM", "C# .NET"). The checker reads the ad and the extracted list against the labelling
guide and answers, per skill: keep, drop (with a reason) or rename (split or name it as the ad does).

Why another model with a code check after it: a model asked to correct itself without outside feedback often
does not improve and can get worse (Huang et al., ICLR 2024); checking with outside feedback does help (CRITIC,
Gou et al., ICLR 2024). So the checker is another model family, and its renames are checked by code again (every
new name must share a word with the ad's quote; otherwise the original name stays). It is told to keep a skill
when unsure: one wrongly dropped skill is a false gap removed from every student, so the bar for dropping is high.
"""
import json
import os
import re
import time

from app.services.evidence import normalise_text

# Which model checks (11 Oct). It must not be a labeller of the answer key (Claude / Qwen / Gemini), or the test
# favours it, and should not be the extractor's family (gpt-oss), or they may share blind spots. Tried: Llama on Groq
# (404, not open to her free account), Mistral Medium (free tier: 429 on the very first call). Chosen: Cohere's
# Command A Plus (another company and model family; trial key: 20 chat calls a minute, 1,000 a month, we need ~60).
# Options in backend/.env: CHECKER_PROVIDER=groq (gpt-oss-20b, same family as the extractor) or mistral; CHECKER_MODEL.
CHECKER_PROVIDER = "cohere"
CHECKER_MODELS = {"cohere": "command-a-plus-05-2026", "groq": "openai/gpt-oss-20b", "mistral": "mistral-medium-latest"}
COHERE_URL = "https://api.cohere.com/v2/chat"
RATE_WAITS = (20, 40, 60)                   # on a per-minute limit (429) or a server error (5xx): wait, try again
MISTRAL_URL = "https://api.mistral.ai/v1/chat/completions"


def provider() -> str:
    return (os.getenv("CHECKER_PROVIDER") or CHECKER_PROVIDER).strip().lower()


def model() -> str:
    return os.getenv("CHECKER_MODEL") or CHECKER_MODELS[provider()]
MAX_NEW_NAMES = 5

RULES = """A technical skill is a programming language, framework, library, tool, software product, platform, database,
protocol, standard or certification, or a technical method or domain (e.g. "Network security", "Machine learning",
"Agile").

NOT technical skills:
- soft skills and personal qualities (communication, teamwork, analytical, problem solving)
- tasks that name no skill ("prepare reports", "support users")
- degrees, years of experience, spoken languages (English, Mandarin, Japanese), work conditions, benefits
- qualities of a system rather than a skill (speed, correctness, scalability, reliability, latency)
- business areas, products or customers of the company (travel, rewards, accounts, onboarding), job titles
- team, department or product names of the company, unless the ad asks for skill in them
- a general word next to its specific items ("Programming languages" when the ad says "Python or Java")

Names: a short standard name (1-4 words). Separate technologies stay separate ("BGP, OSPF" -> "BGP", "OSPF";
"PP/QM" in an SAP ad -> "SAP PP", "SAP QM"). Name a skill as specifically as the ad does ("Object detection", not
"Detection", when the ad means object detection)."""

PROMPT = """You check skills that another model extracted from a job ad. Each numbered skill is kept unless you say:
- "drop": it is clearly NOT a technical skill by the rules below
- "rename": it is a technical skill but badly named or several skills joined; give the right name(s)
A skill is kept when it is a technical skill the ad asks for, prefers, will teach, or names as used in the work.

When unsure, keep. Never add skills that are not in the list.

{rules}

List ONLY the skills to drop or rename (leave kept skills out); reason = at most 8 words.
Return only JSON: {{"decisions": [{{"id": 1, "action": "drop|rename", "names": ["..."], "reason": "..."}}]}}
("names" only for rename; {{"decisions": []}} if every skill is kept.)

Job title: {title}

Ad:
{text}

Extracted skills (id. name -- quote from the ad):
{skills}"""


def ask(prompt: str) -> dict:
    """One retry if the answer is not valid JSON (e.g. cut off); a second failure stops the run (it can resume)."""
    call = {"cohere": ask_cohere, "mistral": ask_mistral, "groq": ask_groq}[provider()]
    try:
        return call(prompt)
    except json.JSONDecodeError:
        print("  answer was not valid JSON: asking once more")
        return call(prompt)


def _post_json(url: str, key: str, body: dict, name: str) -> dict:
    """POST with waits on a per-minute limit (429) or a server error (5xx); the response JSON, or an error."""
    import httpx
    for wait in (*RATE_WAITS, None):
        r = httpx.post(url, timeout=120, headers={"Authorization": f"Bearer {key}"}, json=body)
        busy = r.status_code == 429 or r.status_code >= 500      # rate limit, or a passing server error
        if not busy or wait is None:
            break
        print(f"  {name} {'rate limit' if r.status_code == 429 else f'server error {r.status_code}'}: waiting {wait} s")
        time.sleep(wait)
    if r.status_code != 200:
        raise RuntimeError(f"{name} {r.status_code}: {r.text[:300]}")
    return r.json()


def ask_cohere(prompt: str, model_name: str | None = None) -> dict:
    from app.config import settings
    if not settings.cohere_api_key:
        raise RuntimeError("COHERE_API_KEY is not set in backend/.env")
    data = _post_json(COHERE_URL, settings.cohere_api_key, {
        "model": model_name or model(), "temperature": 0, "max_tokens": 8000, "response_format": {"type": "json_object"},
        "messages": [{"role": "user", "content": prompt}]}, "Cohere")
    parts = (data.get("message") or {}).get("content") or []
    return json.loads(next((p.get("text") for p in parts if p.get("type", "text") == "text"), "") or "{}")


def ask_groq(prompt: str, model_name: str | None = None) -> dict:
    from groq import Groq
    from app.config import settings
    r = Groq(api_key=settings.groq_api_key).chat.completions.create(
        model=model_name or model(), temperature=0, max_completion_tokens=8192,
        response_format={"type": "json_object"}, messages=[{"role": "user", "content": prompt}])
    return json.loads(r.choices[0].message.content or "{}")


def ask_mistral(prompt: str) -> dict:
    from app.config import settings
    if not settings.mistral_api_key:
        raise RuntimeError("MISTRAL_API_KEY is not set in backend/.env")
    data = _post_json(MISTRAL_URL, settings.mistral_api_key, {
        "model": model(), "temperature": 0, "max_tokens": 8000, "response_format": {"type": "json_object"},
        "messages": [{"role": "user", "content": prompt}]}, "Mistral")
    return json.loads(data["choices"][0]["message"]["content"] or "{}")


def _words(text: str) -> set[str]:
    return {w for w in re.split(r"[\s/,()]+", normalise_text(text)) if len(w) >= 2}


def check_skills(title: str, ad_text: str, skills: list[dict], ask=ask) -> tuple[list[str], list[dict]]:
    """skills: [{"skill", "quote"}]. Returns (names after the check, log of every drop / rename / refused rename).
    A skill the checker gives no valid answer for is kept (safe default)."""
    if not skills:
        return [], []
    listed = "\n".join(f"{i}. {s['skill']} -- \"{(s.get('quote') or '').strip()}\"" for i, s in enumerate(skills, 1))
    answer = ask(PROMPT.format(rules=RULES, title=title, text=ad_text, skills=listed))
    by_id = {}
    for d in answer.get("decisions", []) if isinstance(answer, dict) else []:
        try:
            by_id[int(d.get("id"))] = d
        except (TypeError, ValueError):
            continue
    out, log = [], []
    for i, s in enumerate(skills, 1):
        d = by_id.get(i) or {}
        action = str(d.get("action", "keep")).strip().lower()
        reason = " ".join(str(d.get("reason") or "").split())
        if action == "drop":
            log.append({"skill": s["skill"], "action": "drop", "new": "", "reason": reason})
            continue
        if action == "rename":
            names = [" ".join(str(n).split()) for n in (d.get("names") or []) if str(n).strip()][:MAX_NEW_NAMES]
            evidence = _words(s.get("quote") or "") | _words(s["skill"])
            ok = [n for n in names if _words(n) & evidence]
            if ok and [n.lower() for n in ok] != [s["skill"].lower()]:
                out += ok
                log.append({"skill": s["skill"], "action": "rename", "new": "; ".join(ok), "reason": reason})
                continue
            if names:     # every new name failed the code check: keep the original, report it
                log.append({"skill": s["skill"], "action": "rename refused", "new": "; ".join(names), "reason": reason})
        out.append(s["skill"])
    seen, names = set(), []
    for n in out:                                         # a rename can repeat a skill already in the list
        if n.lower() not in seen:
            seen.add(n.lower())
            names.append(n)
    return names, log


# ── Category check in the app (8 Dec) ─────────────────────────────────────────────────────────────────────────────
# The keep / drop checker above failed its gate (11 Oct, scores_checked.txt): of its 77 drops, 17 were real skills, all
# in categories that need judgement (business area, "generic", task, role: Banking, KYC, Typography, Kotlin). Its drops
# for "spoken language" (2) and "quality of a system" (10) were wrong once (Data integrity), and its "soft skill" drops
# were all soft skills. So the app asks a narrower question: which items fall in one of four plain categories, and acts
# only on those. Everything else stays, whatever the model thinks of it. No word list: the model reads each name with
# its quote, so a word that is a skill in one ad ("Security") and not in another is judged where it stands.
# Input = title + names + quotes (not the whole ad): ~10x fewer tokens, so the free tier covers a daily fetch.
CATEGORY_PROMPT = """You check names that another model extracted from a job ad as skills. Each comes with the ad's own
words. Find ONLY the names that are one of these four things:

- "spoken_language": a human language the person speaks or writes (English, Mandarin, Bahasa Malaysia). A programming
  language is NOT a spoken language.
- "system_quality": a property a system or product should have, named on its own (latency, cost, scalability,
  reliability, speed, correctness, uptime). NOT a skill or practice about it ("performance tuning", "security",
  "observability", "high availability design", "error handling").
- "device": a physical object used at work, named on its own (laptop, printer, phone, scanner). NOT the skill of
  supporting or configuring it ("printer support", "desktop support"), and NOT network equipment in an IT job
  (routers, switches, firewalls).
- "soft_skill": a personal or interpersonal ability (communication, teamwork, analytical thinking, problem solving,
  time management, leadership). NOT a technical method ("troubleshooting", "debugging", "root cause analysis").

When unsure, leave the name out. Most names are real skills: leave them out. Never judge whether a skill is important
or required; only whether it is one of the four things above.

Return only JSON: {{"found": [{{"id": 1, "category": "spoken_language|system_quality|device|soft_skill",
"reason": "at most 8 words"}}]}} ({{"found": []}} when none).

Job title: {title}

Names (id. name -- the ad's words):
{skills}"""

CATEGORIES = ("spoken_language", "system_quality", "device", "soft_skill")
# 8 Dec measurement (docs/evidence/job_skill_extraction/category_check.json + 40 saved jobs outside the 30): the
# soft_skill calls were right every time; the device calls were mostly wrong (LiDAR, GNSS, RTU, HMI are real skills)
# and the system_quality calls were mixed (QoS). So the app ACTS only on these two, and only by moving a "hard" name
# to soft: nothing is ever dropped. Devices and system qualities stay with the fixed tidy rules (job_skill_tidy 1b/1c).
SOFT_CATEGORIES = ("soft_skill", "spoken_language")


def categorise(title: str, skills: list[dict], ask=ask) -> dict[int, dict]:
    """skills: [{"skill", "quote"}]. Returns {index (0-based): {"category", "reason"}} for the names the model puts in
    one of CATEGORIES; answers naming any other category or an unknown id are ignored."""
    if not skills:
        return {}
    listed = "\n".join(f"{i}. {s['skill']} -- \"{(s.get('quote') or '').strip()[:200]}\""
                       for i, s in enumerate(skills, 1))
    answer = ask(CATEGORY_PROMPT.format(title=title, skills=listed))
    out = {}
    for d in answer.get("found", []) if isinstance(answer, dict) else []:
        try:
            i = int(d.get("id")) - 1
        except (TypeError, ValueError):
            continue
        cat = str(d.get("category") or "").strip().lower()
        if 0 <= i < len(skills) and cat in CATEGORIES:
            out[i] = {"category": cat, "reason": " ".join(str(d.get("reason") or "").split())}
    return out


def app_ask(provider_name: str):
    """The ask function for the app's category check, by provider ("groq" or "cohere"), with that provider's model
    (CHECKER_MODELS), whatever CHECKER_PROVIDER says for the evaluation script."""
    call = {"groq": ask_groq, "cohere": ask_cohere}[provider_name]
    return lambda prompt: call(prompt, CHECKER_MODELS[provider_name])
