# Topic 12: The right table never reached the LLM. Can better search fix it? (LiveSQLBench-Large) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat)
Folder: `topics/12-table-search-livesql/` in `hakmimi/ai-engineering-lab`
Source articles:
- LinkedIn Engineering (Albert Chen et al.), "Practical text-to-SQL for data analytics", Dec 9, 2024,
  https://www.linkedin.com/blog/engineering/ai/practical-text-to-sql-for-data-analytics (re-read 2026-12-15)
- Pinterest Engineering, "How we built Text-to-SQL at Pinterest",
  https://medium.com/pinterest-engineering/how-we-built-text-to-sql-at-pinterest-30bad30dabff (not re-read: Medium
  refuses automated reads; what we use from it is in topic 06's design)
Data: the same as topic 06, unchanged: **LiveSQLBench-Large-v1** (CC BY 4.0, pinned `a418e108…`) and Snowflake's
**SQL-Schema-Retrieval** `livesqlbench_large_table` answer key (pinned `e60c65cf…`). Nothing new downloaded.

## 1. Intent

LinkedIn's SQL Bot finds tables with embedding search: "After retrieving the top 20 tables via EBR, we employ a LLM
re-ranker to select the top 7 tables for query writing." It lists "how many items to retrieve" among the things to
tune, but gives no number for it. It describes embedding search only (no keyword or hybrid search).

Topic 06 put numbers on LinkedIn's method. The LLM re-ranker was not the weak part: it kept nearly every needed table it
was shown, and invented almost none. **Search was.** On the held-out set, every needed table reached the top 20 for only
55% of questions (62% with Pinterest-style table summaries), so for the rest no re-ranker could be right.

This topic asks the next question, with the same data, sets and answer key, so the numbers compare directly with 06.
The answer key is Snowflake's list of tables used by the BIRD team's gold SQL. We never write it.

The question for the reader: **when search is the bottleneck, does showing the LLM more tables, or searching two ways
at once, get the right tables through?**

This is the **small version** (agreed in chat 2026-12-15): table finding only, three paid levels, one free control.

## 2. The claims under test (decided)

| # | Claim or question | How we test it |
|---|---|---|
| 1 | LinkedIn: "how many items to retrieve" is a setting to tune (their choice: 20 → 7) | Level 6 (top **30** → 7) vs topic 06's level 3 (top 20 → 7): all found, and does the LLM still pick well from more? |
| 2 | Our question, not the articles': keyword + embedding search together miss less than embeddings alone (LinkedIn uses embeddings only) | Level 7 (hybrid top 20 → 7) vs topic 06's level 3; level 8 (hybrid top 30 → 7) |
| 3 | Topic 06's open point: did level 5j win because of the joined tables, or just because it handed over 3 more? | Level 5c (free control) vs 5j |
| 4 | It stays practical | $ and seconds per question |

Not tested: business-definition lookup (kept for later), query writing, personalization, LinkedIn's knowledge graph.

## 3. The data (decided)

Unchanged from topic 06: 18 databases, **971 tables**, 332 SELECT questions with 1–8 gold tables each, column
descriptions by the BIRD team. Read from topic 06's data folder; `key.json` stays uncommitted, as in 06.

## 4. The levels (decided)

Every paid level uses topic 06's level 3 cards (table name + columns + column descriptions), its re-ranker prompt and
its rule for padding / cutting to 7. Only the search changes.

| Level | What it does | Cost |
|---|---|---|
| **3 · topic 06's baseline** | Embedding top 20 → LLM picks 7. **Numbers taken from topic 06's run files**, not re-run | free |
| **6 · bigger shortlist** | Embedding top **30** → LLM picks 7 | paid |
| **7 · hybrid search** | BM25 and embedding rankings fused with reciprocal rank fusion (k = 60, the usual default, not tuned), top 20 → LLM picks 7 | paid |
| **8 · hybrid + bigger** | Hybrid top 30 → LLM picks 7 | paid |
| **5c · control for 5j** | Topic 06's level 5 picks + search ranks 21–23 of level 5's search. 10 tables, like 5j | free (06's saved answers) |
| **Ceilings** | For embedding and hybrid search at 20, 30 and 40: are all needed tables in the list? No LLM | free |

## 5. Data sets (decided)

- Topic 06's sets, unchanged: **main 173** questions (9 databases, tuning allowed), **held-out 159** (the other 9).
- **Honest note on the held-out set:** all 332 questions were used in topic 06, so there is no fresh held-out set. The
  ideas for this topic were written after seeing 06's results, held-out included. To keep it fair, **every setting is
  fixed before any run** (30, 20, k = 60), nothing is tuned on either set, and the README says so.
- **No leaks:** the model sees only the question and the table cards; ids are opaque.
- **Spot check:** the key and questions are the same as topic 06's. Proposed: skip, as in 06 (author's call at stop 3).

