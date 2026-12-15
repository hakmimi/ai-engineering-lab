# Should the question go before or after the long document?

Anthropic's long-context guide puts the documents first and the query last. OpenAI's GPT-4.1 guide says to put instructions before the context if you only place them once. I wanted to see whether moving a single question changed what a model got right when several contracts were in the same prompt. [Anthropic's prompting guide](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices) · [GPT-4.1 prompting guide](https://cookbook.openai.com/examples/gpt4-1_prompting_guide)

On the held-out contracts, putting the question first scored **80.9%**, and putting it last scored **80.7%**. The 0.2-point gap was smaller than the variation across repeats. On these packs, either placement worked about as well.

![ContractNLI label accuracy by question position](charts/label-right.svg)

## One move in the prompt

I reused the five-contract packs from the context-rot experiment. Every prompt contained the target NDA and four other NDAs. The question named one contract and asked whether it supported, contradicted, or never mentioned a statement. The model also had to cite its evidence.

Both layouts put the fixed rules and answer format in the API instructions. The user message held the same documents and question in one of two orders.

| Layout | User message |
| --- | --- |
| Question after | Five contracts, then the question |
| Question before | Question, then five contracts |

I used four target contracts per set, asked 17 statements about each, and ran each layout three times on both sets with `gpt-6-luna`. I scored against the published ContractNLI labels and evidence spans. I used the key as published and skipped the manual spot check. [ContractNLI](https://stanfordnlp.github.io/contract-nli/)

## What happened

| Layout | Main accuracy | Held-out accuracy | Held-out repeat range |
| --- | ---: | ---: | ---: |
| Most common label | 44.1% | 41.2% | — |
| Question after | 76.5% | 80.7% | 79.1%–82.1% |
| Question before | 77.5% | 80.9% | 79.4%–82.4% |

On the held-out set, the model found a gold evidence span on 76.2% of eligible questions with the question last and 78.4% with it first. Neither layout cited a span from another contract. Question-last had four unreadable answers and two API failures across both sets. Question-first had none. Accuracy uses the readable answers.

The older five-contract experiment scored 80.4% held out. In that run the documents went in the API instructions and the question was the entire user message. Its cached-input share was 98.0%, versus 68.2% with the question last and 66.7% with it first in this experiment. That reference changes which API field holds the documents, so the cache difference cannot be attributed to question position alone. This experiment cost $0.58 including smoke tests.

## What I would carry forward

I would choose the layout that’s easier to maintain for packs of this size. If a production workload depends on repeated reads of the same documents, I would measure its cached-input share along with accuracy. The two layouts here ended up with similar cache shares even though they put the reusable document text in different places.

This experiment used one model, and most packs were below the 20,000-token threshold in Anthropic's guidance. The model was `gpt-6-luna`, while the guides address Claude and GPT-4.1. A separate test could put the question at both ends or move the fixed rules too. Here, only the position of the question changed.

[Full results and repeat ranges](results.md)
