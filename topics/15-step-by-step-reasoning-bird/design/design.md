# Topic 15: Should you still tell a reasoning model to "think step by step"? (BIRD Mini-Dev) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat, stop 2)
Folder: `topics/15-step-by-step-reasoning-bird/` in `hakmimi/ai-engineering-lab`
Source article: OpenAI, "Reasoning best practices" (no date on the page),
https://developers.openai.com/api/docs/guides/reasoning-best-practices
Data: BIRD Mini-Dev (Li et al., 2023/2024), https://github.com/bird-bench/mini_dev, CC BY-SA 4.0, the same pinned files
as topics 05, 07, 09 and 11 (nothing new downloaded).

## 1. Intent

OpenAI's guide tells people how to prompt its reasoning models. One of its tips: "Avoid chain-of-thought prompts…
prompting them to 'think step by step' or 'explain your reasoning' is unnecessary." It says such prompts "may not enhance
performance (and can sometimes hinder it)". On examples: "Try zero shot first, then few shot if needed". The page cites
no experiments and shows no numbers.

This topic takes one task the lab knows well, text-to-SQL on BIRD, and changes one sentence of the prompt: none, "think
step by step", or three worked examples. BIRD's gold SQL decides right / wrong by the rows it returns. We never write the
key.

The question for the reader: **if your model already reasons on its own, does "think step by step" still help, do
nothing, or hurt?**

This is the **small version** (agreed in chat 2026-12-15): one cheap model, three prompt levels, 60 + 60 questions, a
**new held-out set**, 3 repeats. "No difference" is a possible result and would be reported as one.

## 2. The claims under test (decided)

| # | Article's claim | How we test it |
|---|---|---|
| 1 | "think step by step" is "unnecessary" for reasoning models | Right: level 2 (step by step) vs level 1 (plain) |
| 2 | It "may not enhance performance (and can sometimes hinder it)" | The same gap, with the noise floor; a drop below level 1 counts as "hinder" |
| 3 | "Try zero shot first, then few shot if needed" | Right: level 3 (three examples) vs level 1 |

Not tested: "explain your reasoning" (a second wording), reasoning effort settings, other OpenAI models, other tasks.

**Is `gpt-6-luna` a reasoning model?** Checked in the repo (2026-12-15): `shared/llm.py` does not say. Topic 03's smoke run
(2026-11-09) found it accepts `reasoning: {"effort": "none"}` (`topics/03-input-tokens-latency-contract-nli/ndaspeed/config.py`),
which suggests it is a reasoning model with an effort setting. The repo does **not** record its default effort or whether
it spends reasoning tokens at that default: topic 03 ran at "none" (0 reasoning tokens in all its run files), and
`shared/llm.py` does not save reasoning tokens. The build records them (see 7), and the smoke run settles it before the
full runs. If the model spends no reasoning tokens at its default, that goes to the author before going on.

## 3. The data (decided)

BIRD Mini-Dev SQLite: 500 rows on 11 databases, each with a hint, gold SQL by the BIRD authors, and a difficulty. Two ids
(137, 138) are listed twice with identical rows, so 498 distinct questions. Topic 05 split the databases 6 / 5 (seed
2026): main databases and held-out databases.

Counted on the pinned file (2026-12-15), after taking out topic 05's main and held-out sets (120) and topic 11's new
held-out set (60):

| Pool | Count | Used for |
|---|---|---|
| Unused, 5 held-out databases | **102**: simple 20, moderate 58, challenging 24 | the new held-out set |
| Unused, 6 main databases | **216**: simple 74, moderate 100, challenging 42 | the 3 examples of level 3 |

**Left out:** topic 05's held-out set and topic 11's new set (both looked at by earlier topics).

## 4. The levels (decided)

Topic 05's level 0 code, schema text and answer reader (`sqlloop`), one call per question. Every level sends the same
text except one line.

| Level | What it does |
|---|---|
| **1 · plain** | Topic 05's one-prompt level (schema, hint, question), with the last line: "Put only the final query (one SELECT statement) in `<sql></sql>`." |
| **2 · step by step** | Level 1, last line: "Think step by step, then put only the final query (one SELECT statement) in `<sql></sql>`." |
| **3 · three examples** | Level 1, plus 3 worked examples (question, hint, gold SQL) before the question |

