# 11 · If an agent won't check its work, can the tools check it instead?

In [topic 09](../09-agentic-patterns-bird/) my SQL agent had a `run_sql` tool and ten steps. It still answered at once most of the time. Dozens of its final queries used table names that SQLite can't read, and it had run none of them before sending them in. That post ended with an idea I didn't test: stop asking the agent to check, and make the check part of the tool.

Anthropic's [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) has a name for this. In its appendix on tools it says: "Poka-yoke your tools. Change the arguments so that it is harder to make mistakes." So this time I left the model and the prompts alone and changed only the tools.

## Mistake-proof tools, in Anthropic's words

The article's advice, in my words:

1. **Shape the tool so the common mistake is hard to make.** Its example: a coding agent kept getting relative file paths wrong, so "we changed the tool to always require absolute filepaths—and we found that the model used this method flawlessly."
2. **Let the agent get "ground truth" from the environment at each step**, such as tool results or running code, to see how it's doing.

It shows no numbers for either one. It also says the page is old now: "Much of the tooling landscape described in this post has changed since December 2024."

If it holds, the lesson is simple. When an agent keeps making the same mistake, fix the tool before you fight the prompt.

## Same agent, four sets of tools

### The question

**If I change only the agent's tools, does it get more SQL questions right, and does it close the gap to a plain one-prompt workflow?**

### The data

