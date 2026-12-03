"""
Extra ranking metrics from the existing E2 judgements (3 Dec 2026, report objective 4)
=====================================================================================
Reads docs/evidence/ranking/rankings.json and grades.json (written by scripts/evaluation/evaluate_ranking.py) and
adds, for each order (SkillMap, keyword, keyword + level penalty, random), with "relevant" = grade 2 (good fit):

  P@10        share of the top 10 that are good fits (same as evaluate_ranking.py; checked against per_profile.csv)
  recall@10   good fits in the top 10 / all good fits found by the judges for that profile (pooled recall: the
              judges graded the union of every order's top 10, so jobs outside that pool are unknown). Profiles
              with no good fit at all are left out of recall and F1 (undefined there)
  F1@10       harmonic mean of P@10 and recall@10
  MRR         1 / position of the first good fit (0 if none in the top 10), averaged over the profiles
  hit rate@10 share of profiles with at least one good fit in the top 10

Each with a 95% bootstrap confidence interval over the 10 profiles (same method and seed as evaluate_ranking.py).

Usage (backend/, venv on; no model, no network, a few seconds):
  python scripts/evaluation/ranking_extra.py
"""
import argparse
import csv
import json
import os
import random

K = 10
SYSTEMS = {"S": "SkillMap (Job Matches)", "B1": "Keyword match", "B2": "Keyword match + level penalty", "R": "Random order"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="../docs/evidence/ranking")
    args = ap.parse_args()
    grades = json.load(open(os.path.join(args.dir, "grades.json"), encoding="utf-8"))
    orders = json.load(open(os.path.join(args.dir, "rankings.json"), encoding="utf-8"))["orders"]
    pids = sorted(orders)

    def per_profile(pid, order):
        good = {k.split("|", 1)[1] for k, v in grades.items() if k.startswith(pid + "|") and v == 2}
        top = order[:K]
        hits = [ref in good for ref in top]
        p = sum(hits) / K
        r = sum(hits) / len(good) if good else None          # undefined when the judges found no good fit at all
        f1 = (2 * p * r / (p + r) if p + r else 0.0) if r is not None else None
        first = next((i + 1 for i, h in enumerate(hits) if h), None)
        return {"p10": p, "r10": r, "f1_10": f1, "mrr": 1 / first if first else 0.0, "hit10": 1.0 if any(hits) else 0.0,
                "good_in_pool": len(good)}

    rows = {s: [per_profile(pid, orders[pid][s]) for pid in pids] for s in SYSTEMS}

    # same P@10 as evaluate_ranking.py, or the inputs are not the ones that produced scores.txt
    with open(os.path.join(args.dir, "per_profile.csv"), encoding="utf-8-sig") as f:
        saved = {r["profile"]: r for r in csv.DictReader(f)}
    for s in SYSTEMS:
        for pid, m in zip(pids, rows[s]):
            if abs(m["p10"] - float(saved[pid][f"{s}_p10"])) > 1e-9:
                raise SystemExit(f"P@10 differs from per_profile.csv for {pid}/{s}: rerun evaluate_ranking.py first")

    rng = random.Random(0)
    boots = [[rng.randrange(len(pids)) for _ in pids] for _ in range(10_000)]
    def mean(xs):
        return sum(xs) / len(xs)

    def ci(xs):
        bs = [[rng2.randrange(len(xs)) for _ in xs] for _ in range(10_000)] if len(xs) != len(pids) else boots
        return tuple(sorted(mean([xs[i] for i in b]) for b in bs)[j] for j in (249, 9749))
    rng2 = random.Random(0)

    metrics = [("p10", "P@10"), ("r10", "Recall@10 (pooled)"), ("f1_10", "F1@10"), ("mrr", "MRR"), ("hit10", "Hit rate@10")]
    lines = [f"Ranking metrics from the E2 judgements: {len(pids)} profiles, relevant = grade 2 (good fit), "
             f"median of 3 judges; 95% bootstrap CI over profiles", ""]
    head = f"{'':<32}" + "".join(f"{lab:>24}" for _, lab in metrics)
    lines.append(head)
    out_rows = []
    for s, name in SYSTEMS.items():
        cells = []
        for key, lab in metrics:
            xs = [m[key] for m in rows[s] if m[key] is not None]
            lo, hi = ci(xs)
            cells.append(f"{mean(xs):.3f} ({lo:.2f}-{hi:.2f})")
            out_rows.append({"order": name, "metric": lab, "mean": round(mean(xs), 3), "ci95_low": round(lo, 3), "ci95_high": round(hi, 3)})
        lines.append(f"{name:<32}" + "".join(f"{c:>24}" for c in cells))
    none = [pid for pid, m in zip(pids, rows['S']) if not m['good_in_pool']]
    lines += ["", "Good fits found by the judges per profile: "
                  + ", ".join(f"{pid} {m['good_in_pool']}" for pid, m in zip(pids, rows['S'])),
              f"Recall@10 and F1@10 are averaged over the {len(pids) - len(none)} profiles with at least one good fit "
              f"(none for {', '.join(none) or '-'}, so recall is undefined there); P@10, MRR and hit rate over all {len(pids)}."]
    text = "\n".join(lines)
    open(os.path.join(args.dir, "ranking_extra.txt"), "w", encoding="utf-8").write(text + "\n")
    with open(os.path.join(args.dir, "ranking_extra.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    print(text)
    print(f"\nSaved ranking_extra.txt and ranking_extra.csv to {args.dir}")


if __name__ == "__main__":
    main()
