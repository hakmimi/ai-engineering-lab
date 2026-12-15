# Results

Scores are from complete runs. Unreadable answers and API errors are counted separately.
An executable query is right if it returns the gold rows. SQL errors count against the run.
Same answer compares normalized database rows on questions yielding rows in every repeat.

## Main set

| Prompt | Right | Repeat range | Simple | Moderate | Challenging | Same rows | SQL errors | Unreadable | API errors | Reasoning tokens | Visible tokens | Seconds/call | USD/call |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plain | 55.0% | 53.3%–56.7% | 72.2% | 50.0% | 41.7% | 42 of 58 | 4 | 0 | 0 | 221.5 | 79.2 | 4.52 | 0.00022 |
| Step by step | 55.6% | 53.3%–58.3% | 72.2% | 50.0% | 44.4% | 48 of 57 | 4 | 0 | 0 | 223.3 | 78.9 | 5.23 | 0.00019 |
| Three examples | 55.6% | 53.3%–58.3% | 72.2% | 47.8% | 50.0% | 49 of 59 | 3 | 0 | 0 | 191.9 | 70.8 | 4.71 | 0.00018 |

## New held-out set

| Prompt | Right | Repeat range | Simple | Moderate | Challenging | Same rows | SQL errors | Unreadable | API errors | Reasoning tokens | Visible tokens | Seconds/call | USD/call |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Plain | 59.9% | 59.3%–61.0% | 72.2% | 55.2% | 52.8% | 51 of 58 | 2 | 0 | 0 | 180.5 | 69.4 | 4.12 | 0.00018 |
| Step by step | 58.2% | 57.6%–59.3% | 74.1% | 52.9% | 47.2% | 50 of 60 | 0 | 0 | 0 | 188.9 | 69.5 | 4.19 | 0.00018 |
| Three examples | 59.9% | 55.9%–62.7% | 72.2% | 56.3% | 50.0% | 50 of 59 | 1 | 0 | 0 | 169.0 | 62.3 | 3.89 | 0.00017 |

Published reference SQL failed or timed out for question 518. Its calls are included in cost and operational counts and excluded from accuracy.

Spend: $0.207 over 9 run files, smoke runs included. The largest single run cost $0.040.
