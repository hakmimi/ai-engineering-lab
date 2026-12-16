# Follow-up analysis · 16 December 2026

The original experiment deliberately scored each response twice. This retrospective check asked whether the convergence under the lenient reader was credible. It used saved responses and benchmark records. It involved no additional generation or independent human adjudication.

## Evidence and reproduction

The analysis used the three complete arms in each of `runs/gsm8k-main`, `gsm8k-heldout`, `lastletter-main`, and `lastletter-heldout` from the Topic 16 worktree. Full files have a null limit, no partial flag, and three repeats. Smoke runs were excluded. The [outcome export](data/follow_up_outcomes.csv) contains run filenames, IDs, repeat and arm, archived scores, and derived structural flags. It contains no response text or extracted values. The raw local benchmark files matched the [recorded hashes](data/build_log.json). The public ledger can reproduce the tabulations. The local raw runs and raw Last Letter data are required to inspect text and reproduce all diagnostic flags directly.

Run `python topics/16-json-output-gsm8k/audit_saved.py` from the lab root to summarize the public ledger. Pass `--runs PATH` to recompute from the original local run files. The script is read-only. The archived scorer is [read.py](jsonfmt/read.py) and [score.py](jsonfmt/score.py).

## Scoring and exact counts

The strict reader takes the last matching case-sensitive answer line or the top-level JSON answer. It accepts a parsed object with an answer key and does not validate the entire output contract. The lenient reader checks an embedded object or textual answer key, then a loose answer line, then the last number or four-letter word. For GSM8K it first tries numeric normalization of the extracted field, then removes a trailing parenthesis and takes the last number. The fallback can select an intermediate calculation or the wrong quantity. Both compare against the benchmark key. Strict excludes unreadable responses, while lenient can score them. API failures, empty replies and cutoffs fall outside both readable denominators. None occurred in these full runs.

| Split | Free text strict → lenient | Instructed JSON | Schema JSON |
|---|---:|---:|---:|
| GSM8K held-out | 155 → 278 / 300 | 117 → 278 / 300 | 109 → 280 / 300 |
| GSM8K main | 96 → 171 / 180 | 78 → 170 / 180 | 68 → 171 / 180 |
| Last Letter held-out | 293 → 293 / 300 | 293 → 293 / 300 | 293 → 293 / 300 |
| Last Letter main | 144 → 144 / 150 | 144 → 144 / 150 | 144 → 144 / 150 |

Held-out GSM8K is 51.7%, 39.0%, and 36.3% strict, versus 92.7%, 92.7%, and 93.3% lenient. Across 1,440 GSM8K responses, 725 switch to right and zero switch to wrong. In 717 recoveries the strict answer contains one numeric token under the original pattern. This count measures expression and scoring sensitivity, not 725 verified semantic recoveries.

| Split | Pass all nine | Fail all nine | Mixed |
|---|---:|---:|---:|
| GSM8K held-out | 89 | 6 | 5 |
| GSM8K main | 54 | 2 | 4 |
| Last Letter held-out | 96 | 2 | 2 |
| Last Letter main | 48 | 2 | 0 |

GSM8K held-out lenient repeat counts out of 100 are 94/91/93, 92/93/93, and 93/94/93 in arm order. The question is the comparison unit. Repeated responses reveal variation within the same question. Overlap weakens the claim of radically different outcomes on this panel. It cannot establish equivalence or separate semantic differences from scorer differences.

## Focused checks

- **Age, gh003.** The key is 109. All nine saved answer fields give 109 years or 109 years old. Strict rejects each and lenient credits each.
- **Studio earnings, gm42.** The question gives $25 rental and $1.50 in costs per student per session for ten students and three sessions per week. The key treats $480 of monthly costs as earnings. Four saved responses receive credit after the reader pulls 480 from an answer that withholds an earnings figure. The extraction misidentifies the quantity. The model's challenge to the question is defensible.
- **Equivalent duration, gh014.** All nine replies give one hour and 35 minutes. The key is 95 minutes. Strict rejects the phrase, and lenient extracts 35. Both fail.
- **Paired rate, gh093.** A response ending in “10 cycles per $1” is read as 1. This is one reason paired labels can differ while the intended answer agrees.
- **Reference arithmetic, gh067.** The benchmark solution computes Sasha's two scores as 14 and 4, then uses Julie's 10 in its total. All nine model replies give Sasha's correct total of 18. Both scorers follow the incorrect key of 14.
- **Ambiguity, gh056 and gh086.** Scoops purchased and scoops received differ. The car problem's key subtracts a fixed dollar amount each year, while the responses compound the stated percentage. Treat these separately from a clear arithmetic error or a clearly incorrect output. Last Letter also contains genuine response slips, including an incorrect letter in lh025.
- **Last Letter keys, lm37, lm41, lh071, lh077.** The literal rule yields five letters and all nine saved responses per item follow it. The keys contain four letters. The build log records 15 literal-rule mismatches among 500 checked raw rows. These are mechanical checks. Raw question text and saved Last Letter replies remain local. The original keys and scores stand.

## Structure, meaning and use

All 1,860 saved JSON replies parsed and had exactly the expected two keys. All 930 enforced-schema replies used two strings. In instructed JSON, 11 of 930 used a number in the answer field. No full response was dropped for an error, empty text, or cutoff.

| Concept | What it asks |
|---|---|
| Mathematical correctness | Is the mathematical solution correct? |
| Semantic correctness | Does the intended final answer address the requested quantity correctly? |
| Format compliance | Does the response meet its specified output contract? |
| Operational usability | Can the chosen downstream system safely use the response? |

“109 years old” is correct and meets a string schema, while a numeric consumer could reject it. Neither reader independently verifies mathematical or semantic correctness. The token averages of 70, 71 and 65 describe token use. This experiment did not evaluate a downstream consumer. The inspected counterexamples establish that the mechanisms exist, with no prevalence estimate. The [hypothesis map](HYPOTHESES.md) records the remaining optional work.
