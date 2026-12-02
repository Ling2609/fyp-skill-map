"""
"Download plan (PDF)" in the AI Assistant (13 Oct 2026, mock-up v4_plan_pdf, her pick). The whole plan message as an
A4 page to print and tick off: a header (who it is for, the goal, the job, what they have and miss), the plan's own
sections, a "Done" box on every step, and a note that the AI wrote it. 28 Nov: colour is allowed (her call: a plain
black-and-white plan looked boring), but nothing may depend on colour alone and every text and rule must stay legible
when printed in greyscale: darker greys for small text, rules heavier than a hairline, a word (not only a hue) for
every meaning.

The plan is the assistant's Markdown reply; markdown-it reads it (headings, paragraphs, lists, the plan table).
Links are printed as their address, since paper can't be clicked.
"""
import math
import re
from datetime import date
from io import BytesIO
# Bandit B406: reviewed, escapes text written INTO the PDF; no XML is read or parsed
from xml.sax.saxutils import escape  # escape() only escapes text for the PDF; no XML is parsed  # nosec B406

from markdown_it import MarkdownIt
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (Flowable, HRFlowable, KeepTogether, ListFlowable, ListItem, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

# 13 Oct (audit): say what the check does and doesn't cover, and that search links are searches
DISCLAIMER = ("Made by SkillMap's AI Assistant from your profile and the job's skills. Links to resources were checked "
              "to open on the date shown in SkillMap, not reviewed in full; Coursera and YouTube links are searches, "
              "so pick a result yourself. Check each resource before you rely on it.")
MD = MarkdownIt("commonmark").enable("table").enable("strikethrough")

INK = colors.HexColor("#16142b")
ACCENT = colors.HexColor("#2557c4")
ACCENT_STRONG = colors.HexColor("#1d469f")
ACCENT_SOFT = colors.HexColor("#e3ebfa")
HAVE_SOFT = colors.HexColor("#dcf2ef")
HAVE_STRONG = colors.HexColor("#0f7a70")
PARTIAL = colors.HexColor("#e0a21a")
LINE = colors.HexColor("#9db0d8")        # was #c9d5ee: near-invisible in greyscale
MUTED = colors.HexColor("#374151")       # small grey text (was #4b5566 / #6b7280)

SERIF, SERIF_BOLD = "Times-Roman", "Times-Bold"   # 28 Nov (her request): Times New Roman body text
_base = dict(fontName=SERIF, textColor=colors.black, alignment=TA_LEFT)
# 28 Nov (her request: "at least 12"): every line of reading text is 12pt or more. Two things stay a little smaller on
# purpose, and she can raise them: the web addresses (monospace, 10pt: at 12pt a long address wraps over 5 lines) and
# the small print (disclaimer, page number, 10pt).
BODY_PT, LEAD_PT = 12, 16
S = {
    "meta": ParagraphStyle("meta", fontSize=12, leading=15, **{**_base, "textColor": ACCENT}),
    "title": ParagraphStyle("title", fontSize=26, leading=30, spaceBefore=4, spaceAfter=6,
                            **{**_base, "fontName": SERIF_BOLD, "textColor": ACCENT_STRONG}),
    "info": ParagraphStyle("info", fontSize=BODY_PT, leading=16, spaceAfter=2, **{**_base, "textColor": INK}),
    # 27 Nov (her review: the sections sat too close on paper): space above a section label, some under it
    "h": ParagraphStyle("h", fontSize=15, leading=18, spaceBefore=20, spaceAfter=7,
                        **{**_base, "fontName": SERIF_BOLD, "textColor": ACCENT_STRONG}),
    "body": ParagraphStyle("body", fontSize=BODY_PT, leading=LEAD_PT, spaceAfter=10, **_base),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=10.5, leading=13, spaceAfter=4),  # listing, not prose
    "cell": ParagraphStyle("cell", fontSize=BODY_PT, leading=16, **_base),
    "head": ParagraphStyle("head", fontSize=BODY_PT, leading=16, **{**_base, "fontName": SERIF_BOLD, "textColor": ACCENT_STRONG}),
    "step": ParagraphStyle("step", fontSize=BODY_PT, leading=16, **{**_base, "fontName": SERIF_BOLD, "textColor": ACCENT}),
    "last": ParagraphStyle("last", fontSize=BODY_PT, leading=16, **{**_base, "textColor": HAVE_STRONG, "fontName": SERIF_BOLD}),
    "note": ParagraphStyle("note", fontSize=9, leading=11.6, **_base),
    # a URL is one long word: break it anywhere, or it runs into the next column
    "url": ParagraphStyle("url", **{**_base, "fontName": "Courier", "fontSize": 9, "leading": 11.5,
                                     "textColor": MUTED, "wordWrap": "CJK", "splitLongWords": 1}),
    "res": ParagraphStyle("res", fontSize=BODY_PT, leading=16, **{**_base, "fontName": SERIF_BOLD, "textColor": INK}),
    "stepmeta": ParagraphStyle("stepmeta", fontSize=BODY_PT, leading=16, **{**_base, "textColor": INK}),
    "caption": ParagraphStyle("caption", fontSize=BODY_PT, leading=16, **{**_base, "textColor": MUTED, "alignment": TA_LEFT}),
    "thead": ParagraphStyle("thead", fontSize=BODY_PT, leading=15, **{**_base, "fontName": SERIF_BOLD, "textColor": ACCENT_STRONG}),
}
S["prose"] = ParagraphStyle("prose", parent=S["body"], alignment=TA_JUSTIFY)
# the step's action line is reading text too, so it is justified; its meta line stays left
S["cell_j"] = ParagraphStyle("cell_j", parent=S["cell"], alignment=TA_JUSTIFY)


