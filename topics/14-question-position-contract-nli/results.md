# Results

A and B move only the question. The topic 13 reference uses a different API layout.
Accuracy and citation scores average the repeats. Cost and time are from the first repeat.

## Main set

| Layout | n | Label right | Repeat range | Evidence found | Wrong-contract citations | Unreadable | API failures | Cached input | USD/question | Seconds/question |
|---|---|---|---|---|---|---|---|---|---|---|
| Most common label | 68 | 44.1% | 44.1%–44.1% | 0.0% | 0.0% | 0.0 | 0.0 | — | 0.00000 | 0.00 |
| Question after | 67 | 76.5% | 75.8%–77.6% | 74.6% | 0.0% | 0.7 | 0.7 | 75.3% | 0.00112 | 4.55 |
| Question before | 68 | 77.5% | 75.0%–79.4% | 80.3% | 0.0% | 0.0 | 0.0 | 75.5% | 0.00113 | 6.16 |
| Topic 13 reference | 68 | 77.5% | 75.0%–79.4% | 75.2% | 0.0% | 0.0 | 0.0 | 98.0% | 0.00030 | 4.14 |

Before minus after: +1.0 points.

## Held-out set

| Layout | n | Label right | Repeat range | Evidence found | Wrong-contract citations | Unreadable | API failures | Cached input | USD/question | Seconds/question |
|---|---|---|---|---|---|---|---|---|---|---|
| Most common label | 68 | 41.2% | 41.2%–41.2% | 0.0% | 0.0% | 0.0 | 0.0 | — | 0.00000 | 0.00 |
| Question after | 67 | 80.7% | 79.1%–82.1% | 76.2% | 0.0% | 0.7 | 0.0 | 68.2% | 0.00169 | 7.90 |
| Question before | 68 | 80.9% | 79.4%–82.4% | 78.4% | 0.0% | 0.0 | 0.0 | 66.7% | 0.00177 | 4.02 |
| Topic 13 reference | 68 | 80.4% | 79.4%–80.9% | 78.4% | 0.0% | 0.0 | 0.0 | 98.0% | 0.00034 | 4.28 |

Before minus after: +0.2 points.

## Spend

All 8 run files: $0.58; largest single run $0.16 (topic ceiling $5, $1 per run). 2 run files are not in the tables (smoke runs, partial runs, and full runs replaced by a newer one); their cost is counted here. The topic 13 reference row was paid for in topic 13.