## 6. What is measured (decided)

Free levels once; paid levels **3 repeats**.

| KPI | Meaning |
|---|---|
| **All found** (main KPI) | Every gold table is in the 7 (10 for 5c / 5j) |
| Table recall | Share of gold tables found |
| Search ceiling | All gold tables are in the list the LLM was shown |
| Made-up tables | Names the LLM returns that it wasn't shown |
| By number of tables needed | 1 / 2 / 3+ tables, as in 06 |
| API failures | Kept apart, not scored |
| $, seconds | Per question |

**What topic 06 found** (held-out, all found): level 3 55%, ceiling 55%; level 5 61%, ceiling 62%; 5j 78%.
**What I expect** (the author's guesses, written before any run): the author gave no guess (2026-12-15). **Claude's guesses**,
written 2026-12-15 before any run, held-out, all found: level 6 ≈ 60%, level 7 ≈ 58%, level 8 ≈ 63%; 5c ≈ 64% against
5j's 78%. Bet: a bigger list helps more than hybrid search, and the joined tables, not the extra 3, made 5j win.

`results.md` and `charts/*.svg` are generated from run files only.

## 7. How it gets made

Decided (carried over): Python, pytest, offline tests with fakes; `shared/llm.py`, `shared/runs.py`, `shared/charts.py`,
`shared/publish_post.py`. Worktree `C:\Workshop\ai-engineering-lab-topic12`, branch `topic-12-table-search-livesql`.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna` re-ranker and `text-embedding-3-small` embeddings, as in 06. Embeddings come from 06's cache
  (no new embedding cost).
- **Reuse:** import topic 06's `tablefind` (cards, BM25, embedding search, re-ranker, scoring) and read its run files
  for level 3 and 5. New code: fusion, the larger shortlist, the 5c control, the report.
- **Baseline from 06's files, not re-run:** saves money; the model and code are the same. The README says the baseline
  ran in November.
- **Budget:** 06 measured about $0.0015 per question for 20 described cards on the first repeat (later repeats hit the
  cache). Three levels, 30 cards for two of them: estimate **about $2–3**, checked by `--dry-run` and a 5-question smoke
  run. Per command `--budget` $1; topic ceiling **$5**.
- **Author decision 2026-12-15 at stop 3:** no spot check (the key is topic 06's; correction 2026-12-15: topic 06 was not spot-checked either, see its README). Only
  level 6 is run (main and held-out); 5c is free. Levels 7 and 8 are **not run** (~$2.0 saved): the free search
  ceilings already show level 7 cannot beat topic 06's level 3 on held-out and level 8 can at most tie. `results.md`
  shows them as "not run"; no numbers are estimated for them.
- **Package:** `tablesearch`.

## 8. Goals, non-goals, anti-goals

Goals: raise the search ceiling and see whether more tables or two kinds of search get the needed tables to the LLM.

Non-goals: new embedding models, tuning k or the list sizes, query writing.

Anti-goals (a failure even if it runs):
- Choosing list sizes or fusion settings from results.
- The model seeing the key.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md`, `design/` (this file, plan, process diagram), `data/NOTICE.md`, `tablesearch/`, `evals/`, `charts/`,
`results.md`.

## 10. Left to the builder

BM25 tokenisation (reuse 06's), tie-breaking in fusion, chart layout.

## Publish (decided at stop 2)

Date: **2026-12-28T10:00:00+02:00** · Publish without asking again: **no** (not given; ask before publishing)
