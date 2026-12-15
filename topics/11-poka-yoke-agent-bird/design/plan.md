# Topic 11 (poka-yoke agent) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run topic 09's free agent with two tool changes (real table names; an `answer` tool that runs the query first) against level 5 and level 0, on topic 09's main set and a new, unseen held-out set.

**Architecture:** A new package `pokayoke` that imports topic 09's `agentflow` (levels 0 and 5 unchanged, scoring, what-if), topic 07's `sqlblame.warehouse` (cards) and topic 05's `sqlloop` (data, SQL runner). New code: the new held-out set, one parametrised agent for 5n / 5g / 5ng, a runner, a report.

**Tech Stack:** Python 3, pytest, `shared/llm.py`, `shared/runs.py`, `shared/charts.py`, SQLite.

**Spec:** `topics/11-poka-yoke-agent-bird/design/design.md`

## Global Constraints

- Model `gpt-6-luna` in every role (`shared.llm.default_model("small")`).
- Levels exactly `("0", "5", "5n", "5g", "5ng")`. Agent cap `AGENT_MAX_STEPS = 10` (from agentflow).
- Sets exactly `("main", "new")`: main = topic 05's `main.json` (60); new = 60 drawn from unused BIRD Mini-Dev questions on `card_games, financial, student_club, superhero, toxicology`, seed **2026**, mix **simple 18 / moderate 30 / challenging 12**.
- New held-out questions must not overlap topic 05's `main.json` or `test.json` (by `qid`).
- Gold SQL, difficulty and the right database never reach a prompt.
- 3 repeats; per command `--budget` default $1; topic ceiling $5 (`shared.runs.DEFAULT_CEILING_USD`).
- Run files under `topics/11-poka-yoke-agent-bird/runs/` (git-ignored); `results.md` from run files only.
- Prompt wording for the new tools is fixed on the main set only; nobody opens `data/new.json` to read questions before the runs.
- Run commands from the repo root with `PYTHONPATH=.;topics/05-evaluator-optimizer-text-to-sql;topics/07-text-to-sql-where-it-breaks;topics/09-agentic-patterns-bird;topics/11-poka-yoke-agent-bird`.

## Review Focus

1. With real-name cards the agent may still write `superhero.superhero` → at 5n that's a normal SQL error (scored); at 5ng the gate rejects it and the agent continues. (Task 2 test `test_5ng_rejects_prefixed_sql_then_accepts_fixed`.)
2. 5g on the **last step** with a failing query → that answer is final (scored as SQL error), never "no answer". (Task 2 test `test_5g_last_step_failing_answer_is_final`.)
3. 5g with a query that runs but returns 0 rows → accepted; only errors are rejected. (Task 2 test `test_5g_empty_result_is_accepted`.)
4. A gold-SQL / difficulty marker leaking into a 5n/5g/5ng prompt. (Task 2 test `test_new_levels_never_show_gold_or_difficulty`.)
5. The new set overlapping old sets or containing a main-set database. (Task 1 test `test_new_set_is_fresh_and_on_heldout_dbs`.)

---

### Task 1: Topic scaffold and the new held-out set

**Files:**
- Create: `topics/11-poka-yoke-agent-bird/pokayoke/__init__.py`, `pokayoke/paths.py`, `pokayoke/data.py`
- Create: `topics/11-poka-yoke-agent-bird/data/new.json`, `data/build_log.json`, `data/NOTICE.md`
- Create: `topics/11-poka-yoke-agent-bird/evals/test_pyk_data.py`
- Modify: `pyproject.toml` (add `topics/11-poka-yoke-agent-bird` to `pythonpath`, `topics/11-poka-yoke-agent-bird/evals` to `testpaths`)
- Modify: `.gitignore` if `topics/*/runs/` is not already covered

**Interfaces:**
- Produces: `paths.TOPIC_DIR, DATA_DIR, RUNS_DIR, CHARTS_DIR`; `data.SETS = ("main", "new")`; `data.HELD_DBS` (the 5 names);
  `data.MIX = {"simple": 18, "moderate": 30, "challenging": 12}`;
  `data.draw_new(rows: list[dict], used: set[int], seed: int = 2026) -> list[dict]` (BIRD rows in, `Question`-shaped dicts out: `qid, db_id, question, evidence, gold_sql, difficulty`);
  `data.load_set(name: str) -> list[sqlloop.models.Question]`; `python -m pokayoke.data` writes `new.json` + `build_log.json`.

