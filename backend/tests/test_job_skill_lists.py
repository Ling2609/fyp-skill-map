"""How a job ad's lists and level words become requirements (8 Dec, Mintel "Software Engineer (Agentic AI)" on the
live site showed 40 required skills). Rule 3 in app/services/job_skill_tidy.py: a "such as" list ending in "and"
names the stack, so all of it is wanted (server dry run, RAPSYS / Coca-Cola); "such as A or B" and "e.g. A, B and C"
are one choice; "A or B, together with ..." is one choice. Rule 2c: "is
particularly valuable" in the quote, or "or a willingness to" in the sentence, makes a skill nice to have."""
from app.services.job_skill_tidy import choice_groups, optional_levels


def _items(names, quote, level="required"):
    return [{"skill": n, "evidence_quote": quote, "type": "hard", "level": level} for n in names]


def _groups(items):
    out = {}
    for it in items:
        out.setdefault(it.get("alternative_group") or it["skill"], []).append(it["skill"])
    return sorted(sorted(v) for v in out.values())


def test_a_such_as_list_ending_in_and_is_the_stack_so_all_are_wanted():
    quote = "technologies such as React, Node.js, and PostgreSQL"
    items = _items(["React", "Node.js", "PostgreSQL"], quote)
    choice_groups(items, f"Requirements\nHands-on experience using {quote}.")
    assert _groups(items) == [["Node.js"], ["PostgreSQL"], ["React"]]
    quote = "software using technologies such as Java, AWS, Docker, and related tools"     # Experian
    items = _items(["Java", "AWS", "Docker"], quote)
    choice_groups(items, f"Requirements\nDesign, develop, test, and deploy {quote}.")
    assert _groups(items) == [["AWS"], ["Docker"], ["Java"]]
    quote = ("reliability practices such as SLIs, SLOs, error budgets, safe deployments, rollback strategies, "
             "capacity planning, and postmortem follow ups")                              # Grab: "and" 3 items on
    items = _items(["SLIs", "SLOs", "Error budgets", "Safe deployments"], quote)
    choice_groups(items, f"Requirements\nYou understand {quote}.")
    assert _groups(items) == [["Error budgets"], ["SLIs"], ["SLOs"], ["Safe deployments"]]
    quote = "frameworks such as React, Angular, VueJS, etc. and databases such as PostgreSQL"  # Manatal: "etc" ends it
    items = _items(["React", "Angular", "VueJS"], quote)
    choice_groups(items, f"Requirements\nExperience with {quote}.")
    assert _groups(items) == [["Angular", "React", "VueJS"]]


def test_a_such_as_list_with_or_and_an_eg_list_with_and_are_one_choice():
    quote = "ETL tools such as Airflow, SSIS, or AWS Step Functions"
    items = _items(["Airflow", "SSIS", "AWS Step Functions"], quote)
    choice_groups(items, f"Requirements\nExposure to {quote}.")
    assert _groups(items) == [["AWS Step Functions", "Airflow", "SSIS"]]
    quote = "a programming language (e.g., Python, Java and C++)"
    items = _items(["Python", "Java", "C++"], quote)
    choice_groups(items, f"Requirements\nGood knowledge of {quote}.")
    assert _groups(items) == [["C++", "Java", "Python"]]


def test_a_list_joined_by_and_without_such_as_stays_all_wanted():
    quote = "together with SQL, APIs, authentication, and system integrations"
    items = _items(["SQL", "APIs", "Authentication", "System integration"], quote)
    choice_groups(items, f"Requirements\nGood backend skills, {quote}.")
    assert _groups(items) == [["APIs"], ["Authentication"], ["SQL"], ["System integration"]]


def test_or_before_the_last_item_closes_the_list():
    ad = "Requirements\nBackend development using Python and technologies such as FastAPI or Django, together with SQL, APIs."
    items = _items(["Python"], "backend development using Python") + \
        _items(["FastAPI", "Django"], "technologies such as FastAPI or Django") + _items(["SQL"], "together with SQL")
    choice_groups(items, ad)
    assert _groups(items) == [["Django", "FastAPI"], ["Python"], ["SQL"]]


