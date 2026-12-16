# Three ways to investigate the JSON score gap

The original experiment used both readers on the **same saved responses**. The branches below show distinct questions about one result. They do not represent the timing of hypothesis formation or analyst work. See the [hypothesis history](HYPOTHESES.md) and [follow-up evidence and reproduction](FOLLOW_UP_ANALYSIS.md).

| Reader · held-out GSM8K | Free text | Instructed JSON | Enforced JSON |
|---|---:|---:|---:|
| Strict | 52% | 39% | 36% |
| Lenient | 93% | 93% | 93% |

```mermaid
%%{init: {"flowchart":{"wrappingWidth":280,"nodeSpacing":18,"rankSpacing":24,"padding":10}}}%%
flowchart TD
  accTitle: Three branches of the Topic 16 investigation
  Q["Does requiring JSON make a model<br/>worse at solving problems?"]
  E["Same saved responses, two original readers<br/>Strict: 52% · 39% · 36%<br/>Lenient: 93% · 93% · 93%"]

  M["The model<br/>Did problem-solving change?"]
  S["The scorer<br/>Did the readers understand the answers?"]
  B["The benchmark<br/>Can we trust the key and agreement?"]
  M1["H1 · Unresolved<br/>JSON makes the model solve fewer problems.<br/>The gap nearly vanishes with a common reader.<br/>Neither reader independently assesses reasoning."]
  M2["H4 · Partially supported<br/>Similar averages hide different outcomes.<br/>In 100 questions, 89 pass all nine, six fail all nine,<br/>and five vary. Some flips come from scoring."]
  S1["H2 · Supported<br/>Strict scoring rejects correct answers.<br/>All nine answers giving 109 years were rejected."]
  S2["H3a · Rejected · retrospective<br/>The lenient reader always finds the intended answer.<br/>It credits 480 in costs when earnings are withheld.<br/>This supports H3: lenient extraction can fail."]
  B1["H5 · Supported by examples<br/>Reference keys can make answers look wrong.<br/>Four Last Letter keys give four letters for five inputs."]
  B2["H3b · Rejected · retrospective<br/>Reader agreement guarantees correctness.<br/>Both reject 1 hour and 35 minutes against 95 minutes.<br/>The key was correct."]
  X["Shared scorer and benchmark check<br/>Both readers missed the duration conversion. The key was correct."]
  Y["Model check<br/>The paired overlap describes this panel."]
  C["The apparent JSON penalty depends heavily on measurement.<br/>An effect on actual problem-solving remains open."]
  U["Future work: independently assess problem-solving,<br/>estimate scorer errors, and test a numeric contract with a consumer."]

  Q --> E
  E --> M & S & B
  M --> M1 --> M2
  S --> S1 --> S2
  B --> B1 --> B2
  S2 & B2 --> X
  M2 --> Y
  X & Y --> C
  C --> U

  classDef neutral fill:#f1f3f5,color:#182331,stroke:#89929e
  classDef supported fill:#e6f7f3,color:#182331,stroke:#168779
  classDef rejected fill:#fcecec,color:#182331,stroke:#c44545
  classDef partial fill:#fff5d5,color:#182331,stroke:#d39e00
  classDef unresolved fill:#eaf3ff,color:#182331,stroke:#397bc4
  class Q,E,M,S,B,X,Y,C neutral
  class S1,B1 supported
  class S2,B2 rejected
  class M2 partial
  class M1,U unresolved
```

Gray marks a research step, green means supported by evidence here, red means rejected by a counterexample, amber means partially supported, and blue marks unresolved or future work. The shared check joins the scorer and benchmark branches. The duration example shows a failure of both readers even though its reference key is valid. See the [case-level evidence](FOLLOW_UP_ANALYSIS.md#focused-checks).
