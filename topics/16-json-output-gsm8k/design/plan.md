# Topic 16 (JSON output vs. reasoning, GSM8K + Last Letter) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Everything up to stop 3: sets built from the pinned raw files, the `shared/llm.py` change, three levels,
runner (with `--dry-run`), report and charts, and the spot-check sheet. No paid call.

**Architecture:** Package `jsonfmt` in `topics/16-json-output-gsm8k/`. `build_data` turns the git-ignored raw files into
committed sets (GSM8K: questions + key; Last Letter: row numbers only) and a build log with checksums. `data` loads a set
and its key (Last Letter from `data/raw/` after a checksum check). `prompts` holds the one prompt with three format parts.
`read` has the strict readers (per level) and one lenient reader (all levels). `score` turns one answer into an outcome.
`run` calls the model, `report` writes `results.md` and SVGs from run files only, `spot_check` writes the stop 3 sheet.

**Tech Stack:** Python 3, pytest, `shared/llm.py` (OpenAI Responses API), `shared/runs.py`, `shared/charts.py`.

**Spec:** `topics/16-json-output-gsm8k/design/design.md` (approved at stop 2, 2026-12-15).

## Global Constraints

- Model `gpt-6-luna`, default reasoning effort; `max_output_tokens` 2,000 (`MAX_OUTPUT_TOKENS = 2000`).
- Seed 2026. GSM8K: split test.jsonl once (by seed), main 60, held-out 100, no item in both. Last Letter: main 50 from
  train.json, held-out 100 from test.json; no question text in both.
- Last Letter has no licence: **no Last Letter question or answer text in git**; only row numbers and SHA-256.
- Raw files (untrusted) in git-ignored `data/raw/`: `test.jsonl` (749,738 B,
  `3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14`), `lastletter-test.json` (22,945 B,
  `60495b96896bc6fc0b7f758cc209af2ea976334562670e40c6c31f81d35b06ec`), `lastletter-train.json` (53,433 B,
  `50726a0d6fd1382e7c2bef27a8414351a5e47bdc561798450750f482961e4bf8`). Read only as data, never run.
- Prompt words identical at every level except the format part; levels 2 and 3 share the format part word for word.
- Format parts (verbatim from the design):
  - L1: ``Work it out step by step, then end with one last line: `Answer: <the final answer only>`.``
  - L2 / L3: ``Work it out step by step. Reply with only a JSON object with two keys, in this order: `reasoning` (your working) and `answer` (the final answer only).``
- Schema (L3 only): `{"reasoning": string, "answer": string}`, both required, `additionalProperties: false`, reasoning first.
- The model sees only the prompt. Keys never enter a prompt. Ids opaque.
- API errors, cut-offs, empty replies and format-broken answers are counted apart, never as wrong.
- Runner: `--level {1,2,3} --data {gsm8k,lastletter} --set {main,heldout} --repeats 3 --limit --budget 1.0 --workers --yes --dry-run`.
  Topic ceiling $5 (`shared.runs.DEFAULT_CEILING_USD`). Run files under `runs/` (git-ignored), set name `<data>-<set>`.
- `shared/llm.py`: `json_schema=None` and `CallRecord.reasoning_tokens=0` default off; all existing tests still pass.
- Stop at stop 3: no paid call, no push, no merge.

## Review Focus

