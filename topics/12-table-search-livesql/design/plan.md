# Topic 12 (better table search) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure whether a bigger shortlist (30) and hybrid BM25 + embedding search (reciprocal rank fusion) get the needed tables to topic 06's LLM re-ranker more often, plus a free control (5c) for topic 06's level 5j.

**Architecture:** A new package `tablesearch` that imports topic 06's `tablefind` (data, cards, BM25, embeddings, re-ranker prompt and parser, scoring, report helpers, and its saved run files). New code: fusion, the three paid levels, free search ceilings, the 5c control, a runner and a report.

**Tech Stack:** Python 3, pytest, `shared/llm.py`, `shared/runs.py`, `shared/charts.py`, OpenAI embeddings from topic 06's on-disk cache.

**Spec:** `topics/12-table-search-livesql/design/design.md`

## Global Constraints

- Paid levels exactly `("6", "7", "8")`: 6 = embedding top **30** → 7; 7 = hybrid top **20** → 7; 8 = hybrid top **30** → 7. Re-ranker `gpt-6-luna` (`tablefind.run.rerank_model()`), topic 06's `SYSTEM`, `rerank_prompt`, `parse_picks`, `fill`, `K = 7`, `RERANK_MAX_TOKENS`.
- Every level uses topic 06's **description cards** (`card(t, with_desc=True)`) for embedding search, BM25 and the re-ranker.
- Fusion: reciprocal rank fusion, `k = 60`, over the full BM25 and embedding rankings; ties by table id. Fixed before any run; never tuned.
- Sets and key: topic 06's (`main` 173, `test` 159), read through `tablefind.data`. `key.json` stays uncommitted.
- Embeddings only from topic 06's cache for free work (`Embedder(..., cache_only=True)`); the runner may embed, but every question and card is already cached.
- Baseline level 3, levels 4c/4/5/5j: from topic 06's run files via `tablefind.report.level_runs`, never re-run.
- 3 repeats for paid levels; per command `--budget` $1; topic ceiling $5 counted over this topic's `runs/`.
- `results.md` and `charts/*.svg` from run files only.
- Run from the repo root with `PYTHONPATH=.;topics/06-text-to-sql-table-retrieval;topics/12-table-search-livesql`.

## Review Focus

