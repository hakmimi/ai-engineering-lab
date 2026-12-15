# Should you still tell a reasoning model to think step by step?

OpenAI's reasoning guide says a model that already reasons can usually do without a step-by-step instruction. For text-to-SQL, the question is whether adding that line changes the rows the model returns. I also tested a prompt with three worked examples to see what a larger edit would buy. [OpenAI's reasoning best practices](https://developers.openai.com/api/docs/guides/reasoning-best-practices)

On held-out questions, the plain prompt and the three-example prompt both scored **59.9%**. “Think step by step” scored **58.2%**, a gap of one question per repeat on average. The plain prompt already used reasoning tokens, and the extra instruction slightly increased them without improving accuracy in this run.

![BIRD Mini-Dev execution accuracy by prompt](charts/right.svg)

## What changed

Every prompt included the database schema, the question, and the benchmark hint. Every answer had to give a single SQL query. I used `gpt-6-luna` at its default reasoning setting. The plain prompt used 1,758 reasoning tokens across five smoke-test questions.

| Prompt | Change |
| --- | --- |
| Plain | Ask for the final query |
| Step by step | Add “Think step by step” before the same final-query instruction |
| Three examples | Add three worked question, hint, and SQL examples to the plain prompt |

I used 60 existing main questions and 60 previously unused questions from five held-out databases. Each prompt got three repeats per set. The examples came from three main databases and never appeared in either evaluation set. I used BIRD's published SQL as the reference and skipped the manual spot check. A model query was right if it returned the same set of rows as the published query. SQL execution failures counted against accuracy, and unreadable answers and API failures were tallied separately. [BIRD Mini-Dev](https://github.com/bird-bench/mini_dev)

One held-out reference query exceeded the 10-second execution limit and also timed out in a separate 90-second check. Every prompt still got that question. Its calls and costs are included, and accuracy uses the remaining 59 held-out questions, subject to any unreadable answers or API failures.

## What happened

| Prompt | Main accuracy | Held-out accuracy | Held-out repeat range | Held-out reasoning tokens per call |
| --- | ---: | ---: | ---: | ---: |
| Plain | 55.0% | 59.9% | 59.3%–61.0% | 180.5 |
| Step by step | 55.6% | 58.2% | 57.6%–59.3% | 188.9 |
| Three examples | 55.6% | 59.9% | 55.9%–62.7% | 169.0 |

There were no unreadable answers or API failures in the full runs. On the held-out set, the plain prompt produced two SQL execution errors, the step-by-step prompt produced zero, and the example prompt produced one. The example prompt used fewer reasoning tokens on average and had the widest accuracy range across repeats.

For context, an earlier run on the main set scored 54% with a prompt that used `<thoughts>` tags. That run had a different prompt and sits outside this comparison. These runs cost $0.21 including smoke tests.

## What I would carry forward

I would start with the plain prompt for this setup. A single run with the worked examples could look better or worse than the plain prompt. Across three repeats the two got exactly the same number of held-out answers right. If I were choosing examples to improve results, I would check them on a separate set and look at which queries changed, as well as the overall score.

This is one model at its default setting, one wording, and three fixed examples. The examples came from different databases than the held-out questions. The experiment measures practical execution accuracy on these databases. Two queries can still return the same set of rows on the benchmark database and behave differently on other data.

[Full results, including repeat ranges and token counts](results.md)
