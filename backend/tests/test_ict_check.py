"""5 Dec: the AI title check for titles the title rule rejects (app/services/ict_check.py), without calling the AI."""
from app.services.ict_check import BATCH, ask_about, is_ict, load_decisions, save_decisions

JOBS = [{"job_title": "Software Engineer", "job_description": "Build APIs."},           # the rule says yes
        {"job_title": "Senior DevSecOps Engineer", "job_description": "Secure CI/CD pipelines."},
        {"job_title": "Safety Officer", "job_description": "Site safety inspections."},
        {"job_title": "Senior DevSecOps Engineer", "job_description": "The same title again."}]


def test_only_titles_the_rule_rejects_are_asked_once_each():
    asked = []

    def ask(system, prompt):
        asked.append(prompt)
        return ["yes", "no"]
    decisions = {}
    assert ask_about(JOBS, decisions, ask) == ["Senior DevSecOps Engineer"]
    assert len(asked) == 1 and "Software Engineer" not in asked[0] and asked[0].count("DevSecOps") == 1
    assert decisions == {"Senior DevSecOps Engineer": True, "Safety Officer": False}
    assert is_ict("Senior DevSecOps Engineer", decisions) and not is_ict("Safety Officer", decisions)
    assert ask_about(JOBS, decisions, ask) == [] and len(asked) == 1     # answered before: no new call


def test_no_answer_or_a_wrong_count_changes_nothing():
    decisions = {}
    assert ask_about(JOBS, decisions, lambda s, p: []) == []                       # AI down: dropped, as before
    assert ask_about(JOBS, decisions, lambda s, p: ["yes"]) == []                  # one answer for two adverts
    assert ask_about(JOBS, decisions, lambda s, p: ["maybe", "no"]) == []
    assert decisions == {} and not is_ict("Senior DevSecOps Engineer", decisions)


def test_titles_are_sent_in_batches():
    jobs = [{"job_title": f"Operations Lead {i}", "job_description": "x"} for i in range(BATCH + 5)]
    sizes = []

    def ask(system, prompt):
        n = prompt.count("Title: ")
        sizes.append(n)
        return ["no"] * n
    ask_about(jobs, {}, ask)
    assert sizes == [BATCH, 5]


def test_answers_are_kept_between_runs(tmp_path):
    path = tmp_path / "decisions.json"
    save_decisions({"Server Administrator": True, "Sales Officer": False}, path)
    assert load_decisions(path) == {"Server Administrator": True, "Sales Officer": False}
    assert load_decisions(tmp_path / "missing.json") == {}
