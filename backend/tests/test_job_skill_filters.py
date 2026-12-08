"""Words the AI reads from a job ad that are not skills, dropped before the job is saved (rules 1b and 1c in
app/services/job_skill_tidy.py): a device on its own ("Laptop", "Printer"; exploratory testing round 3, 7 Dec) and a
quality of a system on its own ("Latency", "Cost"; found in the live smoke test, 8 Dec)."""
from app.services.job_skill_store import check_job_skills
from app.services.job_skill_tidy import is_device, is_quality


def test_a_device_is_not_a_skill():
    assert is_device("Laptops") and is_device("printer") and is_device("Mobile phones")
    assert not is_device("Printer support") and not is_device("Desktop Support") and not is_device("Routers")
    ad = "Help staff with laptops, Windows, printers and networking. Some Linux is useful."
    mentions = [{"skill": s, "evidence_quote": "Help staff with laptops, Windows, printers and networking",
                 "type": "hard", "level": "required"} for s in ("Laptop", "Windows", "Printer", "Networking")]
    checked = check_job_skills(mentions, ad)
    assert sorted(k["skill"] for k in checked.kept) == ["Networking", "Windows"]
    assert {r["skill"] for r in checked.rejected} >= {"Laptop", "Printer"}
    assert checked.tidy["device"] == 2


def test_a_quality_of_a_system_is_not_a_skill():
    """8 Dec (live smoke test): "reliability, observability, error handling, security, latency, cost" gave "Latency"
    and "Cost" as skills to learn. The bare quality goes; skills about it and areas people learn stay."""
    assert is_quality("Latency") and is_quality("cost") and is_quality("Scalability") and is_quality(" Maintainability ")
    for name in ("Performance tuning", "High availability", "Security", "Observability", "Compliance", "Error Handling",
                 "Quality assurance", "Scalable systems design"):
        assert not is_quality(name), name
    quote = "reliability, observability, error handling, security, latency, cost"
    ad = f"An understanding of the challenges of production, including {quote}."
    mentions = [{"skill": s, "evidence_quote": quote, "type": "hard", "level": "required"}
                for s in ("Reliability", "Observability", "Error Handling", "Security", "Latency", "Cost")]
    checked = check_job_skills(mentions, ad)
    assert sorted(k["skill"] for k in checked.kept) == ["Error Handling", "Observability", "Security"]
    assert {r["skill"] for r in checked.rejected} >= {"Reliability", "Latency", "Cost"}
    assert checked.tidy["quality"] == 3
