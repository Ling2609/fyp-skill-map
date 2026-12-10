"""
Four checks on a job's skills after the quote check (5 Oct; her request "make sure things go well and accurately").
Found in the first bulk run (Harumio, Motorola, Sitecore, Tenpower) and measured on the dry-run CSV + the live ads.
All four work from the quote, level and ad text alone, so they also run over jobs already saved
(scripts/pipeline/tidy_saved_job_skills.py) without calling Groq. Running them twice changes nothing.

1. names_skill    A hard skill whose quote does not name it is rejected: Harumio "Shopify API" and "Redis" quoted
                  the tag line "Next.js TypeScript React ...". The quote check (evidence.check_quote) only proves the
                  quote is in the ad, not that it is about the skill; cited text often does not support what it is
                  cited for (Liu, Zhang & Liang 2023: 74.5% of citations support their sentence). Naming it = one
                  of its words in any form ("tests" = testing), its initials ("AD" = Active Directory), or the name
                  without spaces ("App-Dynamics"). Kept lenient on purpose: it targets skills the quote never
                  mentions, not loose wording (on 52 real ads: 4 rejected, e.g. "Debugging" from "investigate
                  bugs"). Soft skills are not checked: reworded by nature and not scored.
2. duty_level     "required" from a duty becomes "unspecified": Motorola "Collaborate with front-end team" ->
                  front-end development, required. A duty is what the job does; a qualification is what the
                  person must bring (UCSB HR, "Job Description Basics"). Duty = the sentence sits under a duties
                  heading ("Responsibilities", "What you'll do"), or has no heading and starts with a task verb
                  ("Develop", "Collaborate"). Never changed when the sentence itself has requirement words
                  ("must", "required", "qualification"...) or sits under a requirements heading.
3. choice_groups  Skills listed as examples or options in one quote become one either-or group: Tenpower "one or
                  more programming languages (e.g., Python, Java, C++, C#)" came back as 4 requirements. "e.g."
                  gives examples, not a complete list (Merriam-Webster; UNC Writing Center), so the ad asks for
                  the category and any one member meets it. Only a list of named skills next to each other, joined
                  by "or", or after "e.g." / "such as" / "one or more" / "at least one" / "any of" / "either";
                  a list joined by "and" stays separate (all wanted), and a list with items we don't have is left
                  alone rather than half-grouped. The LLM's own groups are left alone.
4. merge_descriptor_names
                  The same skill named twice, once with describing words: "CI/CD" + "CI/CD pipelines",
                  "Video conferencing" + "Video conferencing equipment". Merged only when the extra words just
                  describe (DESCRIPTORS: tools, technologies, pipelines, development...), never when they name
                  something else ("React" / "React Native", "SQL" / "SQL Server", "Automation" / "Network
                  automation" stay apart): the A8 rule, merge only what is clearly the same. The stronger level
                  wins (required > unspecified > preferred > trained), with its own name and quote; on a tie the
                  shorter name. Siblings with no shared base ("Power BI Desktop" / "Power BI Service") stay apart.
"""
import re

from app.services.evidence import _PREFERRED, _TRAINED, LEVEL_RANK, locate, normalise_text
from app.services.skill_names import FILLER, GENERIC, _singular

STOP = {"and", "or", "of", "the", "in", "for", "with", "to", "a", "an", "on", "&"}
# Words that only describe a skill, never name a different one (rule 4). FILLER (skill_names) + these.
DESCRIPTORS = set(FILLER) | {
    "technology", "pipeline", "equipment", "interface", "solution",
    "application", "concept", "basic", "fundamental", "desktop", "implementation", "operation",
    "environment", "stack", "tooling", "suite", "software", "method", "methodology", "practice", "technique",
    "process", "expertise", "ability", "capability", "competency",
}

# Not "Job Description" or "About the role": ads often put duties AND requirements under one such heading
_DUTY_HEADING = re.compile(r"responsibilit|duties|\bduty\b|what you( ?'? ?ll| will) (do|be doing|work on)"
                           r"|your role|role overview|key tasks|day[ -]to[ -]day"
                           r"|job scope|scope of work|accountabilit|key result|your mission"
                           r"|purpose")                     # 9 Dec: LRQA "Role Purpose", Maybank "Job Purposes"
_REQ_HEADING = re.compile(r"requirement|qualification|looking for|who you are|about you|you have|you bring|must have"
                          r"|skills|experience|competenc|criteria|profile|nice to have|preferred|bonus|desirable"
                          r"|what we need|what you need|ideal candidate|eligib")
# Narrower than _REQ_HEADING, for raising a level: no bare "experience" / "profile", which some ads use for the duties
# (Asiakom's "Experience" heading lists "Execute regular data backup activities ...").
_ASKED_HEADING = re.compile(r"requirement|qualification|competenc|skills|must have|looking for|who you are|about you"
                            r"|you have|you bring|what we need|what you need|criteria|eligib|ideal candidate")
_REQ_WORDS = re.compile(r"\b(must|required|requirements?|essential|mandatory|minimum|at least|qualifications?"
                        r"|proficien\w*|experience (in|with)|knowledge (of|in)|familiar\w*|strong|good|solid"
                        r"|understanding of|years?)\b")
