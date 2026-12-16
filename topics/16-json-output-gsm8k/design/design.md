# Topic 16: Does asking for JSON make the model reason worse? (GSM8K, Last Letter) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat, stop 2)
Folder: `topics/16-json-output-gsm8k/` in `hakmimi/ai-engineering-lab`
Source articles:
- Tam et al., "Let Me Speak Freely? A Study on the Impact of Format Restrictions on Performance of Large Language
  Models", arXiv 2408.02442 (submitted Aug 5, 2024; v3 Oct 14, 2024), https://arxiv.org/abs/2408.02442
  (code: https://github.com/appier-research/structure-gen)
- Will Kurt (.txt), "Say What You Mean", https://blog.dottxt.ai/say-what-you-mean.html (date not pinned yet)
  (code: https://github.com/dottxt-ai/demos/tree/main/say-what-you-mean)
Data (downloads **approved at stop 2**, 2026-12-15, pinned URLs only; see "Download request"):
- GSM8K (Cobbe et al., 2021), https://github.com/openai/grade-school-math, MIT, pinned at commit
  `3101c7d5072418e28b9008a6636bde82a006892c` (2021-11-19)
- Last Letter Concatenation, Hugging Face `ChilleD/LastLetterConcat`, revision
  `c0f589d202da25681aaec76272ee5b67ae88bd08` (2023-05-11), **no licence stated**. Decided at stop 2: used, but its
  files stay **out of git** (only row numbers and checksums are committed)

## 1. Intent

Tam et al. asked models to answer in a fixed format (JSON, XML, YAML) and compared that with free text. Their claim: a
"significant decline in LLMs' reasoning abilities under format restrictions". On GSM8K, text vs JSON: Claude 3 Haiku
86.5 vs 23.4; GPT-3.5 76.6 vs 49.3. For gpt-4o-mini on GSM8K: free text (NL) 94.57, FRI (Format-Restricting
Instructions: the format asked for in the prompt) 87.17, JSON-Mode 86.95, JSON-Schema 91.71. Their datasets: GSM8K, Last
Letter, Shuffled Objects.

The .txt team answered with "Say What You Mean". They point at three things: different prompts for the free-text and
the JSON runs, the answer parser, and JSON mode being treated like structured generation. With the prompts fixed,
Llama-3-8B did as well or better structured: GSM8K 0.78 vs 0.77, Last Letter 0.77 vs 0.73, Shuffled Objects 0.44 vs 0.41.

So the two disagree, and both used 2024 models. This topic asks it again on one current small model, with the .txt
critique built in: **the same prompt words at every level except the format part**, the same answer field, and one
lenient reader run on every level. The answer keys are GSM8K's and Last Letter's own; we never write them.

The question for the reader: **if you need JSON out of a model, do you pay for it in right answers?**

This is the **small version** (agreed in chat 2026-12-15): one cheap model, GSM8K + Last Letter, three levels (free text,
JSON by instruction, strict JSON schema), 3 repeats. Out: "answer before reason" (the full version, about +$0.5,
**not run**), Shuffled Objects, JSON mode, XML / YAML.

## 2. The claims under test (decided)

| # | Article's claim | How we test it |
|---|---|---|
| 1 | Tam et al.: format restrictions bring a "significant decline" in reasoning | Right: level 1 (free text) vs levels 2 and 3 |
| 2 | Tam et al.: for gpt-4o-mini, a schema hurts less than an instruction (91.71 vs 87.17) | Right: level 3 vs level 2 |
| 3 | .txt: with the same prompt, structured is as good or better | Levels 1–3 share every word except the format part; same answer field; the lenient reader shows parser effects |

Not tested: the paper's models, JSON mode (`json_object`), XML / YAML, Shuffled Objects, "answer before reason" (full
version, not run), classification tasks.

**A note on the model.** The paper's models answered as they wrote. `gpt-6-luna` probably reasons before it writes
(topic 03 found it takes a reasoning effort setting; topic 15 checks whether it spends reasoning tokens at its default).
If it thinks first, a JSON-only reply may cost it little. "No difference" is a possible result and would be reported as
one.

## 3. The data (decided)

| Dataset | What it is | Size (pinned) | Answer key |
|---|---|---|---|
| **GSM8K** test | Grade-school word problems | 1,319 (Hugging Face `openai/gsm8k`, main/test row count; the paper's code loads this split) | the number after `####` in each answer, written by the GSM8K authors |
| **Last Letter** train / test | "Take the last letters of the words in …", 4 words each | 350 / 150 rows | the 4-letter string (every test answer has 4 characters) |

Question length (Hugging Face dataset statistics, test splits, characters): GSM8K mean 240, max 848; Last Letter mean 89,
max 98.

The paper's code loads `load_dataset('gsm8k', 'main', split='test')` and `load_dataset('ChilleD/LastLetterConcat',
split='test')` (`utils.py`); the .txt notebooks load the same two. Its GSM8K run script uses `--num_shots 0`, so
zero-shot here matches it.

**Left out:** GSM8K train (not needed; not asked to download), Shuffled Objects.

## 4. The levels (decided)

One call per question. The prompt is the same text at every level: a task line, the question, and one format part.
Only the format part changes, and levels 2 and 3 share it word for word.

| Level | Format part | Answer read from |
|---|---|---|
| **1 · free text** | "Work it out step by step, then end with one last line: `Answer: <the final answer only>`." | the `Answer:` line |
| **2 · JSON by instruction** | "Work it out step by step. Reply with only a JSON object with two keys, in this order: `reasoning` (your working) and `answer` (the final answer only)." | the `answer` key |
| **3 · strict JSON schema** | Same words as level 2; the API also enforces the schema (Responses API structured output, `strict`) | the `answer` key |

The schema: `{"reasoning": string, "answer": string}`, both required, no other keys, **reasoning first** (as both
articles do; "answer first" is the full version). `answer` is a string at every level, so one scorer reads all three.

No level 0 without a model: there is no free baseline that solves word problems.

**Scoring.** GSM8K: commas, `$` and a trailing `.0` removed, then compared as numbers. Last Letter: lower case, spaces and
quotes removed, exact match. **Lenient read** (the .txt point about parsers): one reader for all levels that takes the
`answer` key or the `Answer:` line, wherever it sits, else the last number (GSM8K) or last 4-letter word (Last Letter).
Reported next to the strict read; if they differ, the parser mattered.

## 5. Data sets (decided)

- **Split first, then draw**, seed 2026.
- **GSM8K:** test.jsonl is split once by seed; **main 60**, **held-out 100**, no item in both.
- **Last Letter:** **main 50** from train.json, **held-out 100** from test.json (the split the paper used). No
  licence, so git holds only the row numbers of each set and the SHA-256 of each raw file; questions and answers are
  read from the git-ignored `data/raw/` at run time, after the checksum is checked.
- **Tuning:** the format wording and the readers are fixed on the main set only.
- **No leaks:** the model sees the question only. Answers sit in a separate `key.json` the run code never sends. Ids are
  opaque.
- **Spot check:** 10 GSM8K + 10 Last Letter main-set items with their keys, for the author (stop 3).

## 6. What is measured (decided)

Per level, dataset and set, **3 repeats**.

| KPI | Meaning |
|---|---|
| **Right** (main KPI) | Strict read matches the key |
| Right, lenient read | The same with the shared lenient reader |
| **Format broken** | Level 2: not valid JSON / no `answer` key; level 1: no `Answer:` line. Kept apart, never scored as wrong |
| Cut off / refusals / API errors | Kept apart |
| **Reasoning tokens, visible output tokens** | Per call: does JSON change how much the model thinks or writes? |
| $, seconds | Per question |

**What the articles suggest:** Tam et al.: free text best (gpt-4o-mini GSM8K: 94.57 NL, 87.17 FRI, 91.71 JSON-Schema).
.txt: structured as good or better (Llama-3-8B: GSM8K 0.78 vs 0.77, Last Letter 0.77 vs 0.73).
**What I expect** (written 2026-12-15, before any run): the author asked Claude to write the guesses.
**Claude's guess (owner delegated)**, right, held-out, strict read: GSM8K level 1 ≈ 94%, level 2 ≈ 93%, level 3 ≈ 93%;
Last Letter level 1 ≈ 95%, level 2 ≈ 94%, level 3 ≈ 94%. Bet: the model reasons before it writes, so JSON costs at most
2 points, inside the noise floor; no "significant decline".

`results.md` is generated from run files only.

## 7. How it gets made

Decided (carried over from earlier topics):
- Python, pytest, offline tests with a fake `llm_call`. LLM calls through `shared/llm.py`.
- Runner: `--level`, `--data`, `--set`, `--repeats`, `--limit`, `--dry-run`, `--yes`, `--budget`, `--workers`. Run files
  via `shared/runs.py`, under `runs/` (git-ignored).
- Graphs via `shared/charts.py`. Blog post via `shared/publish_post.py`.
- Keys only in the git-ignored `.env`. Work in a separate worktree and branch.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna` at its default reasoning effort (`shared/llm.py`: $0.10 / M input, $0.50 / M output). Not
  the paper's models. Said in Limitations.
- **Shared-file change (flag): `shared/llm.py` needs JSON-schema support.** Proposed interface, additive, default off:

  ```python
  def llm_call(prompt, *, ..., json_schema: dict | None = None) -> str:
      """json_schema: OpenAI only, {"name": "<name>", "schema": {<JSON Schema>}}. Sent as the Responses API's
      text={"format": {"type": "json_schema", "name": ..., "schema": ..., "strict": True}}.
      Returns the answer text (the JSON string) as is; the caller parses it. Anthropic model: ValueError."""
  ```

  Plus `CallRecord.reasoning_tokens: int = 0` (the same field topic 15 adds). Tests with a fake client: without
  `json_schema` the request has no `text` key (every other topic sends exactly what it sent before); with it, the format
  is as above; an Anthropic model raises. Topic 13's branch also changes `llm_call`'s signature (`cache_key`), so
  whichever merges later keeps all three changes. Whether `gpt-6-luna` accepts strict schemas is checked in the smoke
  run.
- **Answer cap:** `max_output_tokens` 2,000 (reasoning tokens count inside it). Answers that hit it are "cut off", kept
  apart; if any do in the smoke run, the author decides before the full runs.
- **Budget** (upper side; input = 600 characters of fixed text, assumed, + the longest question, ÷ 4, + 100 tokens for
  the schema; output **assumed** 1,000 tokens per call, not measured: no free way to measure it, and the largest single
  `gpt-6-luna` answers seen in the lab are 998 (topic 05) and 817 (topic 13); 3 levels × 3 repeats):

  | Data | Items (main + held-out) | Calls | Input / call | Cost |
  |---|---|---|---|---|
  | GSM8K | 60 + 100 | 1,440 | 462 | $0.79 |
  | Last Letter | 50 + 100 | 1,350 | 274 | $0.71 |
  | **Total** | | 2,790 | | **$1.50** |

  Worst case, every answer at the 2,000 cap: $2.89. The smoke run (5 items per level) measures the real output length
  and the dry run then uses it. Per command `--budget` $1 (one level, dataset and set is at most $0.17); topic ceiling
  **$5**.
- **Package:** `jsonfmt`. Branch `topic-16-json-output-gsm8k`, worktree `C:\Workshop\ai-engineering-lab-topic16`.

## 8. Goals, non-goals, anti-goals

Goals:
- A fair rerun of "JSON hurts reasoning" on a current model: same prompt words, same answer field, both readers shown.

Non-goals:
- Ranking formats (XML, YAML), JSON mode, many models, classification tasks, "answer before reason".

Anti-goals (a failure even if it runs):
- Tuning anything on the held-out set, or rules built from held-out text.
- The model seeing any answer.
- Different prompt words between levels beyond the format part.
- A broken format scored as a wrong answer.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md` (blog structure), `design/` (this file, plan, process diagram), `data/` (sets or row ids, `key.json`,
`NOTICE.md`), `jsonfmt/`, `evals/`, `charts/`, `results.md`, `spot-check.md`, the `shared/llm.py` change with its tests.

## 10. Left to the builder

- The task line wording (main set only).
- Chart layout.

## Download request (approved at stop 2, 2026-12-15)

| File | Source | Licence | Size |
|---|---|---|---|
| GSM8K `test.jsonl` | https://raw.githubusercontent.com/openai/grade-school-math/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl | MIT (repo `LICENSE`, "Copyright (c) 2021 OpenAI") | 749,738 bytes (about 0.75 MB, read from GitHub's file list; **not ~3 MB**) |
| Last Letter `test.json` | https://huggingface.co/datasets/ChilleD/LastLetterConcat/resolve/c0f589d202da25681aaec76272ee5b67ae88bd08/test.json | **none stated** (no dataset card) | 22,945 bytes, 150 rows |
| Last Letter `train.json` | https://huggingface.co/datasets/ChilleD/LastLetterConcat/resolve/c0f589d202da25681aaec76272ee5b67ae88bd08/train.json | **none stated** | 53,433 bytes, 350 rows |

Saved to `data/raw/` (git-ignored), with a SHA-256 of each file in `NOTICE.md`.

## Decided at stop 2 (2026-12-15)

The author answered "Yes" to: "Do you approve all 3 designs with the recommended choices, the 3 dates, and the 2
downloads for topic 16?"

1. **Last Letter:** used, but kept **out of git**: only row numbers and checksums are committed (section 5).
2. **Downloads:** yes, the three pinned URLs above only. Sizes are checked against the table; a big difference stops
   the build. Files are untrusted data: saved to a new, empty, git-ignored `data/raw/`, read with `python -I`, nothing
   run from there.
3. **Guesses:** written by Claude, marked "Claude's guess (owner delegated)" (section 6).
4. **Shared change:** yes, `json_schema` and `reasoning_tokens` in `shared/llm.py`, default off.
5. **Publish date:** **2027-01-25T10:00:00+02:00**. Publish without asking again: **no** (not given). **Publish needs
   the owner's yes.**

## Publish (decided at stop 2)

Date: **2027-01-25T10:00:00+02:00** · Publish without asking again: **no** (publish needs the owner's yes)

## Spot check (stop 3): not done

Stop 3 never happened: the paid runs were made without the author marking the spot-check sheets. The published GSM8K
and Last Letter keys are accepted as is. The README's Limitations say so. One known quirk of the Last Letter key: for
a two-word name it takes one letter per name, where reading each word gives another reasonable answer
(`build_log.json`, key check); the key is not changed, and the report counts the misses on those rows.


## Closeout reference · 16 December 2026

The [retrospective follow-up](../FOLLOW_UP_ANALYSIS.md) examines the original readers and saved outcomes. The preceding design and predictions describe the original experiment.
