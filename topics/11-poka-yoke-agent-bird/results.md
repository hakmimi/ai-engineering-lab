# 11 · Results

Built by `python -m pokayoke.report` from the run files only. Do not edit by hand.
Model: gpt-6-luna. Right = the final query runs on the question's own database and returns the gold rows (order and duplicates ignored). Same answer 3/3 = all repeats end the same way. Rates are averaged over repeats; API errors are left out of them and counted.

## Main set (60 questions, 6 databases)

Repeats per level: 0 3, 5 3, 5n 3, 5g 3, 5ng 3.

| Level | Right | Right, lowest–highest repeat | Same answer 3/3 | Right 3/3 | Questions in 3/3 | Right database | No answer | SQL errors | $ / question | s / question (median) | Calls / question | API errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 · one prompt | 54% | 52–57% | 75% | 48% | 60 | 100% | 0% | 2% | $0.00044 | 7.4 | 1.0 | 0 |
| 5 · free agent | 46% | 45–47% | 48% | 36% | 58 | 99% | 0% | 16% | $0.00041 | 7.3 | 1.5 | 2 |
| 5n · real names | 52% | 48–57% | 71% | 46% | 56 | 100% | 0% | 2% | $0.00041 | 6.5 | 1.5 | 4 |
| 5g · checked answer | 51% | 50–54% | 73% | 44% | 59 | 100% | 0% | 0% | $0.00042 | 5.3 | 1.6 | 1 |
| 5ng · both | 51% | 48–56% | 68% | 44% | 57 | 100% | 0% | 0% | $0.00040 | 5.4 | 1.5 | 3 |

Noise floor: one question is 1.7 points. Repeats of the same level moved by up to 9 points (level 5n), so smaller gaps between levels are not clear effects.

How the agent worked (averaged over repeats; API errors left out):

| Level | Ran its query first | Answered at once | Answers sent back | Steps |
|---|---|---|---|---|
| 5 · free agent | 1% | 61% | – | 1.5 |
| 5n · real names | 3% | 56% | – | 1.5 |
| 5g · checked answer | 0% | 57% | 0.15 | 1.6 |
| 5ng · both | 1% | 59% | 0.01 | 1.5 |

5 · free agent, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 121 of 178 (68%) | 54% | 14% |
| described a database first | 51 of 178 (29%) | 25% | 22% |
| ran SQL first | 6 of 178 (3%) | 67% | 0% |

5n · real names, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 106 of 176 (60%) | 58% | 3% |
| described a database first | 52 of 176 (30%) | 31% | 2% |
| ran SQL first | 18 of 176 (10%) | 72% | 0% |

5g · checked answer, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 138 of 179 (77%) | 62% | 0% |
| described a database first | 37 of 179 (21%) | 16% | 0% |
| ran SQL first | 4 of 179 (2%) | 25% | 0% |

5ng · both, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 129 of 177 (73%) | 62% | 0% |
| described a database first | 41 of 177 (23%) | 22% | 0% |
| ran SQL first | 7 of 177 (4%) | 29% | 0% |

If the agent's `database.table` names had worked (level 5, offline rerun of its stored queries): 24 answers failed on the prefix (the agent had run 0 of these queries before answering), 11 of them would be right; right would be 52% instead of 46%, same answer 3/3 67% instead of 48%.

Tool levels minus level 5, in points:

| Level | Right | Same answer 3/3 |
|---|---|---|
| 5n · real names | +6 | +23 |
| 5g · checked answer | +5 | +25 |
| 5ng · both | +5 | +20 |

Tool levels minus level 0 (one prompt), in points:

| Level | Right | Same answer 3/3 |
|---|---|---|
| 5n · real names | -2 | -4 |
| 5g · checked answer | -2 | -2 |
| 5ng · both | -2 | -7 |

## New held-out set (60 unseen questions, 5 other databases)

Repeats per level: 0 3, 5 3, 5n 3, 5g 3, 5ng 3.

| Level | Right | Right, lowest–highest repeat | Same answer 3/3 | Right 3/3 | Questions in 3/3 | Right database | No answer | SQL errors | $ / question | s / question (median) | Calls / question | API errors |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 · one prompt | 68% | 68–68% | 83% | 65% | 60 | 100% | 0% | 1% | $0.00035 | 4.4 | 1.0 | 0 |
| 5 · free agent | 55% | 50–59% | 50% | 34% | 58 | 100% | 0% | 21% | $0.00027 | 5.7 | 1.3 | 2 |
| 5n · real names | 62% | 58–65% | 79% | 55% | 58 | 100% | 0% | 1% | $0.00033 | 4.5 | 1.4 | 2 |
| 5g · checked answer | 67% | 65–69% | 84% | 62% | 58 | 100% | 0% | 0% | $0.00031 | 5.3 | 1.6 | 3 |
| 5ng · both | 67% | 63–70% | 77% | 61% | 56 | 100% | 0% | 0% | $0.00025 | 4.0 | 1.4 | 4 |

Noise floor: one question is 1.7 points. Repeats of the same level moved by up to 9 points (level 5), so smaller gaps between levels are not clear effects.

How the agent worked (averaged over repeats; API errors left out):

| Level | Ran its query first | Answered at once | Answers sent back | Steps |
|---|---|---|---|---|
| 5 · free agent | 1% | 70% | – | 1.3 |
| 5n · real names | 2% | 62% | – | 1.4 |
| 5g · checked answer | 1% | 54% | 0.24 | 1.6 |
| 5ng · both | 1% | 70% | 0.01 | 1.4 |

5 · free agent, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 139 of 178 (78%) | 58% | 22% |
| described a database first | 34 of 178 (19%) | 47% | 18% |
| ran SQL first | 5 of 178 (3%) | 20% | 0% |

5n · real names, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 122 of 178 (69%) | 72% | 1% |
| described a database first | 50 of 178 (28%) | 38% | 0% |
| ran SQL first | 6 of 178 (3%) | 67% | 0% |

5g · checked answer, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 144 of 177 (81%) | 74% | 0% |
| described a database first | 31 of 177 (18%) | 39% | 0% |
| ran SQL first | 2 of 177 (1%) | 50% | 0% |

5ng · both, before answering (all repeats):

| Before answering, it | Answers | Right | SQL errors |
|---|---|---|---|
| answered at once | 145 of 176 (82%) | 72% | 0% |
| described a database first | 26 of 176 (15%) | 42% | 0% |
| ran SQL first | 5 of 176 (3%) | 40% | 0% |

If the agent's `database.table` names had worked (level 5, offline rerun of its stored queries): 37 answers failed on the prefix (the agent had run 0 of these queries before answering), 21 of them would be right; right would be 67% instead of 55%, same answer 3/3 79% instead of 50%.

Tool levels minus level 5, in points:

| Level | Right | Same answer 3/3 |
|---|---|---|
| 5n · real names | +7 | +29 |
| 5g · checked answer | +12 | +34 |
| 5ng · both | +11 | +27 |

Tool levels minus level 0 (one prompt), in points:

| Level | Right | Same answer 3/3 |
|---|---|---|
| 5n · real names | -6 | -4 |
| 5g · checked answer | -1 | +1 |
| 5ng · both | -2 | -7 |