_TASK_VERBS = {
    "assist", "design", "develop", "build", "collaborate", "perform", "support", "ensure", "report", "maintain",
    "participate", "create", "implement", "monitor", "work", "partner", "troubleshoot", "manage", "configure",
    "install", "lead", "coordinate", "provide", "conduct", "deploy", "write", "review", "analyse", "analyze",
    "investigate", "continuously", "research", "evaluate", "test", "document", "prepare", "handle", "operate",
    "plan", "drive", "deliver", "own", "contribute", "liaise", "respond", "resolve", "set", "run", "improve",
    "optimise", "optimize", "upgrade", "integrate", "communicate", "help", "be", "act", "attend", "track",
}
_EXPLICIT_CHOICE = re.compile(r"\b(e\.?g\.?|eg|such as|for example|one or more|at least one|any of|one of|either)$")
# Says "any one will do" even with words between it and the list: "one or more languages, including Go, Python"
_COUNT_CHOICE = re.compile(r"\b(one or more|at least one|any one of|any of|one of|either)\b")
# Any word that makes a list a choice (rule 3, groups saved earlier)
_CHOICE_WORDS = re.compile(r"\b(or|and/or|e\.?g\.?|eg|for example|one of|any of|either|at least one)\b")


# ── word helpers ──────────────────────────────────────────────────────────────────────────────────
def _words(text: str) -> list[str]:
    """Normalised words; "TCL/Python/Perl" stays one word (split again where needed)."""
    return [w.strip(".") for w in normalise_text(text).split() if w.strip(".")] if text else []


def _tokens(name: str) -> list[str]:
    """Words of a skill name, split on / and -, singular: "CI/CD pipelines" -> ci, cd, pipeline."""
    out = []
    for w in _words(name):
        out += [_singular(p) for p in re.split(r"[/-]", w) if p]
    return out


_ENDINGS = ("s", "es", "ing", "ed", "er", "ers", "ion", "ions", "ment", "ments", "js")


def _stem(w: str) -> str:
    """Crude stem for comparing two words: "tests" / "testing" -> "test", "debugging" -> "debug"."""
    for end in sorted(_ENDINGS, key=len, reverse=True):
        if w.endswith(end) and len(w) - len(end) >= 3:
            w = w[:-len(end)]
            break
    if len(w) >= 4 and w[-1] == w[-2] and w[-1] not in "aeiou":
        w = w[:-1]
    return w


def _swapped(a: str, b: str) -> bool:
    """One pair of neighbouring letters swapped: the ad's typo "MYQSL" still names MySQL."""
    if len(a) != len(b) or len(a) < 5 or a == b:
        return False
    diff = [i for i in range(len(a)) if a[i] != b[i]]
    return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]


def _word_hits(token: str, word: str) -> bool:
    """Does a quote word name this token? Same word, an ending added either way ("test" ~ "testing", "debug" ~
    "debugging", "React" ~ "ReactJS"), or two long words with the same first 5 letters ("analysis" ~ "analyze"). Never "Java" ~ "JavaScript"
    or "Scala" ~ "scalable"."""
    for part in {word, *(p.strip(".") for p in re.split(r"[/-]", word) if p.strip("."))}:
        if part == token or _singular(part) == token or _swapped(part, token):
            return True
        if len(part) >= 4 and len(token) >= 4 and _stem(part) == _stem(token):
            return True
        short, long_ = sorted((part, token), key=len)
        rest = long_[len(short):]
        if len(short) >= 3 and long_.startswith(short) and (rest in _ENDINGS or (rest[:1] == short[-1] and rest[1:] in _ENDINGS)):
            return True
        if len(token) >= 6 and len(part) >= 6 and part[:5] == token[:5]:     # "analysis" ~ "analyze"
            return True
    return False


def _significant(name: str) -> list[str]:
    toks = _tokens(name)
    sig = [t for t in toks if t not in STOP and t not in FILLER and t not in GENERIC]
    return sig or [t for t in toks if t not in STOP] or toks


def _initials(name: str) -> str:
    parts = [p for p in re.split(r"[\s/-]+", normalise_text(name)) if p and p not in STOP]
    return "".join(p[0] for p in parts) if len(parts) >= 2 else ""


def _whole_at(name: str, words: list[str]) -> int | None:
    """First index where every word of the name stands in order ("human evaluation" in "... human evaluation ,"), or
    None. 8 Dec (Mintel): a list of "evaluation datasets, ..., human evaluation" in a sentence that starts "Experience
    with LLM evaluation" was placed at that first "evaluation", so the list looked broken and was not grouped."""
    toks = [t for t in _tokens(name) if t not in STOP]
    if len(toks) < 2:
        return None
    for i in range(len(words) - len(toks) + 1):
        if all(_word_hits(t, words[i + k]) for k, t in enumerate(toks)):
            return i
    return None


def _positions(name: str, words: list[str]) -> list[int]:
    """Indexes of quote words that name the skill (any significant token, or its initials)."""
    sig, ini = _significant(name), _initials(name)
    hits = [i for i, w in enumerate(words) if any(_word_hits(t, w) for t in sig)]
    if not hits and len(ini) >= 2:
        hits = [i for i, w in enumerate(words) if w in (ini, ini + "s")]
    if not hits and len(sig) == 1 and 2 <= len(sig[0]) <= 5 and sig[0].isalpha():   # "OOP" <- object-oriented programming
        abbr = sig[0]
        for i in range(len(words) - len(abbr) + 1):
            if "".join(w[0] for w in words[i:i + len(abbr)]) == abbr:
                hits = list(range(i, i + len(abbr)))
                break
    return hits


# ── rule 1 ────────────────────────────────────────────────────────────────────────────────────────
def _compact(text: str) -> str:
    return re.sub(r"[^a-z0-9+#]", "", (text or "").lower())


