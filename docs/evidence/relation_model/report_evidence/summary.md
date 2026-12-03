# Relationship model: report evidence (blind set v4, cut-off 0.6)

## Metrics

| Labels | Pairs | Macro-F1 | Accuracy | "Has it" rule | False has-it | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| majority | 132 | 0.667 | 0.689 | top class | 19 | 0.500 | 0.633 | 0.559 |
| majority | 132 | 0.667 | 0.689 | p >= 0.6 (app) | 13 | 0.581 | 0.600 | 0.590 |
| unanimous | 91 | 0.815 | 0.824 | top class | 9 | 0.609 | 0.778 | 0.683 |
| unanimous | 91 | 0.815 | 0.824 | p >= 0.6 (app) | 6 | 0.700 | 0.778 | 0.737 |

## Accuracy per cosine band (majority labels)

| Cosine band | Pairs | Cosine rule (before the model) | Untuned DeBERTa (zero-shot) | Final model (3 seeds) |
|---|---|---|---|---|
| <0.55 | 15 | 0.93 | 0.93 | 0.93 |
| 0.55-0.65 | 39 | 0.33 | 0.56 | 0.51 |
| 0.65-0.75 | 43 | 0.58 | 0.65 | 0.79 |
| 0.75-0.85 | 35 | 0.46 | 0.54 | 0.66 |

## False "has it" at p >= 0.6 (majority labels): 13 pairs

Listed in `false_has.csv`; fill in its error_type column.

## Confusion matrix (majority labels, n = 132; rows = judges, columns = model's top class)

| Judges \ Model | SATISFIES | RELATED | NOT | Total |
|---|---|---|---|---|
| SATISFIES | 19 | 10 | 1 | 30 |
| RELATED | 17 | 56 | 5 | 78 |
| NOT | 2 | 6 | 16 | 24 |

## Agreement between the three judges

Fleiss' kappa = 0.611 over 135 pairs (substantial agreement; Landis & Koch, 1977). All three judges agree on 91 pairs (67%).
