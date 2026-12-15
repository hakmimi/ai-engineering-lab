# 15 · Should you still tell a reasoning model to "think step by step"?

"Think step by step" may be the most copied line in prompt writing. OpenAI's [Reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices) now says to leave it out: models that already reason before they answer don't need it.

The guide gives no numbers. So I took a task this lab already knows, writing SQL for BIRD questions, and changed one line of the prompt.

## One line OpenAI says to drop

The guide's advice, in short:

1. Keep prompts simple and direct. The model reasons on its own.
2. Don't ask it to "think step by step" or "explain your reasoning". In its words, such prompts are "unnecessary" and "may not enhance performance (and can sometimes hinder it)".
3. "Try zero shot first, then few shot if needed."

It shows no results, and it doesn't say how big "hinder" might be.

If it's true, a lot of prompts carry a line that does nothing, or a little harm. And you should start without examples, and add them only if the plain prompt falls short.

## Same question, three prompts

### The question

**If the model already reasons on its own, does "think step by step" help, do nothing, or hurt? And do three worked examples help?**

### The data

The questions come from [BIRD](https://bird-bench.github.io/) Mini-Dev: real SQLite databases (schools, Formula 1, a bank, superheroes and more). Each question has a hint and a correct query written by the BIRD team. I never write the key.

- **Main set:** the same 60 questions on 6 databases that topics 05, 07, 09 and 11 used. Tuning would be allowed here (I didn't tune anything).
- **New held-out set:** 60 questions on the 5 other databases that no earlier topic had used, drawn once with seed 2026 (18 simple, 30 moderate, 12 challenging). Topic 05's held-out set had been run by four topics by now, so I left it out, and topic 11's new set too.

### The levels

Every level sends the same text, except one part.

| Level | What changes |
|---|---|
| **1 · plain** | Schema, hint, question, and the last line "Put only the final query (one SELECT statement) in `<sql></sql>`." |
| **2 · step by step** | The last line becomes "Think step by step, then put only the final query …" |
| **3 · three examples** | Plain, plus three worked examples (question, hint, correct SQL) before the question |

"Plain" needed care. Topic 05's prompt, which I started from, already said "Think it through in `<thoughts>`". That is itself a think-first prompt, so I dropped it for level 1.

The three examples are one simple, one moderate and one challenging question, each from a different main database, drawn from questions no eval set uses. They are the same three for every question.

![The three prompts, from plain to three examples](design/process-diagram.png)

## Right rows, and how much it thinks

- **Right:** the query returns the same rows as BIRD's query (order and duplicates ignored). Averaged over 3 repeats. A query that fails to run counts as wrong.
- **Reasoning tokens:** the hidden thinking the model does before it answers, per call, as the API reports it.
- **Visible output tokens:** what it actually writes, per call.
- **Kept apart:** answers I couldn't read and API errors. There were none.

**What the article suggests:** step by step is "unnecessary" and "can sometimes hinder"; start zero shot. No numbers.

**What I expected:** I asked Claude to write the guess before the runs (Claude's guess, owner delegated). Held-out set: plain about 56%, step by step about 56%, three examples about 58%. The bet: step by step makes no real difference but makes the model write more, and the examples help a little at most.

## The line did nothing

The short answer: **"think step by step" didn't change the score, and it didn't change how much the model thought.**

### 1 · All three prompts scored about the same

![Right answers by prompt, main and new held-out set](charts/right.svg)

On the main set, plain got **55.0%** right, step by step **55.6%**, and three examples **55.6%**. That's a gap of a third of a question.

On the new held-out set, plain and three examples both got **59.9%**, and step by step **58.2%**. That's about one question out of 59. The repeats of a single prompt moved more than that: three examples ranged from **55.9% to 62.7%** across its three runs. So I read all three as a tie.

The hardest questions moved the most, but there are only 12 per set. On held-out challenging questions, step by step got **47.2%** against **52.8%** for plain. On main challenging questions it went the other way, **44.4%** against **41.7%**. That looks like noise, not "hinder".

### 2 · The model thought just as much either way

![Reasoning and visible tokens per call](charts/tokens.svg)

The plain prompt already reasoned: **221.5** reasoning tokens per call on the main set. Step by step gave **223.3**. On the held-out set, **180.5** against **188.9**. The visible answer didn't grow at all (**79.2** vs **78.9** on main, **69.4** vs **69.5** on held-out).

The examples cut both a little: **191.9** reasoning tokens on main and **169.0** on held-out. Maybe seeing finished queries leaves it less to work out.

### What I expected vs. what happened

- Plain about 56% → **59.9%** on held-out.
- Step by step about 56%, no real difference → **58.2%**, a tie. The "no difference" part was right.
- Step by step makes it write more → **wrong**. Visible tokens stayed at **69.5** vs **69.4**.
- Examples help a little at most → **59.9%**, the same as plain.

## What I'd change in my prompts

- **Drop "think step by step" for reasoning models.** On this task it cost nothing and bought nothing. The model already thinks, and the line doesn't make it think more.
- **Start zero shot.** Three examples didn't beat the plain prompt on either set. If I add examples later, I'll test them on a held-out set first, because one lucky run can look like a gain (their repeats spanned almost 7 points).
- **Read your "plain" prompt again.** The prompt I started from had a "think it through" line I had stopped noticing. A baseline that already tells the model to think isn't a baseline.

## What this doesn't show

- **Spot check not done by the author; published answer keys accepted.** I prepared a sheet of main-set questions with their gold SQL and rows (`spot-check.md`), but the paid runs were made without me marking it. BIRD's queries are used as published.
- **One small model.** The guide is about OpenAI's reasoning models in general. I used one, `gpt-6-luna`, at its default reasoning setting. A bigger model, or another effort setting, might react differently.
- **One wording and one set of examples.** I didn't test "explain your reasoning", and I used one fixed set of three examples.
- **Small sets.** 60 questions per set, 3 repeats. One question is 1.7 points; the repeats of one prompt moved by up to almost 7 points. Smaller gaps than that are not clear effects.
- **One held-out question couldn't be scored.** BIRD's own query for question 518 didn't finish within the 10-second limit (nor in a separate 90-second try). Every prompt still answered it, and its cost counts, but held-out accuracy is out of 59.
- **The guesses were Claude's.** The author asked Claude to write them before the runs.
- **The earlier "think in tags" number isn't part of this test.** Topic 05's prompt, with the `<thoughts>` line, got 54% on the main set (its `results.md`). That ran weeks earlier with a larger answer cap, so it's context only.
- **The runner changed slightly between runs.** The plain run on the main set was made before the runner started saving failed reference queries. No reference query failed on the main set, so its numbers are not affected.

**Data credit.** BIRD Mini-Dev by the BIRD-SQL team, CC BY-SA 4.0. See [`data/NOTICE.md`](data/NOTICE.md).

## How it's built

### The data

- **Source:** BIRD Mini-Dev SQLite (500 rows, 498 distinct questions), the same pinned files as topics 05, 07, 09 and 11. Nothing new was downloaded.
- **The sets:** main = topic 05's 60 main questions, unchanged. New held-out = 60 of the 102 unused questions on the 5 held-out databases, drawn with topic 11's seeded draw (seed 2026). The draw leaves out topic 05's main and held-out sets and topic 11's new set; there is no overlap by question id or by question text. The 3 examples come from the 216 unused questions on the main databases, and their queries were checked to run.
- **No leaks:** the model sees the schema, the hint and the question (plus the 3 examples at level 3). The gold SQL of the asked question and its difficulty never reach a prompt.

### The evals

8 offline tests with a fake model, in `evals/test_stepbystep.py`. They check that step by step changes only the last line, that "plain" has no think line, that the asked question's gold SQL never appears in a prompt, that the held-out set and the examples share no id or question text with earlier sets, that smoke runs can't use the held-out set, that a failed reference query is not scored as a model mistake, and that the spend line counts every run file.

### Lessons from building it

- **The "plain" prompt wasn't plain.** Topic 05's prompt asked the model to think in `<thoughts>` tags. Reusing it as-is would have compared "think step by step" with "think it through" and called it "plain vs step by step". A test now checks that level 1 has no think line.
- **A slow answer key looked like a model mistake.** BIRD's query for question 518 timed out. Without care, every prompt would have scored "wrong" on it. The runner records failed reference queries, and the report leaves them out of accuracy for every prompt alike.
- **Overlap by id isn't enough.** I also checked question text, in case BIRD lists one question under two ids. It doesn't, here.
- **The tests weren't in the suite.** The first version of this folder wasn't listed in `pyproject.toml`, so the full test run skipped it. It's listed now.
- **No full run before proof of reasoning.** The runner refuses full runs until a main-set smoke run shows the model spends reasoning tokens. Without that, the whole question ("does it already reason?") would be moot.

<details>
<summary><b>The folder and how to run it</b></summary>

```
15-step-by-step-reasoning-bird/
├── README.md           ← this page
├── results.md          ← every number, built from run files only
├── charts/             ← right.svg, tokens.svg
├── spot-check.md       ← 10 simple + 10 challenging main questions and the 3 examples (not marked)
├── data/
│   ├── heldout.json    ← the 60 new held-out questions
│   ├── examples.json   ← the 3 example question ids
│   ├── build_log.json
│   └── NOTICE.md
├── design/             ← design.md, process-diagram.html/.png
├── stepbystep/
│   ├── run.py          ← builds the sets, runs one prompt on one set
│   └── report.py       ← results.md and charts
└── evals/              ← offline tests
```

From the repo root (PowerShell), with topic 05's BIRD files in its `data/raw/`:

```
$env:PYTHONPATH = ".;topics/05-evaluator-optimizer-text-to-sql;topics/11-poka-yoke-agent-bird;topics/15-step-by-step-reasoning-bird"
.venv\Scripts\python -m stepbystep.run --raw topics/05-evaluator-optimizer-text-to-sql/data/raw --level 2 --set main --dry-run
.venv\Scripts\python -m stepbystep.run --raw topics/05-evaluator-optimizer-text-to-sql/data/raw --level 2 --set heldout --yes
.venv\Scripts\python -m stepbystep.report
```

</details>
