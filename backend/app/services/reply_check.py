"""Code checks on the assistant's reply (7 Dec 2026, exploratory testing round 3).

X17: asked for CV points on a one-line project ("A project built with Python, SQL, REST API, Git."), the model wrote
bullets with Flask, MySQL and Swagger UI, although the prompt forbids adding any tool the student did not give. A
prompt alone does not hold, so the reply is checked by code: every named tool in a CV bullet must be somewhere in the
student's own material (their projects, experience, certifications, skill profile, or what they wrote in this chat).
Tools that are not are listed under the bullets, so the student checks them before copying anything to a real CV.

X18: a learning plan said the job ad lists "experience with containerisation (Docker) preferred"; the ad says "deploy
with Docker". Words shown in quotation marks as the ad's must be the ad's: a quote that is not in the ad loses its
quotation marks (it then reads as the assistant's own summary, not as the employer's words).
"""
import re
import time

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.evidence import normalise_text

# ── named tools in CV bullets ─────────────────────────────────────────────────

_VOCAB: dict = {"at": 0.0, "names": {}}
VOCAB_TTL = 3600          # seconds; the skill names only change when jobs or modules are added


def tool_names(db: Session) -> dict[str, str]:
    """Every skill name SkillMap knows (job ads and modules), lower case -> as written. Read once an hour."""
    if time.time() - _VOCAB["at"] > VOCAB_TTL or not _VOCAB["names"]:
        rows = db.execute(text("select distinct skill_name from job_skills union select distinct skill_name from module_skills"))
        names = {}
        for (name,) in rows:
            name = " ".join((name or "").split())
            if 2 <= len(name) <= 40 and len(name.split()) <= 3:
                names.setdefault(name.lower(), name)
        _VOCAB.update(at=time.time(), names=names)
    return _VOCAB["names"]


_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+(.*)$")
_NOT_CLAIM = re.compile(r"\b(not|don.?t|never)\b[^.]{0,20}\bclaim|\bmissing\b", re.I)
_TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9+#]*(?:[.\-][A-Za-z0-9+#]+)*")


# 14 Dec (testing D5): the CV request is often in an EARLIER message ("Write 3 CV bullet points…", the assistant asks
# for details, "Just write the bullets"), so every message of the student in this chat is read, not only the last; and
# the model's gap marks vary ("[number?]", "[percentage?]"), so any short "[…?]" counts.
_GAP_MARK = re.compile(r"\[[^\]\n]{1,30}\?\]")


def looks_like_cv(reply: str, asked: str) -> bool:
    return bool(_GAP_MARK.search(reply)) or bool(re.search(r"\b(cv|resume|résumé)\b", asked or "", re.I))


def _contains(haystack: str, name: str) -> bool:
    # one name, written a few ways: "RESTful API" is the student's "REST API", "Node.js" their "NodeJS"
    for form in {name, name.replace("restful", "rest"), name.replace(".js", "js"), name.replace("js", ".js")}:
        if re.search(r"(?<![a-z0-9])" + re.escape(form) + r"(?![a-z0-9])", haystack):
            return True
    return False


def unlisted_tools(reply: str, allowed: str, names: dict[str, str]) -> list[str]:
    """Named tools written in the reply's bullet lines that the student's own material never mentions. A tool is a
    known skill name written with a capital (a name, not an ordinary word) and not the bullet's first word (the verb)."""
    allowed = " ".join(allowed.lower().split())
    found: list[str] = []
    for line in reply.split("\n"):
        m = _BULLET.match(line)
        if not m or _NOT_CLAIM.search(line):     # a line about skills NOT to claim yet names them on purpose
            continue
        tokens = [t.rstrip(".") for t in _TOKEN.findall(m.group(1).replace("*", ""))]
        i = 1                                             # tokens[0] is the action verb
        while i < len(tokens):
            for n in (3, 2, 1):
                words = tokens[i:i + n]
                if len(words) < n or not words[0][:1].isupper():
                    continue
                key = " ".join(words).lower()
                if key in names:
                    if not _contains(allowed, key) and names[key] not in found:
                        found.append(names[key])
                    i += n - 1
                    break
            i += 1
    return found


def cv_note(tools: list[str]) -> str:
    if not tools:
        return ""
    listed = ", ".join(tools[:-1]) + (" and " if len(tools) > 1 else "") + tools[-1]
    it = "it" if len(tools) == 1 else "them"
    return (f"\n\n**Check before you use these:** {listed} {'is' if len(tools) == 1 else 'are'} not in your SkillMap "
            f"profile. Keep {it} only if you really used {it}, and add {it} to the project on My Profile; "
            f"otherwise remove {it} from the bullet.")


def check_cv(reply: str, asked: str, allowed: str, db: Session) -> str:
    if not looks_like_cv(reply, asked):
        return reply
    try:
        names = tool_names(db)
    except Exception as e:                    # noqa: BLE001 — a check that fails must not lose the answer
        print(f"[reply_check] skill names unavailable: {type(e).__name__}: {e}")
        return reply
    return reply + cv_note(unlisted_tools(reply, allowed, names))


# ── quotes from the job ad ────────────────────────────────────────────────────

_AD_WORDS = re.compile(r"\b(ad|ads|advert|advertisement|listing|posting|job description|employer)\b", re.I)
_QUOTE = re.compile(r"[“\"]([^”\"\n]{3,200})[”\"]")


def unquote_unverified(reply: str, ad_text: str) -> str:
    """On a line that speaks about the ad, words in quotation marks that are not in the ad lose the marks.
    Code blocks and `inline code` are left alone (a quoted string there is code, not a quote)."""
    ad = normalise_text(ad_text or "")
    out, in_code = [], False
    for line in reply.split("\n"):
        if line.strip().startswith("```"):
            in_code = not in_code
        if in_code or not _AD_WORDS.search(line):
            out.append(line)
            continue

        def fix(m: re.Match) -> str:
            inner = m.group(1)
            if "`" in inner or len(inner.split()) < 2:
                return m.group(0)
            return m.group(0) if ad and normalise_text(inner) in ad else inner
        out.append(_QUOTE.sub(fix, line))
    return "\n".join(out)
