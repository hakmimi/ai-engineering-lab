# 13 · If I paste 29 extra NDAs into the prompt, does the answer get worse?

My habit with long documents is to paste everything in "just in case". More context can't hurt, right? Chroma's report [Context Rot: How Increasing Input Tokens Impacts LLM Performance](https://www.trychroma.com/research/context-rot) (Kelly Hong, Anton Troynikov, Jeff Huber, July 2025) says it can. They tested 18 models and found that "model performance varies significantly as input length changes, even on simple tasks."

Their tests use essays and papers with a planted sentence to find. I wanted to see it on a real job I've used before: one question about one NDA, with a lawyer's answer to check against. Then I buried that NDA among 4, 14 and 29 other NDAs and asked the same question again.

## What Chroma found, and what it would mean

Chroma's method, in short:

1. Take a simple task, like finding a sentence that answers a question.
2. Make the input longer and longer, with filler text around the part that matters.
3. Add look-alike sentences ("distractors") and see if they pull the model off.
4. Compare a short, focused prompt with the full long one.

What they report: scores fall as the input grows. "Even a single distractor reduces performance." A focused prompt beats the full one. And one surprise: "models perform better on shuffled haystacks than on logically structured ones", across all 18 models.

They are careful about it. They say "this evaluation is not exhaustive of real-world use cases", and for the shuffle result, "we do not have a definitive answer for why that occurs."

If this holds for real work, the advice is simple: send the model only what it needs. Every extra document is a cost you pay in answers, not just in tokens.

## One NDA, four pack sizes

### The question

**When I ask about one NDA, do the answers get worse as more other NDAs sit around it in the prompt?**

### The data

The NDAs and answers come from [ContractNLI](https://stanfordnlp.github.io/contract-nli/) (Koreeda and Manning, 2021). Lawyers read each NDA and marked 17 statements as **entailment** (the NDA says it), **contradiction** (it says the opposite) or **not mentioned**. They also marked the sentences that prove it. I didn't write any of the key.

I reused the 60 NDAs from my [topic 02](../02-prompt-vs-workflow-contract-nli/): 30 for the **main set**, where I was allowed to adjust things, and 30 for the **held-out set**, which I never tuned on. In each set, 4 NDAs are the ones I ask about. 4 NDAs × 17 statements = **68 questions per set**.

The other NDAs make good distractors. They cover the same clauses in other words, so the "wrong" text looks a lot like the right text.

### The levels

- **Level 0:** no model. Always answer the most common label. This is the floor.
- **Level 1:** the asked NDA alone.
- **Level 2:** the asked NDA plus 4 other NDAs.
- **Level 3:** plus 14 others.
- **Level 4:** plus 29 others, every NDA in the set.
- **Levels 2s, 3s, 4s:** the same packs, but the other NDAs' sentences are shuffled together. The asked NDA stays whole, in the same place.

Every question names the NDA by a code, like "Contract C07: Receiving Party may share with employees." The model answers with a label and the sentence numbers it relies on. The asked NDA sits at the same relative depth at every size, so a bigger pack doesn't also move it to a new part of the prompt.

![How a question is built and scored](design/process-diagram.png)

## Three things I counted

- **Label right:** the model's label matches the lawyers' label. This is the main score.
- **Evidence found:** at least one cited sentence is one the lawyers marked as proof, in the asked NDA.
- **Wrong-contract citations:** the answer cites a sentence from a different NDA in the pack. That's distraction you can see.
- **Kept apart:** unreadable answers and API failures are counted on their own, never as wrong answers. I also kept cost, seconds and how much of the input came from the cache.

Each level ran 3 times on each set. The model is `gpt-6-luna`, the cheap OpenAI model I use across this series.

**What the article suggests:** scores fall as the pack grows. One distractor already hurts. Focused beats full. Shuffled beats in order.

**What I expect:** I didn't give a guess. Claude's guesses, written before any run, for the held-out set: label right about **78%** alone, **75%** at 5 NDAs, **72%** at 15, **68%** at 30. Wrong-contract citations rise with size. Shuffled and in-order differ by less than the noise.

## The answers held steady

**Headline:** on the held-out set, label right was **80%** at every size, from the NDA alone (about 2,200 input tokens) to 30 NDAs (about 80,000). The model never once cited the wrong NDA.

One question is 1.5 points on a set of 68, so a gap of a point or two is noise. Full tables: [`results.md`](results.md).

### 1 · More NDAs, same score

![Label right by pack size, in order and shuffled](charts/label-right-by-size.svg)

On the main set, label right went **75%** alone, **77%** at 5 NDAs, **75%** at 15 and **74%** at 30. On the held-out set, all four sizes came out at **80%**. The floor (always the most common label) was 44% and 41%. So the model was doing real work, and the extra 29 NDAs didn't drag it down.

Evidence found didn't drop either: **76%** alone and **80%** at 30 NDAs on the held-out set.

### 2 · Not one citation to the wrong NDA

![Wrong-contract citations by pack size](charts/wrong-contract-by-size.svg)

This is the chart I expected to climb. It's flat at **0%** at every size, in order and shuffled, on both sets. The other NDAs have the same clauses, sometimes word for word. The model still kept its citations inside the NDA the question named.

### 3 · Shuffling made no clear difference

On the held-out set, shuffled packs scored **81%**, **81%** and **80%**, against **80%** in order at every size. That's one question or less. On the main set, the 15-NDA pack had one bigger gap: **80%** shuffled against **75%** in order. It didn't show up at the other sizes or on the held-out set, so I don't read it as Chroma's effect.

### 4 · The real cost was money and a little time

On the held-out set, 30 NDAs meant about 36 times the input tokens of one NDA, and cost **$0.00133** a question against **$0.00011**. Even with 98% of the input read from the cache, that's about 12 times the price. Time went from **3.80** to **4.15** seconds a question.

One small sign on the main set: at 30 NDAs, the model gave the same label in all 3 repeats on **72%** of questions, against **85–90%** for the smaller packs. On the held-out set it was **91%**, so I'm not calling it a pattern.

### What I expected vs. what happened

- Claude's guess: label right falls from about 78% to 68% → **no fall**; 80% at every size on held-out.
- Claude's guess: wrong-contract citations rise with size → **0% at every size.**
- Claude's bet: shuffled vs in order within the noise → **right on held-out**; one 5-point gap on the main set at 15 NDAs.
- Chroma: one distractor hurts → **not here.** The NDA alone and 5 NDAs tied on held-out (80%), and went 75% vs 77% on main.

## What I'd do with this

- **Naming the document did most of the work.** Every question said which NDA to read, and every NDA had a code. With that address in hand, the model didn't get lost in 80,000 tokens. If you pack many documents, give each one an id and put the id in the question.
- **Pasting everything "just in case" cost money, not answers.** At 30 NDAs, each question cost about 6 times more on the main set ($0.00090 against $0.00014) and about 12 times more on held-out. They didn't make it worse. So the case for trimming is the bill, at least at this size.
- **Ask for citations with the document id.** It turned "did the model get confused?" into something I could count. Here the count was zero.
- **Don't read Chroma's result as a rule for every task.** Their tasks make the model search. Mine told it where to look. A test where the model must first find the right document is a different, harder question.

## What this doesn't show

- **Spot check not done by the author; ContractNLI's published key accepted.** I didn't mark the 20-question spot-check sheet before the paid runs. I used the lawyers' labels as published, the same key as topics 02 and 03.
- **One model, one task.** Chroma tested 18 models. I tested `gpt-6-luna` on NDA questions only. Their needle tasks, their filler text and Claude models were not tested.
- **The question gives the address.** Each question names the NDA by its code. That makes the job easier than a search. I didn't test questions that leave the model to find the right document.
- **Up to about 80,000 tokens.** Nothing past that was tested.
- **4 NDAs asked about per set.** 68 questions per set, so one question is 1.5 points.
- **The 30-NDA packs hold the same 30 NDAs.** At level 4 every pack in a set has every NDA of that set. They differ only in order and in where the asked NDA sits.
- **Shuffling never moved the asked NDA.** It stays whole, in the same place, in both versions.
- **The pack sits in the API's `instructions` field,** and the question is the user message. Chroma and my topic 03 put the documents in the user message. The layout is the same at every level, so it doesn't favour one level.
- **Thinking effort was left at the API default,** and answers were capped at 4,000 tokens. No answer came back unreadable, so the cap didn't bite.
- **A copy can count as a wrong citation.** Some sentences of an asked NDA appear word for word in other NDAs of the pack. A cite to the copy would count as wrong-contract. It never happened.
- **Wrong-contract citations are a share of all readable answers,** including "not mentioned" answers, which cite nothing.
- **Small reader gaps.** If an answer had two `<answer>` blocks, the first one was read. Level 0's most common label is taken over all 30 main-set NDAs, not just the 68 questions (it's entailment either way).
- **Rate limits and re-runs.** The first full level-4 run on the main set lost 29 of 204 answers to OpenAI's tokens-per-minute limit (4 big packs in parallel). I ran it again one pack at a time. The failed run is kept and its cost counted, but the tables use the newer full run. On held-out, level 3 lost 3 answers to the same limit; they're counted as API failures, not as wrong.
- **Two extra runs.** Level 4s on the main set was run twice in full. The report always takes the newest full run, so it used the second one (75%); the first scored a little higher. An extra level-4s held-out run stopped after 2 of 3 repeats. It's marked partial and left out. Both count in the spend: **$2.20** over all 23 run files, largest single run **$0.21**. That's under the $5 topic ceiling and the $1 per run limit.
- **A stopped run can hide a little cost.** Run files are saved after each repeat. If the stopped held-out run had started its third repeat, what that spent is not in any file. It's at most part of one repeat, a few cents.
- **Cost estimates are rough.** The estimate before a full run scales the smoke run by question count, not pack size, and doesn't filter by set or model. It only gates spending; no result depends on it.

**Data credit.** NDAs, statements, labels and evidence come from **ContractNLI** (Yuta Koreeda and Christopher D. Manning, 2021), CC BY 4.0. See [`data/NOTICE.md`](data/NOTICE.md).

## Under the hood

### The data

- **Source:** topic 02's 60 ContractNLI NDAs (30 from the dev split, 30 from the test split) and its key. Nothing new downloaded.
- **The sets:** `data/choices.json` (seed 2026) holds ids only. Per set: the 4 asked NDAs, each one's random order of the other 29 NDAs (a pack of k NDAs takes the first k−1), and one relative depth per asked NDA, used at every pack size.
- **No leaks:** the model sees the pack and the statement. Labels and evidence stay in topic 02's key, which only the scoring code reads. NDAs carry opaque codes (`C01`…).

### The evals

**36 offline tests**, with a fake model and no API calls:

- **Packs:** sizes and places, seeded and nested choices, opaque codes, the shuffled twin keeps the asked NDA whole and in place, the same relative depth at every size.
- **Prompt and reader:** rules, then pack, then question, and no key in the prompt; cite forms like `C03:4, 6`, ranges and section numbers in brackets; each cite belongs to the contract named before it; cites to sentences that don't exist are dropped and counted.
- **Scoring:** unreadable answers and API failures left out of label right; evidence must be a gold sentence in the asked NDA, not the same number in another one; wrong-contract share; consistency over repeats.
- **Runner:** level 0 is free; a pack's questions go one after another; API errors saved as failures; the budget stop marks a run partial; dry runs spend nothing; one cache key per pack.
- **Report:** "not run" rows, the noise line, charts, and the spend line counting every run file.

### Lessons from building it

- **The cite reader gave other NDAs' sentences to the asked one.** An answer like "C03 span 12" or "C03:4, 6" was first read as citing the asked NDA. That would have hidden exactly the distraction I wanted to measure. The fresh review before any money was spent caught it. Now the reader goes left to right, and each number belongs to the last NDA code before it. A test covers it.
- **My prompt example used a real code.** The answer format showed `C07:12`, and C07 is a real NDA at levels 3 and 4. A model copying the example would have looked distracted. The example is now `C99`, a code no pack has.
- **The asked NDA moved when the pack grew.** At first its place was drawn per size, so a bigger pack also meant a different depth. Two things changed at once. Now each asked NDA gets one relative depth, used at every size.
- **Parallel packs could miss the cache.** Four packs sent at once might not share a cache. One cache key per pack fixed it: 98–100% of the input came from the cache.
- **A cheap run can still hit a rate limit.** Four packs of about 97,000 tokens in parallel went past OpenAI's tokens-per-minute limit, and 29 answers failed. The dollar cost was tiny, so the budget check never saw it coming. The fix was one pack at a time. The failed run stays in the folder, and its cost counts.
- **Two runners on one folder.** A second level-4s run started while the planned one was still going. Nothing broke, because the report takes the newest full run by a fixed rule and the spend sums every file. But it cost money for no new answer. Next time, one runner per topic at a time.

<details>
<summary><b>The folder and how to run it</b></summary>

```
13-context-rot-contract-nli/
├── README.md        ← this page
├── results.md       ← full tables and spend, built from the run files
├── charts/          ← SVG charts, built from the run files
├── design/          ← design.md, plan.md, process-diagram.html / .png
├── contextrot/      ← packs, prompt and reader, scoring, runner, report, spot check
├── data/            ← choices.json (ids only), NOTICE.md
├── evals/           ← offline tests
├── spot-check.md    ← 20 main-set questions with the lawyers' answers (not marked)
└── runs/            ← raw run files (git-ignored)
```

From the repo root (Git Bash on Windows; on Mac or Linux, separate the paths with `:`), with `OPENAI_API_KEY` in `.env`:

```bash
export PYTHONPATH=".;topics/02-prompt-vs-workflow-contract-nli;topics/13-context-rot-contract-nli"
python -m contextrot.run --level 4 --set main --dry-run                  # cost estimate only
python -m contextrot.run --level 4 --set main --packs 1 --repeats 3 --yes # smoke run: 1 pack
python -m contextrot.run --level 4 --set main --workers 1 --yes          # full run, one pack at a time
python -m contextrot.report                                              # results.md and charts
python -m pytest topics/13-context-rot-contract-nli/evals -q
```

</details>
