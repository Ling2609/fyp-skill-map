"""
Report evidence for the relationship model from the scored pairs (3 Dec 2026, report objective 5)
=================================================================================================
Reads the CSV from score_pairs.py and the per-band table from compare_relation_models.py, then writes:

  metrics.csv          macro-F1 and accuracy, and "has it" precision / recall / F1 under BOTH rules:
                         - top class = SATISFIES (how compare_relation_models.py's summary counts "has it")
                         - p(SATISFIES) >= cut-off (what the app does, RELATION_CUTOFF = 0.6)
  per_band.csv         accuracy per cosine band: cosine rule, untuned model, final model
  per_band_chart.svg   that table as grouped bars (no chart library needed; Word can insert an SVG)
  false_has.csv        every false "has it" under the app's rule, with each judge's label and an empty
                       error_type column for you to fill in (the error analysis is your judgement)
  confusion_matrix.csv/.svg  what the judges said (rows) against the model's top class (columns)
  agreement.csv        Fleiss' kappa: how much the three judges agree, i.e. how reliable the labels are
  summary.md           the numbers above as tables, ready to copy into the report

Usage (backend/, venv on):
  python scripts/skill_relations/report_evidence.py
"""
import argparse
import csv
import os

from sklearn.metrics import accuracy_score, f1_score

CLASSES = ["SATISFIES", "RELATED", "NOT"]
BANDS = ["<0.55", "0.55-0.65", "0.65-0.75", "0.75-0.85"]
MODELS = [  # name in compare_relation_models.py's per_band.csv -> short label, colour (validated, colour-blind safe)
    ("SBERT cosine >= 0.7 (before the model)", "Cosine rule (before the model)", "#00b894"),
    ("Untuned nli-deberta-v3-base (zero-shot)", "Untuned DeBERTa (zero-shot)", "#f47230"),
    ("Run 6 - soft labels, 3 seeds (DeBERTa-v3) = FINAL", "Final model (3 seeds)", "#257de0"),
]
JUDGE_MAP = {"SAME": "SATISFIES", "NARROWER": "SATISFIES", "BROADER": "RELATED", "RELATED": "RELATED", "DIFFERENT": "NOT"}


def has_metrics(rows, label, rule, cutoff):
    s = [r for r in rows if r[label]]
    has = [(r["top_class"] == "SATISFIES") if rule == "top" else float(r["p_satisfies"]) >= cutoff for r in s]
    truth = [r[label] == "SATISFIES" for r in s]
    tp = sum(h and t for h, t in zip(has, truth))
    fp = sum(h and not t for h, t in zip(has, truth))
    fn = sum(t and not h for h, t in zip(has, truth))
    return {"pairs": len(s), "true_has": tp, "false_has": fp, "missed_has": fn,
            "precision": tp / (tp + fp) if tp + fp else 0.0, "recall": tp / (tp + fn) if tp + fn else 0.0,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp else 0.0}