def test_a_name_is_placed_where_all_its_words_stand():
    quote = ("Experience with LLM evaluation, or a strong understanding of evaluation approaches, including concepts such "
             "as evaluation datasets, quality metrics, deterministic evaluation, human evaluation")
    items = _items(["Evaluation datasets", "Quality metrics", "Deterministic evaluation", "Human evaluation"], quote)
    choice_groups(items, f"Requirements\n{quote}.")
    assert len(_groups(items)) == 1


def test_welcome_not_needed_becomes_preferred():
    ad = ("Requirements\nExposure to DevOps. Hands-on AWS experience is particularly valuable.\n"
          "Experience with, or a willingness to work across, frontend technologies such as React and TypeScript.\n"
          "Python is required; Docker is a plus.")
    items = (_items(["AWS"], "Hands-on AWS experience is particularly valuable")
             + _items(["React", "TypeScript"], "frontend technologies such as React and TypeScript")
             + _items(["DevOps"], "Exposure to DevOps") + _items(["Python"], "Python is required"))
    assert optional_levels(items, ad) == 3
    level = {it["skill"]: it["level"] for it in items}
    assert level == {"AWS": "preferred", "React": "preferred", "TypeScript": "preferred", "DevOps": "required",
                     "Python": "required"}       # a cue for another skill in the same sentence never moves Python


def test_a_plus_for_another_item_does_not_move_this_skill():
    """The 8 Dec dry run on 844 jobs: the cue belonged to the item in brackets, not to the skill."""
    cases = [("JavaScript", "Experience with Javascript (Typescript is a plus)"),
             ("SQL", "Databases: Basic knowledge of SQL (Oracle exposure is an advantage)"),
             ("English", "Ability to communicate in English, Mandarin is a plus, given the need"),
             ("JUnit", "Testing: JUnit, Mockito (plus integration testing is a bonus)")]
    for skill, quote in cases:
        items = _items([skill], quote)
        assert optional_levels(items, f"Requirements\n{quote}.") == 0, skill
    items = _items(["TypeScript"], "Experience with Javascript (Typescript is a plus)")
    assert optional_levels(items, "Requirements\nExperience with Javascript (Typescript is a plus).") == 1


def test_required_under_a_nice_to_have_list_becomes_preferred():
    """8 Dec spot check (Astreya): "Nice to have" (sentence case, no colon) was not seen as a heading, so ServiceNow
    and CompTIA under it stayed required. The list above it ("Required") must not move."""
    ad = ("Required\n• 3+ years of IT support experience.\n• Basic Linux.\n"
          "Nice to have\n• Experience with ITSM tools (e.g., ServiceNow).\n• Certifications such as CompTIA A+.")
    items = (_items(["Linux"], "Basic Linux") + _items(["ServiceNow"], "Experience with ITSM tools (e.g., ServiceNow)")
             + _items(["CompTIA A+"], "Certifications such as CompTIA A+"))
    assert optional_levels(items, ad) == 2
    assert {it["skill"]: it["level"] for it in items} == {"Linux": "required", "ServiceNow": "preferred",
                                                          "CompTIA A+": "preferred"}


def test_a_short_line_before_a_list_is_a_heading_but_a_sentence_is_not():
    from app.services.evidence import _segments
    segs = _segments("Nice to have\n- Docker\nYou will work with the team.\n- Kafka")
    assert segs[0] == ("Nice to have", "Docker")
    assert ("", "You will work with the team.") in segs     # ends in a full stop: content, not a heading


def test_a_group_saved_by_an_older_rule_is_read_again_but_the_llms_own_group_is_kept():
    quote = "Malaysian requirements such as MFRS, SST and LHDN e-Invoicing"            # YGL, server 8 Dec
    items = _items(["MFRS", "SST"], quote)
    for it in items:
        it["alternative_group"] = "one of: MFRS / SST"
    items += [dict(it, alternative_group="Microcontroller") for it in
              _items(["ESP32", "STM32"], "microcontrollers such as ESP32, STM32, and RP2040")]
    assert choice_groups(items, f"What you'll do\nHelp keep the product current with {quote}.") == 2
    assert _groups(items) == [["ESP32", "STM32"], ["MFRS"], ["SST"]]


