# Topic 13 (context rot on NDAs) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Measure whether one NDA question gets answered worse when the NDA is buried among 4, 14 or 29 other NDAs, in order or with the other NDAs' sentences shuffled.

**Architecture:** A package `contextrot` that reads topic 02's data (`ndaflow.data`), renders packs with topic 02's `render_contract`, reads labels with topic 02's `read_label`, and calls `shared.llm.llm_call` with the fixed text **and the pack** as the cached system part and the question last. A pack's 17 questions go one after another so the pack is read from the prompt cache.

**Tech Stack:** Python 3, pytest, `shared/llm.py`, `shared/runs.py`, `shared/charts.py`; model `gpt-6-luna`.

**Spec:** `topics/13-context-rot-contract-nli/design/design.md`

## Global Constraints

- Levels exactly `("0", "1", "2", "3", "4", "2s", "3s", "4s")`; NDAs per pack `{"1": 1, "2": 5, "3": 15, "4": 30}` (`"Ns"` = same size as `"N"`). Level 0 = always the main set's most common label, no model call, 1 repeat.
- Sets `("main", "test")` = topic 02's dev / test NDAs (30 each). **4 target NDAs per set** × 17 statements = **68 questions**; fillers come from the same set's other 29. Seed **2026**.
- Fillers are nested: one random order of the other 29 per target; a pack of size k takes the first k−1. The target's place is drawn per (target, size) and is the same for `N` and `Ns`. Level 1: place 0.
- Shuffled: the fillers' non-empty spans are pooled, shuffled (seeded by set, target, size), and dealt back into the filler slots keeping each slot's span count; numbered 0.. inside each slot. **The target stays whole with its own span ids.**
- Contracts are shown only as `## Contract C01` … in pack order (no doc ids, no file names). The question: `Contract C07: <statement text>`, always after the pack.
- Evidence is cited as `C07:12`; a bare number means the asked contract. Cites to spans that don't exist are dropped.
- KPIs per level and set, 3 repeats: **label right**, **evidence found** (a cite to a gold span of the target; over questions with gold evidence), **wrong-contract citations** (share of readable answers citing another contract). Unreadable answers and API failures are kept apart, never scored as wrong. Also $, seconds, cached share per question.
- Per command `--budget` $1; topic ceiling $5 (`shared.runs`). Full runs use a smoke run's measured cost (`--packs 1 --repeats 3`) × 1.5; before one exists, the no-cache upper side.
- The model never sees labels or evidence. `results.md` and charts from run files only.
- PYTHONPATH from the repo root: `.;topics/02-prompt-vs-workflow-contract-nli;topics/13-context-rot-contract-nli`.

## Review Focus

1. A cite like `C7:3`, `C07-3`, `[C07:3]` or a bare `3` → read as the right contract and span. (Task 2 `test_read_answer_cite_forms`.)
2. A shuffled pack leaking target sentences into filler slots, or moving the target → the target text and place are identical to the in-order twin. (Task 1 `test_shuffled_twin_keeps_target`.)
3. Evidence of a not_mentioned answer, or a cite to another contract's gold span id with the same number → never counted as evidence found. (Task 3 `test_same_number_other_contract_is_not_evidence`.)
4. Threads: questions of one pack sent out of order or in parallel (cache broken) → sequential per pack. (Task 4 `test_pack_questions_sequential_in_order`.)
5. A budget stop mid-pack → run marked partial; never reported. (Task 4 `test_budget_stop_marks_partial`.)

---

### Task 1: Scaffold, targets and packs

**Files:** Create `contextrot/__init__.py`, `contextrot/paths.py`, `contextrot/packs.py`, `data/NOTICE.md`, `data/choices.json` (generated), `evals/conftest.py`, `evals/test_cr_packs.py`; Modify `pyproject.toml`.

**Interfaces — Produces:** `packs.LEVELS, SIZE, SETS, SEED, TARGETS = 4`; `packs.choose(contracts, seed) -> dict` (`{"targets": [doc_id×4], "fillers": {doc_id: [29 doc_ids]}, "place": {doc_id: {"1": 0, "2": p, "3": p, "4": p}}}`); `packs.load_choices(set_name) -> dict`; `packs.Pack(level, target_code, codes, slots, text)` where `slots: list[list[tuple[int, str]]]` (span id, text per contract); `packs.build(level, target_doc, contracts_by_id, choice, set_name) -> Pack`.

- [ ] Tests (fake contracts from a helper): `test_choose_is_seeded_and_nested` (4 distinct targets; each filler order = the other 29 in some order; same seed → same choice); `test_pack_sizes_and_place` (level 2 has 5 contracts, target at `place["2"]`, fillers = first 4 of its order; level 1 has only the target); `test_codes_are_opaque` (text contains `## Contract C01` … and no doc id or file name); `test_shuffled_twin_keeps_target` (2s vs 2: same codes, same target code and slot, identical target text; filler span multiset identical; filler order differs; each filler slot keeps its span count); `test_empty_spans_skipped_ids_kept` (target renders `[i] text` with its own ids, empty spans skipped).
- [ ] RED → implement → GREEN. Run `python -m contextrot.packs` to write `data/choices.json` (ids only). Commit `topic 13: targets and packs`.