class Glyph(Flowable):
    """A small section mark drawn with canvas primitives: no icon font is bundled, so these are lines and arcs."""
    def __init__(self, kind, size=3.4 * mm):
        super().__init__()
        self.kind, self.width, self.height = kind, size, size

    def draw(self):
        c, u = self.canv, self.width / 16.0
        c.saveState()
        c.setStrokeColor(ACCENT)
        c.setLineWidth(1.3)
        c.setLineCap(1)
        c.setLineJoin(1)

        def poly(points, fill):
            path = c.beginPath()
            path.moveTo(points[0][0] * u, points[0][1] * u)
            for x, y in points[1:]:
                path.lineTo(x * u, y * u)
            path.close()
            if fill:
                c.setFillColor(ACCENT)
            c.drawPath(path, stroke=0 if fill else 1, fill=1 if fill else 0)

        def lines(*segments):
            for x1, y1, x2, y2 in segments:
                c.line(x1 * u, y1 * u, x2 * u, y2 * u)

        if self.kind == "play":
            poly([(4, 2), (4, 14), (13, 8)], fill=True)
        elif self.kind == "book":
            c.rect(3 * u, 2.5 * u, 10 * u, 11 * u, stroke=1, fill=0)
            lines((6.4, 2.5, 6.4, 13.5))
        elif self.kind == "route":
            c.circle(4.5 * u, 12 * u, 1.6 * u, stroke=1, fill=0)
            c.circle(11.5 * u, 4 * u, 1.6 * u, stroke=1, fill=0)
            lines((6.1, 12, 9, 12), (9, 12, 9, 4), (9, 4, 9.9, 4))
        elif self.kind == "code":
            lines((6, 5, 3, 8), (3, 8, 6, 11), (10, 5, 13, 8), (13, 8, 10, 11))
        elif self.kind == "alert":
            poly([(8, 13.5), (14, 3), (2, 3)], fill=False)
            lines((8, 6, 8, 9))
        elif self.kind == "case":
            c.rect(2 * u, 3 * u, 12 * u, 9 * u, stroke=1, fill=0)
            lines((6, 12, 6, 13.5), (6, 13.5, 10, 13.5), (10, 13.5, 10, 12))
        elif self.kind == "check":
            c.circle(8 * u, 8 * u, 6 * u, stroke=1, fill=0)
            lines((5, 8, 7.3, 5.7), (7.3, 5.7, 11, 10.3))      # down, then up (it was drawn upside-down)
        c.restoreState()


SECTION_MARKS = [
    ("quick start", "play"), ("resource", "book"), ("your plan", "route"), ("worked example", "code"),
    ("common mistake", "alert"), ("show it", "case"), ("portfolio", "case"), ("check your progress", "check"),
]


def mark_for(text: str) -> str | None:
    low = (text or "").lower()
    for needle, kind in SECTION_MARKS:
        if needle in low:
            return kind
    return None


class GapBar(Flowable):
    """How much of the ad's skill list the student already has, as one slim bar: teal for what they have, a pale track
    for the rest. The sentence beside it says the same in words, so nothing depends on the colour. (28 Nov: the coral tick
    that marked "where this plan's skill sits" is gone: paper has no tooltip to explain it, and the first missing skill
    is not always the one the plan is about.)"""
    def __init__(self, have: int, missing: int, bar_w: float, height=4.4 * mm):
        super().__init__()
        self.have, self.missing = have, missing
        self.width, self.height = bar_w, height

    def draw(self):
        c, w, h = self.canv, self.width, self.height
        total = max(self.have + self.missing, 1)
        r = h / 2
        track = colors.HexColor("#e8eef9")
        # 28 Nov (her request): the filled cells shade through the "have" family instead of one flat teal — light where
        # the student starts, deep where they are now. Same hue, so it still prints as one grey ramp.
        shade_from, shade_to = colors.HexColor("#43c9b8"), colors.HexColor("#0b6f66")
        # the track (outlined, so it survives greyscale printing)
        c.setFillColor(track)
        c.setStrokeColor(colors.HexColor("#9db0d8"))
        c.setLineWidth(0.6)
        c.roundRect(0, 0, w, h, r, stroke=1, fill=1)
        # 28 Nov (her request: not just a solid block): one cell per skill, so the bar counts as well as shows; a thin
        # white highlight along the top of the filled cells gives it some depth without a gradient that greys out.
        gap = min(1.2, max(0.6, w / (total * 14)))          # a hairline between cells, never more
        cell_w = (w - gap * (total - 1)) / total
        for i in range(total):
            x = i * (cell_w + gap)
            if i < self.have:
                shade = colors.linearlyInterpolatedColor(
                    shade_from, shade_to, 0, max(self.have - 1, 1), min(i, max(self.have - 1, 1)))
                c.setFillColor(shade)
                c.roundRect(x, 0, cell_w, h, min(r, cell_w / 2.2), stroke=0, fill=1)
                if cell_w > 6:                                # a soft top highlight: depth without a gradient
                    c.setFillColor(colors.Color(1, 1, 1, alpha=0.42))
                    c.rect(x + cell_w * 0.22, h * 0.62, cell_w * 0.56, max(0.4, h * 0.12), stroke=0, fill=1)
            else:
                c.setFillColor(colors.Color(1, 1, 1, alpha=0.55))
                c.roundRect(x, 0, cell_w, h, min(r, cell_w / 2.2), stroke=0, fill=1)
        # a nib at the right end of the filled part, so "how far" reads at a glance
        if 0 < self.have < total:
            nx = self.have * (cell_w + gap) - gap / 2
            c.setStrokeColor(colors.HexColor("#0f7a70"))
            c.setLineWidth(1.2)
            c.line(nx, -1 * mm, nx, h + 1 * mm)