# ── 9 Dec spot checks of 19 live ads: where the ad's layout hid its sections ─────────────────────────────────
def test_an_ad_stored_as_one_line_gets_its_headings_back():
    from app.services.job_skill_tidy import cue_levels, duty_levels
    ad = ("The Role. As an Engineer, you will be responsible for integrating, validating, and debugging software. "
          "Your contributions will play a key role in delivering reliable and innovative solutions across our domains. "
          "Key Responsibilities - Perform verification and validation on software. - Create validation plans. "
          "Qualifications: Minimum Qualifications - Proficiency in languages such as C, C++, or Python. "
          "Preferred Qualifications - Knowledge of OS internals and device drivers. - Strong analytical skills.")
    duty = _items(["Debugging"], "integrating, validating, and debugging software")
    task = _items(["Verification"], "Perform verification and validation on software")
    extra = _items(["Device drivers"], "Knowledge of OS internals and device drivers")
    duty_levels(duty + task, ad)
    cue_levels(extra, ad)
    assert [duty[0]["level"], task[0]["level"], extra[0]["level"]] == ["unspecified", "unspecified", "preferred"]


def test_a_heading_written_as_a_bullet_still_heads_its_list():
    from app.services.job_skill_tidy import cue_levels
    ad = ("Key Responsibilities\n• Support system implementation and UAT.\n• Requirements\n"
          "• Familiarity with EPM platforms such as Anaplan, TM1, Jedox and Hyperion.")
    items = _items(["Anaplan"], "Familiarity with EPM platforms such as Anaplan", level="unspecified")
    cue_levels(items, ad)
    assert items[0]["level"] == "required"


def test_a_heading_stuck_to_the_last_duty_still_heads_its_list():
    from app.services.job_skill_tidy import cue_levels
    ad = ("Job Responsibilities:\n• Write unit and integration tests.\n"                    # Cognizant, v9 9 Dec
          "• Participate actively in sprint ceremonies, retrospectives, and team discussions.Job Requirements:\n"
          "• Experience integrating Large Language Model (LLM) APIs into enterprise-grade applications.")
    items = _items(["LLM APIs"], "integrating Large Language Model (LLM) APIs into enterprise-grade applications",
                   level="unspecified")
    cue_levels(items, ad)
    assert items[0]["level"] == "required"


def test_a_long_heading_with_a_note_in_brackets_is_still_a_heading():
    from app.services.job_skill_tidy import cue_levels
    ad = ("Essential Skills\n• T-SQL database programming\n"                                # Commerz, v9 9 Dec
          "Additional preferred Skills (technical, methodology and business):\n"
          "• Experience in software methodology, processes and quality assurance")
    items = _items(["Quality assurance"], "quality assurance", level="unspecified")
    cue_levels(items, ad)
    assert items[0]["level"] == "preferred"


def test_duties_under_an_experience_heading_are_not_raised_to_required():
    from app.services.job_skill_tidy import cue_levels
    ad = "Experience\n• Monitor and maintain IT systems and servers.\n• Conduct preventive maintenance."
    items = _items(["Server administration"], "Monitor and maintain IT systems and servers", level="unspecified")
    cue_levels(items, ad)
    assert items[0]["level"] == "unspecified"


def test_options_quoted_one_by_one_are_read_in_their_sentence():
    ad = ("Nice to have\n• Experience with Agentic AI frameworks such as OpenAI Agents SDK, LangGraph, AutoGen, "
          "CrewAI, or similar technologies.\n• Good SQL and relational database skills (e.g. Oracle, SQL Server, DB2).")
    items = [_items([n], n, level="preferred")[0] for n in ["OpenAI Agents SDK", "LangGraph", "AutoGen", "CrewAI"]]
    items += _items(["Oracle", "SQL Server", "DB2"], "Oracle, SQL Server, DB2")
    choice_groups(items, ad)
    assert _groups(items) == [["AutoGen", "CrewAI", "LangGraph", "OpenAI Agents SDK"], ["DB2", "Oracle", "SQL Server"]]


def test_the_companys_own_products_in_about_us_are_not_skills():
    from app.services.job_skill_tidy import drop_company_text
    ad = ("About us\nYGL builds and implements NERVO ERP, along with MES and smart WMS solutions.\n\n"
          "What you'll do\n• Write functional specifications for NERVO ERP setups.")
    items = _items(["MES", "NERVO ERP"], "builds and implements NERVO ERP, along with MES and smart WMS solutions")
    kept, dropped = drop_company_text(items, ad)
    assert [k["skill"] for k in kept] == ["NERVO ERP"] and [d["skill"] for d in dropped] == ["MES"]
