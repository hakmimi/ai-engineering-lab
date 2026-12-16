# ai-engineering-lab

Code for my blog posts at https://hakmimi.github.io/Blog/.

One folder per topic. Each one is based on an Anthropic article, rebuilt on a different use case.

```
topics/
  01-<topic>/
    README.md          what it is, takeaways, caveats, tradeoffs
    quick_setup/       the simple version
    better_version/    fixes for the caveats
    data/              sample inputs
    evals/             checks that show it works
    results.md         real numbers from my runs
shared/                code reused across topics (LLM client, cost/latency tracking)
```


## Investigation maps and stopping

For a study with competing explanations, use a lightweight investigation map when it helps a reader follow the evidence. Show the original question, expectations, observations, explanations, tests, and how the conclusion changed. Preserve chronology and distinguish exploratory findings from planned tests. Use neutral gray for research steps and label judgments in words as well as color. Green means supported by positive evidence, red means contradicted by evidence, amber means partially supported, and blue means unresolved or future work.

Identify which questions are essential to the main conclusion, which are useful but optional, and which belong to future research. Stop when the consequential alternatives have been examined, the key evidence is inspectable, and the claim reflects the remaining limitations. Narrow the claim if stronger evidence would cost more than the question warrants. Short observations can stand without a map.