class TickBox(Flowable):
    """A fillable PDF checkbox that also prints as an empty square."""
    def __init__(self, label, size=4 * mm):
        super().__init__()
        self.label = label
        self.width = self.height = size

    def draw(self):
        self.canv.acroForm.checkboxRelative(
            tooltip=self.label, x=0, y=0, size=self.width,
            checked=False, buttonStyle="check", borderWidth=0.8,
            borderColor=ACCENT, fillColor=colors.white, textColor=ACCENT,
            annotationFlags="print", fieldFlags="",
        )


def _inline(token) -> str:
    """markdown-it inline tokens -> ReportLab's small markup (bold, italic, code); links become 'text (address)'."""
    out, href = [], []
    for c in token.children or []:
        t = c.type
        if t == "text":
            out.append(escape(c.content))
        elif t == "code_inline":
            out.append(f'<font name="Courier">{escape(c.content)}</font>')
        elif t in ("softbreak", "hardbreak"):
            out.append(" " if t == "softbreak" else "<br/>")
        elif t == "strong_open":
            out.append("<b>")
        elif t == "strong_close":
            out.append("</b>")
        elif t == "em_open":
            out.append("<i>")
        elif t == "em_close":
            out.append("</i>")
        elif t == "link_open":
            href.append(c.attrs.get("href", ""))
        elif t == "link_close":
            url = href.pop() if href else ""
            if url:
                out.append(f" ({escape(url)})")
    return "".join(out)


def _is_heading(flow) -> bool:
    """A section heading is a one-row table (mark + text); everything else is body."""
    return isinstance(flow, Table) and len(getattr(flow, "_cellvalues", [])) == 1


def _generic_table(rows: list[list[str]], width: float) -> list:
    """Any other table the assistant writes: plain rows, wrapping cells, one width per column."""
    n = max(len(r) for r in rows)
    data = [[Paragraph(cell or "", S["cell"]) for cell in (r + [""] * (n - len(r)))] for r in rows]
    table = Table(data, colWidths=[width / n] * n, repeatRows=1)
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef3fc")),
        ("LINEBELOW", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    table.spaceBefore = 4
    table.spaceAfter = 6
    return [table]


_TIME = re.compile(r"\s*~?\s*(?:about\s+|around\s+)?(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*"
                   r"(min(?:ute)?s?|h(?:ou)?rs?|h|weeks?|wks?)\s*", re.I)
_PER_WEEK = re.compile(r"(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*(?:a|per|/|each)\s*week", re.I)
# 29 Nov (her review: the timeline showed hours, not weeks): the assistant writes a step as "1 week (5 h)", so the
# hours in brackets are the step's time, and weeks with their hours give the hours a week a saved plan never stored
_WEEK_HOURS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:weeks?|wks?)\s*\(\s*~?\s*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*\)", re.I)
_BRACKET_HOURS = re.compile(r"^(.*?)\s*\(\s*~?\s*(\d+(?:\.\d+)?)\s*(?:hours?|hrs?|h)\s*\)\s*$", re.I)


def parse_hours(text: str, hours_per_week: float | None = None) -> float | None:
    """A step's time in hours: '2 h' -> 2, '15 min' -> 0.25, '2-3 h' -> 2.5, '1 week' -> the hours a week. Anything
    else ('a few days', '3 days') is None: the chart is for real numbers only, so it never guesses."""
    plain = _spaces(re.sub(r"<[^>]+>", "", text or "")).strip()
    bracket = _BRACKET_HOURS.match(plain)              # "1 week (5 h)", "2 days (2 h)": the hours in brackets are the work
    if bracket and re.fullmatch(r"~?\s*\d+(?:\.\d+)?\s*[a-z]+", bracket.group(1).strip(), re.I):
        return float(bracket.group(2))
    found = _TIME.fullmatch(plain)
    if not found:
        return None
    low, high, unit = float(found.group(1)), found.group(2), found.group(3).lower()
    value = (low + float(high)) / 2 if high else low
    if unit.startswith("min"):
        return value / 60
    if unit.startswith("w"):
        return value * hours_per_week if hours_per_week else None
    return value