1. A shortlist of 30 stored under the answer key `top20` (kept for topic 06's scorer) being reported as a "top-20 ceiling" → the report must label it by the level's list size. (Task 4 test `test_ceiling_column_names_list_size`.)
2. A re-ranker pick from outside the 30 shown → counted as made up, as in 06. (Task 2 test `test_pick_outside_shortlist_is_made_up`.)
3. Fusion ties or a table missing from one ranking → deterministic order, never dropped. (Task 1 test `test_rrf_ties_by_id_and_keeps_one_sided`.)
4. A cache miss during a free computation → fail loudly, never call the API. (Task 1 test `test_ceilings_refuse_api_calls`.)
5. 5c taking ranks 21–23 of the wrong search (level 3's instead of level 5's summary search). (Task 4 test `test_5c_uses_level5_summary_search`.)

---

### Task 1: Scaffold, fusion and free ceilings

**Files:**
- Create: `topics/12-table-search-livesql/tablesearch/__init__.py`, `tablesearch/paths.py`, `tablesearch/hybrid.py`, `tablesearch/ceilings.py`
- Create: `topics/12-table-search-livesql/evals/conftest.py` (puts topic 06's `evals` on `sys.path` for `td_helpers`), `evals/test_ts_hybrid.py`
- Create: `topics/12-table-search-livesql/data/NOTICE.md`
- Modify: `pyproject.toml` (pythonpath + testpaths for topic 12)
- Worktree setup (not committed): directory junctions for topic 06's `cache/`, `runs/`, `data/raw/`, and a copy of `data/key.json`, from the main checkout.

**Interfaces:**
- Produces: `paths.TOPIC_DIR, RUNS_DIR, CHARTS_DIR, DATA_DIR`; `hybrid.RRF_K = 60`;
  `hybrid.rrf(rankings: list[list[str]], k: int = RRF_K) -> list[str]`;
  `hybrid.Index` (built once: `ids`, description `cards` by id, `bm25` on description-card tokens, normalized description-card `vecs`, `dbs`) via `hybrid.build_index(tables, embedder) -> Index`;
  `hybrid.ranking(index, qtext, qvec, method: str) -> list[str]` for `method in ("embedding", "bm25", "hybrid")` (full ranking);
  `ceilings.ceilings(index, questions, qvecs, key, sizes=(20, 30, 40)) -> dict[str, dict[int, float]]` (method → size → share of questions with every gold table in the top N).

- [ ] **Step 1: Failing tests** in `evals/test_ts_hybrid.py`:
  - `test_rrf_scores_and_order`: `rrf([["a","b","c"],["b","c","a"]])` == `["b","a","c"]` (b: 1/61+1/62 > a: 1/61+1/63 > c).
  - `test_rrf_ties_by_id_and_keeps_one_sided`: `rrf([["x"],["y"]])` == `["x","y"]`; `rrf([["a","b"],["a"]])` contains `"b"`.
  - `test_ranking_methods` (tiny tables from `td_helpers`, a fake embedder): `ranking(..., "embedding")` equals `tablefind.embed.cosine_top_k` over all ids; `"bm25"` equals `tablefind.search.top_k` of BM25 on description cards; `"hybrid"` equals `rrf` of the two.
  - `test_ceilings_counts_gold_within_n`: two questions, gold sets chosen so the embedding ceiling at size 1 is 0.5 and at size 2 is 1.0.
  - `test_ceilings_refuse_api_calls`: an `Embedder(cache_only=True)` with an empty cache raises when asked for a missing text (topic 06 behaviour), so `build_index` with an empty cache raises instead of calling out.
- [ ] **Step 2: Run** `pytest topics/12-table-search-livesql/evals/test_ts_hybrid.py -v` → FAIL (no module).
- [ ] **Step 3: Implement** `paths.py`, `hybrid.py`, `ceilings.py`. Reuse `tablefind.cards.card`, `tablefind.search.BM25, tokens, top_k`, `tablefind.embed.normalize, cosine_top_k`.
- [ ] **Step 4: Run** → PASS. **Step 5:** NOTICE.md (same data as topic 06, nothing new downloaded; key not committed). **Step 6: Commit** `topic 12: hybrid search (RRF k=60) and free ceilings`.

### Task 2: Paid levels 6, 7, 8

**Files:**
- Create: `tablesearch/levels.py`; Test: `evals/test_ts_levels.py`

**Interfaces:**
- Consumes: Task 1 `Index`, `ranking`; `tablefind.rerank.SYSTEM, K, rerank_prompt, parse_picks, fill`; `tablefind.levels.RERANK_MAX_TOKENS`; `shared.llm.llm_call, Tracker`.
- Produces: `levels.LEVELS = ("6", "7", "8")`; `levels.SPEC = {"6": ("embedding", 30), "7": ("hybrid", 20), "8": ("hybrid", 30)}`;
  `levels.Ctx(index, embedder, model, tracker)`; `levels.run_level(level, q, ctx) -> dict` with topic 06's answer shape `{"picks", "top20", "made_up", "filled", "status"}` — `top20` holds the shortlist actually shown (30 at levels 6 and 8; key name kept so `tablefind.score.score` works).

- [ ] **Step 1: Failing tests:**
  - `test_shortlist_size_and_method`: with a fake LLM that echoes the first 7 shown ids, level 6 shows 30 embedding-ranked cards (`len(top20) == 30`, order == `ranking(...,"embedding")[:30]`), level 7 shows 20 hybrid-ranked, level 8 30 hybrid-ranked (pool of ≥ 40 tables in the helper).
  - `test_prompt_is_topic06s`: the prompt equals `rerank_prompt(q.text, [cards of shortlist])` and the system is `SYSTEM`; label `l{level}:{qid}`.
  - `test_pick_outside_shortlist_is_made_up`: an LLM answer naming a table at rank 31 → in `made_up`, not in `picks`; picks filled to 7 from the shortlist.
  - `test_unreadable_answer_is_error`: no `<tables>` → `status == "error"`, `picks == []`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** `levels.py`. **Step 4: Run** → PASS. **Step 5: Commit** `topic 12: levels 6, 7, 8 (bigger shortlist, hybrid)`.

### Task 3: Runner

**Files:**
- Create: `tablesearch/run.py`; Test: `evals/test_ts_run.py`

**Interfaces:**
- Consumes: Task 1 `build_index`, Task 2 `LEVELS, SPEC, Ctx, run_level`; `tablefind.data.SETS, load_questions, load_tables, load_key`; `tablefind.run.rerank_model, make_embedder`; `tablefind.score.score`; `shared.runs`.
- Produces: `run.estimate_cost_usd(level, questions, tables, model, repeats) -> float` (topic 06's upper-side formula with the level's list size); `run.main(argv) -> int`, flags `--level {6,7,8} --set {main,test} --repeats 3 --limit --budget 1.0 --workers 8 --yes --dry-run --runs-dir`; run files with topic 06's shape (`answers`, `seconds`, `cost_usd`, `calls`, `llm_seconds`, `errors` per repeat; `model`, `embed_model`, `limit`, `partial`, `n`, `cost_usd`).

- [ ] **Step 1: Failing tests:** `test_estimate_scales_with_list_size` (level 6 estimate > level 7 estimate on the same questions; level 6 ≈ 1.5× level 7's re-ranker input part); `test_dry_run_spends_nothing`; `test_run_saves_scored_run_with_fake_llm_and_embedder` (monkeypatch loaders and `llm_call`; `--limit 2 --repeats 2 --yes` → one run file, `partial is False`, scores printable); `test_api_failure_is_failed_not_scored`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** (topic 06's `main`, `_run_repeat` and save-after-every-repeat logic, with this topic's levels). **Step 4: Run** → PASS. **Step 5: Commit** `topic 12: runner`.

### Task 4: The 5c control, report and charts

**Files:**
- Create: `tablesearch/control.py`, `tablesearch/report.py`, `data/next3_summary.json` (generated, committed: table ids only); Test: `evals/test_ts_report.py`

**Interfaces:**
- Consumes: `tablefind.report.level_runs, summary, _derive`; `tablefind.joins.add_search, next_after_shortlist`; `tablefind.cards.summary_card`; `tablefind.data.load_summaries`; Task 1 `ceilings`.
- Produces: `control.next3_summary(tables, summaries, questions, embedder) -> dict[qid, list[str]]` (ranks 21–23 of the summary-card search) and `python -m tablesearch.control` (cache only) writing `data/next3_summary.json`;
  `report.build_results(runs_dir, runs06_dir, ceilings_by_set) -> str`; `report.build_charts(...) -> list[Path]`; `python -m tablesearch.report`.

- [ ] **Step 1: Failing tests:**
  - `test_5c_uses_level5_summary_search`: with fake embeddings where summary-card and description-card rankings differ, `next3_summary` returns the summary ranking's 21–23.
  - `test_results_rows` (synthetic run files for 06 levels 3/5 and 12 levels 6/7/8): per set a table with rows `3 · topic 06 (search 20, LLM picks 7)`, `6 · search 30, LLM picks 7`, `7 · hybrid 20, LLM picks 7`, `8 · hybrid 30, LLM picks 7`, `5 · Pinterest summaries (topic 06)`, `5c · 5 + 3 from search`, `5j · 5 + 3 joined (topic 06)`; missing ones show `not run`.
  - `test_ceiling_column_names_list_size`: the column reads `Search ceiling (list shown)` and a note says levels 6 and 8 show 30.
  - `test_ceilings_table`: rows `embedding`, `bm25`, `hybrid`; columns 20 / 30 / 40.
  - `test_by_gold_size_and_noise_line`: the 1 / 2 / 3+ table, and "one question is 0.6 points (main) / 0.6 points (held-out)" from n.
  - `test_charts_written`: `all-found-by-level.svg`, `ceiling-by-list-size.svg`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS; run `python -m tablesearch.control` (cache only) and commit its output. **Step 5: Commit** `topic 12: 5c control, report and charts`.

### Task 5: Process diagram

- [ ] Write `design/process-diagram.html` (question → search (embedding / BM25 / fused) → shortlist 20 or 30 → LLM picks 7 → scored against the key) in topic 09's style; render the PNG with headless Chrome; commit `topic 12: process diagram`.

### After the tasks (lab steps 6–8, not code)

- Fresh review by an opus subagent before any paid call; fix findings RED → GREEN.
- 🛑 3: the spot check. The questions and key are topic 06's; the design proposes skipping as in 06 — the author decides.
- Runs: `--dry-run` each level, a `--limit 5 --repeats 3` smoke run (so the estimate includes the prompt cache), then full runs on `main`, then `test`.