- [ ] **Step 1: Write the failing tests** in `evals/test_pyk_data.py`:
  - `test_draw_new_mix_and_seed`: on a synthetic pool (ids 1..400, 5 held dbs + 1 other db, all difficulties), `draw_new` returns 60 rows, counts by difficulty == `MIX`, every `db_id in HELD_DBS`, no `qid in used`, and two calls give the same list.
  - `test_draw_new_maps_bird_fields`: a BIRD row `{"question_id": 5, "db_id": "superhero", "question": "Q", "evidence": "E", "SQL": "S", "difficulty": "simple"}` maps to `{"qid": 5, ..., "gold_sql": "S", ...}`.
  - `test_new_set_is_fresh_and_on_heldout_dbs` (skipped if `data/new.json` missing): the committed set has 60 rows, the `MIX`, only `HELD_DBS`, and no `qid` in topic 05's `main.json` ∪ `test.json`.
  - `test_load_set_main_is_topic05_main`: `load_set("main")` equals `sqlloop.data.load_set("main")`.
- [ ] **Step 2: Run** `pytest topics/11-poka-yoke-agent-bird/evals/test_pyk_data.py -v` → FAIL (no module).
- [ ] **Step 3: Implement** `paths.py`, `data.py`. Sort the pool by `question_id` before drawing; one `random.Random(seed)`; `sample` per difficulty in `MIX` order. `__main__` reads `sqlloop.data.RAW_DIR / "mini_dev_sqlite.json"`, `used` = qids of topic 05 `main` + `test`, writes `new.json` (indent 1) and `build_log.json` (`seed`, `mix`, `held_dbs`, `pool_size` per difficulty, `source`).
- [ ] **Step 4: Build the set without reading it:** `python -m pokayoke.data` → prints only counts. Run the tests → PASS.
- [ ] **Step 5: Write `data/NOTICE.md`** (BIRD Mini-Dev, CC BY-SA 4.0, what was drawn and how; main set and databases reused from topic 05).
- [ ] **Step 6: Commit** `topic 11: new held-out set (60 unseen BIRD questions) and scaffold`.

### Task 2: The tool-changed agent (levels 5n, 5g, 5ng)