def _spaces(text: str) -> str:
    """The assistant writes "1 week": narrow and no-break spaces count as spaces."""
    return re.sub(r"[   ]", " ", text)


def hours_per_week_in(text: str) -> float | None:
    text = _spaces(text or "")
    found = _PER_WEEK.search(text)
    if found:
        return float(found.group(1))
    paired = _WEEK_HOURS.search(_spaces(re.sub(r"<[^>]+>", "", text or "")))   # "2 weeks (10 h)" -> 5 hours a week
    return float(paired.group(2)) / float(paired.group(1)) if paired and float(paired.group(1)) else None


def _hours_text(hours: float) -> str:
    return f"{round(hours * 60)} min" if hours < 1 else f"{round(hours, 1):g} h"


class TimelineChart(Flowable):
    """When each step happens, as one bar per step laid end to end (28 Nov, her request for more than tables).

    28 Nov, second pass (her review: "not understandable"): the chart now says what it is. The rows are named
    "Step 1…", an hour axis with ticks runs underneath, each bar carries its own duration, and a sentence under the
    chart says that the bars are laid end to end, so the total is the plan's length. With the hours a week known the
    axis is weeks instead, which answers "when will I be done". Every bar carries its time in words and the last one
    (adding it to SkillMap) is teal, so nothing depends on colour alone."""

    def __init__(self, rows, width, per_week=None):
        super().__init__()
        self.rows, self.per_week = rows, per_week
        self.total = sum(h for _, h, _ in rows)
        self.weeks = math.ceil(self.total / per_week - 1e-9) if per_week else 0
        # 29 Nov (her sketch): with the hours a week known, the weeks are columns with their names on top
        self.row_h, self.axis_h = 5.8 * mm, 6 * mm
        self.head_h = 14 * mm if per_week else 8 * mm
        self.width, self.height = width, self.head_h + len(rows) * self.row_h + self.axis_h + 1 * mm

    def draw(self):
        c, w = self.canv, self.width
        label_w = 20 * mm
        plot_w = w - label_w - 2 * mm
        span = self.weeks * self.per_week if self.per_week else self.total
        k = plot_w / max(span, 1)
        top = self.height - self.head_h
        base = self.axis_h                                   # the axis sits at the bottom
        c.saveState()
        c.setLineWidth(0.6)
        c.setStrokeColor(LINE)

        # the title, and a subtitle that says how to read it
        c.setFont(SERIF_BOLD, 12)
        c.setFillColor(ACCENT_STRONG)
        c.drawString(0, self.height - 5.0 * mm, "Timeline")
        c.setFont(SERIF, 9.5)
        c.setFillColor(MUTED)
        c.drawString(c.stringWidth("Timeline", SERIF_BOLD, 12) + 3 * mm, self.height - 5.0 * mm,
                     "each step starts where the one before it ends, "
                     + (f"at {self.per_week:g} hours a week" if self.per_week else "in hours of work"))

        # the axis: a rule with ticks, hours (or weeks) underneath
        c.setStrokeColor(LINE)
        c.line(label_w, base, label_w + plot_w, base)
        if self.per_week:
            # each week a column: every other one lightly shaded, a line between them, "Week N" on top
            col = self.per_week * k
            for i in range(self.weeks):
                x = label_w + i * col
                if i % 2 == 0:
                    c.setFillColor(colors.Color(0.93, 0.95, 0.99))
                    c.rect(x, base, col, top - base, stroke=0, fill=1)
                c.setFont(SERIF_BOLD, 9.5)
                c.setFillColor(ACCENT_STRONG)
                c.drawCentredString(x + col / 2, top + 1.6 * mm, f"Week {i + 1}")
            c.setStrokeColor(colors.Color(0.66, 0.74, 0.88))
            for i in range(self.weeks + 1):
                x = label_w + i * col
                c.line(x, base, x, top + 5.5 * mm)
            ticks = [(i * self.per_week, f"{i * self.per_week:g}h") for i in range(self.weeks + 1)]
        else:
            # whole steps only, and never past the end of the plan (a "10 h" tick outside the axis was the last bug)
            step = 2 if self.total > 6 else 1
            ticks = []
            value = 0.0
            while value <= self.total + 1e-9:
                ticks.append((value, "0" if value == 0 else _hours_text(value).replace(" ", "")))
                value += step
            # the end of the plan gets its own tick when it does not land on a whole step, so the last bar is not
            # floating past the final label
            if self.total - ticks[-1][0] > step * 0.35:
                ticks.append((self.total, _hours_text(self.total).replace(" ", "")))
        c.setFont(SERIF, 9)
        c.setFillColor(MUTED)
        for value, text in ticks:
            x = label_w + value * k
            c.line(x, base, x, base - 1.2 * mm)
            c.drawCentredString(x, base - 4.6 * mm, text)


        # vertical guides for the same ticks, very light (weeks already have their own lines)
        c.setStrokeColor(colors.Color(0.79, 0.84, 0.93, alpha=0.7))
        for value, _ in ([] if self.per_week else ticks[1:]):
            x = label_w + value * k
            c.line(x, base, x, top)

        start = 0.0
        for index, (label, hours, last) in enumerate(self.rows):
            y = top - (index + 1) * self.row_h + 1.4 * mm
            c.setFont(SERIF_BOLD, 11)
            c.setFillColor(HAVE_STRONG if last else ACCENT)
            c.drawString(0, y + 1.2 * mm, f"Step {label}" if label.isdigit() else label)
            x, bar = label_w + start * k, max(hours * k, 1.4 * mm)
            c.setFillColor(HAVE_STRONG if last else ACCENT)
            c.setStrokeColor(HAVE_STRONG if last else ACCENT_STRONG)
            c.roundRect(x, y, bar, 4.4 * mm, 1.2 * mm, stroke=1, fill=1)
            text, tw = _hours_text(hours), c.stringWidth(_hours_text(hours), SERIF, 10)
            c.setFillColor(INK)
            c.setFont(SERIF, 10)
            if x + bar + 2 * mm + tw <= label_w + plot_w:
                c.drawString(x + bar + 2 * mm, y + 1.2 * mm, text)
            else:
                c.drawRightString(x - 2 * mm, y + 1.2 * mm, text)
            start += hours
        c.restoreState()


