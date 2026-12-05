"""
Is a tidied job description still the advert? (18 Oct, her finding: an employer post whose description was only
"test ttttt..." was shown on Job Detail as a full invented ad: responsibilities, a Master's degree, dental insurance,
on-call duty. Gemini had been told it was "REWRITING, not copying" and nothing checked its answer.)

The check is deliberately simple and needs no model: a bullet is grounded when most of its content words (3+
letters, not common words) also appear in the original advert. Matching uses each word's first 5 letters as a
substring of the advert, so a fixed run-together word ("teamworkand") or another ending (manage / managing) still
counts. Headers ("## Requirements") are not checked. An answer with any bullet below GROUNDED_SHARE is rejected
whole (the page then shows the advert's own text): one invented line is enough to mislead a student.
"""
import re

GROUNDED_SHARE = 0.6        # share of a bullet's content words that must be found in the advert
STEM = 5                    # compare the first 5 letters
STOPWORDS = set("""
the and for with you your our are will this that from into have has can our all any its their they them who what
when where which while within also such well able more most other each both than then there these those about
across after before over under using use used work working job role team teams company include including etc per
must should would could may might shall very good strong excellent new one two via other others based
""".split())


NUMBER_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7",
                "eight": "8", "nine": "9", "ten": "10", "twelve": "12"}


def _content_words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z][a-z0-9+#.]*", text.lower()) if len(w) >= 3 and w not in STOPWORDS]


def _found(word: str, src: str, squashed: str) -> bool:
    """18 Oct (her report): "three to six months" must match an advert's "3-6 months"."""
    if word in NUMBER_WORDS and re.search(rf"(?<!\d){NUMBER_WORDS[word]}(?!\d)", src):
        return True
    return word[:STEM] in src or word[:STEM] in squashed


def grounded_share(bullet: str, source: str) -> float:
    words = _content_words(bullet)
    if not words:
        return 1.0
    src = re.sub(r"\s+", " ", source.lower())
    squashed = src.replace(" ", "")          # run-together words in scraped ads
    found = sum(1 for w in words if _found(w, src, squashed))
    return found / len(words)


def ungrounded(bullets: list[str], source: str) -> list[tuple[str, float]]:
    """The bullets whose words are mostly not in the advert, with their share (empty = the answer is grounded)."""
    out = []
    for b in bullets:
        if b.startswith("## "):
            continue
        share = grounded_share(b, source)
        if share < GROUNDED_SHARE:
            out.append((b, round(share, 2)))
    return out


# ── 5 Dec: nothing left out (her review of a live ad: the opening summary of the role was missing) ─────────────────
# The check above stops ADDED text; this one stops LEFT-OUT text. The tidy step may drop pure company promotion, so a
# missing sentence alone is not a fault. Two rules, from the advert's structure and its own title, no word lists:
#   1. a left-out sentence in the first half of the advert that carries most of the job title's words is the
#      summary of the role ("The IT Executive (Software Tester) is responsible for ..."), so the answer is refused
#      (a closing line such as "We look forward to welcoming a Senior .NET Developer" may be left out);
#   2. more than MISSING_SHARE of the advert's sentences left out: the answer is refused.
# Measured on the 346 saved tidy versions of live ads (5 Dec): rule 1 flagged 63, each a real summary of the role that
# had been left out ("We are looking for a Senior Software Engineer to ..."); with 20% for rule 2, 116 were flagged,
# mostly ads whose company promotion was (rightly) left out, so rule 2 only catches an answer missing half the advert.
MISSING_SHARE = 0.5
MIN_WORDS = 5               # shorter lines (headings, "Health Insurance") are not counted
COVERED_SHARE = 0.6         # a sentence counts as kept when this share of its content words is in the answer
_SENTENCE = re.compile(r"\n+|\s*[•▪●]\s*|(?<=[a-z0-9)][.!?;])\s*(?=[A-Z][a-z])")


def sentences(text: str) -> list[str]:
    """The advert's sentences: its own lines, its bullet characters, and sentence ends (also where a job site joined
    two sentences without a space: "network.This")."""
    return [t.strip(" -*") for t in _SENTENCE.split(text or "") if t and t.strip(" -*")]


def left_out(bullets: list[str], source: str, title: str = "") -> tuple[list[str], bool]:
    """(the advert's sentences the answer leaves out, whether the answer must be refused for it)."""
    kept_text = re.sub(r"\s+", " ", " ".join(bullets).lower())
    squashed = kept_text.replace(" ", "")
    counted, missing, early = 0, [], []
    countable = [t for t in sentences(source) if len(_content_words(t)) >= MIN_WORDS]
    for i, sent in enumerate(countable):
        words = _content_words(sent)
        counted += 1
        if sum(1 for w in words if _found(w, kept_text, squashed)) / len(words) < COVERED_SHARE:
            missing.append(sent)
            if i < len(countable) / 2:
                early.append(sent)
    title_words = {w[:STEM] for w in _content_words(title)}
    about_role = [m for m in early if len(title_words) >= 2
                  and len(title_words & {w[:STEM] for w in _content_words(m)}) * 2 > len(title_words)]
    refuse = bool(about_role) or (counted > 0 and len(missing) / counted > MISSING_SHARE)
    return missing, refuse
