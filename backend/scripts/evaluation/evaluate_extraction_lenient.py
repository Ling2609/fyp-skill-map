"""
Skill extraction: a second, lenient score and an error breakdown (29 Nov 2026, report Chapter 5)
================================================================================================
The strict scores (scores_checked.txt, module_prompt_v2/scores.txt) count a skill as found only when the extractor and
the answer key name it the same way after the usual tidying (evaluate_job_skill_extraction.plain). So "MQTT protocol
usage" against an answer of "MQTT" is BOTH a wrong extra and a miss. This script keeps the strict score as the main
result and adds, on the same frozen data (nothing is extracted or labelled again, no AI is called):

1. A LENIENT score. The rule was fixed before running it (and is not tuned afterwards):
   inside the same ad / module, an extra and a miss are the same skill when, after plain():
     (a) the words of one are all among the words of the other ("mqtt" in "mqtt protocol usage"), the shorter one
         having at least one word that is not a generic word; or
     (b) one is the initials of the other ("IAM" / "identity and access management").
   Each extra pairs with at most one miss (closest pairs first). A pair counts as found (TP) instead of FP + FN.
   Reported with 95% bootstrap CIs over ads / modules, next to the strict score.

2. An ERROR BREAKDOWN of what is left (job ads, with the checker, as in the app), by plain text rules only:
   extras  - "same skill, other words" (paired by the rule above)
           - "in the ad, not in the answer key": the ad names it (found / all its words in one sentence)
           - "partly in the ad": some of its words are in one sentence
           - "not in the ad": none of its words are
   misses  - "same skill, other words" (paired)
           - "named tool or language" (a single product/language name, e.g. "Docker", "R")
           - "other skill"
   errors_breakdown.csv has every row with the ad sentence, and 20 random rows marked for the author to check
   (column author_agrees: fill in yes / no; the share agreeing goes in the report as the breakdown's accuracy).

Usage (backend/, venv on; reads docs/evidence, writes there):
  python scripts/evaluation/evaluate_extraction_lenient.py
Writes docs/evidence/job_skill_extraction/{lenient_scores.txt, errors_breakdown.csv, errors_breakdown.txt}
and    docs/evidence/module_prompt_v2/lenient_scores.txt
"""
import csv
import json
import os
import random
import re
import sys
from collections import Counter

sys.path.append(".")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import evaluate_job_skill_extraction as e1  # noqa: E402
import evaluate_spacy_baseline as sb  # noqa: E402

JOBS = "../docs/evidence/job_skill_extraction"
MODS = "../docs/evidence/module_prompt_v2"
GENERIC = {"skill", "skills", "knowledge", "experience", "basic", "basics", "advanced", "and", "of", "the", "for", "with",
           "in", "a", "to", "development", "management", "usage", "use", "using", "application", "applications"}


def load(folder, name):
    with open(os.path.join(folder, name), encoding="utf-8") as f:
        return json.load(f)


def wordset(name: str) -> set[str]:
    return {w for w in re.split(r"[\s/\-]+", e1.plain(name)) if w}


def initials(name: str) -> str:
    return "".join(w[0] for w in re.split(r"[\s/\-]+", name.lower()) if w and w not in GENERIC)


def same_skill(a: str, b: str) -> bool:
    """The lenient rule (fixed before the run): word containment, or initials."""
    wa, wb = wordset(a), wordset(b)
    small, big = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    if small and small - GENERIC and small <= big:
        return True
    for short, long_ in ((a, b), (b, a)):
        s = re.sub(r"[^a-z0-9]", "", short.lower())
        if 2 <= len(s) <= 6 and " " not in short.strip() and len(long_.split()) >= 2 and s == initials(long_):
            return True
    return False


def pair_up(extras: list[str], misses: list[str]) -> list[tuple[str, str]]:
    """One-to-one pairs under the lenient rule, the pairs sharing the most words first."""
    cands = sorted(((len(wordset(x) & wordset(m)), x, m) for x in extras for m in misses if same_skill(x, m)), reverse=True)
    used_x, used_m, pairs = set(), set(), []
    for _, x, m in cands:
        if x not in used_x and m not in used_m:
            used_x.add(x)
            used_m.add(m)
            pairs.append((x, m))
    return pairs


def lenient(rows: list[dict]) -> tuple[list[dict], list[list[tuple[str, str]]]]:
    """Strict rows (sb.counts) -> lenient rows: each pair moves from fp + fn to tp."""
    out, all_pairs = [], []
    for r in rows:
        pairs = pair_up(r["fp"], r["fn"])
        px, pm = {x for x, _ in pairs}, {m for _, m in pairs}
        fp, fn = [x for x in r["fp"] if x not in px], [m for m in r["fn"] if m not in pm]
        out.append({**r, "tp": r["tp"] + len(pairs), "fp": fp, "fn": fn, "fp_n": len(fp), "fn_n": len(fn)})
        all_pairs.append(pairs)
    return out, all_pairs