def _timeline(rows: list[list[str]], section: str, width: float, per_week: float | None = None) -> list:
    """The timeline for a plan table, or nothing when its times can't be read as numbers (never a guessed chart)."""
    head, body = rows[0], rows[1:]
    if len(body) < 2 or len(head) < 3:
        return []
    per_week = per_week or hours_per_week_in(section) or hours_per_week_in(" ".join(" ".join(r) for r in rows))
    data = []
    for index, row in enumerate(body, start=1):
        cells = (row + [""] * len(head))[:len(head)]
        last = index == len(body) and "skillmap" in re.sub(r"<[^>]+>", "", " ".join(cells[:2])).lower()
        hours = parse_hours(cells[2], per_week)
        if (not hours or hours <= 0) and last:
            # 29 Nov (her real plan): the closing "Add it to SkillMap" row sometimes has its time in another column
            hours = next((h for h in (parse_hours(c, per_week) for c in cells) if h and h > 0), None)
        if not hours or hours <= 0:
            return []
        data.append(("SkillMap" if last else str(index), hours, last))
    chart = TimelineChart(data, width, per_week)
    total = sum(h for _, h, _ in data)
    summary = f"About {_hours_text(total)} in all"
    if per_week:
        summary += f": roughly {chart.weeks} week{'s' if chart.weeks != 1 else ''} at {per_week:g} hours a week"
    return [Spacer(1, 12), chart, Spacer(1, 3), Paragraph(escape(summary + "."), S["info"]), Spacer(1, 6)]


def _steps(rows: list[list[str]], width: float) -> list:
    """The plan's steps as blocks instead of a five-column grid: number on the left, the action beside it, the tick box
    at the right edge, and one quiet line under it for the time and what "done" looks like. Blocks cannot fall out of
    line the way narrow table columns do, and they read in one pass on paper."""
    head, body = rows[0], rows[1:]
    out = []
    tick_w = 9 * mm
    num_w = 9 * mm
    indent = num_w + tick_w            # the time / "Done when" line lines up under the action text
    for index, row in enumerate(body, start=1):
        cells = (row + [""] * len(head))[:len(head)]
        label = (cells[0] or str(index)).strip()
        what = (cells[1] if len(cells) > 1 else "").strip()
        time = (cells[2] if len(cells) > 2 else "").strip()
        when = (cells[3] if len(cells) > 3 else "").strip()
        last = index == len(body) and "skillmap" in label.lower()
        row_style = S["last"] if last else S["cell"]
        # 28 Nov (audit): the last step drew a literal check mark, which Helvetica cannot print (a broken glyph on
        # every plan). It is now drawn like the section marks (lines and arcs), so no font is needed to show it.
        number = Glyph("check", size=4.6 * mm) if last else Paragraph(escape(label), S["step"])
        # 28 Nov: the tick box now sits right after the number, next to its step, instead of at the far right edge
        block = Table([[number,
                        TickBox(f"Mark step {label} as done", size=5 * mm),
                        Paragraph(what, row_style)]],
                      colWidths=[num_w, tick_w, width - indent])
        block.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("TOPPADDING", (1, 0), (1, 0), 1),
        ]))
        # a little colour, only where it helps scanning, and always with words: the time in accent blue, "Done when:"
        # in dark grey, the condition itself in ink; "START HERE" is a word, not just a hue.
        parts = []
        if index == 1:
            parts.append('<font color="#1d469f"><b>START HERE</b></font>')
        if time:
            parts.append(f'<font color="#1d469f"><b>{time}</b></font>')
        if when:
            parts.append(f'<font color="#374151">Done when:</font> <font color="#16142b">{when}</font>')
        meta = "&nbsp;&nbsp;·&nbsp;&nbsp;".join(parts)
        meta_style = ParagraphStyle("stepmeta_in", parent=S["stepmeta"], leftIndent=indent)
        lead = [Spacer(1, 7)] if index == 1 else [Spacer(1, 9), HRFlowable(width="100%", thickness=0.6, color=LINE,
                                                                          spaceBefore=0, spaceAfter=5)]
        out.append(KeepTogether(lead + [block, Spacer(1, 1), Paragraph(meta, meta_style), Spacer(1, 2)]))
    return out


