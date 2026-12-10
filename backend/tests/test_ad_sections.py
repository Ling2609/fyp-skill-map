"""Rule 2d (10 Dec): the model's sentence labels move a skill's level (app/services/ad_sections.py,
job_skill_tidy.section_levels). No model is called: the answers are given."""
from app.services.ad_sections import label_sentences, parse_labels
from app.services.job_skill_store import tidy_skills
from app.services.job_skill_tidy import section_levels

AD = """About the Job
As a Business Analyst, the candidate acts as a bridge between business stakeholders and technical teams.
Define process flows, data mappings and use cases.
We are looking for people with
Strong analytical, problem-solving, and communication skills.
Hands-on experience with Python, Go, or Bash.
Experience in the insurance industry is a strong advantage.
"""


def _item(skill, quote, level):
    return {"skill": skill, "evidence_quote": quote, "level": level, "type": "hard", "alternative_group": ""}


def _labelled():
    answer = {"labels": {"1": "O", "2": "S", "3": "D", "4": "O", "5": "R", "6": "R", "7": "P"}}
    return label_sentences(AD, ask=lambda prompt: answer, use_cache=False)


def test_parse_labels_needs_most_sentences():
    assert parse_labels({"labels": {"1": "D", "2": "R"}}, 2) == ["duty", "requirement"]
    assert parse_labels({"labels": {"1": "D"}}, 5) is None           # 1 of 5 labelled: broken answer
    assert parse_labels({"labels": "DR"}, 2) is None                  # not the numbered form
    assert parse_labels({"labels": {"1": "D", "2": "X"}}, 2) is None  # unknown letter = unlabelled


def test_failed_call_keeps_heading_rules():
    def boom(prompt):
        raise RuntimeError("no network")
    assert label_sentences(AD, ask=boom, use_cache=False) is None


def test_duty_and_summary_lowered_requirement_raised_nice_to_have():
    items = [_item("Data mapping", "data mappings", "required"),
             _item("Stakeholder communication", "bridge between business stakeholders and technical teams", "required"),
             _item("Python", "Python", "unspecified"),
             _item("Insurance domain", "Experience in the insurance industry", "required")]
    assert section_levels(items, _labelled()) == 4
    assert [i["level"] for i in items] == ["unspecified", "unspecified", "required", "preferred"]


def test_not_lowered_when_a_requirement_names_the_skill():
    # quoted from the duties, but the requirements ask for communication too
    items = [_item("Communication", "Define process flows", "required")]
    items[0]["skill"] = "Communication"
    assert section_levels(items, _labelled()) == 0


def test_loose_match_never_used_when_a_sentence_holds_the_quote():
    labelled = [("Collaborate with teams supporting Cisco Nexus and ACI environments.", "duty"),
                ("Experience supporting SAN infrastructure in production environments.", "requirement")]
    items = [_item("Cisco ACI", "ACI environments", "unspecified")]
    assert section_levels(items, labelled) == 0


def test_without_labels_nothing_changes():
    items = [_item("Data mapping", "data mappings", "required")]
    kept, _, changes = tidy_skills(items, AD)
    assert changes["section"] == 0


SKILLS_AD = """Key Responsibilities:
• Design and maintain reporting solutions.

Technical requirements

Backend
• Designing and building REST APIs, scheduled jobs and background tasks.

Experience
• Monitor and maintain IT systems and servers.
"""


def test_never_lowered_under_a_requirements_heading():
    # 10 Dec server dry run (TSH, Accenture): a bare list item under "Technical requirements" -> "Backend" was
    # labelled a duty and lowered. A topic sub-heading passes the question to the heading above it; a section
    # heading of its own ("Experience", which Asiakom fills with duties) does not.
    labelled = [("Design and maintain reporting solutions.", "duty"),
                ("Designing and building REST APIs, scheduled jobs and background tasks.", "duty"),
                ("Monitor and maintain IT systems and servers.", "duty")]
    items = [_item("Reporting", "reporting solutions", "required"),
             _item("REST APIs", "REST APIs", "required"),
             _item("Server maintenance", "maintain IT systems and servers", "required")]
    assert section_levels(items, labelled, SKILLS_AD) == 2
    assert [i["level"] for i in items] == ["unspecified", "required", "unspecified"]
    preferred = [_item("REST APIs", "REST APIs", "required")]
    assert section_levels(preferred, [(labelled[1][0], "preferred")], SKILLS_AD) == 0