1. A model reply in a ```` ```json ```` fence, or with `**Answer:** 42` in bold: strict read = format broken, lenient read
   finds it. → Task 4 tests.
2. A GSM8K answer like `"$1,080.00"` or `"18 dollars"` against key `1080` / `18`: strict normalises `$`, commas and
   `.0`; a unit word makes the strict read wrong, the lenient read takes the number. → Task 4 tests.
3. A cut-off reply (output tokens at the 2,000 cap) or an empty reply (refusal): kept apart, never wrong, never format
   broken. → Task 5 tests.
4. A raw file changed on disk (checksum differs): loading a Last Letter set fails loudly, nothing is sent. → Task 2 test.
5. Budget hit in the middle of a repeat: remaining items are skipped and the run is saved as partial (not reported). →
   Task 6 test.

---

### Task 1: `shared/llm.py`: `json_schema` and `reasoning_tokens`

**Files:**
- Modify: `shared/llm.py` (`CallRecord`, `llm_call`, `_openai_call`)
- Test: `tests/test_llm.py`

**Interfaces:**
- Produces: `llm_call(prompt, *, ..., json_schema: dict | None = None) -> str`; `CallRecord.reasoning_tokens: int = 0`
  (last field, so positional construction elsewhere still works).

- [ ] **Step 1: failing tests** in `tests/test_llm.py` (extend `FakeOpenAI` with an optional `reasoning` count in
  `usage.output_tokens_details`):
  - `test_openai_without_json_schema_sends_no_text_key`: `"text" not in fake.last_kwargs`.
  - `test_openai_json_schema_sends_strict_format`: `fake.last_kwargs["text"] == {"format": {"type": "json_schema",
    "name": "answer", "schema": S, "strict": True}}` for `json_schema={"name": "answer", "schema": S}`.
  - `test_json_schema_on_anthropic_model_raises`: `ValueError`.
  - `test_openai_records_reasoning_tokens`: usage with 120 reasoning → `records[0].reasoning_tokens == 120`; usage
    without `output_tokens_details` → 0.
  - `test_callrecord_positional_still_works`: `CallRecord("x", "gpt-6-luna", 1.0, 1, 2, 0, 0).reasoning_tokens == 0`.
- [ ] **Step 2:** run `pytest tests/test_llm.py` → the new tests fail.
- [ ] **Step 3:** implement. Anthropic path: raise `ValueError` before any request if `json_schema` is given.
- [ ] **Step 4:** run the whole suite → 544 + new pass, 2 skipped.
- [ ] **Step 5:** commit.

### Task 2: data build and loading

**Files:**
- Create: `topics/16-json-output-gsm8k/jsonfmt/__init__.py`, `paths.py`, `data.py`, `build_data.py`
- Create (generated): `data/sets.json`, `data/gsm8k_questions.json`, `data/key.json`, `data/build_log.json`, `data/NOTICE.md`
- Modify: `pyproject.toml` (pythonpath + testpaths), `.gitignore` (done: `data/raw/`, `spot-check-lastletter.local.md`)
- Test: `topics/16-json-output-gsm8k/evals/test_jsonfmt_data.py`

**Interfaces:**
- `paths`: `TOPIC_DIR, DATA_DIR, RAW_DIR, RUNS_DIR, CHARTS_DIR`; `RAW_FILES = {"test.jsonl": sha, "lastletter-test.json": sha, "lastletter-train.json": sha}`.
- `data.Item(id: str, question: str)` (frozen dataclass; no answer field).
- `data.DATASETS = ("gsm8k", "lastletter")`, `data.SETS = ("main", "heldout")`.
- `data.load_set(dataset, set_name, data_dir=DATA_DIR, raw_dir=RAW_DIR) -> list[Item]`
- `data.load_key(dataset, set_name, data_dir=DATA_DIR, raw_dir=RAW_DIR) -> dict[str, str]`
- `data.sha256(path) -> str`; `data.check_raw(name, raw_dir) -> None` (raises `ValueError` on mismatch).
- `build_data.gsm8k_answer(solution: str) -> str` (text after the last `####`, stripped; `ValueError` if none).
- `build_data.split_and_draw(n_rows: int, n_main: int, n_held: int, seed: int) -> tuple[list[int], list[int]]`
  (shuffle `range(n_rows)` with `random.Random(seed)`, first half → main pool, rest → held-out pool; draw `n_main`
  from the main pool with `Random(seed)`, `n_held` from the held-out pool with `Random(seed + 1)`; both sorted).
- `build_data.draw(rows: list[int], n: int, seed: int) -> list[int]` (sorted sample).
- `build_data.main(raw_dir=RAW_DIR, data_dir=DATA_DIR) -> int`.

