"""
Score every pair of a blind test set with the final relationship model (3 Dec 2026, report objective 5: evidence)
=================================================================================================================
Same scoring as the app (app/services/skill_relation.py): softmax over SATISFIES / RELATED / NOT, averaged over the
seeds of the ensemble. Read-only: it writes one CSV and never touches the app's relation cache.

Writes one row per pair: the pair, its cosine band, the three judges' labels, p(SATISFIES), p(RELATED), p(NOT) and
the model's top class.

Usage (backend/, venv on; CPU is fine, under a minute):
  python scripts/skill_relations/score_pairs.py
  python scripts/skill_relations/score_pairs.py --out ../docs/evidence/relation_model/report_evidence/pairs_scored.csv
"""
import argparse
import csv
import glob
import os

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

CLASSES = ["SATISFIES", "RELATED", "NOT"]      # class order of the training notebook (skill_relation.py: SATISFIES = 0)
FINAL = "data/relation_model_esco_onet_v1_skillmap_v2_soft_skillmap_v3_soft_nli-deberta-v3-base_rw3x20_noextend"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default="data/skill_relations/reference_pairs_v4.csv")
    ap.add_argument("--model", default=FINAL, help="model folder (its seed_*/ folders are averaged)")
    ap.add_argument("--out", default="../docs/evidence/relation_model/report_evidence/pairs_scored.csv")
    args = ap.parse_args()

    seeds = sorted(glob.glob(os.path.join(args.model, "seed_*"))) or [args.model]
    rows = list(csv.DictReader(open(args.pairs, encoding="utf-8")))
    a, b = [r["a"] for r in rows], [r["b"] for r in rows]
    probs = np.zeros((len(rows), 3))
    with torch.no_grad():
        for folder in seeds:
            # local model folder only (local_files_only=True), nothing downloaded  # nosec B615
            tok = AutoTokenizer.from_pretrained(folder, local_files_only=True)  # nosec B615
            model = AutoModelForSequenceClassification.from_pretrained(folder, local_files_only=True).eval()  # nosec B615
            out = []
            for i in range(0, len(a), 64):
                batch = tok(a[i:i + 64], b[i:i + 64], padding=True, truncation=True, max_length=64, return_tensors="pt")
                out.append(torch.softmax(model(**batch).logits, dim=-1))
            probs += torch.cat(out).numpy()
    probs /= len(seeds)

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    keep = ["id", "a", "b", "cosine", "band", "band_population", "label_claude", "label_gpt_oss", "label_qwen",
            "label3_majority", "label3_unanimous"]
    with open(args.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(keep + ["p_satisfies", "p_related", "p_not", "top_class"])
        for r, p in zip(rows, probs):
            w.writerow([r[k] for k in keep] + [f"{x:.4f}" for x in p] + [CLASSES[int(p.argmax())]])
    print(f"Scored {len(rows)} pairs with {len(seeds)} seed(s) of {os.path.basename(os.path.normpath(args.model))}")
    print(f"Saved {args.out}")


if __name__ == "__main__":
    main()
