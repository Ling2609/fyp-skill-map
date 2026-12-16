"""
Unit tests for the learning plan PDF's timeline chart. The chart is drawn from the plan's own Time column, so the rule
under test is "real numbers only": a time that cannot be read as a number means no chart, never a guessed one.

  Objective 4, AI assistant:   parse_hours, hours_per_week_in, the timeline appearing (or not) in the plan PDF
"""
from app.services import plan_pdf as P

HEAD = "## Your plan{extra}\n| Step | What to do | Time | Done when |\n|---|---|---|---|\n"


def has_timeline(markdown: str) -> bool:
    return any(isinstance(flow, P.TimelineChart) for flow in P.plan_flowables(markdown, 480))


def test_times_are_read_only_when_they_are_clear():
    assert P.parse_hours("2 h") == 2
    assert P.parse_hours("15 min") == 0.25
    assert P.parse_hours("2-3 h") == 2.5                       # a range: its middle
    assert P.parse_hours("<b>30 minutes</b>") == 0.5           # markup from the table is ignored
    assert P.parse_hours("about 1 hour") == 1
    assert P.parse_hours("3 days") is None                     # no guess about hours in a day
    assert P.parse_hours("a few days") is None
    assert P.parse_hours("") is None


def test_a_week_needs_the_hours_a_week():
    assert P.parse_hours("2 weeks", 5) == 10
    assert P.parse_hours("1 week") is None
    assert P.hours_per_week_in("Plan (5 hours a week, about 3 weeks)") == 5
    assert P.hours_per_week_in("3 h per week") == 3
    assert P.hours_per_week_in("no hours here") is None


def test_the_chart_appears_for_clear_times_in_weeks_or_hours():
    rows = "| 1 | A | 2 h | x |\n| 2 | B | 30 min | y |\n| Add it to SkillMap | C | 10 min | z |\n"
    assert has_timeline(HEAD.format(extra=" (5 hours a week)") + rows)
    assert has_timeline(HEAD.format(extra="") + rows)           # no hours a week: bars in hours


def test_no_chart_when_a_time_cannot_be_read_or_there_is_one_step():
    unreadable = "| 1 | A | 2 h | x |\n| 2 | B | a few days | y |\n| 3 | C | 1 h | z |\n"
    assert not has_timeline(HEAD.format(extra="") + unreadable)
    assert not has_timeline(HEAD.format(extra="") + "| 1 | A | 2 h | x |\n")


def test_the_week_columns_cover_the_whole_plan():
    chart = P.TimelineChart([("1", 4.0, False), ("2", 4.0, False), ("SkillMap", 0.5, True)], 400, per_week=5)
    assert chart.weeks == 2 and chart.total == 8.5
    assert P.TimelineChart([("1", 5.0, False), ("2", 5.0, False)], 400, per_week=5).weeks == 2   # exactly full, no extra week


def test_every_reading_style_is_at_least_12pt():
    for name in ("body", "info", "cell", "head", "step", "last", "res", "stepmeta", "caption", "thead", "meta", "h", "title"):
        assert P.S[name].fontSize >= 12, name


def test_a_week_with_its_hours_in_brackets_is_read():
    """The assistant writes "1 week (5 h)"; that step is 5 hours, and the plan is 5 hours a week, so a plan opened
    from My Plans (which never stored the hours a week) still gets a timeline in weeks."""
    from app.services.plan_pdf import hours_per_week_in, parse_hours
    assert parse_hours("1 week (5 h)") == 5.0
    assert parse_hours("3 weeks (15 h)") == 15.0
    assert parse_hours("1 week") is None                 # still never guessed without the hours a week
    assert hours_per_week_in("| 1 | Read | 2 weeks (10 h) | done |") == 5.0
    assert hours_per_week_in("at 6 hours a week") == 6.0


def test_the_assistants_narrow_spaces_and_days_are_read():
    """Her real plan: "1\u202fweek (5\u202fh)" and "2\u202fdays (2\u202fh)" (narrow no-break spaces)."""
    from app.services.plan_pdf import hours_per_week_in, parse_hours
    assert parse_hours("1\u202fweek (5\u202fh)") == 5.0
    assert parse_hours("2\u202fdays (2\u202fh)") == 2.0
    assert hours_per_week_in("1\u202fweek (5\u202fh)") == 5.0


def test_a_note_under_the_step_table_is_not_a_table_row():
    md = "| Step | What |\n|---|---|\n| 1 | Learn it |\n*The ad does not ask for GraphQL.*"
    assert P.end_table_at_prose(md) == "| Step | What |\n|---|---|\n| 1 | Learn it |\n\n*The ad does not ask for GraphQL.*"
    rows = [t for t in P.MD.parse(P.end_table_at_prose(md)) if t.type == "tr_open"]
    assert len(rows) == 2                    # header + one step; the note is a paragraph


def test_a_resource_with_its_address_at_the_end_keeps_it_in_the_address_column():
    # the assistant's "<https://…>" autolink reaches the table as [address](address)
    item = "**FastAPI Tutorial** – step-by-step guide, about two hours. [https://fastapi.tiangolo.com/tutorial/](https://fastapi.tiangolo.com/tutorial/)"
    name, url, note = P._split_resource(item)
    assert (name, url, note) == ("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/", "step-by-step guide, about two hours")
    name, url, note = P._split_resource("**k6 search** – https://www.youtube.com/results?search_query=k6 – pick a short tutorial")
    assert (name, url, note) == ("k6 search", "https://www.youtube.com/results?search_query=k6", "pick a short tutorial")
