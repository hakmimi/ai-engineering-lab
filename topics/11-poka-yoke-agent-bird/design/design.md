# Topic 11: If the agent won't check its work, can the tools make it? (BIRD Mini-Dev) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat)
Folder: `topics/11-poka-yoke-agent-bird/` in `hakmimi/ai-engineering-lab`
Source article: Anthropic (Erik S. and Barry Zhang), "Building effective agents", Dec 19, 2024, Appendix 2 "Prompt engineering your tools"
https://www.anthropic.com/engineering/building-effective-agents
Data: BIRD Mini-Dev (Li et al., 2023/2024), https://github.com/bird-bench/mini_dev, CC BY-SA 4.0, the same pinned
files as topics 05, 07 and 09 (nothing new downloaded).

## 1. Intent

Topic 09 found that a free agent lost to every workflow on held-out questions (45% vs 57–61%), and most of the gap was
one habit: it copied `database.table` labels into its SQL, and never ran a query before answering (0 of 35 failing
answers had been run first). The post ended with an untested idea: make checking a step the agent can't skip.

Anthropic's guide says the same thing in two places. Agents should "gain “ground truth” from the environment at each
step (such as tool call results or code execution) to assess its progress." And, in Appendix 2: "Poka-yoke your tools.
Change the arguments so that it is harder to make mistakes." Its example: "we changed the tool to always require
absolute filepaths—and we found that the model used this method flawlessly." It shows no numbers for the change. The
page itself says "Much of the tooling landscape described in this post has changed since December 2024."

This topic changes only the agent's tools, keeps the model and prompts of topic 09, and measures whether the gap closes.
BIRD's gold SQL decides right / wrong by the rows it returns. We never write the key.

The question for the reader: **if you can't make an agent check its work, can you build tools that check it for it?**

This is the **small version** (agreed in chat 2026-12-15): one task, one cheap model, 60 + 60 questions, 3 repeats,
and a **new held-out set** (see 5).

## 2. The claims under test (decided)

