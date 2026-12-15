# Topic 13: Does an AI read worse when you give it more to read? (ContractNLI) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat)
Folder: `topics/13-context-rot-contract-nli/` in `hakmimi/ai-engineering-lab`
Source article: Chroma Technical Report (Kelly Hong, Anton Troynikov, Jeff Huber), "Context Rot: How Increasing Input
Tokens Impacts LLM Performance", July 14, 2025, https://www.trychroma.com/research/context-rot
(code: https://github.com/chroma-core/context-rot)
Data: ContractNLI (Koreeda & Manning, 2021), https://stanfordnlp.github.io/contract-nli/, CC BY 4.0 — the same 60 NDAs
and 17 statements as topics 02 and 03, read from topic 02's data folder (nothing new downloaded).

## 1. Intent

Chroma tested 18 models on simple tasks while making the input longer. Their main claim: "model performance varies
significantly as input length changes, even on simple tasks." They also found that look-alike text ("distractors")
hurts, that a short focused prompt beats the full long one, and one surprise: "models perform better on shuffled
haystacks than on logically structured ones", across all 18 models. Their own caveats: "this evaluation is not
exhaustive of real-world use cases", and for the shuffle result, "we do not have a definitive answer for why that
occurs." Their haystacks are Paul Graham essays and arXiv papers, with planted sentences ("needles").

This topic asks the same thing on a real job, with an answer key written by lawyers: one NDA question, with the NDA
alone or buried among 4, 14 or 29 other NDAs. The other NDAs are natural distractors: they cover the same clauses in
other words.

The question for the reader: **if you paste more documents into the prompt "just in case", do the answers get worse?**

This is the **small version** (agreed in chat 2026-12-15): one cheap model, four pack sizes, in order vs shuffled,
68 + 68 questions, 3 repeats.

## 2. The claims under test (decided)

| # | Chroma's claim | How we test it |
|---|---|---|
| 1 | Performance drops as input length grows, "even on simple tasks" | Label right: 1 vs 5 vs 15 vs 30 NDAs (about 3K → 92K tokens) |
| 2 | "Even a single distractor reduces performance"; similar text hurts | Level 1 (NDA alone) vs level 2 (+4 other NDAs); **wrong-contract citations** as a direct sign of distraction |
| 3 | Focused prompts beat full ones (their LongMemEval test) | Level 1 vs level 4 |
| 4 | Surprise: shuffled text beats coherent text | Levels 2s/3s/4s (other NDAs' sentences shuffled) vs 2/3/4 |

Not tested: Chroma's 18 models, their needle tasks, unrelated (non-legal) filler, inputs over ~100K tokens.

## 3. The data (decided)

ContractNLI: 607 NDAs with 17 statements each, labelled by lawyers as entailment / contradiction / not mentioned, with
evidence spans. Topic 02 drew 60 NDAs (seed 2026): 30 from the dev split (main) and 30 from the test split (held-out).
60 NDAs are about 185K tokens, so one NDA is about 3K.

**Left out:** nothing new; the same 60 NDAs.

## 4. The levels (decided)

The question always comes **after** the pack, the same for every level: "Contract C07: <statement>". The model answers a
label and the span ids it relies on. Contracts carry opaque ids; spans are numbered inside each contract.

| Level | What the model reads | About |
|---|---|---|
| **0 · no model** | Always answers the most common label of the main set | free |
| **1 · focused** | The target NDA alone | 3K tokens |
| **2 · 5 NDAs** | The target NDA + 4 other NDAs, in their normal order | 15K |
| **3 · 15 NDAs** | + 14 others | 46K |
| **4 · 30 NDAs** | + 29 others (every NDA of the set) | 92K |
| **2s / 3s / 4s · shuffled** | The same packs, but the **other** NDAs' sentences are shuffled together; the target NDA stays whole, in the same place | same |

The target's place in the pack is drawn at random (seed 2026) and kept the same between a level and its shuffled twin.

## 5. Data sets (decided)

- **Main set (tuning allowed):** 4 target NDAs drawn from the 30 dev NDAs × 17 statements = **68 questions**. Filler NDAs
  come from the same 30.
- **Held-out set (never tuned on):** 4 target NDAs from the 30 test NDAs × 17 statements = **68 questions**, filler from
  the same 30. Prompt wording is fixed on the main set first.
- **No leaks:** the model sees the pack and the statement only. Labels and evidence sit in topic 02's key, which the run
  code never sends.
- **Spot check:** 10 + 10 main-set questions with the lawyers' label and evidence, for the author (stop 3).

## 6. What is measured (decided)

Per level and set, **3 repeats** (level 0 once).

| KPI | Meaning |
|---|---|
| **Label right** (main KPI) | Matches the lawyers' label |
| **Evidence found** | At least one cited span is a gold evidence span |
| **Wrong-contract citations** | Share of answers citing a span from another NDA (distraction you can see) |
| Unreadable answers / API errors | Kept apart, never scored as wrong |
| $, seconds, cached share | Per question |

**What Chroma suggests:** accuracy falls as packs grow; one distractor already hurts; focused beats full; shuffled
beats coherent.
**What topic 03 saw (not a test of this):** on a long pack, label right was 67–75%.
**What I expect** (the author's guesses, written before any run): the author gave no guess (2026-12-15). **Claude's guesses**,
written 2026-12-15 before any run, held-out, label right: 1 NDA ≈ 78%, 5 ≈ 75%, 15 ≈ 72%, 30 ≈ 68%; wrong-contract
citations rise with size. Bet: shuffled vs in-order differs by less than the noise on this task.

`results.md` is generated from run files only.

## 7. How it gets made

Decided (carried over): Python, pytest, offline tests with a fake `llm_call`; `shared/llm.py`, `shared/runs.py`,
`shared/charts.py`, `shared/publish_post.py`. Worktree `C:\Workshop\ai-engineering-lab-topic13`, branch
`topic-13-context-rot-contract-nli`.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna` (same as topics 02/03).
- **Order of calls:** the 17 questions on one pack are sent one after another, so the pack is read from the prompt cache
  after the first. Topic 03 measured 92–94% cached on long packs. Cached share is reported; if the cache misses badly in
  the smoke run, stop and ask.
- **Budget:** about 21M input tokens per set and repeat across all levels. With caching that is **about $2–3** for
  everything; without it about $12, which is over the ceiling. Checked by `--dry-run` and a smoke run on 1 pack.
  Per command `--budget` $1; topic ceiling **$5**.
- **Reuse:** topic 02's data loader, label reading and evidence scoring.
- **Package:** `contextrot`.

## 8. Goals, non-goals, anti-goals

Goals: one real task, a lawyers' key, and a clear line of accuracy against input size, in order and shuffled.

Non-goals: many models, needle tests, the exact token count where it breaks.

Anti-goals (a failure even if it runs):
- Tuning anything on the held-out set.
- The model seeing a label or the evidence.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md`, `design/` (this file, plan, process diagram), `data/` (target and filler choices, `NOTICE.md`),
`contextrot/`, `evals/`, `charts/`, `results.md`, `spot-check.md`.

## 10. Left to the builder

Answer tag format, how span ids are shown, chart layout.

## Publish (decided at stop 2)

Date: **2027-01-04T10:00:00+02:00** · Publish without asking again: **no** (not given; ask before publishing)

## Spot check (decided at stop 3, 2026-12-15)

The author did not mark `spot-check.md` and accepts ContractNLI's published answer key as is. Paid runs approved.
The README must say under Limitations: "spot check not done by the author; ContractNLI's key accepted as published".
Level 4 main re-run with 1 worker after 29 rate-limit failures; the failed run is kept and its cost counted.