### Task 2: Asking and reading the answer

**Files:** Create `contextrot/ask.py`, `evals/test_cr_ask.py`.

**Interfaces — Consumes:** Task 1 `Pack`. **Produces:** `ask.system_text(pack) -> str`; `ask.question_text(pack, statement) -> str`; `ask.read_answer(text, pack) -> dict` (`{"label": str | "error", "cites": [[code, span_id], ...]}`); `ask.majority_label(key) -> str`; `ask.ANSWER_TOKENS = 4000`.

- [ ] Tests: `test_system_has_rules_then_pack_and_no_key` (ROLE and LABEL_RULES from topic 02, the cite format `C07:12`, the pack text last; no gold label words tied to a statement, no evidence ids, no doc id); `test_question_comes_after_pack` (prompt = `Contract C03: <text>` only); `test_read_answer_cite_forms` (`C7:3`, `C07-3`, `[C07:3]`, bare `3` → `["C07", 3]` when C07 is asked; a cite to a missing span or code is dropped; not_mentioned keeps no cites); `test_unreadable_is_error` (no `<answer>` or two labels → `"error"`); `test_majority_label` (from a key → the most common label).
- [ ] RED → implement → GREEN. Commit `topic 13: prompt and answer reading`.

### Task 3: Scoring

**Files:** Create `contextrot/score.py`, `evals/test_cr_score.py`.

**Interfaces — Produces:** `score.score_repeat(results: dict[qid, dict], key: dict[qid, Answer], target_code: dict[qid, str]) -> dict` with `n, label_right, evidence_found, wrong_contract, unreadable, failed`; `score.consistency(repeats) -> float` (share of questions with the same label in every repeat).

- [ ] Tests: `test_label_right_skips_unreadable_and_failed`; `test_evidence_found_needs_target_gold_span` (over gold-evidence questions only); `test_same_number_other_contract_is_not_evidence`; `test_wrong_contract_share`; `test_consistency`.
- [ ] RED → implement → GREEN. Commit `topic 13: scoring`.

### Task 4: Runner

**Files:** Create `contextrot/run.py`, `evals/test_cr_run.py`.

**Interfaces — Consumes:** Tasks 1–3; `ndaflow.data.load_contracts, load_statements, load_answer_key`. **Produces:** `run.estimate_cost_usd(level, packs, n_statements, repeats, model) -> float` (no cache, output at ANSWER_TOKENS); `run.measured_estimate(level, n_questions, repeats, runs_dir) -> float | None` (newest complete smoke run, per answered question, × 1.5); `run.main(argv)`, flags `--level --set --repeats 3 --packs N --budget 1.0 --workers 4 --yes --dry-run --runs-dir`. Run file: `model, limit_packs, partial, questions, cost_usd, repeats: [{results, scores}]`, `results[qid] = {label, cites, target, error, cost_usd, seconds, input_tokens, cached_tokens}`.

- [ ] Tests (fake `llm_call`): `test_level0_is_free_and_one_repeat`; `test_pack_questions_sequential_in_order` (calls per pack in statement order, never two at once for one pack); `test_run_saves_scored_run`; `test_api_error_kept_apart`; `test_budget_stop_marks_partial`; `test_dry_run_spends_nothing`; `test_measured_estimate_from_complete_smoke`.
- [ ] RED → implement → GREEN. Real `--dry-run` for every level and set. Commit `topic 13: runner`.

### Task 5: Report, spot check and diagram

**Files:** Create `contextrot/report.py`, `contextrot/spot_check.py`, `spot-check.md` (generated), `design/process-diagram.html/.png`, `evals/test_cr_report.py`.

**Interfaces — Produces:** `report.build_results(runs_dir) -> str`; `report.build_charts(runs_dir, out_dir) -> list[Path]` (`label-right-by-size.svg`, `wrong-contract-by-size.svg`); `spot_check.pick(key, seed) -> list[qid]` (10 with gold label entailment/contradiction + 10 not_mentioned, main set's 68).

- [ ] Tests: `test_results_rows_and_not_run` (rows `0 · most common label`, `1 · NDA alone`, `2 · 5 NDAs`, `3 · 15 NDAs`, `4 · 30 NDAs`, `2s · 5, shuffled`, `3s · 15, shuffled`, `4s · 30, shuffled`); `test_noise_line_from_n` ("one question is 1.5 points" for 68); `test_cached_share_column`; `test_charts_written`; `test_spot_pick_10_and_10`.
- [ ] RED → implement → GREEN. Generate `spot-check.md`; draw and render the diagram. Commit `topic 13: report, spot check, diagram`.

### After the tasks

Fresh opus review → fixes RED→GREEN → 🛑3 (author marks `spot-check.md`) → per level: `--dry-run`, smoke `--packs 1 --repeats 3` (check cached share; if the cache misses badly, stop and ask), full runs main then test.
