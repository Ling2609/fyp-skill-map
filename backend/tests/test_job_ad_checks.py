"""5 Dec (her review of a live ad, IT Executive (Software Tester)): C# and .NET were dropped because the job site glued
the ad's lines together ("PythonC# / .NETDatabase"); the tidy version left out the role's opening summary; an ad with
no line breaks showed as one block. These check the three fixes without the database or an AI call."""
import json
from types import SimpleNamespace

import app.services.job_skill_tidy as tidy
from app.routers.jobs import cached_bullets, format_description_rules
from app.services.description_check import left_out, sentences

KNOWN = {"javascript", "postgresql", "nosql", "github", "python", "java", "sql", "c#", ".net"}


def _named(skill, quote, monkeypatch):
    monkeypatch.setattr(tidy, "_known", {tidy._compact(n) for n in KNOWN})
    return tidy.names_skill({"skill": skill, "type": "hard", "evidence_quote": quote})


def test_glued_lines_still_name_their_skills(monkeypatch):
    quote = "PythonC# / .NETDatabase (SQL / NoSQL)"
    assert _named("C#", quote, monkeypatch)
    assert _named(".NET", quote, monkeypatch)


def test_a_skill_name_is_never_split(monkeypatch):
    assert not _named("Java", "Experience with JavaScript frameworks", monkeypatch)
    assert not _named("SQL", "Strong PostgreSQL administration", monkeypatch)


SUMMARY = "The IT Executive (Software Tester) is responsible for testing the company's software and reporting defects."
AD = "\n".join([
    SUMMARY,
    "Responsibilities:",
    "Design and run manual test cases for every new release of the web application.",
    "Record defects clearly in the tracking tool and follow them up with the developers.",
    "Requirements:",
    "Degree in Computer Science or Information Technology from a recognised university.",
    "Good knowledge of Python, C# and SQL for writing automated test scripts.",
    "We look forward to welcoming a new IT Executive (Software Tester) to our friendly team.",
])
TITLE = "IT Executive (Software Tester)"
FULL = ["## About the role", SUMMARY, "## Responsibilities",
        "Design and run manual test cases for every new release of the web application.",
        "Record defects clearly in the tracking tool and follow them up with the developers.",
        "## Requirements",
        "Degree in Computer Science or Information Technology from a recognised university.",
        "Good knowledge of Python, C# and SQL for writing automated test scripts."]


def test_leaving_out_the_role_summary_is_refused():
    missing, refuse = left_out([b for b in FULL if b != SUMMARY and b != "## About the role"], AD, TITLE)
    assert SUMMARY in missing and refuse


def test_leaving_out_a_closing_line_is_allowed():
    missing, refuse = left_out(FULL, AD, TITLE)                       # the welcome line is left out, nothing else
    assert len(missing) == 1 and missing[0].startswith("We look forward") and not refuse


def test_leaving_out_half_the_ad_is_refused():
    assert left_out(FULL[:4], AD, TITLE)[1]


def test_joined_sentences_are_split():
    assert sentences("Maintain the network.This role reports to the manager.") == [
        "Maintain the network.", "This role reports to the manager."]


def test_an_ad_with_no_line_breaks_is_laid_out_per_sentence():
    wall = ("We are hiring a support engineer.Responsibilities include fixing faults.You will keep the servers "
            "running.Requirements: a degree in IT.")
    parts = format_description_rules(wall)
    assert len(parts) >= 4 and all(len(p) < 120 for p in parts)


def test_scraped_line_breaks_are_decoded():
    parts = format_description_rules("Install the servers.&#xa;Fix faults &amp; write reports.")
    assert parts[-1] == "Fix faults & write reports." and not any("&#xa;" in p for p in parts)


def test_a_saved_version_missing_the_summary_is_redone():
    def job(bullets):
        return SimpleNamespace(formatted_description=json.dumps(bullets), description=AD, job_title=TITLE)
    assert cached_bullets(job(FULL)) == FULL
    assert cached_bullets(job([b for b in FULL if b != SUMMARY])) is None