def table(title: str, strict: list[dict], loose: list[dict], pairs) -> list[str]:
    strict_ci, loose_ci = sb.with_ci(strict), sb.with_ci(loose)
    d = sb.paired(strict, loose)
    def fmt(m):
        return "".join(f"{m[k]['value']:>8.3f} ({m[k]['ci95'][0]:.3f}-{m[k]['ci95'][1]:.3f})" for k in ("precision", "recall", "f1"))
    n = sum(len(p) for p in pairs)
    lines = [title, "", f"{'':<9} {'precision':>21} {'recall':>21} {'F1':>21}",
             f"{'strict':<9} {fmt(strict_ci)}", f"{'lenient':<9} {fmt(loose_ci)}", "(95% CI, bootstrap over items)", "",
             f"{n} extra/miss pairs judged the same skill by the lenient rule, e.g.:"]
    examples = [p for ps in pairs for p in ps][:12]
    lines += [f"  extracted \"{x}\"  =  answer key \"{m}\"" for x, m in examples]
    lines += ["", "Lenient minus strict, paired 95% CI: " + ", ".join(
        f"{k} {d[k]['diff']:+.3f} ({d[k]['ci95'][0]:+.3f} to {d[k]['ci95'][1]:+.3f})" for k in ("precision", "recall", "f1"))]
    return lines


def is_tool(name: str) -> bool:
    """A single product or language name ("Docker", "R", "C#", "Node.js"), not a phrase."""
    n = name.strip()
    return len(n.split()) == 1 and (n[:1].isupper() or any(c in n for c in "#+.")) and n.lower() not in GENERIC


def jobs():
    ads, key = load(JOBS, "ads.json"), load(JOBS, "answer_key.json")
    checked = load(JOBS, "checked_skills.json")
    pred = {r: v["skills"] for r, v in checked.items()}            # with the checker, as in the app
    strict = sb.counts(ads, key, pred)
    loose, pairs = lenient(strict)
    lines = table(f"Job-ad skill extraction (with the checker), {len(ads)} ads, "
                  f"{sum(len(key[a['job_ref']]) for a in ads)} answer-key skills: strict vs lenient", strict, loose, pairs)

    # the breakdown of every strict error
    text = {a["job_ref"]: a["text"] for a in ads}
    rows = []
    for a, r, ps in zip(ads, strict, pairs):
        px = {x: m for x, m in ps}
        pm = {m: x for x, m in ps}
        for x in r["fp"]:
            where, sent = e1.where_in_ad(x, text[a["job_ref"]])
            kind = ("same skill, other words" if x in px else
                    "in the ad, not in the answer key" if where in ("found", "words found") else
                    "partly in the ad" if where == "partly" else "not in the ad")
            rows.append({"job_ref": a["job_ref"], "title": a["title"], "error": "extra", "skill": x, "kind": kind,
                         "pair": px.get(x, ""), "ad_sentence": sent[:240], "author_agrees": ""})
        for m in r["fn"]:
            kind = "same skill, other words" if m in pm else "named tool or language" if is_tool(m) else "other skill"
            rows.append({"job_ref": a["job_ref"], "title": a["title"], "error": "miss", "skill": m, "kind": kind,
                         "pair": pm.get(m, ""), "ad_sentence": e1.where_in_ad(m, text[a["job_ref"]])[1][:240], "author_agrees": ""})
    for i in random.Random(29).sample(range(len(rows)), min(20, len(rows))):
        rows[i]["author_agrees"] = "CHECK"                         # the author writes yes / no over CHECK
    with open(os.path.join(JOBS, "errors_breakdown.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    summary = ["", "Breakdown of the strict errors (rules, no AI; every row in errors_breakdown.csv):"]
    for kind_of in ("extra", "miss"):
        part = [r for r in rows if r["error"] == kind_of]
        summary.append(f"  {kind_of}{'es' if kind_of == 'miss' else 's'} ({len(part)}):")
        for k, n in Counter(r["kind"] for r in part).most_common():
            summary.append(f"    {k:<36} {n:>4}  ({n / len(part):.0%})")
    summary.append("  20 rows are marked CHECK in errors_breakdown.csv: write yes / no in author_agrees, and report the share.")
    with open(os.path.join(JOBS, "lenient_scores.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(os.path.join(JOBS, "errors_breakdown.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(summary) + "\n")
    print("\n".join(lines + summary))


def modules():
    mods, key, ext = load(MODS, "modules.json"), load(MODS, "answer_key.json"), load(MODS, "module_extractions.json")
    pred = {m["job_ref"]: ext[m["job_ref"]]["v2"]["skills"] for m in mods}   # prompt v2, the one the app uses
    strict = sb.counts(mods, key, pred)
    loose, pairs = lenient(strict)
    lines = table(f"Module skill extraction (prompt v2), {len(mods)} modules, "
                  f"{sum(len(key[m['job_ref']]) for m in mods)} answer-key skills: strict vs lenient", strict, loose, pairs)
    with open(os.path.join(MODS, "lenient_scores.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    jobs()
    modules()