def _inline_md(text: str) -> str:
    """Plain text with **bold** and `code` turned into the PDF's own markup, for a step's action.
    Done by hand rather than with a regex: the replacement strings must not be read as back references."""
    text = escape(text)
    while "`" in text:
        head, _, rest = text.partition("`")
        code, sep, tail = rest.partition("`")
        if not sep:
            break
        text = head + '<font face="Courier">' + code + "</font>" + tail
    while "**" in text:
        head, _, rest = text.partition("**")
        bold, sep, tail = rest.partition("**")
        if not sep:
            break
        text = head + "<b>" + bold + "</b>" + tail
    return text


def _plain(tokens) -> str:
    """One list item's text with its links kept as [title](url), so the resources table can split them."""
    for token in tokens:
        if token.type != "inline":
            continue
        out, in_link, href = "", False, ""
        for child in token.children or []:
            if child.type == "link_open":
                out += "["
                in_link = True
                href = child.attrGet("href") or ""      # the address sits on link_open, not on link_close
            elif child.type == "link_close":
                out += "](" + href + ")"
                in_link = False
            elif child.type == "code_inline":
                out += "`" + child.content + "`"
            elif child.type in ("text", "html_inline") and not (in_link and child.type == "html_inline"):
                out += child.content
        return out.strip()
    return ""