def chart(table, path):
    W, H, L, R, T, B = 760, 420, 64, 24, 92, 72
    pw, ph = W - L - R, H - T - B
    gw, bw, gap = pw / len(BANDS), 34, 2
    def y(v):
        return T + ph * (1 - v)

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
         'font-family="Segoe UI, Arial, sans-serif" role="img">',
         '<title>Accuracy per cosine band, blind set v4</title>', f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="{L}" y="28" font-size="16" font-weight="600" fill="#191919">Accuracy per cosine band '
         '(blind set v4, majority labels, n = 132)</text>']
    lx = L
    for _, lab, col in MODELS:
        s.append(f'<rect x="{lx}" y="46" width="12" height="12" rx="2" fill="{col}"/>'
                 f'<text x="{lx + 18}" y="56" font-size="12.5" fill="#191919">{lab}</text>')
        lx += 18 + len(lab) * 6.6 + 22
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{"#bdbdbd" if v == 0 else "#ececec"}"/>'
                 f'<text x="{L - 8}" y="{y(v) + 4:.1f}" font-size="11.5" fill="#666666" text-anchor="end">{v:.2f}</text>')
    s.append(f'<text transform="translate(18 {T + ph / 2}) rotate(-90)" font-size="12" fill="#666666" '
             'text-anchor="middle">Accuracy (3 classes)</text>')
    for i, band in enumerate(BANDS):
        gx = L + gw * i + (gw - (3 * bw + 2 * gap)) / 2
        for j, (name, lab, col) in enumerate(MODELS):
            n, acc = table[(name, band)]
            x, top = gx + j * (bw + gap), y(acc)
            s.append(f'<path d="M{x:.1f},{T + ph} V{top + 4:.1f} Q{x:.1f},{top:.1f} {x + 4:.1f},{top:.1f} '
                     f'H{x + bw - 4:.1f} Q{x + bw:.1f},{top:.1f} {x + bw:.1f},{top + 4:.1f} V{T + ph}" fill="{col}">'
                     f'<title>{lab}, cosine {band}: {acc:.2f} ({n} pairs)</title></path>')
            if j == len(MODELS) - 1:   # label the final model's bars; the table under the figure has every value
                s.append(f'<text x="{x + bw / 2:.1f}" y="{top - 6:.1f}" font-size="11.5" font-weight="600" '
                         f'fill="#191919" text-anchor="middle">{acc:.2f}</text>')
        cx = L + gw * i + gw / 2
        s.append(f'<text x="{cx:.1f}" y="{T + ph + 20}" font-size="12.5" fill="#191919" text-anchor="middle">{band}</text>'
                 f'<text x="{cx:.1f}" y="{T + ph + 36}" font-size="11" fill="#666666" text-anchor="middle">'
                 f'{table[(MODELS[0][0], band)][0]} pairs</text>')
    s.append(f'<text x="{L + pw / 2}" y="{H - 10}" font-size="12" fill="#666666" text-anchor="middle">SBERT cosine '
             'similarity of the pair (the app asks the model only at 0.55 and above)</text></svg>')
    open(path, "w", encoding="utf-8").write("\n".join(s))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scored", default="../docs/evidence/relation_model/report_evidence/pairs_scored.csv")
    ap.add_argument("--per-band", default="../docs/evidence/relation_model/comparison_set4/per_band.csv")
    ap.add_argument("--cutoff", type=float, default=float(os.environ.get("RELATION_CUTOFF") or 0.6))
    ap.add_argument("--out", default="../docs/evidence/relation_model/report_evidence")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    rows = list(csv.DictReader(open(args.scored, encoding="utf-8")))
    md = [f"# Relationship model: report evidence (blind set v4, cut-off {args.cutoff})", ""]

    # 1. metrics under both rules
    md += ["## Metrics", "", "| Labels | Pairs | Macro-F1 | Accuracy | \"Has it\" rule | False has-it | Precision | Recall | F1 |",
           "|---|---|---|---|---|---|---|---|---|"]
    with open(os.path.join(args.out, "metrics.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["labels", "pairs", "macro_f1", "accuracy", "has_rule", "true_has", "false_has", "missed_has", "precision", "recall", "f1"])
        for label, name in (("label3_majority", "majority"), ("label3_unanimous", "unanimous")):
            s = [r for r in rows if r[label]]
            mf1 = f1_score([r[label] for r in s], [r["top_class"] for r in s], average="macro", labels=CLASSES)
            acc = accuracy_score([r[label] for r in s], [r["top_class"] for r in s])
            for rule, rule_name in (("top", "top class"), ("cut", f"p >= {args.cutoff} (app)")):
                m = has_metrics(rows, label, rule, args.cutoff)
                w.writerow([name, m["pairs"], f"{mf1:.3f}", f"{acc:.3f}", rule_name, m["true_has"], m["false_has"],
                            m["missed_has"], f"{m['precision']:.3f}", f"{m['recall']:.3f}", f"{m['f1']:.3f}"])
                md.append(f"| {name} | {m['pairs']} | {mf1:.3f} | {acc:.3f} | {rule_name} | {m['false_has']} | "
                          f"{m['precision']:.3f} | {m['recall']:.3f} | {m['f1']:.3f} |")

    # 2. per-band table + chart (the final model's numbers are checked against the scored pairs)
    table = {(r["model"], r["band"]): (int(r["n"]), float(r["accuracy"])) for r in csv.DictReader(open(args.per_band, encoding="utf-8"))}
    for band in BANDS:
        s = [r for r in rows if r["label3_majority"] and r["band"] == band]
        mine = sum(r["top_class"] == r["label3_majority"] for r in s) / len(s)
        if abs(mine - table[(MODELS[-1][0], band)][1]) > 0.002:
            raise SystemExit(f"per_band.csv does not match the scored pairs in band {band}: rerun compare_relation_models.py")
    with open(os.path.join(args.out, "per_band.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["cosine band", "pairs"] + [m[1] for m in MODELS])
        for band in BANDS:
            w.writerow([band, table[(MODELS[0][0], band)][0]] + [f"{table[(m[0], band)][1]:.2f}" for m in MODELS])
    md += ["", "## Accuracy per cosine band (majority labels)", "", "| Cosine band | Pairs | " + " | ".join(m[1] for m in MODELS) + " |",
           "|---|---|" + "---|" * len(MODELS)]
    md += [f"| {b} | {table[(MODELS[0][0], b)][0]} | " + " | ".join(f"{table[(m[0], b)][1]:.2f}" for m in MODELS) + " |" for b in BANDS]
    chart(table, os.path.join(args.out, "per_band_chart.svg"))

    # 3. false "has it" under the app's rule, for your error analysis
    wrong = sorted([r for r in rows if r["label3_majority"] and r["label3_majority"] != "SATISFIES"
                    and float(r["p_satisfies"]) >= args.cutoff], key=lambda r: -float(r["p_satisfies"]))
    with open(os.path.join(args.out, "false_has.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "student skill", "job skill", "cosine", "p_satisfies", "majority", "unanimous",
                    "claude", "gpt_oss", "qwen", "judges_disagree", "error_type"])
        for r in wrong:
            judges = [r["label_claude"], r["label_gpt_oss"], r["label_qwen"]]
            w.writerow([r["id"], r["a"], r["b"], r["cosine"], f"{float(r['p_satisfies']):.2f}", r["label3_majority"],
                        r["label3_unanimous"] or "-", *judges, "yes" if len({JUDGE_MAP[j] for j in judges}) > 1 else "no", ""])
    md += ["", f"## False \"has it\" at p >= {args.cutoff} (majority labels): {len(wrong)} pairs",
           "", "Listed in `false_has.csv`; fill in its error_type column."]

    # 4. confusion matrix: majority label (rows) against the model's top class (columns)
    lab = [r for r in rows if r["label3_majority"]]
    cm = {(t, p): sum(1 for r in lab if r["label3_majority"] == t and r["top_class"] == p) for t in CLASSES for p in CLASSES}
    with open(os.path.join(args.out, "confusion_matrix.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["label \\ model"] + CLASSES + ["total"])
        for t in CLASSES:
            w.writerow([t] + [cm[(t, p)] for p in CLASSES] + [sum(cm[(t, p)] for p in CLASSES)])
    md += ["", f"## Confusion matrix (majority labels, n = {len(lab)}; rows = judges, columns = model's top class)", "",
           "| Judges \\ Model | " + " | ".join(CLASSES) + " | Total |", "|---|" + "---|" * (len(CLASSES) + 1)]
    md += [f"| {t} | " + " | ".join(str(cm[(t, p)]) for p in CLASSES) + f" | {sum(cm[(t, p)] for p in CLASSES)} |" for t in CLASSES]
    confusion_chart(cm, len(lab), os.path.join(args.out, "confusion_matrix.svg"))

    # 5. agreement between the three judges (Fleiss' kappa over the 3 classes): how reliable the reference labels are
    judged = [[JUDGE_MAP[r[k]] for k in ("label_claude", "label_gpt_oss", "label_qwen")] for r in rows
              if all(r[k] in JUDGE_MAP for k in ("label_claude", "label_gpt_oss", "label_qwen"))]
    for r in rows:   # the mapping must reproduce the test set's own majority labels, or the kappa would measure something else
        js = [JUDGE_MAP.get(r[k]) for k in ("label_claude", "label_gpt_oss", "label_qwen")]
        top = max(set(js), key=js.count)
        if r["label3_majority"] and js.count(top) >= 2 and top != r["label3_majority"]:
            raise SystemExit(f"JUDGE_MAP does not reproduce the majority label of pair {r['id']}")
    kappa = fleiss_kappa(judged, CLASSES)
    all3 = sum(1 for js in judged if len(set(js)) == 1)
    md += ["", "## Agreement between the three judges", "",
           f"Fleiss' kappa = {kappa:.3f} over {len(judged)} pairs ({band_word(kappa)} agreement; Landis & Koch, 1977). "
           f"All three judges agree on {all3} pairs ({all3 / len(judged):.0%})."]
    with open(os.path.join(args.out, "agreement.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["pairs", "fleiss_kappa", "all_three_agree", "share_all_agree"])
        w.writerow([len(judged), f"{kappa:.3f}", all3, f"{all3 / len(judged):.3f}"])

    open(os.path.join(args.out, "summary.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"Saved metrics.csv, per_band.csv, per_band_chart.svg, false_has.csv, confusion_matrix.csv/.svg, "
          f"agreement.csv, summary.md to {args.out}")


def fleiss_kappa(items, categories):
    """Fleiss' kappa for items each rated by the same number of raters (here 3 judges)."""
    n, k = len(items[0]), len(categories)
    counts = [[it.count(c) for c in categories] for it in items]
    p_i = [(sum(x * x for x in row) - n) / (n * (n - 1)) for row in counts]
    p_bar = sum(p_i) / len(items)
    p_j = [sum(row[j] for row in counts) / (len(items) * n) for j in range(k)]
    p_e = sum(p * p for p in p_j)
    return (p_bar - p_e) / (1 - p_e)


def band_word(k):
    """Landis & Koch (1977) wording."""
    return ("poor" if k < 0 else "slight" if k <= 0.2 else "fair" if k <= 0.4 else "moderate" if k <= 0.6
            else "substantial" if k <= 0.8 else "almost perfect")


def confusion_chart(cm, total, path):
    """3 x 3 grid, one blue hue from light (few pairs) to dark (many); the count in each cell, diagonal outlined."""
    cell, L, T = 110, 150, 96
    W, H = L + cell * 3 + 30, T + cell * 3 + 60
    top = max(cm.values()) or 1
    ramp = ["#eaf2fc", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI, Arial, sans-serif" role="img">',
         '<title>Confusion matrix, final model, blind set v4</title>', f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         f'<text x="20" y="28" font-size="16" font-weight="600" fill="#191919">Confusion matrix (majority labels, n = {total})</text>',
         f'<text x="{L + cell * 1.5}" y="{T - 30}" font-size="12.5" fill="#666666" text-anchor="middle">Model (top class)</text>',
         f'<text transform="translate(24 {T + cell * 1.5}) rotate(-90)" font-size="12.5" fill="#666666" text-anchor="middle">Judges (majority)</text>']
    for j, c in enumerate(CLASSES):
        s.append(f'<text x="{L + cell * j + cell / 2}" y="{T - 10}" font-size="12.5" fill="#191919" text-anchor="middle">{c}</text>')
        s.append(f'<text x="{L - 10}" y="{T + cell * j + cell / 2 + 4}" font-size="12.5" fill="#191919" text-anchor="end">{c}</text>')
    for i, t in enumerate(CLASSES):
        for j, p in enumerate(CLASSES):
            v = cm[(t, p)]
            fill = ramp[min(len(ramp) - 1, round(v / top * (len(ramp) - 1)))]
            dark = ramp.index(fill) >= 4
            x, y = L + cell * j, T + cell * i
            s.append(f'<rect x="{x + 1}" y="{y + 1}" width="{cell - 2}" height="{cell - 2}" fill="{fill}"'
                     + (' stroke="#191919" stroke-width="2"' if i == j else '') + f'><title>{t} judged, model said {p}: {v}</title></rect>')
            s.append(f'<text x="{x + cell / 2}" y="{y + cell / 2 + 8}" font-size="22" font-weight="600" '
                     f'fill="{"#ffffff" if dark else "#191919"}" text-anchor="middle">{v}</text>')
    s.append(f'<text x="20" y="{H - 18}" font-size="11.5" fill="#666666">Outlined = correct. Darker = more pairs.</text></svg>')
    open(path, "w", encoding="utf-8").write("\n".join(s))


if __name__ == "__main__":
    main()
