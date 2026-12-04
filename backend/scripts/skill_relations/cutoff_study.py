"""
Cut-off study for the final relationship model (4 Dec, supervisor asked how accuracy could be raised).

The app says "you have it" when the model's p_satisfies >= RELATION_CUTOFF (0.6). A higher cut-off gives fewer false
"has it" but also misses more real ones. This script checks every cut-off from 0.50 to 0.95:

  1. CHOOSE on the spent sets v1, v2, v3 only (the same rule as choose_cutoff.py: best mean population-weighted
     "has it" F1, majority labels). The blind set v4 plays no part in the choice.
  2. REPORT the chosen cut-off on v4 once. The v4 rows for the other cut-offs are printed for the sensitivity chart
     only; they are marked "not used to choose".

The model runs once per set; its scores are saved (scored_v*.csv), and --scored reuses them without the model.

Usage (from backend/, venv active):
  python scripts/skill_relations/cutoff_study.py
  python scripts/skill_relations/cutoff_study.py --scored ../docs/evidence/relation_model/cutoff_study   (no model run)
Output: docs/evidence/relation_model/cutoff_study/ (cutoffs.csv, summary.md, chart.svg, scored_v1..v4.csv)
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.append(".")
sys.path.append(os.path.dirname(__file__))
from evaluate_reference import SETS, weighted_has  # noqa: E402

FINAL = "data/relation_model_esco_onet_v1_skillmap_v2_soft_skillmap_v3_soft_nli-deberta-v3-base_rw3x20_noextend"
SPENT, BLIND = ["v1", "v2", "v3"], "v4"
CUTOFFS = [round(c, 2) for c in np.arange(0.50, 0.951, 0.05)]


def plain_has(df: pd.DataFrame, truth: str, cut: float) -> dict:
    """'Has it' on the pairs as they are (not weighted): precision, recall, F1, false 'has it', yes/no accuracy."""
    s = df[df[truth].notna() & (df[truth] != "")]
    t, h = s[truth] == "SATISFIES", s.p_satisfies >= cut
    tp, fp, fn = int((t & h).sum()), int((~t & h).sum()), int((t & ~h).sum())
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"n": len(s), "precision": round(p, 3), "recall": round(r, 3),
            "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0, "false_has": fp,
            "yes_no_accuracy": round(float((t == h).mean()), 3)}


def load(args) -> dict:
    sets = {}
    for name in SPENT + [BLIND]:
        cached = os.path.join(args.scored or args.out, f"scored_{name}.csv")
        if args.scored:
            sets[name] = pd.read_csv(cached)
            continue
        from evaluate_reference import model_predict
        df = pd.read_csv(SETS[name])
        df = df[df.label3_majority.notna() & (df.label3_majority != "")].reset_index(drop=True)
        _, p = model_predict(df.a.astype(str).tolist(), df.b.astype(str).tolist(), args.model)
        df["p_satisfies"] = p[:, 0].round(6)
        df.to_csv(cached, index=False, encoding="utf-8")
        sets[name] = df
        print(f"{name}: {len(df)} pairs scored", flush=True)
    return sets


def chart(rows: list[dict], chosen: float, path: str) -> None:
    """Two lines over the cut-offs: mean weighted F1 on v1-v3 (used to choose) and weighted F1 on v4 (blind)."""
    W, H, L, R, T, B = 640, 340, 56, 20, 40, 48
    x = lambda c: L + (c - 0.5) / 0.45 * (W - L - R)          # noqa: E731
    y = lambda v: T + (1 - v) * (H - T - B)                    # noqa: E731
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Arial" font-size="12">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           f'<text x="{L}" y="22" font-size="14" font-weight="700" fill="#1f2937">"Has it" F1 by cut-off (population-weighted)</text>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v)}" y2="{y(v)}" stroke="#e5e7eb"/>'
                   f'<text x="{L - 8}" y="{y(v) + 4}" text-anchor="end" fill="#6b7280">{v:.2f}</text>')
    for c in CUTOFFS:
        out.append(f'<text x="{x(c)}" y="{H - B + 18}" text-anchor="middle" fill="#6b7280">{c:.2f}</text>')
    out.append(f'<text x="{(L + W - R) / 2}" y="{H - 8}" text-anchor="middle" fill="#374151">cut-off (p_satisfies)</text>')
    out.append(f'<line x1="{x(chosen)}" x2="{x(chosen)}" y1="{T}" y2="{H - B}" stroke="#9ca3af" stroke-dasharray="4 3"/>'
               f'<text x="{x(chosen) + 4}" y="{T + 12}" fill="#374151">chosen {chosen:.2f}</text>')
    for key, colour, dash in (("spent_w_f1", "#2557c4", ""), ("blind_w_f1", "#e9795a", ' stroke-dasharray="6 4"')):
        pts = " ".join(f"{x(r['cutoff']):.1f},{y(r[key]):.1f}" for r in rows)
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="2.5"{dash}/>')
        out += [f'<circle cx="{x(r["cutoff"]):.1f}" cy="{y(r[key]):.1f}" r="3" fill="{colour}"/>' for r in rows]
    for i, (colour, label) in enumerate((("#2557c4", "v1-v3 mean (used to choose)"), ("#e9795a", "v4 blind (not used to choose)"))):
        lx = W - R - 230
        out.append(f'<rect x="{lx}" y="{T + 2 + i * 18}" width="14" height="4" fill="{colour}"/>'
                   f'<text x="{lx + 20}" y="{T + 8 + i * 18}" fill="#374151">{label}</text>')
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=FINAL)
    ap.add_argument("--scored", help="folder with scored_v1..v4.csv from an earlier run (skips the model)")
    ap.add_argument("--out", default="../docs/evidence/relation_model/cutoff_study")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    sets = load(args)

    rows = []
    for c in CUTOFFS:
        spent = [weighted_has(sets[n], "label3_majority", sets[n].p_satisfies >= c) for n in SPENT]
        b = sets[BLIND]
        maj, una = plain_has(b, "label3_majority", c), plain_has(b, "label3_unanimous", c)
        rows.append({"cutoff": c,
                     "spent_w_precision": round(float(np.mean([s["precision"] for s in spent])), 4),
                     "spent_w_recall": round(float(np.mean([s["recall"] for s in spent])), 4),
                     "spent_w_f1": round(float(np.mean([s["f1"] for s in spent])), 4),
                     "blind_w_f1": weighted_has(b, "label3_majority", b.p_satisfies >= c)["f1"],
                     **{f"v4_majority_{k}": v for k, v in maj.items()},
                     **{f"v4_unanimous_{k}": v for k, v in una.items()}})
    chosen = max(rows, key=lambda r: r["spent_w_f1"])["cutoff"]       # first best: ties keep the lower cut-off
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "cutoffs.csv"), index=False, encoding="utf-8")
    chart(rows, chosen, os.path.join(args.out, "chart.svg"))

    r = next(x for x in rows if x["cutoff"] == chosen)
    lines = ["# Cut-off study (final model, run 6)", "",
             f"Chosen on v1-v3 only (best mean population-weighted \"has it\" F1, majority labels): **{chosen}**.",
             "v4 (blind) did not take part in the choice; its rows below are for the sensitivity chart only.", "",
             "| Cut-off | v1-v3 mean P / R / F1 (weighted) | v4 majority P / R / F1 | v4 false has it | v4 yes/no accuracy | v4 unanimous P / R / F1 |",
             "|---|---|---|---|---|---|"]
    for x in rows:
        mark = " **(chosen)**" if x["cutoff"] == chosen else ""
        lines.append(f"| {x['cutoff']:.2f}{mark} | {x['spent_w_precision']:.3f} / {x['spent_w_recall']:.3f} / {x['spent_w_f1']:.3f}"
                     f" | {x['v4_majority_precision']:.3f} / {x['v4_majority_recall']:.3f} / {x['v4_majority_f1']:.3f}"
                     f" | {x['v4_majority_false_has']} of {x['v4_majority_n']} | {x['v4_majority_yes_no_accuracy']:.3f}"
                     f" | {x['v4_unanimous_precision']:.3f} / {x['v4_unanimous_recall']:.3f} / {x['v4_unanimous_f1']:.3f} |")
    lines += ["", f"At the chosen cut-off on v4 (majority labels, n = {r['v4_majority_n']}): \"has it\" precision "
              f"{r['v4_majority_precision']:.3f}, recall {r['v4_majority_recall']:.3f}, {r['v4_majority_false_has']} false "
              f"\"has it\", yes/no accuracy {r['v4_majority_yes_no_accuracy']:.3f}. Unanimous labels (n = {r['v4_unanimous_n']}): "
              f"precision {r['v4_unanimous_precision']:.3f}, recall {r['v4_unanimous_recall']:.3f}."]
    with open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