def _resources_table(items: list[str] | list[list[str]], width: float) -> Table:
    """The Resources section as a table (her review: a title with its long address in the same cell ran off the line):
    the name, what it covers, and the address in its own narrow column, which wraps instead of overflowing."""
    rows = [[Paragraph("Resource", S["thead"]), Paragraph("What it covers", S["thead"]), Paragraph("Address", S["thead"])]]
    for item in items:
        if isinstance(item, list):          # a markdown table row: | Resource | What it covers |
            name, url, note = _split_resource(item[0] if item else "")
            given = (item[1] if len(item) > 1 else "").strip()
            note = " ".join(x for x in (note, given) if x).strip() or note
        else:
            name, url, note = _split_resource(item)
        rows.append([Paragraph(escape(name), S["res"]),
                     Paragraph(escape(note), S["cell"]),   # justified cells in a narrow column leave rivers
                     Paragraph(escape(url), S["url"])])
    table = Table(rows, colWidths=[width * 0.27, width * 0.44, width * 0.29], repeatRows=1)
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef3fc")),
        ("LINEBELOW", (0, 0), (-1, -1), 0.6, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    table.spaceBefore = 4
    table.spaceAfter = 8
    return table


def _split_resource(item: str) -> tuple[str, str, str]:
    """'**FastAPI Tutorial** – https://… | Parts 1-3 …' -> (name, url, note). Understands bold names, [name](url)
    links, and a bare address in the text, so every shape the assistant writes lands in the right column."""
    text = (item or "").strip()
    name, url, note = text, "", ""
    if text.startswith("[") and "](" in text:
        name, rest = text[1:].split("](", 1)
        url, _, note = rest.partition(")")
    else:
        found = re.search(r"https?://[^\s)|]+", text)
        if found:
            url = found.group(0).rstrip(".,;)")
            name = (text[:found.start()] + text[found.end():]).strip()
    for dash in ("—", "–", " - "):
        if dash in name:
            head, _, tail = name.partition(dash)
            name, note = head, (tail + (" " + note if note else ""))
            break
    name = re.sub(r"<[^>]+>", "", name)                 # markup from the table path
    name = re.sub(r"\*\*", "", name)                    # bold markers from the list path
    note = re.sub(r"^[\s\-–—:]+", "", note)             # a dash or colon between the title and its description
    return name.strip(" .;*"), url.strip(), note.strip(" .;*")


def one_line(parts, width, sizes=(12, 11.5, 11, 10.5, 10, 9.6)):
    """The For / Goal / Job line on one line. Bold labels; if it does not fit the page width the size steps down
    (12 → 9.6 pt) and only as a last resort the job title is trimmed — a wrapped header looks like a mistake."""
    from reportlab.pdfbase.pdfmetrics import stringWidth

    def build(cut=None):
        segs = []
        for index, (label, value) in enumerate(parts):
            value = value or ""
            if cut and index == len(parts) - 1 and len(value) > cut:
                value = value[:cut].rstrip(" ,;·-") + "…"
            segs.append(f"<b>{label}:</b> {escape(value)}")
        return " · ".join(segs)

    def fits(markup, size):
        plain = markup.replace("<b>", "").replace("</b>", "")
        return stringWidth(plain, SERIF, size) * 1.03 <= width

    for size in sizes:
        text = build()
        if fits(text, size):
            return text, size
    for cut in range(64, 15, -4):
        text = build(cut)
        if fits(text, sizes[-1]):
            return text, sizes[-1]
    return build(24), sizes[-1]


def plan_flowables(markdown: str, width: float, skip_title: bool = True, per_week: float | None = None) -> list:
    """The plan's Markdown as PDF blocks, in order."""
    return _blocks(MD.parse(markdown or ""), width, skip_title, per_week=per_week)


def _blocks(tokens, width, skip_title=False, *, in_list=False, per_week=None):
    out, i = [], 0
    section = ""          # the heading the following blocks belong to (27 Nov: "Resources" gets a table)
    next_number = 1
    first_heading = True
    while i < len(tokens):
        t = tokens[i]
        if t.type not in ("fence", "code_block", "ordered_list_open"):
            next_number = 1
        if t.type == "heading_open":
            text = _inline(tokens[i + 1])
            section = (tokens[i + 1].content or "").strip() if not skip_title or not first_heading else section
            if not (skip_title and first_heading and tokens[i + 1].content.lower().startswith("learning plan")):
                kind = mark_for(tokens[i + 1].content)
                head = Table([[Glyph(kind) if kind else "", Paragraph(text, S["h"])]],
                             colWidths=[5.5 * mm, width - 5.5 * mm] if kind else [0, width])
                head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                          ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                          ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                                          ("BOTTOMPADDING", (0, 0), (-1, 0), 0)]))
                # 27 Nov: the heading is a one-row table, so the Paragraph's own spaceBefore is ignored — the gap has to
                # be set on the table itself, or sections run into each other exactly as she saw.
                head.spaceBefore = 0 if first_heading else 26
                head.spaceAfter = 2
                out += [head, HRFlowable(width="100%", thickness=0.8, color=LINE, spaceBefore=0, spaceAfter=6)]
            first_heading = False
            i += 3
        elif t.type in ("fence", "code_block"):          # a command block: monospace, wrapped like any text
            out.append(Preformatted(t.content.rstrip("\n"), S["code"], maxLineLength=64))
            i += 1
        elif t.type == "paragraph_open":
            out.append(Paragraph(_inline(tokens[i + 1]), S["body" if in_list else "prose"]))
            i += 3
        elif t.type in ("bullet_list_open", "ordered_list_open") and "resource" in section.lower():
            # 27 Nov (her review): the resources read as a list of title + long address in one cell; as a table they line
            # up, and the address has a column of its own that wraps.
            raw, j = [], i + 1
            while tokens[j].type == "list_item_open":
                item_end, depth = j + 1, 1
                while depth:
                    kind = tokens[item_end].type
                    depth += (kind == "list_item_open") - (kind == "list_item_close")
                    item_end += 1
                raw.append(_plain(tokens[j + 1:item_end - 1]))
                j = item_end
            out.append(_resources_table(raw, width))
            i = j + 1
        elif t.type in ("bullet_list_open", "ordered_list_open"):
            items, j = [], i + 1
            while tokens[j].type == "list_item_open":
                item_end, depth = j + 1, 1
                while depth:
                    kind = tokens[item_end].type
                    depth += (kind == "list_item_open") - (kind == "list_item_close")
                    item_end += 1
                blocks = _blocks(tokens[j + 1:item_end - 1], max(1, width - 12), in_list=True)
                items.append(ListItem(blocks or [Paragraph("", S["body"])], leftIndent=12))
                j = item_end
            ordered = t.type == "ordered_list_open"
            start = int(t.attrGet("start") or next_number) if ordered else None
            if ordered:
                next_number = start + len(items)
            out.append(ListFlowable(items, bulletType="1" if ordered else "bullet", start=start,
                                    bulletFontSize=8 if not ordered else 9.5, leftIndent=12))
            i = j + 1
        elif t.type == "table_open":
            rows, row, j = [], None, i
            while tokens[j].type != "table_close":
                tj = tokens[j]
                if tj.type == "tr_open":
                    row = []
                elif tj.type == "tr_close":
                    rows.append(row)
                elif tj.type == "inline":
                    row.append(_inline(tj))
                j += 1
            if rows:
                first = " ".join(rows[0]).lower() if rows[0] else ""
                if "resource" in first:
                    out.append(_resources_table(rows[1:], width))
                elif "step" in first:
                    # 28 Nov: the steps come first and the timeline closes the section, so the page fills and the
                    # chart can never push a heading into an empty page of its own
                    out += _steps(rows, width) + _timeline(rows, section, width, per_week)
                else:
                    out.extend(_generic_table(rows, width))
            i = j + 1
        else:
            i += 1
    return out


# 13 Oct (her first real PDF showed "data■heavy", "step■by■step"): the model writes non-breaking hyphens and thin
# spaces, which the PDF's built-in Helvetica can't draw. They are swapped for plain ones before printing.
_PLAIN = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2212": "-", "\u00ad": "",
                        "\u00a0": " ", "\u2007": " ", "\u2009": " ", "\u200a": " ", "\u202f": " ",
                        "\u200b": "", "\u2060": "", "\ufeff": "", "\u2264": "<=", "\u2265": ">=",
                        "\u2192": "->", "\u2190": "<-", "\u2713": "v", "\u2714": "v"})


def plain_text(text: str) -> str:
    return (text or "").translate(_PLAIN)


_SPOT = re.compile(r"[\*_]*\bspot(?:\s+it)?\s*:[\*_]*\s*", re.I)
_FIX = re.compile(r"[\*_]*\bfix\s*:[\*_]*\s*", re.I)

_ITEM = re.compile(r"\s*(\d+\.)\s+")