No level 0 without a model: there is no free baseline that writes SQL. Level 1 is the baseline.

**Note on "plain" (decided at stop 2: drop the line).** Topic 05's level 0 prompt is not plain: its last line says "Think it through in
`<thoughts></thoughts>`, then put only the final query (one SELECT statement) in `<sql></sql>`." That is itself a "think
first" prompt. Claude's recommendation: drop that line for level 1, as in the table above. Topic 05's own level 0 runs
(main set, same model, run 2026-11-09) can then be shown as a free reference point ("think in tags"), main set only.

**The 3 examples:** one simple, one moderate, one challenging, drawn with seed 2026 from the 216 unused questions on the
main databases, each from a different database, each gold query checked to run. The same 3 for every question. Their
schemas are not shown (only question, hint and SQL). They never come from an eval set. On the main set an example can
share a database with the question; on the held-out set it never can. Reported per set, so this shows.

## 5. Data sets (decided)

- **Main set (tuning allowed):** topic 05's 60 main questions, unchanged (18 simple / 30 moderate / 12 challenging), so
  numbers compare with topics 05, 07, 09 and 11.
- **New held-out set (never tuned on):** **60 new questions** from the 102 unused questions on the 5 held-out databases,
  seed 2026, 18 simple / 30 moderate / 12 challenging, built the way topic 11 built its set (`pokayoke/data.py`: ids
  sorted, duplicates kept once, sampled per difficulty). **Why new:** topic 05's held-out set has been run by four
  topics, and topic 11's new set will have been looked at by the time this runs.
- **No leaks:** the model sees the schema, the hint and the question (and in level 3 the 3 examples). Gold SQL of the
  asked question and its difficulty never reach a prompt. A test checks it.
- **Spot check:** 10 + 10 main-set questions (the 10 simplest and the 10 most challenging) with their gold SQL and rows,
  and the 3 examples, for the author (stop 3). Not the new held-out set: nobody looks at it before the runs.

## 6. What is measured (decided)

Per level and set, **3 repeats**.

| KPI | Meaning |
|---|---|
| **Right** (main KPI) | The query returns the gold rows (BIRD's rule, order and duplicates ignored; topic 05's scorer) |
| Right by difficulty | simple / moderate / challenging |
| **Same answer 3/3** | All 3 repeats end the same way |
| SQL errors | Final queries that don't run |
| Unreadable answers / API errors | Kept apart, never scored as wrong |
| **Reasoning tokens, visible output tokens** | Per call: does "step by step" change how much the model thinks or writes? |
| $, seconds | Per question |

