"""
When are two live job postings the same job?

Two jobs are the same when title, company and location match after normalising case, punctuation and spacing.
Location is part of the key: the same role in two cities is two openings. Titles are also compared with spaces
removed ("Front End" = "Frontend"), plus two spellings of their own (".NET" -> "net", "systems" -> "system").
Used by the live-job fetcher and scripts/tools/remove_duplicate_jobs.py, so both follow one rule.
"""
import re


def _norm(text: str | None) -> str:
    text = (text or "").lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)   # "Graduate-Program (KL)" -> "graduate program kl"
    return " ".join(text.split())


# Spellings that removing spaces cannot bring together (word is different, not split)
ROLE_ALIASES = [
    (r"\bdot\s?net\b", "net"),     # ".NET" already becomes "net"; "Dotnet" / "Dot NET" become it too
    (r"\bsystems?\b", "system"),   # "Systems Analyst" = "System Analyst"
]


def role_key(title: str | None) -> str:
    """The title as one string: "'Front-End' Engineer" and "Frontend Engineer" give the same key."""
    text = _norm(title)
    for pattern, spelling in ROLE_ALIASES:
        text = re.sub(pattern, spelling, text)
    return text.replace(" ", "")


def job_key(title: str | None, company: str | None, location: str | None) -> tuple[str, str, str]:
    return (role_key(title), _norm(company), _norm(location))