Files written: `sets.json` = `{"gsm8k-main": [{"id": "gm01", "file": "test.jsonl", "row": 17}, ...], "gsm8k-heldout":
[{"id": "gh001", ...}], "lastletter-main": [{"id": "lm01", "file": "lastletter-train.json", "row": 3}],
"lastletter-heldout": [{"id": "lh001", "file": "lastletter-test.json", ...}]}`; ids are numbered after sorting by row
(they say nothing about the answer). `gsm8k_questions.json` = id → question. `key.json` = GSM8K id → answer only.
Last Letter: question and key read from raw at load time. `build_log.json`: seed, file sizes and SHA-256, row counts,
pool sizes, skipped rows with reason, overlap check, and the Last Letter key check (count of rows whose key equals the
last letters of the 4 quoted words; mismatches listed by row, **not changed**).

- [ ] **Step 1: failing tests** (tiny fake raw files in `tmp_path`, checksums patched via a `raw_files` argument):
  - `test_gsm8k_answer_takes_text_after_hashes`: `"...\n#### 1,080" → "1,080"`; no `####` → `ValueError`.
  - `test_split_and_draw_no_overlap_and_seeded`: sizes 60 / 100 from 1319, disjoint, same result twice, all < 1319.
  - `test_build_writes_no_lastletter_text`: after `main()` on fakes, no Last Letter question or answer string appears in
    any file under `data_dir` (raw excluded).
  - `test_lastletter_overlap_removed_from_main_pool`: a train question equal to a test question is never drawn for main
    (logged in `build_log["skipped"]`).
  - `test_load_set_has_no_answer_and_key_is_separate`: `Item` has no answer attribute; `load_key` returns id → answer.
  - `test_load_lastletter_fails_on_checksum_change` (Review Focus 4).
  - `test_real_sets_sizes_and_disjoint` (skipped if `data/sets.json` missing): sizes 60/100/50/100; GSM8K main and
    held-out rows disjoint; Last Letter main questions not in held-out questions (skipped if raw missing).
- [ ] **Step 2:** run → fail.
- [ ] **Step 3:** implement; add the topic to `pyproject.toml`.
- [ ] **Step 4:** run `python -m jsonfmt.build_data` once on the real raw files; tests pass; write `NOTICE.md` (citations,
  licences, pinned URLs, sizes, SHA-256, local file names, what changed: only row selection; Last Letter kept out of git).
- [ ] **Step 5:** commit.

### Task 3: prompts and levels

**Files:**
- Create: `jsonfmt/prompts.py`, `jsonfmt/levels.py`
- Test: `evals/test_jsonfmt_prompts.py`

**Interfaces:**
- `prompts.LEVELS = ("1", "2", "3")`; `prompts.TASK_LINE = "Solve the problem below."`;
  `prompts.FORMAT = {"1": ..., "2": ..., "3": <same as "2">}`; `prompts.SCHEMA = {"name": "answer", "schema": {...}}`.
- `prompts.build_prompt(question: str, level: str) -> str` = `f"{TASK_LINE}\n\n{question}\n\n{FORMAT[level]}"`.
- `levels.MAX_OUTPUT_TOKENS = 2000`.
- `levels.ask(item: Item, level: str, *, llm, model: str, tracker: Tracker) -> str` — one call:
  `llm(build_prompt(item.question, level), model=model, label=f"level-{level}", tracker=tracker,
  max_tokens=MAX_OUTPUT_TOKENS, json_schema=SCHEMA if level == "3" else None)`.

- [ ] **Step 1: failing tests:**
  - `test_levels_differ_only_in_format_part`: removing `FORMAT[level]` from each prompt gives the same text; `FORMAT["2"] == FORMAT["3"]`.
  - `test_format_parts_are_the_designs_words` (exact strings above).
  - `test_schema_strict_shape`: properties order `["reasoning", "answer"]`, both string, both required, no extra keys.
  - `test_ask_sends_schema_only_at_level_3` (fake llm records kwargs; `max_tokens == 2000` everywhere).
  - `test_item_has_no_answer_field`: `Item` fields are exactly `id`, `question`.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** commit.

### Task 4: readers (strict per level, one lenient for all)

**Files:**
- Create: `jsonfmt/read.py`
- Test: `evals/test_jsonfmt_read.py`

**Interfaces:**
- `read.strict_read(level: str, text: str) -> str | None` — L1: value of the last line matching
  `^\s*Answer:\s*(.+?)\s*$` (multiline); L2/L3: `json.loads(text.strip())` must be a dict with key `answer` →
  `str(value)`; otherwise `None` (= format broken).