# 5 Dec (her review of a live ad: "Required Skills: PythonC# / .NETDatabase (SQL / NoSQL)"): job sites join an ad's
# separate lines without a space, so C# and .NET were read as part of "PythonC#" and ".NETDatabase" and dropped as
# "quote does not name the skill", though the ad requires them. A glued word is also read in its parts, split where the
# letter case changes (lower then upper: "Python|C#"; two capitals then a word: ".NET|Database"). It is never split
# when the whole word is itself a skill name in the database (JavaScript, NoSQL, PostgreSQL, GitHub): that guard comes
# from the stored skills, not from a word list, so "Java" is still never read in "JavaScript".
_GLUE = re.compile(r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")
_known = None


def _known_names() -> set[str]:
    """Every skill name already stored (jobs and modules), compacted; empty when the database can't be read."""
    global _known
    if _known is None:
        try:
            from app.database import SessionLocal
            from app.models.job import JobSkill
            from app.models.module import ModuleSkill
            with SessionLocal() as db:
                names = [n for (n,) in db.query(JobSkill.skill_name).distinct()]
                names += [n for (n,) in db.query(ModuleSkill.skill_name).distinct()]
            _known = {_compact(n) for n in names if n}
        except Exception:
            _known = set()
    return _known


def _unglued(quote: str) -> list[str]:
    """The parts of the quote's glued words ("PythonC#" -> python, c#), as _words() would give them."""
    out = []
    for raw in re.findall(r"[A-Za-z0-9+#.]+", quote or ""):
        parts = [x for x in _GLUE.split(raw) if len(x.strip(".")) >= 2]
        if len(parts) < 2 or _compact(raw) in _known_names():
            continue
        out += [w for x in parts for w in _words(x)]
    return out


def names_skill(item: dict) -> bool:
    """True when the quote names the skill: one of its words (or initials), or the whole name written without
    spaces ("WebAPIs", "App-Dynamics", "In Design"). A general word is enough ("Database management" from "Perform
    database operations"): the rule is there for skills the quote does not mention at all ("Redis" quoting the
    tag line), not to second-guess the wording. Soft skills always pass (see module docstring)."""
    if item.get("type") == "soft":
        return True
    name, quote = item.get("skill", ""), item.get("evidence_quote", "")
    words = _words(quote) + _unglued(quote)
    if _positions(name, words):
        return True
    general = [t for t in _tokens(name) if t not in STOP and t not in FILLER]
    if any(_word_hits(t, w) for t in general for w in words):
        return True
    c = _compact(name)
    if len(c) < 4:
        return False
    parts = [_compact(p) for p in re.split(r"[\s,/;:()]+", quote or "") if _compact(p)]
    joined = {"".join(parts[i:i + n]) for n in range(1, 5) for i in range(len(parts) - n + 1)}
    return c in joined or any(_singular(j) == c for j in joined)     # whole words only: never "Java" in "JavaScript"


def drop_unnamed(items: list[dict]) -> tuple[list[dict], list[dict]]:
    kept, rejected = [], []
    for it in items:
        (kept if names_skill(it) else rejected).append(it)
    return kept, [{**r, "reason": "quote does not name the skill"} for r in rejected]


# ── rule 1b (7 Dec, exploratory testing round 3) ─────────────────────────────────────────────────────
# A device on its own is not a skill: "Help staff with laptops, Windows, printers" gave "Laptop" and "Printer" as
# required skills, so a student "lacked" a printer. Only the bare device name goes; a skill about a device stays
# ("Printer support", "Desktop Support", "Computer hardware"), and so does network equipment ("Routers"), which
# is technical knowledge in an IT job. On the saved live ads this matches 32 rows (Printers 14, Laptops 5 ...).
_DEVICE = re.compile(r"^(?:laptops?|notebooks?|printers?|computers?|desktops?|pcs?|monitors?|scanners?|"
                     r"(?:mobile |smart ?)?phones?|tablets?|keyboards?|mouse|mice|projectors?|headsets?|webcams?)$",
                     re.I)


def is_device(name: str) -> bool:
    return bool(_DEVICE.match(" ".join((name or "").split())))


def drop_devices(items: list[dict]) -> tuple[list[dict], list[dict]]:
    kept, rejected = [], []
    for it in items:
        (rejected if is_device(it.get("skill", "")) else kept).append(it)
    return kept, [{**r, "reason": "a device, not a skill"} for r in rejected]


# ── rule 1c (8 Dec, live smoke test) ────────────────────────────────────────────────────────────────
# A quality of a system on its own is not a skill: "the challenges of ... reliability, observability, error handling,
# security, latency, cost" gave "Latency" and "Cost" as required skills, so a student had to "learn Cost". Only the
# bare word goes; a skill about it stays ("Performance tuning", "Scalable systems design", "High availability"), and
# so do areas people learn and are hired for (Security, Observability, Compliance). On the saved ads this matches
# about 40 of 53,598 rows (Scalability 11, Reliability 6, Maintainability 4 ...).
_QUALITY = re.compile(r"^(?:latency|costs?|reliability|scalability|maintainability|performance|availability|uptime|"
                      r"accuracy|resilience|usability|quality|efficiency|robustness|stability|throughput)$", re.I)


def is_quality(name: str) -> bool:
    return bool(_QUALITY.match(" ".join((name or "").split())))


# "About us", "About Capco", "Who we are", "Why join Mintel": text about the employer. Not "About the role / job /
# position / team / you / requirements", "Who we are looking for" or "Why join this program", which describe the
# work or the candidate.
_COMPANY_HEADING = re.compile(r"^(about (?!(the |this |your |our )?(role|job|position|team|manager|opportunity|candidate"
                              r"|requirements?|program(me)?|internship|vacancy)\b|you)"
                              r"|who we are(?! looking)|our company|company (overview|profile|description)|why join\b(?! this))")


def drop_company_text(items: list[dict], ad_text: str) -> tuple[list[dict], list[dict]]:
    """9 Dec spot check (YGL): MES, WMS and ESG solutions were taken from "About us" ("YGL builds and implements
    NERVO ERP, along with MES, smart WMS and ESG solutions"): the employer's products, not asked of the candidate.
    A skill quoted from such a section is dropped, unless the ad names it again elsewhere (NERVO ERP is in the
    duties, so it stays)."""
    from app.services.evidence import _segments
    if not ad_text:
        return items, []
    segs = _segments(ad_text)
    kept, dropped = [], []
    for it in items:
        where = locate(ad_text, it.get("evidence_quote", ""))
        name = normalise_text(it.get("skill", ""))
        about = where is not None and _COMPANY_HEADING.search(normalise_text(where[0]))
        elsewhere = any(not _COMPANY_HEADING.search(normalise_text(h)) and name and name in normalise_text(s)
                        for h, s in segs)
        (dropped if about and not elsewhere else kept).append(it)
    return kept, [{**d, "reason": "taken from the text about the company, not asked of the candidate"} for d in dropped]


def drop_qualities(items: list[dict]) -> tuple[list[dict], list[dict]]:
    kept, rejected = [], []
    for it in items:
        (rejected if it.get("type") != "soft" and is_quality(it.get("skill", "")) else kept).append(it)
    return kept, [{**r, "reason": "a quality of a system, not a skill"} for r in rejected]


# ── rule 2 ────────────────────────────────────────────────────────────────────────────────────────
_LABEL = re.compile(r"^([^:]{1,40}):\s*(.+)$")          # "Web Development: Assist in developing ..."
_YOU_WILL = re.compile(r"^(?:[^.]{0,80}? )?you ?(?:ll|will)(?: \w+ly)? (\w+)(?: responsible)?")
_CONTINUES = re.compile(r"^(this|these|it)\s+(includes?|involves?|covers?)\b|^including\b", re.I)


def is_duty(ad_text: str, quote: str, _depth: int = 0) -> bool:
    """The quote's sentence is a duty, not a qualification.
    Ads written as one paragraph have no headings, only inline labels ("Web Development: Assist in developing
    robust frontend interfaces"; Motorola, 5 Oct): the label is read like a heading and the verb after it is the
    first word. A sentence that only continues the previous one ("This includes connecting applications to LLMs")
    takes the previous sentence's answer."""
    from app.services.evidence import _segments
    where = locate(ad_text, quote)
    if where is None:
        return False
    heading, sentence = normalise_text(where[0]), where[1].strip()
    m = _LABEL.match(sentence)
    if m and len(m.group(1).split()) <= 5:
        label, sentence = normalise_text(m.group(1)), m.group(2)
        if _REQ_HEADING.search(label):
            return False
        # the label decides, unless the section above is a requirements one ("Job Description" says nothing)
        heading = label if _DUTY_HEADING.search(label) else (heading if _REQ_HEADING.search(heading) else "")
    if _CONTINUES.search(sentence) and _depth == 0:
        segs = [s for _, s in _segments(ad_text)]
        if where[1] in segs and segs.index(where[1]) > 0:
            return is_duty(ad_text, segs[segs.index(where[1]) - 1], _depth + 1)
    sentence = normalise_text(sentence)
    if _REQ_WORDS.search(sentence) or _REQ_HEADING.search(heading):
        return False
    # 9 Dec spot check: "As a ... Engineer, you will be responsible for integrating, validating, and debugging"
    # (Intel), "You will support ... working across WAN, LAN, VPN" (LRQA) are duties told to "you", wherever they
    # stand. Only "you will" + a task verb or "be responsible": "you will have / need" is a requirement.
    m = _YOU_WILL.search(sentence)
    if m and (m.group(1) in _TASK_VERBS - {"be"} or m.group(0).endswith("be responsible")):
        return True
    if heading and _DUTY_HEADING.search(heading):
        return True
    # 9 Dec spot check (Stampede): duties under topic headings ("Teamwork": "Collaborate with team members ...",
    # "Testing": "To review and test software components ...") were saved as required. A heading that names
    # neither duties nor requirements says nothing, so the sentence's first verb decides, as with no heading.
    words = [w for w in sentence.split() if w != "to"][:1]
    return bool(words) and words[0] in _TASK_VERBS


def duty_levels(items: list[dict], ad_text: str) -> int:
    """required -> unspecified for duties (in place). Returns how many were changed."""
    changed = 0
    for it in items:
        if it.get("level") == "required" and it.get("level_cue") != "required" and is_duty(ad_text, it.get("evidence_quote", "")):
            it["level"] = "unspecified"
            it["level_conflict"] = bool(it.get("level_cue") and it["level_cue"] != "unspecified")
            it["tidy"] = "required -> unspecified (a duty)"
            changed += 1
    return changed


def heading_level(ad_text: str, quote: str) -> str | None:
    """"preferred" / "trained" when the section heading above the quote says so ("Good to Have", "Preferred
    Qualifications", "What you'll learn"), else None. The heading only, not the sentence: a sentence can mix both
    ("Comfortable with writing database queries ... with an added advantage of ... AWS storage solutions")."""
    where = locate(ad_text, quote)
    heading = normalise_text(where[0]) if where else ""
    if not heading:
        return None
    if _TRAINED.search(heading):
        return "trained"
    if _PREFERRED.search(heading) or re.search(r"\b(good to have|nice to have|plus|bonus|advantage)", heading):
        return "preferred"
    return None


def cue_levels(items: list[dict], ad_text: str) -> int:
    """Rule 2b (5 Oct): "unspecified" means the LLM found no clue; when the section heading says nice to have or
    "you will learn", use that. Hytech: "Python and/or Java" under "Additional Good to Have" was saved as a duty.
    Heading only (sentence cues were wrong on mixed sentences: 6 of 28 on the saved jobs); never for "required"."""
    changed = 0
    for it in items:
        if it.get("level") not in ("unspecified", "required"):
            continue
        level = heading_level(ad_text, it.get("evidence_quote", ""))
        # 9 Dec spot check (Intel): 9 items under "Preferred Qualifications" were saved as required. The heading
        # alone decides here too, and only "preferred": a "you will learn" heading never lowers a requirement.
        if it["level"] == "required" and level != "preferred":
            continue
        if not level and it["level"] == "unspecified" and _asked_for(ad_text, it.get("evidence_quote", "")):
            level = "required"
        if level:
            it["tidy"] = f"{it['level']} -> {level} (the heading says so)"
            it["level"] = level
            it["level_conflict"] = False
            changed += 1
    return changed


def _asked_for(ad_text: str, quote: str) -> bool:
    """9 Dec spot check (HFG, Avensys, GienTech): items under the ad's "Requirements" / "Competencies" heading were
    saved as unspecified ("Familiarity with EPM platforms such as Anaplan ..."). Under such a heading, a sentence
    that is not a task ("Monitor and maintain IT systems" under Asiakom's "Experience" heading is one) and says
    nothing about being optional is a requirement."""
    where = locate(ad_text, quote)
    if where is None:
        return False
    heading, sentence = normalise_text(where[0]), normalise_text(where[1])
    if not _ASKED_HEADING.search(heading) or _DUTY_HEADING.search(heading) or _PREFERRED.search(sentence):
        return False
    first = sentence.split()[0] if sentence else ""
    # "You will play a pivotal role in building out APIs" (Restive, under "Who You Are") tells the work, not a need;
    # "You'll have demonstrated expertise" and "you will bring" are needs.
    m = _YOU_WILL.search(sentence)
    work = bool(m) and m.group(1) not in {"have", "bring", "need", "possess"} and bool(re.match(r"you ?(ll|will) ", sentence))
    return first not in _TASK_VERBS and not (m and m.group(1) in _TASK_VERBS) and not work


# ── rule 2c (8 Dec, Mintel, live) ───────────────────────────────────────────────────────────────────
# "required" when the ad's own words make it optional: "Hands-on AWS experience is particularly valuable" and
# "Experience with, or a willingness to work across, frontend technologies such as React and TypeScript" were saved
# as required, so React, TypeScript and AWS counted against a student's match. Narrow on purpose (sentence cues were
# wrong on mixed sentences, rule 2b): "valuable / a plus / an advantage" only inside the quote itself, and "or a
# willingness to" (experience OR willingness = not a must) in its sentence.
_OPTIONAL_QUOTE = re.compile(r"\b(?:is|are|would be) (?:particularly |especially |highly |very |extremely )?"
                             r"(?:valuable|a plus|a bonus|an? (?:\w+ )?advantage|advantageous|desirable)\b")
_OPTIONAL_SENTENCE = re.compile(r"\bor (?:a |the |show )?willing(?:ness)? to\b")


def _cue_is_about(skill: str, quote: str) -> bool:
    """The "welcome" words follow this skill's own name in the same short clause: "Hands-on AWS experience is
    particularly valuable" (AWS). Not when they belong to another item: "Javascript (Typescript is a plus)",
    "SQL (Oracle exposure is an advantage)", "English, Mandarin is a plus" (the dry run on 844 jobs, 8 Dec)."""
    q = " ".join((quote or "").lower().split())        # not normalise_text: it drops the brackets and commas we need
    m = _OPTIONAL_QUOTE.search(q)
    if not m:
        return False
    words = q[:m.start()].split()
    sig = _significant(skill)
    last = max((i for i, w in enumerate(words) if any(_word_hits(t, w.strip("(),;:.")) for t in sig)), default=None)
    if last is None or re.search(r"[),;:.]$", words[last]):
        return False
    between = words[last + 1:]
    return len(between) <= 4 and not any(re.search(r"[(),;:]", w) for w in between)


def optional_levels(items: list[dict], ad_text: str) -> int:
    """required -> preferred when the ad says the skill is welcome, not needed (in place). Returns how many changed."""
    changed = 0
    for it in items:
        if it.get("level") != "required":
            continue
        quote = it.get("evidence_quote", "")
        where = locate(ad_text, quote) if ad_text else None
        under_heading = heading_level(ad_text, quote) == "preferred" if ad_text else False   # "Nice to have" list (8 Dec)
        if under_heading or _cue_is_about(it["skill"], quote) or (where and _OPTIONAL_SENTENCE.search(normalise_text(where[1]))):
            it["level"] = "preferred"
            it["level_conflict"] = False
            it["tidy"] = ("required -> preferred (listed under a nice-to-have heading)" if under_heading
                          else "required -> preferred (the ad says it is welcome, not needed)")
            changed += 1
    return changed


# ── rule 3 ────────────────────────────────────────────────────────────────────────────────────────
def choice_groups(items: list[dict], ad_text: str = "") -> int:
    """Group skills listed as options/examples in one quote (in place). Returns how many skills were grouped.
    The list is read in the quote's whole sentence when the ad is given: the LLM often quotes only the list
    ("including Go, Python, C++, Java, Rust") and leaves out the words that make it a choice (Bitdeer, 6 Oct: "one
    or more languages, including Go, Python, C++, Java, Rust, or related technologies" became 5 requirements)."""
    # 8 Dec server spot check: groups this rule saved earlier ("one of: ...") were never looked at again, so a list
    # grouped by an older version of the rule (YGL "such as MFRS, SST and LHDN e-Invoicing") stayed grouped. Such a
    # group is undone when its quote has no word that makes a choice (only "such as ... and"), then read again. A
    # quote with "or" / "e.g." keeps its group: the list may now be part-saved and could not be regrouped whole
    # (INSPHERE "MES, EAP, SCADA, SPC or RMS"). The LLM's own groups (its own labels) are always left alone.
    before = [it.get("alternative_group") or "" for it in items]
    # 9 Dec second pass (Roche "(e.g., Tableau, QlikView)", quoted "e.g., Tableau" and "QlikView"): a group is read
    # in its members' ad sentence, as it was made, and undone whole, so one bare quote cannot split it every run.
    def _choice_text(it):
        where = locate(ad_text, it.get("evidence_quote", "")) if ad_text else None
        return normalise_text(where[1] if where else it.get("evidence_quote", ""))
    undo = {it["alternative_group"] for it in items
            if (it.get("alternative_group") or "").startswith("one of: ")
            and not _CHOICE_WORDS.search(_choice_text(it))}
    for it in items:
        if (it.get("alternative_group") or "") in undo:
            it["alternative_group"] = ""
    # 9 Dec spot check: the LLM sometimes quotes each option on its own ("Adobe AJO", "Hightouch"; Hilti "CDPs such
    # as Data 360 (Salesforce) OR Adobe AJO, OR Microsoft Dynamics 365, Hightouch"; Mintel "such as OpenAI Agents
    # SDK, LangGraph, AutoGen, CrewAI, or similar"), so no two shared a quote and the choice was never read. Skills
    # are put together by the ad sentence their quote comes from, and only by the quote when it cannot be found.
    by_quote: dict[tuple, list[dict]] = {}
    for it in items:
        if not (it.get("alternative_group") or "").strip() and it.get("type") == "hard":
            where = locate(ad_text, it.get("evidence_quote", "")) if ad_text else None
            by_quote.setdefault(normalise_text(where[1] if where else it.get("evidence_quote", "")), []).append(it)
    used = {(it.get("alternative_group") or "").lower() for it in items}
    for quote, members in by_quote.items():
        where = locate(ad_text, members[0].get("evidence_quote", "")) if ad_text else None
        words = _list_words(where[1] if where else members[0].get("evidence_quote", ""))
        spans = {}
        for m in members:
            pos = _positions(m["skill"], words)
            if pos and m["skill"].strip().lower() not in {s.lower() for s in spans}:
                whole = _whole_at(m["skill"], words)
                if whole is not None:               # where the whole name stands, not a lone word of it earlier
                    start, end = whole, whole + len([t for t in _tokens(m["skill"]) if t not in STOP]) - 1
                else:
                    start = end = min(pos)          # first place it is named (a word can recur: "Power BI ... Power Apps")
                    while end + 1 in pos:
                        end += 1
                name_words = set(_tokens(m["skill"]))   # widen over the name's other words: "data analytics"
                while start > 0 and any(_word_hits(t, words[start - 1]) for t in name_words):
                    start -= 1
                while end + 1 < len(words) and any(_word_hits(t, words[end + 1]) for t in name_words):
                    end += 1
                spans[m["skill"].strip()] = (start, end, m)
        order = sorted(spans.values(), key=lambda s: s[0])
        runs, run = [], order[:1]
        for prev, cur in zip(order, order[1:]):
            gap = words[prev[1] + 1:cur[0]]
            if all(g in {",", "or", "and", "and/or", "e.g", "eg"} for g in gap) and len(gap) <= 3:
                run.append(cur)
            else:
                runs.append(run)
                run = [cur]
        runs.append(run)
        runs = [sub for run in runs for sub in _split_mixed(words, run)]
        for run in runs:
            if len(run) < 2 or not _is_choice(words, run, {sp[0] for sp in order}):
                continue
            label = "one of: " + " / ".join(s[2]["skill"].strip() for s in run)
            label = label[:80]
            while label.lower() in used:
                label += " *"
            used.add(label.lower())
            for s in run:
                for it in items:            # every mention with this skill and quote (several sentences, same words)
                    if it is s[2] or (it.get("type") == "hard" and it.get("skill", "").strip().lower() == s[2]["skill"].strip().lower()
                                      and normalise_text(it.get("evidence_quote", "")) == quote
                                      and not (it.get("alternative_group") or "").strip()):
                        it["alternative_group"] = label
                        it["tidy"] = "grouped: any one counts"
    # only what changed counts: a group read again and made the same is not news
    return sum(1 for it, old in zip(items, before) if (it.get("alternative_group") or "") != old)


def _split_mixed(words: list[str], run: list[tuple]) -> list[list[tuple]]:
    """"Docker or Kubernetes and AWS" -> [Docker, Kubernetes], [AWS]: with both "or" and "and" in a list, the
    "and" separates wanted items. A list with "and" only stays whole (and is not a choice)."""
    gaps = [words[p[1] + 1:c[0]] for p, c in zip(run, run[1:])]
    if not any("or" in g or "and/or" in g for g in gaps) or not any("and" in g for g in gaps):
        return [run]
    out, cur = [], run[:1]
    for g, item in zip(gaps, run[1:]):
        if "and" in g:
            out.append(cur)
            cur = [item]
        else:
            cur.append(item)
    return out + [cur]


def _list_words(quote: str) -> list[str]:
    """Like _words, but commas stay as "," words: they show where a list goes on past the skills we have."""
    out = []
    for i, piece in enumerate((quote or "").split(",")):
        out += ([","] if i else []) + _words(piece)
    return out


_OPEN_END = ("or equivalent", "or similar", "or other", "or any", "or related", "or comparable")


def _list_joiner(words: list[str], i: int) -> str:
    """The word that joins the last item of a list going on from words[i]: "and", "or", "and/or", "etc", or ""
    when the list has ended first (an item longer than four words is a new part of the sentence, not an item)."""
    item = 0
    for w in words[i:]:
        if w in {"and", "or", "and/or", "etc"}:
            return w
        item = 0 if w == "," else item + 1
        if item > 4:
            return ""
    return ""


def _is_choice(words: list[str], run: list[tuple], starts: set[int] = frozenset()) -> bool:
    """A choice, and the whole list: a run that is only part of a longer list ("Docker, Azure, React or vector
    databases" with Docker and Azure not among the skills) is left alone, never half-grouped."""
    gaps = [g for prev, cur in zip(run, run[1:]) for g in words[prev[1] + 1:cur[0]]]
    before = words[max(0, run[0][0] - 5):run[0][0]]
    found = _EXPLICIT_CHOICE.search(" ".join(w for w in before if w != ","))
    cue = bool(found)
    # 8 Dec server dry run: "technologies such as React, Node.js, and PostgreSQL" (RAPSYS, all three in the job
    # title), "such as Python, SQL, LangChain, LangGraph and FastAPI" (Coca-Cola) name the stack the job uses, so
    # after "such as" a list ending in "and" is all wanted; with "or" it is still a choice. "e.g." and the counting
    # cues ("one or more", "any of", "either") say "examples / any one" outright, so they still group an "and" list.
    if "and" in gaps and (not cue or (found.group(1) == "such as" and not {"or", "and/or"} & set(gaps))):
        return False                                    # "Jira and Confluence": all wanted
    # The list can go on past the saved skills before it ends in "and": Experian "such as Java, ..., Gradle, and
    # related tools"; Grab "such as SLIs, SLOs, error budgets, safe deployments, rollback strategies, capacity
    # planning, and postmortem follow ups" (8 Dec server dry run, the "and" three items on). Follow the list
    # comma by comma to the word that joins its last item; a long stretch with no comma means the list has ended.
    if cue and found.group(1) == "such as" and not {"or", "and/or"} & set(gaps) \
            and _list_joiner(words, run[-1][1] + 1) == "and":
        return False
    if not cue and before[-1:] == ["including"]:         # "one or more languages, including Go, Python"
        cue = bool(_COUNT_CHOICE.search(" ".join(words[max(0, run[0][0] - 9):run[0][0]])))
    after = " ".join(w for w in words[run[-1][1] + 1:run[-1][1] + 4] if w != ",")
    open_end = after.startswith(_OPEN_END)
    # "or" before the last item closes an English list ("A, B or C"), so a comma after it starts a new part of the
    # sentence: "such as FastAPI or Django, together with SQL" (Mintel) was two required skills, not one choice.
    # After "such as", every item in the run is an example, so a run that is part of a longer list is grouped too.
    closed = bool(run[1:]) and any(g in {"or", "and/or"} for g in words[run[-2][1] + 1:run[-1][0]])
    if before[-1:] == [","] and not cue:
        return False                                    # the list starts earlier, with items we don't have
    if words[run[-1][1] + 1:run[-1][1] + 2] == [","] and not (open_end or closed or cue):
        return False                                    # the list goes on after the run
    if after.startswith(("or ", "and/or ")) and not (open_end or cue):
        return False                                    # "... or Kafka" with Kafka not among the skills
    nxt = run[-1][1] + 2                                # the word after "and"
    if after.startswith("and ") and nxt not in starts and not cue:
        return False                                    # "SFC, ERP and local applications": all of them
    return "or" in gaps or "and/or" in gaps or cue or open_end


# ── rule 4 ────────────────────────────────────────────────────────────────────────────────────────
def _extends(short: str, long: str) -> bool:
    """long = short + describing words at the end: "CI/CD" -> "CI/CD pipelines", "Power BI" -> "Power BI Desktop".
    Only at the end: a word in front names a field of its own ("Application security", "Computer vision")."""
    a = [t for t in _tokens(short) if t not in STOP]
    b = [t for t in _tokens(long) if t not in STOP]
    if not a or len(a) >= len(b) or all(t in DESCRIPTORS for t in a) or b[:len(a)] != a:
        return False
    return all(t in DESCRIPTORS for t in b[len(a):])


def merge_descriptor_names(kept: list[dict]) -> tuple[list[dict], list[tuple[str, str]]]:
    """One entry per skill named with and without describing words. Returns (kept, [(dropped, kept name)]).
    The entry is named by the plain name ("Power BI"), with the level, quote and type of its strongest mention;
    names with no plain one between them ("Power BI Desktop" / "Power BI Service") stay apart."""
    def free(it):
        return not (it.get("alternative_group") or "").strip()

    owner: dict[int, int] = {}                        # index of a longer name -> index of its plain name
    for j, long_ in enumerate(kept):
        bases = [i for i, short in enumerate(kept) if i != j and free(short) and free(long_)
                 and short.get("type") == long_.get("type") and _extends(short.get("skill", ""), long_.get("skill", ""))]
        if bases:
            owner[j] = min(bases, key=lambda i: (len(_tokens(kept[i]["skill"])), i))
    while any(owner.get(b) is not None for b in owner.values()):     # chains: A <- A tools <- A tools platform
        owner = {j: (owner.get(b, b) if owner.get(b) is not None else b) for j, b in owner.items()}
    out, merged = [], []
    for i, it in enumerate(kept):
        if i in owner:
            continue
        group = [i] + [j for j, b in owner.items() if b == i]
        if len(group) == 1:
            out.append(it)
            continue
        best = min(group, key=lambda g: (LEVEL_RANK.get(kept[g].get("level"), 1), g != i, g))
        entry = {**kept[best], "skill": it["skill"]}
        others = [kept[g]["skill"] for g in group if g != i]
        entry["tidy"] = "same skill as " + ", ".join(others)
        merged += [(o, it["skill"]) for o in others]
        out.append(entry)
    return out, merged


# ── rule 2d (10 Dec): the model's sentence labels (app/services/ad_sections.py) ─────────────────────────
# The 9-10 Dec spot checks (16 jobs, 539 skills): 66 of 113 errors were levels, and they came from layout the heading
# rules cannot see: Lenovo's summary "The candidate will lead ..." and Mastercard's "About the Role" saved as required,
# Great Eastern's duty list with no heading, Commerz's "We are seeking candidates with ... expertise in" saved as
# unspecified. A model labels every sentence once (duty, summary, requirement, nice to have, company); the label then
# moves the level. It only moves a level in the label's direction and never invents or renames a skill.
def _labels_of(labelled: list[tuple[str, str]], quote: str) -> list[tuple[str, str]]:
    """Every (sentence, label) that holds the quote word for word (each part of a "..." quote). A short quote
    ("Python", "switching") is often in several sentences (the summary and the requirements): the caller decides from
    all of them. Only when no sentence holds it word for word (a quote slightly reworded) the closest one is used:
    a loose match on every sentence tied "ACI environments" to "SAN infrastructure in production environments"."""
    from app.services.evidence import QUOTE_MATCH, check_quote, quote_parts
    parts = [normalise_text(p) for p in quote_parts(quote or "") if len(p.strip()) >= 2]
    if not parts:
        return []
    exact = [(s, lab) for s, lab in labelled if all(p in normalise_text(s) for p in parts)]
    if exact:
        return exact
    q = max(parts, key=len)
    best = max(((check_quote(q, s)[1], s, lab) for s, lab in labelled), default=(0, "", ""))
    return [(best[1], best[2])] if best[0] >= QUOTE_MATCH else []


def _named_in(name: str, sentence: str) -> bool:
    """Every main word of the skill's name is in the sentence ("Fibre Channel" in "Fibre Channel protocols")."""
    words = _words(sentence)
    return all(any(_word_hits(t, w) for w in words) for t in _significant(name))


def _asked_headings(ad_text: str) -> dict[str, bool]:
    """sentence -> True when the nearest heading above it that names a section kind asks for skills
    ("Technical requirements", "Must have Back Office skills"), False under a duties heading or none.
    Topic sub-headings ("Backend", "Cloud and delivery") say nothing: the heading above them decides."""
    from app.services.evidence import _segments
    units = _segments(ad_text or "", include_headings=True)
    parent = {s: units[i][0] for i, (_, s) in enumerate(units[:-1]) if units[i + 1][0] == s}
    out: dict[str, bool] = {}
    for heading, sentence in units:
        h, seen, asked = heading, set(), False
        while h and h not in seen:
            seen.add(h)
            low = normalise_text(h)
            if _DUTY_HEADING.search(low):
                break
            if _ASKED_HEADING.search(low):
                asked = True
                break
            if _REQ_HEADING.search(low):     # a section of its own that may hold duties (Asiakom's "Experience")
                break
            h = parent.get(h, "")
        out.setdefault(sentence, asked)
    return out


def section_levels(items: list[dict], labelled: list[tuple[str, str]] | None, ad_text: str = "") -> int:
    """required -> unspecified for a duty or summary sentence, unspecified -> required for a requirement sentence,
    required / unspecified -> preferred for a nice-to-have sentence (in place). Returns how many changed.
    A sentence that itself says "must", "required", "minimum" ... is never lowered (the label would be wrong).
    10 Dec server dry run: the model labels a bare list item ("Settlement and payment processing.", "Docker, Git,
    pull-request reviews and CI/CD pipelines.") a duty even under "Must have Back Office skills" (Accenture) or
    "Technical requirements" (TSH): 57 skills were lowered. Under such a heading a duty label never lowers."""
    if not labelled:
        return 0
    asked = _asked_headings(ad_text) if ad_text else {}
    changed = 0
    for it in items:
        found = _labels_of(labelled, it.get("evidence_quote", ""))
        if not found:
            continue
        labels = {lab for _, lab in found}
        level, new = it.get("level"), None
        # 10 Dec: under a requirements heading the label never lowers, to "unspecified" or to "preferred" (Robert
        # Walters: "Experience troubleshooting equipment issues ..." under "What you bring" was labelled nice to have);
        # a real nice-to-have there says so ("is a plus") and the cue rule already caught it
        under_asked = any(asked.get(s) for s, _ in found)
        # lowered only when EVERY sentence holding the quote is a duty or summary (Mastercard: "machine learning" is in
        # the summary and in the requirements: it stays required); raised when ANY of them is a requirement
        # nor when a requirement sentence names the skill itself (Millennium: "Fibre Channel technologies" is quoted
        # from the summary, but the requirements ask for "Fibre Channel protocols")
        if (level == "required" and labels <= {"duty", "summary"}
                and not any(_REQ_WORDS.search(normalise_text(s)) for s, _ in found)
                and not under_asked
                and not any(lab == "requirement" and _named_in(it.get("skill", ""), s) for s, lab in labelled)):
            new, label = "unspecified", "/".join(sorted(labels))
        elif level == "unspecified" and "requirement" in labels:
            new, label = "required", "requirement"
        elif level in ("required", "unspecified") and labels == {"preferred"} and not under_asked:
            new, label = "preferred", "nice to have"
        if new:
            it["tidy"] = f"{level} -> {new} (the sentence is a {label})"
            it["level"] = new
            it["level_conflict"] = False
            changed += 1
    return changed
