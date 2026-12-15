# 14 · Should the question go before or after the documents?

Every time I paste a stack of contracts into a prompt, I hesitate over one small thing: does my question go at the top or at the bottom? Two guides I trust give opposite answers. Anthropic's [Prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) says to put long documents first and the question last. OpenAI's [GPT-4.1 Prompting Guide](https://cookbook.openai.com/examples/gpt4-1_prompting_guide) says that if you write your instructions only once, put them above the context.

Neither guide shows its test data. So I took one real multi-document job with a lawyer-written answer key, and moved only the question.

## Two guides, two answers

Anthropic's advice, from the section "Long context prompting", which it scopes to "20k+ tokens":

1. "Place your long documents and inputs near the top of your prompt, above your query, instructions, and examples."
2. "Queries at the end can improve response quality by up to 30 percent in tests, especially with complex, multidocument inputs."

OpenAI's advice for GPT-4.1: "ideally place your instructions at both the beginning and end of the provided context… If you'd prefer to only have your instructions once, then above the provided context works better than below."

Neither shows numbers you can check. Anthropic gives "up to 30 percent" with no data behind it. OpenAI gives no number at all.

If Anthropic is right, every long prompt should end with the question. If OpenAI is right, the question goes on top. If neither matters at a normal size, I can stop worrying about it and lay out prompts however is easiest to maintain.

## Same five NDAs, the question moved

### The question

**When the question appears once, in a pack of several NDAs, do answers get better with the question before the documents or after them?**

### The data

The NDAs and answers come from [ContractNLI](https://stanfordnlp.github.io/contract-nli/) (Koreeda and Manning, 2021). Lawyers marked 17 statements for each NDA as **entailment** (the NDA says it), **contradiction** (it says the opposite) or **not mentioned**, with the sentences that prove it. I didn't write any of the key.

I reused the packs from my [topic 13](../13-context-rot-contract-nli/): each question is about one NDA, packed with 4 other NDAs. The **main set** comes from 30 NDAs I was allowed to adjust things on. The **held-out set** comes from 30 other NDAs I never tuned on. Each set has 4 asked NDAs × 17 statements = **68 questions**. Nothing here was tuned at all: the prompt text is topic 13's, unchanged.

### The levels

- **Level 0:** no model. Always answer the most common label. This is the floor.
- **Level A · question after:** the rules and answer format go in the API's `instructions`. The user message holds the 5 NDAs, then the question.
- **Level B · question before:** the same, but the user message holds the question, then the 5 NDAs.
- **Topic 13 reference:** topic 13's level 2, copied from its run files, not re-run. Same pack and question, but the pack sits in `instructions` and the question is the whole user message. It's a third layout, not part of the A/B test.

A and B send exactly the same text. Only the order inside the user message changes.

![Where the question sits in each level](design/process-diagram.png)

## What I counted

- **Label right:** the model's label matches the lawyers' label. This is the main score.
- **Repeat range:** the lowest and highest label-right score over the 3 repeats. It's my noise floor: a gap inside it doesn't mean much.
- **Evidence found:** at least one cited sentence is one the lawyers marked as proof, in the asked NDA.
- **Wrong-contract citations:** the answer cites a sentence from another NDA in the pack. This is where "multidocument" confusion would show.
- **Kept apart:** unreadable answers and API failures are counted on their own, never as wrong. I also kept cost and seconds (first repeat) and the cached share of the input.

Each level ran 3 times on each set, with `gpt-6-luna`, the cheap OpenAI model I use across this series.

**What the articles suggest:** Anthropic: after is better, "up to 30 percent". OpenAI: before is better, no number.

**What I expect:** I asked Claude to write the guesses before any run. Held-out label right: question after about **78%**, question before about **77%**. The bet: the gap stays inside the noise, under 2 points, because these packs are short for the effect Anthropic describes.

## A tie, on both sets

**Headline:** on the held-out set, question before scored **80.9%** and question after **80.7%**. That's **+0.2 points**, well inside the repeat ranges.

### 1 · Moving the question didn't change the score

![Label right by question placement](charts/label-right.svg)

On the main set, before beat after by **+1.0 points** (**77.5%** vs **76.5%**). On the held-out set, by **+0.2 points**. The repeat ranges overlap almost completely: **79.1%–82.1%** for after and **79.4%–82.4%** for before on held-out. One question is about 1.5 points on a set of 68, so both gaps are less than one question.

The floor was 44.1% (main) and 41.2% (held-out), so the model was doing real work in both layouts. Topic 13's layout landed in the same place: **77.5%** and **80.4%**.

### 2 · No mixed-up NDAs in either layout

Wrong-contract citations were **0.0%** in every layout, on both sets. The question names the NDA by its code, and the model kept its citations inside that NDA wherever the question sat.

Evidence found leaned a little toward question before: **80.3%** vs **74.6%** on main, **78.4%** vs **76.2%** on held-out. It's the same direction on both sets, but it's a handful of questions. I wouldn't build on it.

### 3 · Question last was the only layout that lost the question

The unreadable answers all came with the question after the pack: **0.7** per repeat on each set, so four answers in all. Each time, the model replied asking for the question ("Please provide the statement you'd like me to judge."), even though it was right there at the end. Question first had none. It's rare, but it's a real failure mode, and it only showed up in Anthropic's recommended order. Two more answers in that layout were lost to connection errors on the main set; those count as API failures, not as wrong.

### 4 · The layout that mattered was the cache, not the question

This surprised me. Per question, in the first repeat, question after cost **$0.00112** on main and question before **$0.00113**. On held-out it was **$0.00169** vs **$0.00177**. So with the pack in the user message, putting the question last did not let the model reuse the pack from the cache between questions. Topic 13's layout, with the pack in `instructions`, cost **$0.00030** and **$0.00034**: about 4 to 5 times less, and its cached share was **98.0%**.

The A and B cached shares (**66.7%–75.5%**) come from repeats 2 and 3, which sent the exact same prompts again. They don't come from sharing the pack between questions.

Time per question didn't follow the layout. Question after was faster on main (**4.55** vs **6.16** seconds) and slower on held-out (**7.90** vs **4.02**).

### What I expected vs. what happened

- Claude's guess: after about 78%, before about 77% → **80.7% and 80.9%** on held-out; both a bit higher, in the other order.
- Claude's bet: the gap stays under 2 points → **right**: +0.2 points held-out, +1.0 main.
- Anthropic: question last is better, up to 30 percent → **not here**; at this size it was a tie.
- OpenAI: question first is better → **not here either**, beyond a lean in evidence found.
- The design expected question-after to read the pack from the cache, like topic 13 did → **it didn't**; A cost the same as B.

## What I'd take from this

- **At around 13,000 to 17,000 tokens, place the question wherever it's easiest.** Before or after made no difference to the answers here. That fits Anthropic's own scope: their advice is for 20,000 tokens and up.
- **Name the document in the question.** In both layouts, the model never cited the wrong NDA. The id in the question did the steering, not the position.
- **If you reuse documents across questions, keep them in the fixed part of the prompt.** On OpenAI, putting the pack in `instructions` cut the cost per question by about 4 to 5 times, compared with sending it in the user message, question first or last.
- **Read the odd answers.** The only failures that set the layouts apart were four replies asking for a question that was already there. A score alone would have hidden them.

## What this doesn't show

- **Spot check not done by the author; ContractNLI's published key accepted.** Stop 3 (the spot-check sheet) was never held for this topic. The paid runs went ahead on topic 13's decision, where I also didn't mark the sheet and accepted the lawyers' key as published.
- **Most packs are below Anthropic's 20k-token scope.** I kept topic 13's 5-NDA packs on purpose (decided at stop 2). The same packs average about 13,055 input tokens per question on main and 16,572 on held-out (topic 13's level 2). Seven of the eight packs are under 20,000 tokens. So this does not test the size Anthropic's advice is written for.
- **One model, and not the guides' models.** Anthropic writes about Claude, OpenAI about GPT-4.1. I tested `gpt-6-luna` only.
- **"Both ends" was not run.** OpenAI's first choice is instructions at both the start and the end. That was the full version of this topic, about $1.60 more, and it was not run. The rules and answer format also stayed on top in every level; only the question moved.
- **The question names the NDA.** That makes the job easier than one where the model has to find the right document first.
- **The topic 13 reference is a different layout.** It moves the pack into `instructions` as well, so it is not a third point on the before/after line. It's there for scale and cost.
- **68 questions per set.** One question is about 1.5 points. Every gap between A and B here is smaller than that.
- **The runner moved after the runs.** The runs were made with this topic's layout code hooked into topic 13's runner. Afterwards I moved it into this topic's own `qplace/run.py`, so topic 13's code stays as it ran topic 13. With a fake model, the moved runner sends the same calls and writes the same run files as the original.
- **No fresh review before spending.** Most of the code is topic 13's, which was reviewed. The small amount of new code (the two layouts, the runner hooks and the report) was not reviewed before the paid runs.
- **Money.** **$0.58** over all 8 run files, smoke runs included; largest single run **$0.16**. That's under the $5 topic ceiling and the $1 per run limit. The topic 13 reference row cost nothing extra here.
- **Topic 13's small known gaps carry over:** thinking effort at the API default and a 4,000-token answer cap; wrong-contract share counted over all readable answers, "not mentioned" included; the first of two `<answer>` blocks is read; a crash mid-repeat loses that repeat's cost; level 0's most common label is taken over all 30 main-set NDAs.

**Data credit.** NDAs, statements, labels and evidence come from **ContractNLI** (Yuta Koreeda and Christopher D. Manning, 2021), CC BY 4.0. See [`data/NOTICE.md`](data/NOTICE.md).

## How it's built

### The data

- **Source:** topic 02's 60 ContractNLI NDAs and its key, through topic 13's packs. Nothing new downloaded or copied.
- **The sets:** topic 13's `data/choices.json` (seed 2026): 4 asked NDAs per set, each with its 4 other NDAs and its place in the pack. Topic 14 reads it as is.
- **No leaks:** the model sees the pack and the statement. Labels and evidence stay in topic 02's key, which only the scoring code reads. NDAs carry opaque codes (`C01`…).

### The evals

**15 offline tests** here, with a fake model and no API calls, on top of topic 13's tests for the shared packs, reader and scoring:

- **Layouts:** A and B send the same instructions and the same pieces, in two orders; only the question moves. The pack is topic 13's 5-NDA pack, byte for byte.
- **Runner:** model, cache key and call label per layout; level 0 is free; bad arguments stop before any call; the budget never passes the $5 topic ceiling.
- **Topic 13 untouched:** topic 13's runner has no topic 14 hooks.
- **Report:** the spend line counts every run file, and the reference row reads topic 13's run folder by default.

### Lessons from building it

- **I expected the cache to come for free.** The design assumed question-after would read the pack from the cache, like topic 13 did at 98%. On these runs it didn't: A cost the same as B in the first repeat. The difference from topic 13 is that the pack moved from `instructions` into the user message. I don't know exactly why that lost the cache. If cost matters, measure the cache in the smoke run for every layout, not just the first one.
- **Don't change another topic's code to reuse it.** The first version added layout hooks to topic 13's runner. Topic 13's results didn't change, but its code no longer matched what ran it. The hooks now live in this topic's own runner, and a test checks that topic 13's runner has none.
- **Smoke runs leave traces in the cache.** The first full run on the main set found one pack already cached from its smoke run. It only touched cost and the cached share, not the answers, and it hit A and B the same way.

<details>
<summary><b>The folder and how to run it</b></summary>

```
14-question-position-contract-nli/
├── README.md        ← this page
├── results.md       ← full tables and spend, built from the run files
├── charts/          ← SVG chart, built from the run files
├── design/          ← design.md, process-diagram.html / .png
├── qplace/          ← the two layouts, the runner, the report
├── data/            ← NOTICE.md (NDAs and packs come from topics 02 and 13)
├── evals/           ← offline tests
├── spot-check.md    ← points to topic 13's sheet (not marked)
└── runs/            ← raw run files (git-ignored)
```

From the repo root (Git Bash on Windows; on Mac or Linux, separate the paths with `:`), with `OPENAI_API_KEY` in `.env`:

```bash
export PYTHONPATH=".;topics/02-prompt-vs-workflow-contract-nli;topics/13-context-rot-contract-nli;topics/14-question-position-contract-nli"
python -m qplace.run --level B --set main --dry-run                     # cost estimate only
python -m qplace.run --level B --set main --packs 1 --repeats 1 --yes   # smoke run: 1 pack
python -m qplace.run --level B --set main --yes                         # full run
python -m qplace.report    # results.md and chart; reads topic 13's runs/ for the reference row
python -m pytest topics/14-question-position-contract-nli/evals -q
```

</details>