- `read.lenient_read(dataset: str, text: str) -> str | None` — same for every level, first hit wins:
  1. a JSON object with an `answer` key anywhere (code fences stripped; first `{` … last `}`; then a regex for
     `"answer"\s*:\s*("…"|number)`);
  2. the last line containing `answer` + `:` (case-insensitive, `*` and `_` removed), value after the colon;
  3. GSM8K: the last number in the text; Last Letter: the last 4-letter word.
  For GSM8K the value found in 1–2 is reduced to its last number if it has one.
- `read.norm(dataset: str, s: str | None) -> str | None` — GSM8K: remove `,`, `$`, spaces; parse as a number; return a
  canonical string (`"18"`, `"2.5"`), `None` if not a number. Last Letter: lower case, remove spaces, `"`, `'`, `` ` ``.
- `read.same(dataset, answer, key) -> bool` = `norm(answer) is not None and norm(answer) == norm(key)`.

- [ ] **Step 1: failing tests** (Review Focus 1, 2): L1 `"...\nAnswer: 18"` → `"18"`; `"**Answer:** 18"` strict →
  `None`, lenient → `"18"`; L2 fenced JSON strict → `None`, lenient → answer; L2 JSON with no `answer` key → `None`;
  `same("gsm8k", "$1,080.00", "1080")` true; `same("gsm8k", "18 dollars", "18")` false, `same("gsm8k",
  lenient_read("gsm8k", '{"reasoning":"..","answer":"18 dollars"}'), "18")` true; Last Letter `' "Y A J O" '` vs
  `"yajo"` true; lenient fallback last 4-letter word; `"Answer:"` in the middle and again at the end → last one.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** commit.

### Task 5: scoring one answer and one repeat

**Files:**
- Create: `jsonfmt/score.py`
- Test: `evals/test_jsonfmt_score.py`

**Interfaces:**
- `score.OUTCOMES = ("right", "wrong", "format_broken", "cut_off", "empty", "api_error")`.
- `score.score_answer(dataset, level, text, key, *, output_tokens: int, error: str) -> dict` with keys
  `outcome, strict, lenient, right, right_lenient`. Order: `error` → `api_error`; `output_tokens >= MAX_OUTPUT_TOKENS`
  → `cut_off`; blank text → `empty`; strict read `None` → `format_broken`; else right / wrong. `right_lenient` is
  computed for right / wrong / format_broken; `None` for the three kept-apart outcomes.
- `score.score_repeat(results: dict[str, dict]) -> dict`: `n`, counts per outcome, `right` (right ÷ (right + wrong)),
  `right_all` (right ÷ n), `right_lenient` (lenient right ÷ (right + wrong + format_broken)), `format_broken` (÷ n),
  `reasoning_tokens`, `visible_tokens` (output − reasoning, mean per call over answered items), `cost` and `seconds`
  (mean per item). Rates are `None` when the denominator is 0.

- [ ] **Step 1: failing tests** (Review Focus 3): cut-off text with a good `Answer:` line → `cut_off`, not right;
  empty → `empty`; error → `api_error`; format broken never counted in `right`'s denominator; repeat math on a
  hand-made 5-item dict.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** commit.

### Task 6: runner

**Files:**
- Create: `jsonfmt/run.py`
- Test: `evals/test_jsonfmt_run.py`

**Interfaces:**
- `run.estimate_cost_usd(items, level, repeats, model) -> float` — per call input `(600 + len(question)) / 4 + 100`
  tokens, output 1,000 tokens, list price, no cache.
- `run.measured_estimate(level, dataset, n_items, repeats, runs_dir) -> float | None` — newest smoke run (`limit` set)
  of this level and dataset: cost per call × n × repeats × `SMOKE_MARGIN = 1.5`.
- `run.main(argv, *, llm=llm_call) -> int`. Flow as topic 09: estimate → print → `--dry-run` returns 0 (no key needed,
  no client) → budget and ceiling checks → `require_api_key` → confirm unless `--yes` → repeats with a thread pool and a
  `Ledger` → `save_run(runs_dir, f"{data}-{set}", level, run)` in a `finally` (partial on budget or crash). API errors:
  `openai.OpenAIError`, `anthropic.AnthropicError` → outcome `api_error` with the error text; anything else stops the run.
- Each result stores `text`, `outcome`, `strict`, `lenient`, `right`, `right_lenient`, `seconds`, `calls`
  (`asdict(CallRecord)`), `cost_usd`. The key is loaded by the runner and used only after the call, to score.

- [ ] **Step 1: failing tests** with a fake `llm`: dry run prints the estimate and makes no call; a 3-item `--limit`
  run writes one run file with `limit`, outcomes and costs; level 3 passes the schema; an `openai.APIError` becomes
  `api_error` and the run goes on; budget passed mid-run → `partial: true`, remaining items `skipped` (Review Focus 5);
  `--budget` lower than the estimate → returns 2, no call; every prompt the fake sees equals `build_prompt(question,
  level)` for its own item.
- [ ] **Step 2–4:** fail → implement → pass.
- [ ] **Step 5:** commit.

### Task 7: report and charts

**Files:**
- Create: `jsonfmt/report.py`
- Test: `evals/test_jsonfmt_report.py`

**Interfaces:**
- `report.build_results(runs_dir) -> str` and `report.build_charts(runs_dir, out_dir) -> list[Path]`; `main()` writes
  `results.md` and `charts/right.svg`, `charts/tokens.svg`.
- Sections: GSM8K held-out, GSM8K main, Last Letter held-out, Last Letter main. Each: one row per level; a level with no
  full run says **not run**. Columns: Right, lowest–highest repeat, Right (all items), Right (lenient), Format broken,
  Cut off, Empty, API errors, Reasoning tokens / call, Visible output tokens / call, $ / question, s / question. Under
  each table: noise floor line (one item = 100/n points; largest spread over repeats). Header line quotes the articles'
  numbers as "what the articles suggest" (not ours).
- Charts: `right.svg` (panels = the four sections, categories = levels, series Right s1, Right lenient s2; `None` → "not
  run"); `tokens.svg` (held-out sets, series reasoning s1, visible s2).

- [ ] **Step 1: failing tests:** with no runs, every level says "not run" and charts still render with "not run";
  with a fake full run, numbers in the table match `score_repeat` averages; smoke and partial runs ignored.
- [ ] **Step 2–4:** fail → implement → pass; run `python -m jsonfmt.report` to write the "not run" `results.md`.
- [ ] **Step 5:** commit.

### Task 8: spot-check sheet and process diagram

**Files:**
- Create: `jsonfmt/spot_check.py`, generated `spot-check.md` (committed) and `spot-check-lastletter.local.md`
  (git-ignored: Last Letter text stays out of git), `design/process-diagram.html` + `.png`
- Test: `evals/test_jsonfmt_spot_check.py`

**Interfaces:**
- `spot_check.pick(items, n, seed=2026) -> list[Item]`; `spot_check.render_gsm8k(...) -> str`, `render_lastletter(...) -> str`.
- 10 GSM8K main items (5 with the shortest GSM8K solution, 5 with the longest), each shown as the level 1 prompt, then
  the key and the authors' worked solution. 10 Last Letter main items (seed 2026), each as the level 1 prompt and key,
  plus the build log's mechanical key check. **You** column empty; not marked.

- [ ] **Step 1: failing tests:** 20 rows; empty **You** column; `spot-check.md` holds no Last Letter question text.
- [ ] **Step 2–4:** fail → implement → pass; generate both files; render the diagram PNG with headless Chrome.
- [ ] **Step 5:** commit.

### Task 9: fresh review, fixes, dry runs, stop 3

- [ ] Opus subagent reviews the whole branch diff against design and plan (held-out leaks, labels the model can see,
  failures scored as misses, noise floor, reproducibility from run files, Last Letter text in git).
- [ ] Fix Critical / Important with RED → GREEN; record rulings in `.superpowers/sdd/plan/progress.md`.
- [ ] `--dry-run` for each level × dataset × set; copy the totals into the stop 3 report. No paid call.
