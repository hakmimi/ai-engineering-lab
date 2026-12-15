# 16 · Results

Built by `python -m jsonfmt.report` from the run files only. Do not edit by hand.

Model: gpt-6-luna. One call per question; levels share every prompt word except the format part. **Right** = the strict read (level 1: the last `Answer:` line; levels 2 and 3: the reply is one JSON object with an `answer` key) matches the key, out of the answers that could be read that way. **Right, all items** counts every question, so broken formats, cut-offs and errors count as not right. **Right, lenient read** uses one reader for every level (an `answer` key or an answer line anywhere, else the last number or 4-letter word), out of the answers that were not cut off, empty or errors. If strict and lenient differ, the parser mattered. Format broken, cut off (2,000 output tokens), empty replies and API errors are kept apart, never scored as wrong. Rates are averaged over repeats.

What the articles reported (their numbers, not ours): Tam et al., gpt-4o-mini on GSM8K: free text 94.57, format by instruction (FRI) 87.17, JSON-Mode 86.95, JSON-Schema 91.71. .txt, Llama-3-8B: GSM8K 0.77 free text vs 0.78 structured; Last Letter 0.73 vs 0.77.

## GSM8K, held-out set (100 questions)

| Level | Right | Right, lowest–highest repeat | Right, all items | Right, lenient read | Format broken | Cut off | Empty | API errors | Reasoning tokens / call | Visible output tokens / call | $ / question | s / question | Lenient right, strict not |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 · free text | 52% | 50–53% | 52% | 93% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 70 | 92 | $0.00009 | 4.6 | 123 of 300 |
| 2 · JSON by instruction | 39% | 37–40% | 39% | 93% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 71 | 90 | $0.00009 | 3.7 | 161 of 300 |
| 3 · strict JSON schema | 36% | 36–37% | 36% | 93% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 65 | 93 | $0.00009 | 3.4 | 171 of 300 |

Noise floor: one question is 1.0 points. Repeats of the same level moved by up to 3 points (level 2), so smaller gaps between levels are not clear effects.

## GSM8K, main set (60 questions)

| Level | Right | Right, lowest–highest repeat | Right, all items | Right, lenient read | Format broken | Cut off | Empty | API errors | Reasoning tokens / call | Visible output tokens / call | $ / question | s / question | Lenient right, strict not |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 · free text | 53% | 52–55% | 53% | 95% | 0% | 0 of 180 | 0 of 180 | 0 of 180 | 65 | 91 | $0.00009 | 5.8 | 75 of 180 |
| 2 · JSON by instruction | 43% | 40–45% | 43% | 94% | 0% | 0 of 180 | 0 of 180 | 0 of 180 | 70 | 89 | $0.00009 | 4.0 | 92 of 180 |
| 3 · strict JSON schema | 38% | 32–42% | 38% | 95% | 0% | 0 of 180 | 0 of 180 | 0 of 180 | 65 | 94 | $0.00009 | 3.7 | 103 of 180 |

Noise floor: one question is 1.7 points. Repeats of the same level moved by up to 10 points (level 3), so smaller gaps between levels are not clear effects.

## Last Letter, held-out set (100 questions)

| Level | Right | Right, lowest–highest repeat | Right, all items | Right, lenient read | Format broken | Cut off | Empty | API errors | Reasoning tokens / call | Visible output tokens / call | $ / question | s / question | Lenient right, strict not |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 · free text | 98% | 97–98% | 98% | 98% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 56 | 62 | $0.00006 | 2.9 | 0 of 300 |
| 2 · JSON by instruction | 98% | 97–98% | 98% | 98% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 61 | 51 | $0.00006 | 2.8 | 0 of 300 |
| 3 · strict JSON schema | 98% | 97–98% | 98% | 98% | 0% | 0 of 300 | 0 of 300 | 0 of 300 | 49 | 57 | $0.00006 | 2.8 | 0 of 300 |

Two-word-name rows (the published key takes one letter per name): 2 of the questions. Wrong answers on them: 18 of 21 wrong answers, all levels.

Noise floor: one question is 1.0 points. Repeats of the same level moved by up to 1 points (level 3), so smaller gaps between levels are not clear effects.

## Last Letter, main set (50 questions)

| Level | Right | Right, lowest–highest repeat | Right, all items | Right, lenient read | Format broken | Cut off | Empty | API errors | Reasoning tokens / call | Visible output tokens / call | $ / question | s / question | Lenient right, strict not |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 · free text | 96% | 96–96% | 96% | 96% | 0% | 0 of 150 | 0 of 150 | 0 of 150 | 57 | 61 | $0.00006 | 3.0 | 0 of 150 |
| 2 · JSON by instruction | 96% | 96–96% | 96% | 96% | 0% | 0 of 150 | 0 of 150 | 0 of 150 | 61 | 51 | $0.00006 | 2.9 | 0 of 150 |
| 3 · strict JSON schema | 96% | 96–96% | 96% | 96% | 0% | 0 of 150 | 0 of 150 | 0 of 150 | 50 | 56 | $0.00006 | 3.3 | 0 of 150 |

Two-word-name rows (the published key takes one letter per name): 2 of the questions. Wrong answers on them: 18 of 18 wrong answers, all levels.

Noise floor: one question is 2.0 points. Repeats of the same level moved by up to 0 points (level 3), so smaller gaps between levels are not clear effects.

Spend: $0.219 over 18 run files, smoke and partial runs included. The largest single run cost $0.028.

