"""
What each sentence of a job ad is (10 Dec): the employer, a summary of the role, a duty, a requirement, a nice-to-have,
a benefit, or other (headings, how to apply).

Why: the spot checks of 9-10 Dec (report-updates/spot-check-final-9dec.md) found that 59% of the remaining errors were
levels, and almost all came from the ad's layout, not from its words: a duty list with no heading (Great Eastern), a
summary paragraph (Mastercard "About the Role"), a whole ad on one line (Intel). Heading rules (evidence._segments)
cannot see those; a model reading the whole ad can. One call per ad (gpt-oss-20b on Groq, a different daily limit
from the extractor's gpt-oss-120b), cached by the ad's text, so the tidy run and later runs never ask twice.

Only the labels come from the model. The skills, their quotes and the rule that turns a label into a level
(job_skill_tidy.section_levels) stay as they are, so a wrong label can move a level but never invent a skill.
"""
import hashlib
import json
import os
import re

from app.services.evidence import _segments

LABELS = {"C": "company", "S": "summary", "D": "duty", "R": "requirement", "P": "preferred", "B": "benefit",
          "O": "other"}
MAX_SENTENCES = 160          # the longest saved ad has about 120; past this the rest keeps the old rules
MAX_CHARS = 300              # each sentence as the model sees it (enough to tell what it is)
CACHE = os.path.join(os.path.dirname(__file__), "..", "..", "data", "ad_sections_cache.json")
VERSION = "sections-v2"      # part of the cache key: a new prompt never reuses old answers

PROMPT = """Below are the numbered sentences of one job advertisement, in order. Label each one with ONE letter:

C = about the employer or client (who they are, what they build or sell, their culture, awards)
S = summary of the role (what the role is about, the team, its purpose), not a task list and not a need
D = a duty: work the person will do in the job
R = a requirement: something the candidate must have or be (skills, experience, knowledge, degree, language)
P = nice to have: the ad says it is preferred, a plus, an advantage, desirable or bonus
B = benefit or offer (salary, leave, insurance, perks, training offered)
O = anything else (a heading, location, how to apply, legal text, contact details)

Judge each sentence by what it says, using the sentences around it: a list of tasks after a summary is duties even
with no heading; "you will design APIs" is a duty; "you have 5 years of Java" is a requirement even inside a
summary. A requirement that ends with an optional extra ("SQL; Python is a plus") is R.

Return JSON only, every sentence number with its letter: {"labels": {"1": "S", "2": "D", ...}}

Sentences:
"""


def sentences(ad_text: str) -> list[tuple[str, str]]:
    """The (heading, sentence) units the labels refer to: every line of the ad, headings included."""
    return _segments(ad_text, include_headings=True)[:MAX_SENTENCES]


def _key(ad_text: str) -> str:
    return hashlib.sha256((VERSION + "\n" + (ad_text or "")).encode("utf-8")).hexdigest()[:24]


def _load_cache() -> dict:
    try:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save_cache(cache: dict) -> None:
    tmp = CACHE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f)
    os.replace(tmp, CACHE)


def parse_labels(answer: dict, n: int) -> list[str | None] | None:
    """One label name per sentence (None for a sentence the answer left out or gave an unknown letter), or None when
    fewer than 90% of the sentences have a label (the answer is broken)."""
    got = (answer or {}).get("labels")
    if not isinstance(got, dict):
        return None
    out = [None] * n
    for k, v in got.items():
        letter = re.sub(r"[^A-Za-z]", "", str(v)).upper()[:1]
        if str(k).strip().isdigit() and 1 <= int(k) <= n and letter in LABELS:
            out[int(k) - 1] = LABELS[letter]
    return out if sum(x is not None for x in out) >= 0.9 * n else None


def label_sentences(ad_text: str, ask=None, use_cache: bool = True) -> list[tuple[str, str]] | None:
    """[(sentence, label)] for the ad, or None when the model could not be asked or answered badly (the caller then
    keeps the heading rules). ask(prompt) -> dict; default: Groq gpt-oss-20b (skill_checker.app_ask("groq"))."""
    units = sentences(ad_text)
    if not units:
        return None
    key = _key(ad_text)
    cache = _load_cache() if use_cache else {}
    labels = cache.get(key)
    if not (isinstance(labels, list) and len(labels) == len(units)):
        if ask is None:
            from app.services.skill_checker import app_ask
            ask = app_ask("groq")
        listing = "\n".join(f"{i + 1}. {s[:MAX_CHARS]}" for i, (_, s) in enumerate(units))
        try:
            labels = parse_labels(ask(PROMPT + listing), len(units))
        except Exception as e:                       # noqa: BLE001 — a failed call must never cost a job its skills
            print(f"[ad sections] not labelled: {type(e).__name__}: {e}")
            return None
        if labels is None:
            print(f"[ad sections] not labelled: the answer labelled under 90% of the {len(units)} sentences")
            return None
        if use_cache:
            cache[key] = labels
            _save_cache(cache)
    return [(s, lab) for (_, s), lab in zip(units, labels) if lab]