**Files:**
- Create: `pokayoke/prompts.py`, `pokayoke/levels.py`
- Test: `evals/test_pyk_levels.py` (fixtures: copy `world`, `Q`, `SQL_SUM` from topic 09's `test_flow_levels.py`; import `FakeLLM`, `make_dbs` from `flow_helpers`)

**Interfaces:**
- Consumes: `agentflow.levels.solve, Ctx, AGENT_MAX_STEPS, PREVIEW_ROWS, RUN_TIMEOUT_S`; `agentflow.prompts.AGENT_INTRO, AGENT_STEP, AGENT_LAST, STEP, NO_SQL, BAD_ACTION, read_action, render_action`; `sqlblame.warehouse.render_cards`; `shared.patterns.agent_loop, Final`.
- Produces: `levels.LEVELS = ("0", "5", "5n", "5g", "5ng")`;
  `levels.solve(q, level: str, ctx: Ctx, cards, path_of=db_path) -> dict` — same dict shape as agentflow's (`db, sql, stop, handoff, steps, trace`) plus, for 5g/5ng, `rejected: int` (answers sent back);
  `prompts.render_real_cards(cards) -> str`; `prompts.AGENT_INTRO_REAL`, `prompts.ANSWER_DOC_CHECKED`, `prompts.ANSWER_REJECTED` (format key `{error}`).

- [ ] **Step 1: Write the failing tests:**
  - `test_levels_listed`: `LEVELS == ("0", "5", "5n", "5g", "5ng")`.
  - `test_0_and_5_are_topic09_unchanged`: for a scripted agent run, `solve(Q, "5", …)` returns exactly what `agentflow.levels.solve(Q, "5", …)` returns, with identical `FakeLLM.calls`; same for `"0"`.
  - `test_real_cards_have_no_db_prefix`: `render_real_cards` contains `"-- database: shop"` and the line `"orders: oid INTEGER, cid INTEGER, total REAL"`, and no `"shop.orders"`.
  - `test_5n_system_prompt_differs_only_in_the_table_list`: 5n's system prompt == 5's with the card block and the one sentence introducing it replaced (assert the rest of `AGENT_INTRO` is a substring of it).
  - `test_5n_prefixed_answer_is_final_and_fails`: agent answers `SELECT * FROM shop.orders` at step 1 → `stop == "answer"`, `steps == 1` (scored later as SQL error).
  - `test_5ng_rejects_prefixed_sql_then_accepts_fixed`: step 1 answer with `shop.orders` → step 2 prompt contains `ANSWER_REJECTED` text and `"no such table"`; step 2 answer `SQL_SUM` → final, `rejected == 1`, `steps == 2`.
  - `test_5g_last_step_failing_answer_is_final`: 10 failing answers → `stop == "answer"`, `steps == 10`, `rejected == 9`, final sql is the 10th.
  - `test_5g_empty_result_is_accepted`: `SELECT * FROM orders WHERE 0` → final at step 1, `rejected == 0`.
  - `test_5g_intro_documents_the_check`: 5g's system prompt contains `ANSWER_DOC_CHECKED`; 5n's does not.
  - `test_new_levels_never_show_gold_or_difficulty`: for each of 5n/5g/5ng, no prompt or system in `FakeLLM.calls` contains `"GOLD-MARK"` or `"DIFF-MARK"`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.** `prompts.py`: `render_real_cards` groups cards by `db_id` (sorted), a `-- database: <db>` line, then `<table>: <col type, …>` lines; `AGENT_INTRO_REAL = AGENT_INTRO.replace(OLD, NEW)` with `assert OLD in AGENT_INTRO`, where OLD = `"These are all its tables, as database.table with their columns:"` and NEW = `"These are all its tables, grouped by database, with their columns. Use table names as they are, without the database name:"`; `ANSWER_DOC_CHECKED` replaces the `answer` tool's one-line description with `"runs your final query first: if it fails you see the error and keep going; if it runs, it is your answer and the task ends"`; `ANSWER_REJECTED = "Your answer was not accepted, because the query failed:\n{error}\nFix it and answer again."`. `levels.py`: `solve` sends `"0"`/`"5"` to `agentflow.levels.solve`; `_agent(q, ctx, cards, path_of, real_names: bool, checked: bool)` mirrors topic 09's `_agent` (same tools, `on_database`, preview, labels `agent-{n}`); the `call` closure records `last`; the checked `answer` runs `run_sql(path_of(db), sql, timeout_s=RUN_TIMEOUT_S, max_rows=PREVIEW_ROWS)` and returns `ANSWER_REJECTED` (and counts it) on error unless `last`.
- [ ] **Step 4: Run** `pytest topics/11-poka-yoke-agent-bird/evals/test_pyk_levels.py topics/09-agentic-patterns-bird/evals -q` → PASS (topic 09 still green).
- [ ] **Step 5: Commit** `topic 11: levels 5n, 5g, 5ng (real names, checked answer)`.

### Task 3: Scoring and the runner

**Files:**
- Create: `pokayoke/score.py`, `pokayoke/run.py`
- Test: `evals/test_pyk_run.py`

**Interfaces:**
- Consumes: `agentflow.score.score_repeat, consistency, rows_hash`; `agentflow.whatif.ran_before_answering`; `agentflow.run.gold_rows, Ledger, measured_estimate, estimate_cost_usd, load_cards, _empty, SKIPPED, API_ERRORS, RUN_TIMEOUT_S`; Task 1 `load_set, SETS`; Task 2 `solve, LEVELS`.
- Produces: `score.score_repeat(results: dict, db_of: dict) -> dict` = agentflow's keys + `ran_first` (share of answers whose exact SQL the agent ran with `run_sql` before answering, agent levels only, else None) + `answered_at_once` (share with `steps == 1`) + `rejected` (mean, 5g/5ng only); `run.main(argv) -> int` with flags `--level --set {main,new} --repeats 3 --limit --budget 1.0 --workers 4 --yes --dry-run --runs-dir`.

- [ ] **Step 1: Write the failing tests:**
  - `test_score_adds_agent_habits`: two results (one with a `run_sql` of the final SQL in `trace` before the answer, one `steps == 1`) → `ran_first == 0.5`, `answered_at_once == 0.5`; a level-0-shaped result set gives `ran_first is None`.
  - `test_dry_run_prints_estimate_and_spends_nothing`: `main(["--level", "5g", "--set", "new", "--dry-run", "--runs-dir", tmp])` returns 0, no run file, and the estimate for 5g equals agentflow's estimate for `"5"` on the same questions.
  - `test_run_with_fake_llm_saves_scored_run` (monkeypatch `llm_call`, `db_path`, `load_set`, `load_cards` to the `world`): `--level 5ng --repeats 2 --limit 2 --yes` saves `runs/main/level-5ng-*.json` with `limit == 2`, `scores.right`, `scores.ran_first`, `consistency`.
  - `test_api_error_is_kept_apart`: an `openai.APIError` from the fake LLM → result `error` set, `scores.api_errors == 1`, not counted wrong.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** `score.py` (wrap agentflow's `score_repeat`, add the 3 keys); `run.py` as topic 09's `main` with: `--set` choices `SETS`, `load_set` from Task 1, `solve` from Task 2, estimate via `estimate_cost_usd({"5n": "5", "5g": "5", "5ng": "5"}.get(level, level), …)`, `measured_estimate` on this topic's `RUNS_DIR`, and our `score_repeat`. Keep the budget, ceiling, partial-run and gold-first logic as in topic 09.
- [ ] **Step 4: Run** the topic's evals → PASS.
- [ ] **Step 5: Commit** `topic 11: runner and agent-habit scores`.

### Task 4: Report and charts

**Files:**
- Create: `pokayoke/report.py`
- Test: `evals/test_pyk_report.py`

**Interfaces:**
- Consumes: `shared.runs.latest_run`, `shared.charts.bar_chart, pct`, `agentflow.whatif.prefix_whatif`, Task 1 `load_set`, `sqlloop.data.db_path`, `agentflow.run.gold_rows`.
- Produces: `report.build_results(runs_dir: Path, whatif: dict | None = None) -> str`, `report.build_charts(runs_dir, out_dir) -> list[Path]`, `python -m pokayoke.report` writing `results.md` and `charts/*.svg`.

- [ ] **Step 1: Write the failing tests** with synthetic run files in `tmp_path`:
  - `test_results_has_both_sets_every_level_and_not_run`: missing levels show `not run`; set headings "Main set (60 questions, 6 databases)" and "New held-out set (60 unseen questions, 5 other databases)".
  - `test_results_tables`: per set, (a) topic 09's main table columns for each level; (b) an "How the agent worked" table for 5/5n/5g/5ng: ran its query first, answered at once, answers sent back, steps; (c) "Tool levels minus level 5" and "minus level 0" in points for Right and Same answer 3/3; (d) the noise-floor line (one question = 1.7 points; largest spread between repeats of one level).
  - `test_whatif_line_for_level_5`: given a `whatif` dict, the line "If the agent's `database.table` names had worked …" appears under level 5 for that set.
  - `test_charts_written`: two SVGs (`right-by-level.svg`, `same-answer-by-level.svg`), each panel per set, `None` values rendered as not run.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (reuse topic 09's `level_row` logic with this topic's `NAMES`: `0 · one prompt`, `5 · free agent`, `5n · real names`, `5g · checked answer`, `5ng · both`).
- [ ] **Step 4: Run** → PASS. **Step 5: Commit** `topic 11: report and charts from run files`.

### Task 5: Spot-check sheet and process diagram

**Files:**
- Create: `pokayoke/spot_check.py`, `spot-check.md` (generated), `design/process-diagram.html`, `design/process-diagram.png`
- Test: `evals/test_pyk_spot.py`

- [ ] **Step 1: Failing test** `test_spot_check_uses_main_set_only`: the sheet lists 20 questions, all from `load_set("main")` (10 simple + 10 challenging, seed 2026), each with question, hint, gold SQL, the first 5 gold rows and a `✓ / ✗` column; no `qid` from `new.json`.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** `spot_check.py` (`python -m pokayoke.spot_check` writes `spot-check.md`). **Step 4: Run** → PASS.
- [ ] **Step 5:** Write `design/process-diagram.html` (question → agent → tools, with the two changes marked; light/dark tokens like topic 09's) and render the PNG with the headless Chrome command in the lab reference.
- [ ] **Step 6: Commit** `topic 11: spot-check sheet and process diagram`.

### After the tasks (lab steps 6–8, not code)

- Fresh review of the branch by an opus subagent before any paid call (lab step 6); fix findings RED → GREEN.
- 🛑 3: the author marks `spot-check.md`.
- Runs: level 0/5/5n/5g/5ng `--dry-run`, a `--limit 5 --repeats 1` smoke run per new level, then full runs on `main` then `new`.
