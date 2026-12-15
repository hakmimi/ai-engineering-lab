# 16 · If you ask for JSON, do you pay for it in right answers?

A lot of apps want JSON back from the model, because code has to read the answer. So a 2024 paper is worth a second look: Tam et al., [Let Me Speak Freely?](https://arxiv.org/abs/2408.02442), found a "significant decline in LLMs' reasoning abilities under format restrictions". On grade-school math, one model fell from 86.5% right in free text to 23.4% in JSON.

The .txt team answered with [Say What You Mean](https://blog.dottxt.ai/say-what-you-mean.html). Their point: the free-text and JSON runs used different prompts, and the answer reader was part of the problem. With those fixed, their model did as well or better in JSON.

Both used 2024 models. I wanted to ask the question again on a current one, with the .txt critique built in from the start.

## Two papers, opposite answers

**Tam et al.** asked models to answer in a fixed format (JSON, XML, YAML) and compared that with free text. Their datasets were GSM8K (word problems), Last Letter (a letter puzzle) and Shuffled Objects. For gpt-4o-mini on GSM8K they reported:

- free text **94.57**
- JSON by instruction **87.17**
- strict JSON schema **91.71**

**The .txt reply** pointed at three things: different prompts per format, the answer parser, and mixing up "JSON mode" with real structured output. With one prompt for both, Llama-3-8B scored 0.78 structured vs 0.77 free on GSM8K, and 0.77 vs 0.73 on Last Letter.

If Tam et al. are right, every JSON output costs you right answers, and you should let the model write freely and parse later. If .txt is right, the cost comes from the prompt and the parser, not from JSON.

## Same words, three ways to hand back the answer

### The question

**With the same prompt words and the same answer field, does asking for JSON lower the share of right answers?**

### The data

- **GSM8K** ([Cobbe et al., 2021](https://github.com/openai/grade-school-math), MIT): grade-school word problems. The key is the number its authors wrote after `####`.
- **Last Letter** (Hugging Face `ChilleD/LastLetterConcat`, the version both articles used): "take the last letters of these four names". It has no licence, so none of its text is in this repo. Git holds only row numbers and file checksums.

I split each source first, then drew the sets, with seed 2026:

- **Main set:** 60 GSM8K + 50 Last Letter questions. Wording and readers could be tuned here.
- **Held-out set:** 100 GSM8K + 100 Last Letter questions, never tuned on. No question is in both sets.

### The levels

One call per question. The prompt is a task line, the question, and one format part. Only the format part changes.

| Level | Format part | Answer read from |
|---|---|---|
| **1 · free text** | "Work it out step by step, then end with one last line: `Answer: <the final answer only>`." | the `Answer:` line |
| **2 · JSON by instruction** | "Work it out step by step. Reply with only a JSON object with two keys, in this order: `reasoning` (your working) and `answer` (the final answer only)." | the `answer` key |
| **3 · strict JSON schema** | The same words as level 2, and the API enforces the schema `{reasoning, answer}` | the `answer` key |

Reasoning comes first in the JSON, as in both articles. The `answer` field is a string at every level, so one scorer reads them all.

![The three levels, from free text to a strict schema](design/process-diagram.png)

## Two readers, on purpose

- **Right (strict read):** what each level asked for. Level 1: the last `Answer:` line. Levels 2 and 3: the reply is one JSON object with an `answer` key. The value must match the key. For GSM8K, commas, `$` and markup like `**18**` are ignored, then it's compared as a number. "18 dollars" is not a number, so it's wrong.
- **Right (lenient read):** one reader for all levels. It takes the answer key or answer line wherever it is, and pulls the number (or 4-letter word) out of a longer value. If strict and lenient disagree, the parser mattered.
- **Format broken, cut off, empty, API errors:** kept apart, never scored as wrong.
- **Tokens:** reasoning tokens (the hidden thinking) and visible output tokens per call.

Everything ran 3 times.

**What the articles suggest:** Tam et al.: free text is best (gpt-4o-mini GSM8K: 94.57 free, 87.17 JSON by instruction, 91.71 schema). .txt: structured is as good or better.

**What I expected:** I asked Claude to write the guesses before the runs (Claude's guess, owner delegated). Held-out, strict read: GSM8K about 94% free text, 93% JSON, 93% schema. Last Letter about 95%, 94%, 94%. The bet: the model thinks before it writes, so JSON costs at most 2 points.

## JSON didn't hurt the math. The reader did.

The short answer: **with a lenient reader, all three formats tie. With a strict reader, JSON looks 13 to 16 points worse, and the reason is what the model put in the answer field.**

### 1 · On math, the strict score fell with JSON, the lenient one didn't move

![Strict and lenient right answers by format, GSM8K and Last Letter](charts/right.svg)

On the GSM8K main set, the strict reader gave **53%** for free text, **43%** for JSON by instruction and **38%** for the strict schema. The lenient reader gave **95%**, **94%** and **95%**.

The held-out set told the same story. Strict: **52%**, **39%**, **36%**. Lenient: **93%** for all three.

No reply broke its format: **0%** format broken at every level. Nothing was cut off and no call failed. So the model did return clean JSON, every time. The trouble was inside the `answer` value. It wrote things like "109 years old" or "21 cookies" where the key says 109 or 21. On the held-out set, the lenient reader found a right answer the strict reader missed in **123 of 300** free-text answers, **161 of 300** JSON answers and **171 of 300** schema answers.

So free text had the same habit, just less of it. Asking for JSON made the model add units more often, and a strict reader counts that as a wrong answer.

### 2 · On the letter puzzle, nothing changed at all

Last Letter came out at **96%** on the main set and **98%** on the held-out set, for all three formats, with both readers.

Almost all the misses were on two questions whose published key reads a two-word name as one name. On the held-out set, **18 of 21** wrong answers were on those two rows; on the main set, **18 of 18**.

### 3 · JSON didn't change how much the model thought

![Reasoning and visible tokens per call, held-out sets](charts/tokens.svg)

On held-out GSM8K, the model spent **70** reasoning tokens per call in free text, **71** with JSON by instruction and **65** with the schema. The visible output stayed between **90** and **93**. The model thinks before it writes, so a JSON wrapper leaves its thinking alone.

### What I expected vs. what happened

- GSM8K free text about 94% (strict) → **52%**. A big miss: I didn't expect the model to add units after "the final answer only". Lenient: **93%**.
- GSM8K JSON and schema about 93% (strict) → **39%** and **36%**. Lenient: **93%** and **93%**, right on the guess.
- "JSON costs at most 2 points" → true for the lenient read, false for the strict one.
- Last Letter about 95%, 94%, 94% → **98%** for all three.

## What I'd do before trusting a format test

- **Look at the values, not only the format.** Every reply was valid JSON. That told me nothing about whether the answer field held a number I could use.
- **A schema can't fix a vague field.** My schema said `answer` is a string, so "109 years old" was perfectly valid. If code needs a number, the schema should say number. (I didn't test that here.)
- **Report both readers.** A strict reader alone would have told me JSON costs 16 points. It doesn't, on this model. That's the .txt point, and here it decided the whole result.
- **Don't fear JSON for reasoning on a model that thinks first.** The thinking happens before the JSON, and it didn't change.

## Where this stops

- **Spot check not done by the author; published answer keys accepted.** I prepared a sheet of 10 GSM8K and 10 Last Letter main-set items, but the paid runs were made without me marking it. The GSM8K and Last Letter keys are used as published.
- **The Last Letter key has a quirk.** For a two-word name it takes one letter per name; reading each word gives another reasonable answer. I kept the key. Those rows cause almost all Last Letter misses (see above).
- **One model, not the papers' models.** I used `gpt-6-luna` at its default reasoning setting. The papers used 2024 models that answered as they wrote. A model without hidden reasoning might lose more under JSON.
- **The lenient reader is a guess at what a forgiving parser does.** It can pull a right number out of a sentence. A sample of its extra credits, checked in the review, were units and short sentences around the right number. It could still be wrong on some.
- **A small version.** Two tasks, three formats. Not tested: "answer before reasoning", JSON mode, XML or YAML, Shuffled Objects, a schema with a number-typed answer.
- **Small sets.** One held-out question is 1 point. On the GSM8K main set the strict score of one level moved by up to 10 points between repeats.
- **The guesses were Claude's.** The author asked Claude to write them before the runs.

**Data credit.** GSM8K by Karl Cobbe et al. (OpenAI), MIT licence. Last Letter Concatenation from Hugging Face `ChilleD/LastLetterConcat` (no licence stated; not redistributed here), a task from Wei et al. (2022). See [`data/NOTICE.md`](data/NOTICE.md).

## How it's built

### The data

- **Source:** GSM8K `test.jsonl` pinned at commit `3101c7d`, and the two Last Letter files pinned at a Hugging Face revision, each checked by SHA-256 before use. The raw files sit in the git-ignored `data/raw/`.
- **The sets:** GSM8K test is shuffled once and cut in two halves; main is drawn from one half and held-out from the other. Last Letter main comes from its train file (rows that repeat a test question are left out), held-out from its test file. GSM8K questions and keys are in `gsm8k_questions.json` and `key.json`. Last Letter has only row numbers in `sets.json`.
- **No leaks:** the model sees the question only. Ids are opaque, and the key is read only when scoring.

### The evals

55 offline tests with a fake model, in `evals/`. They cover the sets (seeded, no overlap, checksums, no Last Letter text in any committed topic file), the prompts (only the format part changes; level 3 sends the schema), both readers, scoring (broken formats, cut-offs and errors kept apart), the runner (dry run, budget, ceiling, partial runs, the pinned model) and the report (not-run levels, spend, the two-word-name count).

### Lessons from building it

A review before any money was spent found five problems. All were fixed before the first paid call: when I re-scored every saved answer with today's code, nothing changed.

- **Markup scored as wrong.** "Answer: **18**" or `\boxed{18}` counted as a wrong answer. That would have punished one format for its styling. Markup around the value is now ignored, with tests.
- **The lenient reader took the wrong number.** In "18 (3 boxes of 6)" it took the 6. It now drops a trailing note in brackets and reads the number before it.
- **A smoke run could touch the held-out set.** A 5-question test run on held-out would have meant looking at it early. The runner now refuses it.
- **The model could change under me.** The runner followed an environment setting for the model, while the design pins `gpt-6-luna`. It's now fixed in the code, and a test checks the model that is actually called.
- **Text from the unlicensed dataset got into a note.** A two-word name from the dataset, meant as an example, slipped into the data notice. It's gone from the files, and the topic was squash-merged into main, so main's history doesn't have it either. A test now scans every committed topic file for any pair of names from Last Letter.

<details>
<summary><b>The folder and how to run it</b></summary>

```
16-json-output-gsm8k/
├── README.md                 ← this page
├── results.md                ← every number, built from run files only
├── charts/                   ← right.svg, tokens.svg
├── spot-check.md             ← GSM8K part of the spot-check sheet (not marked)
├── data/
│   ├── sets.json             ← row numbers of every set
│   ├── gsm8k_questions.json  ← GSM8K questions (MIT)
│   ├── key.json              ← GSM8K answers (never sent to the model)
│   ├── build_log.json        ← seed, checksums, Last Letter key check
│   ├── NOTICE.md
│   └── raw/                  ← git-ignored pinned downloads
├── design/                   ← design.md, plan.md, process-diagram.html/.png
├── jsonfmt/
│   ├── build_data.py         ← draws the sets
│   ├── prompts.py, levels.py ← the one prompt and the schema
│   ├── read.py, score.py     ← strict and lenient readers, outcomes
│   ├── run.py                ← one level, one dataset, one set
│   └── report.py             ← results.md and charts
└── evals/                    ← offline tests
```

From the repo root (PowerShell):

```
$env:PYTHONPATH = ".;topics/16-json-output-gsm8k"
.venv\Scripts\python -m jsonfmt.build_data
.venv\Scripts\python -m jsonfmt.run --level 2 --data gsm8k --set main --dry-run
.venv\Scripts\python -m jsonfmt.run --level 2 --data gsm8k --set heldout --yes
.venv\Scripts\python -m jsonfmt.report
```

</details>
