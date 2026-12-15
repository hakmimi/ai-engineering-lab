# Topic 14: Should the question go before or after the long document? (ContractNLI) — Design

Date: 2026-12-15
Status: **approved** (2026-12-15, in chat, stop 2)
Folder: `topics/14-question-position-contract-nli/` in `hakmimi/ai-engineering-lab`
Source articles:
- Anthropic, "Prompting best practices", section "Long context prompting" (no date on the page),
  https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices
- OpenAI, "GPT-4.1 Prompting Guide" (OpenAI Cookbook, archived), https://cookbook.openai.com/examples/gpt4-1_prompting_guide
Data: ContractNLI (Koreeda & Manning, 2021), https://stanfordnlp.github.io/contract-nli/, CC BY 4.0. The same 60 NDAs,
17 statements and lawyers' key as topics 02, 03 and 13, read from topic 02's data folder (nothing new downloaded).

## 1. Intent

Anthropic's guide says, for long inputs (it scopes the section to "20k+ tokens"): "Place your long documents and inputs
near the top of your prompt, above your query, instructions, and examples." And: "Queries at the end can improve response
quality by up to 30 percent in tests, especially with complex, multidocument inputs." It shows no test data.

OpenAI's GPT-4.1 guide says something else: "ideally place your instructions at both the beginning and end of the
provided context… If you'd prefer to only have your instructions once, then above the provided context works better than
below." It shows no numbers either.

So when the question appears **once**, the two guides disagree: Anthropic says after the documents, OpenAI says before.