The questions come from [BIRD](https://bird-bench.github.io/) Mini-Dev: real SQLite databases, each question with a hint and a correct query written by BIRD's authors. A query is **right** when it returns the same rows as theirs. All 11 databases (75 tables) sit in one "warehouse", so the agent first has to find the right database.

- **Main set:** topic 09's 60 questions on 6 databases. This is where I wrote the new tool text.
- **New held-out set:** 60 questions that no earlier topic used, on the 5 other databases. Same mix: 18 simple, 30 moderate, 12 hard. I didn't reuse topic 09's held-out set, because that's where I found the bad table names. Testing the fix on it would be tuning on it. Nobody read these 60 before the runs.

### The levels

Each level is topic 09's code, with one switch flipped.

| Level | What it does |
|---|---|
| **0 · one prompt** | One call sees all 75 tables and answers with the database and the SQL. Topic 09's simplest workflow, the one to beat. |
| **5 · free agent** | Topic 09's agent, unchanged: `describe` a database, `run_sql`, `answer`, at most 10 steps. Its table list shows names as `database.table`. |
| **5n · real names** | The table list is grouped by database and shows the **real table names**, never a `database.table` label. |
| **5g · checked answer** | `answer` **runs the query first**. If SQLite returns an error, the error goes back to the agent and it keeps going. Only a query that runs can end the task (on the last step, any answer is final). |
| **5ng · both** | Real names and the checked answer. |

![The five levels: one prompt, the free agent, and three tool changes](design/process-diagram.png)

## What counts as better

- **Right:** the final query returns BIRD's rows (order and duplicates ignored). Averaged over 3 repeats.
- **Same answer 3/3:** all 3 repeats end the same way.
- **SQL errors:** final answers that don't run at all.
- **Ran its query first:** the agent ran its exact final query with `run_sql` before answering. A check the `answer` tool does for it doesn't count here.
- **API errors** are counted apart, never scored as wrong.
- Cost and median seconds per question.

The model is `gpt-6-luna`, the cheap model from topic 09, in every role.

**What the article suggests:** tools that make mistakes hard, and checks against the real environment, make agents work better. No numbers.

**What I expected:** I didn't write down a guess. The guesses in the design were Claude's, written before any run, for the new held-out set: free agent about 45%, real names about 55%, checked answer about 55%, both about 58%, one prompt about 60%. The bet: the tools close most of the gap to one prompt, not all of it.

## The tool fixed the error, and nearly the gap

Full tables: [`results.md`](results.md). Every number below comes from the run files.

**Headline:** on the new held-out set, the checked answer took the agent from **55%** to **67%** right, one point behind the one-prompt workflow at **68%**. The agent itself still almost never checked its own work.

### 1 · On new questions, the checked answer helped most

![Right answers by level, main set and new held-out set](charts/right-by-level.svg)

On the **new held-out set**, the free agent was right **55%** of the time. Real names took it to **62%**. The checked answer took it to **67%**, and both together also landed at **67%**. That's **+7**, **+12** and **+11** points. One question is worth 1.7 points, and repeats of the same level moved by up to 9 points. So the checked answer's gain is clear, and the real-names gain is inside the noise.

On the **main set** the picture is flatter. The free agent got **46%**, and the three tool levels got **51–52%**, gains of 5 to 6 points. Repeats there also moved by up to 9 points, so I wouldn't rank them.

### 2 · The agent got much steadier

![Same answer in all 3 runs, by level](charts/same-answer-by-level.svg)

This moved more than accuracy did. On the new held-out set, the free agent gave the same answer in all 3 runs for **50%** of questions. With the checked answer: **84%**. With real names: **79%**. Right all 3 times went from **34%** to **62%** with the checked answer.

On the main set it went from **48%** to **68–73%**.

### 3 · Broken queries went to zero

On the new held-out set, **21%** of the free agent's final answers were SQL that didn't run. With real names: **1%**. With the checked answer, or both: **0%**. On the main set: **16%** for the free agent, **2%** with real names, **0%** with either checked level.

Real names removed the cause: the agent no longer had `database.table` labels to copy. The checked answer caught what was left. With both on, it had almost nothing to catch: **0.01** answers sent back per question. With the checked answer alone it sent back **0.24** per question on the held-out set and **0.15** on main.

### 4 · The agent still didn't check on its own

The agent ran its own final query first in only **0–3%** of answers, at every level. It answered at once in **54–70%** of them. The tools changed what got through, not how the agent worked.

Topic 09's what-if points the same way. I re-ran the free agent's stored queries offline with the `database.table` names allowed. On the held-out set, **21 of 37** answers that failed on those names would have been right: **67% instead of 55%**. That's the same 67% the checked answer reached for real.

### 5 · One prompt still came out on top

The plain one-prompt workflow was right **68%** of the time on the held-out set and **54%** on main. Every tool level was 1 to 6 points behind it on held-out and 2 points behind on main. The checked answer got closest: **-1** on held-out, and **+1** on same answer 3/3 (**84%** vs **83%**). Those gaps are inside the noise. Fixing the tools made the agent about as good as the workflow, not better.

Cost didn't change much. Every level cost **$0.00025–0.00044** per question, with medians of **4.0–7.4 s**.

### What I expected vs. what happened

| Guess (Claude's, held-out set) | What happened |
|---|---|
| Free agent about 45% | **55%** |
| Real names about 55% | **62%** |
| Checked answer about 55% | **67%** |
| Both about 58% | **67%** |
| One prompt about 60% | **68%** |
| The tools close most of the gap, not all | **Closer than that:** the checked answer ended 1 point behind, inside the noise |

Every guess was too low. These new held-out questions may just be easier than topic 09's.

## What I'd do with this

- **Put the check where the answer is accepted.** Asking the agent to test its work didn't work in topic 09, and it still didn't here. A tool that refuses a query that doesn't run got broken answers to **0%** with no change to the model or the prompt.
- **Make the right names the easy names.** Much of the fix was just showing real table names. If a tool's input can be copied wrong, change what the agent copies from.
- **Score the rows anyway.** "It runs" is not "it's right". The checked answer still got a third of held-out questions wrong. The tool checks that SQLite accepts the query; only BIRD's key says it answers the question.
- **A workflow is still a fine default.** One prompt did as well as the best agent here, in one call.

## What this doesn't show

- **I didn't spot-check the answer key.** The spot-check sheet is in [`spot-check.md`](spot-check.md), but I didn't fill it in. I used BIRD's published key as it is, as in topics 05, 07 and 09.
- **Not the article's model.** Anthropic's article is about agents built on Claude. Every role here is `gpt-6-luna`. No other model was tested.
- **One task, one benchmark.** Text-to-SQL on SQLite. The article's own example is file paths in a coding agent. Other tools weren't tested.
- **60 questions per set.** One question is 1.7 points, and repeats moved by up to 9 points. Gaps smaller than that are noise.
- **The new held-out set isn't topic 09's.** Compare levels within this topic, not with topic 09's held-out numbers.
- **"Ran its query first" is topic 09's measure.** It counts a run of the exact final query with any result. If the agent ran a failing query and sent it anyway, it still counts as checked. That would overstate checking; the numbers were near zero anyway.
- **Text tools, not function calling.** The agent writes `<tool>…</tool>` in its answer. Native tool calling was not tested.
- **The SQL timeout is 10 seconds**, in the checked answer and in scoring. A query the check accepted just under the limit could time out in scoring and count as wrong. Rare, but possible.
- **API errors** were left out of the rates and counted: 0 to 4 per level and set.
- **Small gaps in the build, found by the review and left as they are:**
  - The plan's run order had no level-5 smoke run, so the level-5 full run would have refused on its cost estimate. I ran a level-5 smoke run first.
  - The cost estimate for the new set reused the cost per question measured on main-set smoke runs. The per-command budget and the in-run ledger still capped spend.
  - `test_draw_new_maps_bird_fields` can pass without checking the field values.
  - `test_0_and_5_are_topic09_unchanged` compares topic 09's `solve` with itself, so it only checks that levels 0 and 5 are routed to topic 09's code.

**Data credit.** Questions, hints, correct queries and databases come from **BIRD Mini-Dev** (Li et al.), CC BY-SA 4.0. See [`data/NOTICE.md`](data/NOTICE.md).

## How it's built

### The data

- **Source:** BIRD Mini-Dev SQLite, the same pinned files as topics 05, 07 and 09. Nothing new downloaded.
- **Main set:** topic 05's `main.json`, unchanged.
- **New held-out set:** `python -m pokayoke.data` draws 60 of the 162 distinct unused questions on card_games, financial, student_club, superhero and toxicology, with seed 2026. `data/new.json` keeps the questions, and `build_log.json` the pool.
- **No leaks:** the model sees the question, the hint and the table list. The correct query, the difficulty and the right database never reach a prompt.

### The evals

**30 offline tests** (no API calls, a fake model, tiny SQLite databases built in the test):

- **Data:** the mix and seed, no question from an earlier set, held-out databases only, no repeated ids.
- **Levels:** the real-names list has no `database.` prefix; 5n's prompt differs from topic 09's only in the table list; the checked answer sends back a failing query and accepts the fixed one, accepts an empty result, and takes any answer on the last step; no level shows the correct query or the difficulty.
- **Runner:** a dry run spends nothing, API errors are kept apart, repeated question ids are refused.
- **Report:** both sets and every level, "not run" when a run is missing, the what-if line, the noise line from the question count.

### Lessons from building it

- **BIRD lists two questions twice.** Ids 137 and 138 appear twice in the raw file. The first draw picked both copies, so the "60" new questions were 58 distinct ones. The review before any run caught it. The draw now keeps each id once, and the runner refuses repeated ids. The set was redrawn by code before anyone read it.
- **Count habits over answered runs only.** A run that hits the step cap has no answer, so it can't have "answered at once". Counting those would have bent the habit numbers. A test now checks this.
- **Record what the check sent back.** The first version of the checked answer counted rejections but threw away the query and the error. Now every rejection is saved with its step, its SQL and the error.
- **The noise line was hard-coded.** "One question is 1.7 points" was typed in, right only for 60 questions. It now comes from the question count.

<details>
<summary><b>The folder and how to run it</b></summary>

```
11-poka-yoke-agent-bird/
├── README.md        ← this page
├── results.md       ← full results, built from the run files
├── spot-check.md    ← 20 main-set questions for checking the key (not filled in)
├── charts/          ← SVG charts, built from the run files
├── design/          ← design.md, plan.md, process-diagram.html / .png
├── pokayoke/        ← the code: new held-out set, levels 5n / 5g / 5ng, runner, report
├── data/            ← new.json, build_log.json, NOTICE.md
├── evals/           ← offline tests
└── runs/            ← raw run files (git-ignored)
```

From the repo root (Git Bash on Windows; on Mac or Linux, separate the paths with `:` instead of `;`), with `OPENAI_API_KEY` in `.env` and topic 05's `data/raw/` in place:

```bash
export PYTHONPATH=".;topics/05-evaluator-optimizer-text-to-sql;topics/07-text-to-sql-where-it-breaks;topics/09-agentic-patterns-bird;topics/11-poka-yoke-agent-bird"
python -m pokayoke.run --level 5g --set main --dry-run      # cost estimate only
python -m pokayoke.run --level 5g --set main --repeats 3    # asks before spending
python -m pokayoke.report                                   # results.md and charts
python -m pytest topics/11-poka-yoke-agent-bird/evals -q
```

</details>