**What the article suggests:** step by step is "unnecessary" and "can sometimes hinder"; zero shot first. No numbers.
**What topic 05 saw (not a test of this):** its level 0 (the "think in tags" prompt) was right on 54% of the main set
(topic 05's `results.md`, 3 repeats).
**What I expect** (written 2026-12-15, before any run): the author asked Claude to write the guesses.
**Claude's guess (owner delegated)**, right, new held-out set: level 1 ≈ 56%, level 2 ≈ 56%, level 3 ≈ 58%. Bet: "step
by step" makes no difference beyond the noise floor but raises visible output tokens; the examples help a little at most.

`results.md` is generated from run files only.

## 7. How it gets made

Decided (carried over from earlier topics):
- Python, pytest, offline tests with a fake `llm_call`. LLM calls through `shared/llm.py`.
- Runner: `--level`, `--set`, `--repeats`, `--limit`, `--dry-run`, `--yes`, `--budget`, `--workers`. Run files via
  `shared/runs.py`, under `runs/` (git-ignored).
- Graphs via `shared/charts.py`. Blog post via `shared/publish_post.py`.
- Keys only in the git-ignored `.env`. Work in a separate worktree and branch.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna` at its **default** reasoning effort (as topics 05, 09 and 11; `llm_call` has no effort setting).
  The article is about OpenAI's reasoning models in general; this is one small one. Said in Limitations.
- **Shared-file change (flag):** `shared/llm.py`'s `CallRecord` gets `reasoning_tokens: int = 0`, filled from the
  Responses API's `usage.output_tokens_details.reasoning_tokens`. Additive (default 0), no other topic changes, cost
  unchanged (reasoning tokens are already inside `output_tokens`). Topic 16 needs the same field; whichever merges
  second keeps both changes.
- **Budget** (upper side; input from topic 05's real API counts for the same prompt and databases, level 0: main 2,688
  tokens mean, held-out databases 1,841; no cache discount; 60 × 3 = 180 calls per level and set):

  | Level | Input / call | Output / call | Main | Held-out |
  |---|---|---|---|---|
  | 1 · plain | 2,688 / 1,841 | 322 (topic 05's measured mean, with its thoughts line) | $0.077 | $0.062 |
  | 2 · step by step | 2,688 / 1,841 | 1,000 (assumed: above topic 05's largest, 998) | $0.138 | $0.123 |
  | 3 · three examples | + 1,085 (3 largest pool examples, characters ÷ 4) | 322 | $0.097 | $0.082 |
  | **Total** | | | | **$0.58** |

  Topic 05's real level 0 cost, with the cache, was $0.035 per 180 calls, so the real total is likely well under this.
  Per command `--budget` $1; topic ceiling **$5**.
- **Reuse:** import topic 05's `sqlloop` (schema text, SQL runner, scorer, `read_sql`) and copy topic 11's seeded draw.
- **Package:** `stepbystep`. Branch `topic-15-step-by-step-reasoning-bird`, worktree `C:\Workshop\ai-engineering-lab-topic15`.

**Build order (blocker).** The new held-out set must leave out topic 11's `data/new.json`, which is only on the unmerged
branch `topic-11-poka-yoke-agent-bird`. Decided at stop 2: **build after topic 11 merges** (its post is set for 2026-12-21), then rebase on `main`.

## 8. Goals, non-goals, anti-goals

Goals:
- One clear answer, with the noise floor: does one sentence ("think step by step") or three examples change how often a
  reasoning model writes the right SQL, and how much it thinks?

Non-goals:
- A better text-to-SQL prompt. Reasoning effort settings. Many models. "Explain your reasoning".

Anti-goals (a failure even if it runs):
- Tuning anything on the new held-out set, or looking at it before the runs.
- Examples taken from an eval set. The model seeing gold SQL.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md` (blog structure), `design/` (this file, plan, process diagram), `data/` (new held-out set, the 3 example
ids, `build_log.json`, `NOTICE.md`), `stepbystep/`, `evals/`, `charts/`, `results.md`, `spot-check.md`.

## 10. Left to the builder

- How the 3 examples are laid out in the prompt (main set only).
- Pointing at topic 05's git-ignored `data/raw/` from the worktree, as topic 11 does.
- Chart layout.

## Decided at stop 2 (2026-12-15)

The author answered "Yes" to: "Do you approve all 3 designs with the recommended choices, the 3 dates, and the 2
downloads for topic 16?"

1. **"Plain":** topic 05's level 0 prompt **without** the "Think it through in `<thoughts>`" line. Topic 05's existing
   level 0 runs (main set) are shown as a free reference point ("think in tags"), not re-run.
2. **Guesses:** written by Claude, marked "Claude's guess (owner delegated)" (section 6).
3. **0 reasoning tokens in the smoke run:** not decided; if it happens, ask the author before the full runs (section 2).
4. **Publish date:** **2027-01-18T10:00:00+02:00**. Publish without asking again: **no** (not given). **Publish needs
   the owner's yes.**
5. **When to build:** after topic 11 merges (rebase on `main` first).

## Publish (decided at stop 2)

Date: **2027-01-18T10:00:00+02:00** · Publish without asking again: **no** (publish needs the owner's yes)

## Spot check (stop 3): not done

Stop 3 never happened: the paid runs were made without the author marking `spot-check.md`. The published BIRD key
(gold SQL) is accepted as is. The README's Limitations say so.