def split_spot_fix(markdown: str) -> str:
    """28 Nov (her request): in "Common mistakes", the "Spot" and "Fix" parts become their own indented lines.

    Works on every shape the assistant writes — one paragraph ("… Spot: … Fix: …"), italic labels on their own lines
    ("*Spot:* … *Fix:* …"), or already-nested sub-bullets — and it runs when the PDF is built, so plans saved before
    the prompt changed get the same layout.
    """
    lines = (markdown or "").splitlines()
    out, index = [], 0
    while index < len(lines):
        line = lines[index]
        marker = _ITEM.match(line)
        if not marker:
            out.append(line)
            index += 1
            continue
        block, index = [line], index + 1
        while index < len(lines) and lines[index].strip() and not _ITEM.match(lines[index]):
            block.append(lines[index])
            index += 1
        joined = " ".join(part.strip() for part in block)
        spot = _SPOT.search(joined)
        if not spot:
            out.extend(block)
            continue
        head = joined[marker.end():spot.start()].strip(" .;-")
        rest = joined[spot.end():]
        fix = _FIX.search(rest)
        spot_text = (rest[:fix.start()] if fix else rest).strip(" .;-")
        fix_text = (rest[fix.end():] if fix else "").strip(" .;-")
        out.append(marker.group(1) + " " + head)
        if spot_text:
            out.append("   - **Spot it:** " + spot_text)
            if not spot_text.endswith("."):
                out[-1] += "."
        if fix_text:
            out.append("   - **Fix:** " + fix_text)
            if not fix_text.endswith("."):
                out[-1] += "."
    return chr(10).join(out)


def build_pdf(markdown: str, *, student: str, goal: str | None, job: str | None, have: list[str],
              missing: list[str], skill: str | None, today: date | None = None,
              per_week: float | None = None) -> bytes:
    today = today or date.today()
    markdown, student, skill = plain_text(markdown), plain_text(student), plain_text(skill) if skill else skill
    markdown = split_spot_fix(markdown)
    goal, job = plain_text(goal) if goal else goal, plain_text(job) if job else job
    have, missing = [plain_text(x) for x in have], [plain_text(x) for x in missing]
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm,
                            bottomMargin=15 * mm, title=f"Learning plan: {skill or 'your skill'}", author="SkillMap")
    day = f"{today.day} {today.strftime('%b %Y')}"
    story = [Paragraph(f"SkillMap · Learning plan · {day}", S["meta"]),
             Paragraph(escape(f"Learning plan: {skill}" if skill else "Learning plan"), S["title"])]
    # 28 Nov (her request): bold labels and the three facts on ONE line — the size steps down to fit, the job title
    # is trimmed only if nothing else works
    parts = [("For", student)] + ([("Goal", goal)] if goal else []) + ([("Job", job)] if job else [])
    who, who_pt = one_line(parts, doc.width)
    story.append(Paragraph(who, ParagraphStyle("who", parent=S["info"], fontSize=who_pt, leading=who_pt + 3)))
    # 27 Nov (her review: "You already have: ... Missing for this job: ... You already have 2 of 3 of this ad's
    # skills" said it three times): the trail shows how far along she is, one line says what is left.
    if have or missing:
        total = len(have) + len(missing)
        # 28 Nov (her question: is the sentence necessary?): the bar already shows the count, and the plan's own title
        # names the skill being learnt, so the caption says only what the picture cannot: the number in words.
        line = f"{len(have)} of {total} of this ad's skills already on your profile"
        # 27 Nov (her review): the bar on the left, the sentence to its right, both on one line
        bar_w = doc.width * 0.34
        gap_w = 6 * mm
        row = Table([[GapBar(len(have), len(missing), bar_w), Paragraph(escape(line + "."), S["caption"])]],
                    colWidths=[bar_w + gap_w, doc.width - bar_w - gap_w])
        row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                 ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                 ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]))
        story += [Spacer(1, 6), row, Spacer(1, 12)]      # 28 Nov: the intro paragraph sat on the bar's line
    else:
        story.append(Spacer(1, 4))
    # 27 Nov: a whole section kept together pushed short plans onto a second page with a nearly empty first one, so
    # only each step block is kept together (see _steps); sections flow and fill the page.
    # 28 Nov: a section heading must not be left alone at the foot of a page with its content overleaf. The heading,
    # its rule and the first block under it travel together; everything else flows normally.
    flows = plan_flowables(markdown, doc.width, per_week=per_week)
    index = 0
    while index < len(flows):
        flow = flows[index]
        if _is_heading(flow):
            group = [flow]
            index += 1
            while index < len(flows) and len(group) < 2 and not _is_heading(flows[index]):
                group.append(flows[index])
                index += 1
            story.append(KeepTogether(group))
        else:
            story.append(flow)
            index += 1
    story += [Spacer(1, 4), KeepTogether([HRFlowable(width="100%", thickness=0.6, color=LINE, spaceAfter=3),
                                           Paragraph(escape(DISCLAIMER), S["note"])])]

    def footer(canvas, d):
        canvas.saveState()
        canvas.setFont(SERIF, 10)
        canvas.setFillColor(ACCENT)
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {d.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
