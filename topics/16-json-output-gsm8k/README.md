# Topic 16 · 109 years old

Does requiring a language model to answer in JSON make it worse at solving problems? [Tam et al.](https://arxiv.org/html/2408.02442) reported lower reasoning-task scores under some format restrictions, using model-based answer extraction in their main evaluation and examining other extraction methods. [Will Kurt at .txt](https://blog.dottxt.ai/say-what-you-mean.html) challenged the prompting and evaluation setup and reported similar or better structured-output results in his runs. We tested the question on a different model and setup. Our parser findings apply to our own experiment.

## Original experiment

We ran `gpt-6-luna` on 310 questions across GSM8K (60 main, 100 held-out) and Last Letter (50 main, 100 held-out). The three conditions were free text with an answer line, instructed JSON, and API-enforced JSON. The last two shared the exact prompt, making that pair the cleaner comparison of enforcement. The schema requires strings for both `reasoning` and `answer`. Three repeats per item and arm gave 2,790 responses in 12 full run files. The call budget was 2,000 output tokens. Claude generated the original predictions at the author's request. See the [original design](design/design.md) and [generated results](results.md).

Both readers were used in the original experiment. On held-out GSM8K, the strict reader scored 155, 117, and 109 out of 300 per condition. The common lenient reader scored 278, 278, and 280 on those same responses. The strict free-text lead over the enforced schema was about 15.3 percentage points. The lenient scores all round to 93%.

## What the follow-up established

The offline investigation checked individual saved responses, paired the outcomes by question, and reviewed selected keys. It found that the strict reader rejects correct answers with units, the forgiving reader can give credit for the wrong quantity, and both readers can reject equivalent durations or follow an erroneous key. Under the common reader, 89 of 100 held-out math questions passed all nine attempts. Six failed all nine and five varied. JSON validity, mathematical correctness, semantic correctness, and downstream usability are different measurements.

**Conclusion.** The apparent penalty depended heavily on how we read the answers. The experiment leaves the effect of schema enforcement on independently assessed problem-solving unresolved. Similar score averages and token counts cannot establish equivalence. The focused review supports specific mechanisms and examples. Their prevalence would require broader adjudication.

- [Investigation map](INVESTIGATION_MAP.md)
- [Hypotheses and decisions](HYPOTHESES.md)
- [Follow-up analysis, examples, and reproduction](FOLLOW_UP_ANALYSIS.md)

The main measurement conclusion is supported by the paired scoring and inspected counterexamples. This closes the topic at that scope. Estimating scorer error rates, testing a specific downstream consumer, and independently assessing a schema effect are future investigations.