This topic asks it on a real multi-document job with a key written by lawyers: one NDA question, with the asked NDA
packed among 4 other NDAs (topic 13's 5-NDA packs). Only the place of the question moves.

The question for the reader: **when you paste long documents, should your question come before them or after them?**

This is the **small version** (agreed in chat 2026-12-15): one cheap model, topic 13's 5-NDA packs, question after vs
question before, 68 + 68 questions, 3 repeats. Out: "both ends" (the full version, about +$1.6, **not run**).

## 2. The claims under test (decided)

| # | Article's claim | How we test it |
|---|---|---|
| 1 | Anthropic: documents on top, "Queries at the end can improve response quality by up to 30 percent" | Label right: level A (question after) vs level B (question before) |
| 2 | OpenAI: with one copy, "above the provided context works better than below" | The same pair, read the other way |
| 3 | Anthropic: "especially with complex, multidocument inputs" | Every pack holds 5 NDAs; **wrong-contract citations** show if the model mixes them up more in one layout |

Not tested: "both ends" (full version, not run); moving the fixed rules and answer format (they stay on top in every
level); Claude models; inputs past ~26K tokens.

## 3. The data (decided)

ContractNLI: 607 NDAs with 17 statements each, labelled by lawyers as entailment / contradiction / not mentioned, with
evidence spans. Topic 02 drew 60 NDAs (seed 2026): 30 from the dev split (main) and 30 from the test split (held-out).
Topic 13 chose 4 target NDAs per set and, per target, the order of the other NDAs and the target's place
(`data/choices.json` on topic 13's branch). Topic 14 uses those choices unchanged.

Pack size, measured on topic 13's code (characters ÷ 4, the system text of level 2):

| Set | 4 packs (chars ÷ 4) | Mean |
|---|---|---|
| main | 17,211 · 13,710 · 17,261 · 16,930 | 16,278 |
| held-out | 14,652 · 16,674 · 21,596 · 25,842 | 19,691 |

The API counts fewer tokens than characters ÷ 4: in topic 13's first runs, a 30-NDA pack was 97,656 by characters ÷ 4
and 79,165 by the API (about 19% fewer); 1-NDA packs about 16% fewer. So the packs are about **11K–21K real tokens**.
**Most packs sit below Anthropic's "20k+ tokens" line.** Decided at stop 2: keep the 5-NDA packs; this design and the
README's Limitations say that most packs are below the scope Anthropic gives (20k+ tokens).

**Left out:** nothing new.

## 4. The levels (decided)

The prompt parts are topic 13's, unchanged: the role and label rules (topic 02), the answer format and the pack text
(topic 13's `contextrot.ask` and `contextrot.packs`), the question line "Contract C07: <statement>". Only the order moves.

| Level | Order the model reads |
|---|---|
| **0 · no model** | Always the most common label of the main set (topic 13's level 0; free) |
| **A · question after** | rules + answer format → **pack** → **question** |
| **B · question before** | rules + answer format → **question** → **pack** |

Where each part sits in the API call (decided at stop 2: **the recommended layout**):

- **Recommended:** both A and B send the rules as `instructions` and the pack and question together as the user input,
  in the two orders. Nothing else differs. Topic 13's level 2 (rules **and pack** in `instructions`, question as input)
  is then a free third point, copied from topic 13's run files, not re-run.
- **Cheaper:** A = topic 13's level 2 runs, reused as they are. B must then keep the pack in `instructions` too, so the
  question goes into `instructions` before the pack and the user input becomes a fixed line ("Answer the question.").
  Two things then differ from A: the question's place and that fixed line at the end.

**Reuse check (done 2026-12-15):** topic 13's level 2 prompt is `system_text(pack)` as `instructions` and
`question_text()` as input, model `gpt-6-luna`. A run file of it can stand in for level A only if it is the same text:
topic 14 imports `contextrot` and does not copy it, and the build checks that `contextrot/ask.py` and `packs.py` have not
changed since the run file's time stamp. Topic 13's level 2 runs were not in its `runs/` folder yet (its paid runs are
going on now). Run files sit in the git-ignored `runs/`, so they must be **copied before topic 13's worktree is
removed**.

## 5. Data sets (decided)

- **Main set (tuning allowed):** topic 13's main set: 4 target NDAs from the 30 dev NDAs × 17 statements =
  **68 questions**.
- **Held-out set (never tuned on):** topic 13's held-out set: 4 target NDAs from the 30 test NDAs × 17 statements =
  **68 questions**. Nothing is tuned here: the levels only move text that topic 13 already fixed.
- **No leaks:** the model sees the pack and the statement only. Labels and evidence sit in topic 02's key, which the run
  code never sends. Ids are opaque (`C01`…).
- **Spot check:** topic 13's spot check (same questions, same key). The author did not mark it there and accepted
  ContractNLI's key as published (topic 13, stop 3). Stop 3 asks again for this topic.

## 6. What is measured (decided)

Per level and set, **3 repeats** (level 0 once).

| KPI | Meaning |
|---|---|
| **Label right** (main KPI) | Matches the lawyers' label |
| **Evidence found** | At least one cited span is a gold evidence span |
| **Wrong-contract citations** | Share of answers citing a span from another NDA |
| **Gap B − A** | In points, with the spread over the 3 repeats as the noise floor |
| Unreadable answers / API errors | Kept apart, never scored as wrong |
| $, seconds, cached share | Per question |

Scoring is topic 13's `contextrot.score`, unchanged.

**What the articles suggest:** Anthropic: after is better, "up to 30 percent". OpenAI: before is better, no number.
**What topic 13 saw (not a test of this):** to be copied from topic 13's `results.md` once it exists.
**What I expect** (written 2026-12-15, before any run): the author asked Claude to write the guesses.
**Claude's guess (owner delegated)**, label right, held-out: level A ≈ 78%, level B ≈ 77%. Bet: the gap stays inside
the noise floor (under 2 points), because these packs are short for the effect Anthropic describes.

`results.md` is generated from run files only.

## 7. How it gets made

Decided (carried over from earlier topics):
- Python, pytest, offline tests with a fake `llm_call`. LLM calls through `shared/llm.py`.
- Runner: `--level`, `--set`, `--repeats`, `--packs`, `--dry-run`, `--yes`, `--budget`. Run files via `shared/runs.py`,
  under `runs/` (git-ignored).
- Graphs via `shared/charts.py`. Blog post via `shared/publish_post.py`.
- Keys only in the git-ignored `.env`. Work in a separate worktree and branch.

Claude's calls (the author can change them):
- **Model:** `gpt-6-luna` (`shared/llm.py`: $0.10 / M input, $0.50 / M output, $0.01 / M cached input), the same as
  topic 13, so the numbers line up. The articles are about Claude (Anthropic) and GPT-4.1 (OpenAI); this is neither.
  Said in Limitations.
- **Order of calls:** level A sends a pack's 17 questions one after another, so the pack is read from the cache (topic 13
  measured 98% cached). Level B can't share the pack between questions (the question comes first), so it pays full price.
- **Budget** (characters ÷ 4 as tokens, which is 16–19% above the API's count; output at 817 tokens per answer, the
  largest seen in topic 13's first runs; 68 questions × 2 sets × 3 repeats = 408 calls per level):

  | Level | Input tokens | Cost, no cache | Cost, with topic 13's 98% cache |
  |---|---|---|---|
  | A · question after | 7.36M | $0.90 | $0.25 |
  | B · question before | 7.36M | $0.90 | — (can't cache) |
  | **Total (recommended layout)** | | **$1.80** | **about $1.15** |
  | Cheaper layout (A reused) | | $0.90 | — |

  Per command `--budget` $1, so level B runs one set at a time (about $0.14–0.16 per set and repeat). Topic ceiling **$5**.
- **Reuse:** import topic 13's `contextrot` (packs, answer reading, scoring) and topic 02's `ndaflow`. New code only for
  the two layouts, the runner and the report.
- **Package:** `qplace`. Branch `topic-14-question-position-contract-nli`, worktree `C:\Workshop\ai-engineering-lab-topic14`.

**Build must wait (blocker).** This branch was cut from `main` for the design only. The build needs topic 13's
`contextrot`, its `data/choices.json`, and its change to `shared/llm.py` (`cache_key`), and none of these are on `main`
yet. Topic 13's paid runs are going on now. Decided at stop 2: **wait for topic 13 to merge**, then rebase on `main` and build.

## 8. Goals, non-goals, anti-goals

Goals:
- One clear answer to "before or after?" on a real multi-document task, with the noise floor shown.

Non-goals:
- "Both ends" (full version, not run). Claude models. Moving the fixed rules. Finding the size where it starts to matter.

Anti-goals (a failure even if it runs):
- Tuning anything on the held-out set, or rules built from held-out text.
- The model seeing any label or answer field.
- Invented or estimated results. If a run did not happen, `results.md` says so.
- Polished, AI-sounding prose.

## 9. Deliverables

`README.md` (blog structure), `design/` (this file, plan, process diagram), `data/` (`NOTICE.md`; topic 13's choices are
read, not copied), `qplace/`, `evals/`, `charts/`, `results.md`, `spot-check.md`.

## 10. Left to the builder

- The heading words around the question in level B ("# The question").
- Chart layout.

## Decided at stop 2 (2026-12-15)

The author answered "Yes" to: "Do you approve all 3 designs with the recommended choices, the 3 dates, and the 2
downloads for topic 16?"

1. **Pack size:** keep topic 13's 5-NDA packs. Most are below Anthropic's "20k+ tokens"; said here and in Limitations.
2. **Layout:** recommended. Run A and B fresh; the rules in `instructions`, the pack and the question as the user input,
   in the two orders. Topic 13's level 2 is a free third point, copied from its run files, not re-run.
3. **Guesses:** written by Claude, marked "Claude's guess (owner delegated)" (section 6).
4. **Publish date:** **2027-01-11T10:00:00+02:00**. Publish without asking again: **no** (not given). **Publish needs
   the owner's yes.**
5. **When to build:** after topic 13 merges (rebase on `main` first).

## Publish (decided at stop 2)

Date: **2027-01-11T10:00:00+02:00** · Publish without asking again: **no** (publish needs the owner's yes)

## Spot-check decision

The author approved use of the published ContractNLI key and proceeded without marking the spot-check sheet. Record this in the article.