| # | Article's claim | How we test it |
|---|---|---|
| 1 | "Poka-yoke your tools": arguments that make mistakes harder help | Level 5n (real table names) vs level 5 |
| 2 | Agents should get "ground truth" at each step | Level 5g (answer runs the query first) vs level 5 |
| 3 | Fixing the tool, not the model, closes the gap to a workflow | Level 5ng vs level 0 (topic 09's best-and-simplest workflow) |

Not tested: other tasks, other models, native function calling, Anthropic's SWE-bench agent.

## 3. The data (decided)

BIRD Mini-Dev SQLite: 500 questions on 11 databases (75 tables), each with a hint, gold SQL by the BIRD authors, and a
difficulty. Topics 05/07/09 used 60 + 60 of them. **380 are unused**: 216 on the 6 main databases, 164 on the 5 held-out
databases (simple 38, moderate 90, challenging 36). Two of those (ids 137 and 138) are listed twice in the raw file,
identical rows, so the pool really holds **162 distinct questions** (moderate 88). Found by the pre-run review; each id
is kept once and the set redrawn, before anyone read it.

**Left out:** nothing new.

## 4. The levels (decided)

Topic 09's code, writer prompt, schema text and agent loop, unchanged except what each row says.

| Level | What it does |
|---|---|
| **0 · one prompt** | Topic 09's level 0: one call sees all 75 tables and answers `<database>` + `<sql>`. The workflow to beat. |
| **5 · free agent** | Topic 09's level 5, unchanged (`describe`, `run_sql`, `answer`; at most 10 steps). The baseline. |
| **5n · real names** | The starting table list shows each database with its **real table names** (`superhero: superhero, hero_power, …`), never a `db.table` label. Nothing else changes. |
| **5g · checked answer** | `answer` **runs the query first**. If SQLite returns an error, the error comes back as an observation and the agent keeps going; only a query that runs can be the final answer. On the last step an erroring answer is final (counted as an SQL error). |
| **5ng · both** | 5n + 5g. |

The prompt text for the new tool behaviour is written on the main set only.

## 5. Data sets (decided)

- **Main set (tuning allowed):** topic 09's 60 main questions, unchanged, so main-set numbers compare with topic 09.
- **New held-out set (never tuned on):** **60 new questions** drawn from the 162 distinct unused questions on the 5 held-out
  databases, seed 2026, the same mix as before (simple 18 / moderate 30 / challenging 12).
  **Why new:** topic 09's held-out set is where we found the table-name failure. Testing the fix on it would be tuning on
  held-out. The new questions are on the same 5 databases (so the trap is still there), but no one has looked at them.
- **No leaks:** the model sees the question, the hint and the schema. Gold SQL, difficulty and the right database never
  reach a prompt (topic 09's test is reused).
- **Spot check:** 20 main-set questions (the 10 simplest and the 10 most challenging by BIRD's difficulty) with their
  gold SQL and gold rows, for the author to check (stop 3). Not the new held-out set: nobody looks at it before the runs.

## 6. What is measured (decided)

Per level and set, **3 repeats**.

| KPI | Meaning |
|---|---|
| **Right** | The final query returns the gold rows (BIRD's rule, order and duplicates ignored) |
| **Same answer 3/3** | All 3 repeats end the same way |
| **SQL errors** | Final answers that don't run |
| **Checked before answering** | Share of answered runs where the agent ran that exact final query with run_sql first (any result), as topic 09 measured it; runs that hit the step cap have no answer and are left out. Settled before any run, after the review |
| Steps | Agent steps per question (cap 10) |
| API errors | Kept apart, never scored as wrong |
| $, seconds, calls | Per question (median seconds) |

**What the article suggests:** tools that make mistakes harder, and checking against the environment, make agents work
better. No numbers.
**What topic 09 suggests:** a what-if rerun said fixing the table names alone would take the agent from 45% to 61% on
the old held-out set.
**What I expect** (the author's guesses, written before any run): the author gave no guess (2026-12-15). **Claude's guesses**,
written 2026-12-15 before any run, new held-out set, right: level 5 ≈ 45%, 5n ≈ 55%, 5g ≈ 55%, 5ng ≈ 58%, level 0 ≈ 60%.
Bet: the tools close most of the gap, not all of it.

`results.md` is generated from run files only.

## 7. How it gets made

Decided (carried over): Python, pytest, offline tests with a fake `llm_call`; `shared/llm.py`, `shared/runs.py`,
`shared/charts.py`, `shared/publish_post.py`; runner flags `--level --set --repeats --limit --budget --workers --yes
--dry-run`; keys only in the git-ignored `.env`. Worktree `C:\Workshop\ai-engineering-lab-topic11`, branch
`topic-11-poka-yoke-agent-bird`.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna`, the same as topic 09, in every role.
- **Reuse:** import topic 09's `agentflow` (levels 0 and 5 as they are, the agent loop, scoring, what-if) and topic
  05's `sqlloop` (SQL runner, row comparison). New code only for 5n / 5g / 5ng, the new held-out set and the report.
- **Level 5 and 0 are re-run** on both sets, not copied from topic 09, so every level runs in the same weeks.
- **Budget:** topic 09 spent about $1 on 14 runs of 6 levels. This is 5 levels × 2 sets × 3 repeats; estimate
  **about $1**, measured by a smoke run before the full runs. Per command `--budget` $1; topic ceiling **$5**.
- **Package:** `pokayoke`.

## 8. Goals, non-goals, anti-goals

Goals: change only the tools, and measure right / same answer / SQL errors / checking, on questions nobody has seen.

Non-goals: a better prompt, a better model, beating BIRD, re-testing the workflows.

Anti-goals (a failure even if it runs):
- Tuning anything on the new held-out set, or looking at it before the runs.
- The model seeing gold SQL or the right database.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md`, `design/` (this file, plan, process diagram), `data/` (new held-out set ids, `NOTICE.md`), `pokayoke/`,
`evals/`, `charts/`, `results.md`, `spot-check.md`.

## 10. Left to the builder

Wording of the observation shown when `answer` is rejected (main set only), chart layout.

## Publish (decided at stop 2)

Date: **2026-12-21T10:00:00+02:00** · Publish without asking again: **no** (not given; ask before publishing)
