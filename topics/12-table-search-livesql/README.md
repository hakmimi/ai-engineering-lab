# 12 · When search misses the table, does a longer list or a second search help?

[Topic 06](../06-text-to-sql-table-retrieval/) ended on an awkward number. On new databases, the right tables were all in the search's top 20 for only **55%** of questions. The LLM after the search did its job well. It just never saw the tables it needed for the rest. So the weak part wasn't the model. It was the list.

LinkedIn's [Practical text-to-SQL for data analytics](https://www.linkedin.com/blog/engineering/ai/practical-text-to-sql-for-data-analytics) uses that exact setup: "After retrieving the top 20 tables via EBR, we employ a LLM re-ranker to select the top 7 tables for query writing." It names "how many items to retrieve" as something to tune, but gives no number for it. So I tried the two obvious fixes: show the LLM a longer list, and search two ways at once.

## Search 20, pick 7, and the knob nobody turns

LinkedIn's table finding, in my words:

1. **Search.** Turn the question and every table into embeddings, and take the **20** closest tables.
2. **An LLM picks.** Show those 20 to a model and let it choose the **7** the query needs.

They list how many items to retrieve among the things to tune, and they use embedding search only. No keyword search, no mix of the two. They show no numbers for either choice.

If the list size is the bottleneck, the fix is cheap: change one number. If keyword search catches what embeddings miss, the fix is a second index. Either one would be worth knowing before building anything fancier.

## 971 tables, the same questions, one change at a time

### The question

**When search is what loses the right tables, does showing the LLM 30 tables instead of 20, or mixing keyword and embedding search, get them through?**

### The data

Everything is topic 06's, unchanged, so the numbers compare directly:

- **The tables:** [LiveSQLBench-Large](https://huggingface.co/datasets/birdsql/livesqlbench-large-v1) from the BIRD team. 18 databases, **971 tables** in one pool, with column descriptions.
- **The answer key:** Snowflake's [SQL-Schema-Retrieval](https://huggingface.co/datasets/Snowflake/SQL-Schema-Retrieval), which lists the tables each of the BIRD team's correct queries uses. I didn't write it.
- **Main set:** 173 questions on 9 databases.
- **Held-out set:** 159 questions on the other 9.

One honest catch: all 332 questions were already used in topic 06, and I wrote the ideas for this topic after seeing topic 06's results, held-out included. There is no fresh held-out set here. To keep it fair, every setting (30 tables, top 20, the fusion constant k = 60) was fixed before any run, and nothing was tuned on either set.

### The levels

Every paid level uses topic 06's level 3 table cards (name, columns, column descriptions), its picking prompt and its model. Only the search changes.

| Level | What it does | Ran? |
|---|---|---|
| **3 · topic 06's baseline** | Embedding top 20, LLM picks 7. Taken from topic 06's November run files, not re-run | saved |
| **6 · longer list** | Embedding top **30**, LLM picks 7 | yes, paid |
| **7 · hybrid search** | Keyword (BM25) and embedding rankings mixed with reciprocal rank fusion, top 20, LLM picks 7 | **not run** |
| **8 · hybrid, longer list** | Hybrid top 30, LLM picks 7 | **not run** |
| **5 · Pinterest summaries** | Topic 06's level 5, search on LLM-written table summaries. Saved | saved |
| **5j · 5 + 3 joined** | Topic 06's level 5 picks plus 3 tables linked to them by a foreign key. Saved | saved |
| **5c · 5 + 3 from search** | Level 5's picks plus the next 3 tables from search. The control for 5j: same 10 tables, no joins | free |
| **Search ceilings** | For embedding, keyword and hybrid search at 20, 30 and 40: is every needed table in the list? No LLM | free |

Levels 7 and 8 were not run by my choice, made before spending on them. The free ceilings already showed they couldn't win (more on that below).

![The levels: search, a longer list, hybrid search, and the 5c control](design/process-diagram.png)

## Did every table make it?

- **All found** (the main measure): every table the question needs is in the 7 handed over (10 for 5c and 5j).
- **Recall:** the share of needed tables found.
- **Search ceiling:** every needed table was in the list the LLM was shown. No picker can beat this.
- **Made up:** answers that name a table the LLM wasn't shown.
- **Errors:** picker answers with no readable list. **API failures** are counted apart.
- Cost (first repeat) and seconds per question.

Paid levels ran 3 times. The model is `gpt-6-luna` with `text-embedding-3-small` embeddings, as in topic 06.

**What the article suggests:** the list size is worth tuning. No number, and nothing about hybrid search.

**What I expected:** I didn't write down a guess. The guesses in the design were Claude's, written before any run, held-out set, all found: level 6 about 60%, level 7 about 58%, level 8 about 63%, 5c about 64% against 5j's 78%. The bet: a longer list helps more than hybrid search, and it was the joined tables, not the extra 3, that made 5j win.

## The longer list helped; the second search didn't

Full tables: [`results.md`](results.md). Every number below comes from the run files.

**Headline:** going from 20 to 30 tables raised "all found" by **8 points** on both sets, and the LLM kept nearly every table the longer list added. Hybrid search found fewer of the needed tables than embeddings alone, at every list size.

### 1 · Thirty tables beat twenty

![All found and recall, by level, main and held-out](charts/all-found-by-level.svg)

On the **held-out** set, all found went from **55%** to **63%**. On the **main** set, from **52%** to **60%**. Recall rose from **80%** to **84%** (held-out) and **68%** to **74%** (main). One question is 0.6 points here, so 8 points is about 13 questions per set.

The picker didn't waste the longer list. The 30-table list held every needed table for **65%** of held-out questions, and the LLM handed all of them over for **63%**. On main: **61%** in the list, **60%** handed over. It made up a table name in **0–1%** of answers.

The gain was biggest where topic 06 was weakest. For held-out questions that need 3 or more tables, all found went from **38%** to **51%**.

It costs a bit more. On held-out, **$0.00209** per question instead of **$0.00149**, and **11.37 s** instead of **10.48 s**.

### 2 · Hybrid search found less than embeddings alone

![How often each search's top 20, 30 and 40 hold every needed table](charts/ceiling-by-list-size.svg)

This part cost nothing: no LLM, just checking whether each search's list holds every needed table. On held-out:

- **Embedding:** **55%** at 20, **65%** at 30, **74%** at 40.
- **Hybrid** (keyword + embedding): **45%**, **56%**, **62%**.
- **Keyword alone (BM25):** **18%**, **23%**, **27%**.

The main set looks the same: embedding **53 / 61 / 67%**, hybrid **47 / 59 / 62%**, keyword **30 / 35 / 38%**.

Keyword search was so weak on these messy table names that mixing it in pulled good embedding results down the list. That's why I didn't pay for levels 7 and 8. Hybrid top 20 held every needed table for only 45% of held-out questions, below the 55% topic 06's level 3 actually got. Hybrid top 30 held them for 56%, about level 3's score and well under level 6's.

### 3 · The joins mattered, not the extra slots

Topic 06's best result, 5j, handed over 10 tables: 7 picks plus 3 joined by a foreign key. Was it the joins, or just 3 more tables? Level 5c gives the same 7 picks plus the next 3 from search.

On held-out: 5c **64%**, 5j **78%**. On main: 5c **59%**, 5j **68%**. Plain level 5 was at **61%** and **57%**. Three more tables from search added 2 to 3 points. Three joined tables added 11 to 17. For questions needing 3 or more tables on held-out: 5c **52%**, 5j **70%**.

5j is still the best level here, ahead of level 6, though it hands over 10 tables, not 7.

### What I expected vs. what happened

| Guess (Claude's, held-out, all found) | What happened |
|---|---|
| Level 6 about 60% | **63%** |
| Level 7 about 58% | **Not run.** Its search ceiling was 45%, so it couldn't have reached 58% |
| Level 8 about 63% | **Not run.** Its search ceiling was 56% |
| 5c about 64%, against 5j's 78% | **64%** against **78%** |
| A longer list helps more than hybrid | **Yes.** Hybrid was below embedding at every size |
| The joins, not the extra 3, made 5j win | **Yes** |

## What I'd check before building table search

- **Measure the search ceiling first.** It's free and it set the limit for everything after it. Here it told me hybrid search couldn't win before I spent a cent on it.
- **Try a longer list before a smarter search.** Changing 20 to 30 was one number, and the picker kept almost everything the longer list added.
- **Don't assume hybrid beats embeddings.** On cryptic table names, keyword search found too little to help, and mixing it in hurt.
- **Use the joins.** Tables linked by a foreign key beat the same number of tables from search, by a wide margin, on questions that span several tables.

## What this doesn't show

- **No spot check.** I chose not to spot-check the answer key. It's the same key topic 06 used, and topic 06 wasn't spot-checked either, so no one has checked these labels by hand.
- **Levels 7 and 8 were not run, by my choice at the last stop before spending.** The reason was the free search ceilings, held-out included. The main-set ceilings point the same way (hybrid 47% at 20 against level 3's 52%), but the decision was made after seeing both. No numbers are estimated for them.
- **No fresh held-out set.** All 332 questions were used in topic 06, and I designed this topic after seeing its results. Nothing was tuned, but the held-out set is not unseen.
- **The baseline ran in November.** Levels 3, 5 and 5j are topic 06's saved runs, with the same model, prompt and code. Level 6 ran in December. A model update in between would show up as a gap.
- **Unreadable answers count as misses.** When the picker's answer has no readable list, the question scores as "not all found", as in topic 06. That's 0.3 per repeat for level 6 on main and 1.3 on held-out (level 3: 0.0 and 1.3). On held-out that's at most about a point, and the same for both levels.
- **One hybrid method.** Reciprocal rank fusion with k = 60 over BM25 on topic 06's description cards. Other keyword setups or weights could do better. They were not tested.
- **Table finding only.** No SQL was written or run. All found is about getting the tables to the writer, not the final answer.
- **Not LinkedIn's setup.** LinkedIn doesn't say which models it uses, and its warehouse and its 130 test questions are private. This is `gpt-6-luna` and `text-embedding-3-small` on a public benchmark.
- **Repeats aren't shown per run.** `results.md` averages the 3 repeats and doesn't list how far they moved, so I can't give a noise floor beyond "one question is 0.6 points".
- **Small gaps in the build, found by the review and left as they are:**
  - The 5c and 5j rows show level 5's cost per question, though they cost nothing extra.
  - The $5 topic ceiling was checked only against the estimate before each run, not during it.
  - `test_ceilings_refuse_api_calls` uses a fake; no test pins that the ceilings and the 5c control read the embedding cache only.
  - The "by number of tables" table lacks topic 06's "questions per group" line.

**Data credit.** Questions and schemas: **LiveSQLBench-Large-v1** (BIRD team), CC BY 4.0. Answer key: **SQL-Schema-Retrieval** (Snowflake). See [`data/NOTICE.md`](data/NOTICE.md).

## Under the hood

### The data

- **Source:** topic 06's data folder, unchanged and pinned. Nothing new downloaded. `key.json` stays uncommitted, as in topic 06.
- **The sets:** topic 06's split by database: main 173, held-out 159.
- **Embeddings:** from topic 06's cache. The ceilings and the 5c control read the cache only and never call the API.
- **No leaks:** the model sees the question and the table cards. Ids are opaque, and the key never reaches a prompt.

### The evals

**24 offline tests** (no API calls, a fake model and a fake embedder):

- **Search:** fusion scores and order, ties, tables found by only one search, each search method, and ceilings counted right.
- **Levels:** the list size and search per level, topic 06's prompt unchanged, a pick outside the list counts as made up, an unreadable answer is an error.
- **Control:** 5c uses level 5's summary search.
- **Runner:** a dry run spends nothing, API failures are kept apart, the full-run cost estimate comes from the newest complete smoke run.
- **Report:** every row, the ceilings table, the by-size table, the noise line, the seconds columns, the charts.

### Lessons from building it

- **The claim needed seconds, and the report had none.** The review before spending found that `results.md` showed cost but not time. "It stays practical" can't be checked without both. A test now requires the seconds columns.
- **The cost estimate counted the wrong things.** It used smoke runs that had stopped early, and divided by every question, failed ones included. Either one skews the cost per question. It now uses only complete smoke runs and answered questions.
- **A one-repeat smoke run looked too expensive.** The first repeat pays for the uncached prompt; later repeats hit the cache. A smoke run of 1 repeat pushed the estimate over the $1 per-command budget, so runs would have refused to start. Smoke runs now use 3 repeats.
- **A free check saved two paid levels.** The ceilings were meant as a side table. They ended up deciding what not to run.

<details>
<summary><b>The folder and how to run it</b></summary>

```
12-table-search-livesql/
├── README.md        ← this page
├── results.md       ← full results, built from the run files
├── charts/          ← SVG charts, built from the run files
├── design/          ← design.md, plan.md, process-diagram.html / .png
├── tablesearch/     ← the code: hybrid search, ceilings, levels 6/7/8, 5c control, runner, report
├── data/            ← next3_summary.json, NOTICE.md (everything else is topic 06's)
├── evals/           ← offline tests
└── runs/            ← raw run files (git-ignored)
```

From the repo root (Git Bash on Windows; on Mac or Linux, separate the paths with `:` instead of `;`), with `OPENAI_API_KEY` in `.env` and topic 06's `data/`, `cache/` and `runs/` in place:

```bash
export PYTHONPATH=".;topics/06-text-to-sql-table-retrieval;topics/12-table-search-livesql"
python -m tablesearch.run --level 6 --set test --dry-run     # cost estimate only
python -m tablesearch.run --level 6 --set test --repeats 3   # asks before spending
python -m tablesearch.report                                 # results.md and charts (free)
python -m pytest topics/12-table-search-livesql/evals -q
```

</details>
