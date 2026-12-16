# How the investigation changed

See the [hypothesis history](HYPOTHESES.md) and [exact evidence and reproduction](FOLLOW_UP_ANALYSIS.md).

```mermaid
flowchart TD
  Q["Does requiring JSON make a model worse at solving problems?"]
  S["Original experiment: three formats scored 52%, 39%, 36% on held-out GSM8K under strict scoring."]
  C["Two explanations: the format changes problem-solving (H1), or the reader rejects correct expressions (H2)."]
  L["Original diagnostic: apply the common lenient reader to the same responses. All three scores round to 93%."]
  H1["H1 · Unresolved. The gap depends on the reader. Neither reader measures reasoning independently."]
  H2["H2 · Supported. Inspection found all nine correct age answers rejected by strict scoring and recovered by lenient scoring."]
  R["Retrospective test: check recovered values, paired outcomes, and shared failures."]
  H3["H3 · Supported. The lenient reader credits studio costs as earnings and misses a correct equivalent duration."]
  H3a["H3a · Rejected. The studio response explicitly withholds earnings, so the reader does not always identify the intended answer."]
  H4["H4 · Partially supported. In 100 paired math questions, 89 pass all nine, six fail all nine, and five vary. Some flips originate in scoring."]
  H5["H5 · Supported. Four inspected Last Letter keys disagree with the literal instructions. Both readers follow the keys."]
  F["Revised conclusion: the penalty depends heavily on the reader. Reader agreement can also hide mistakes."]
  U["Future work · H1 independently assess problem-solving · H3 estimate scorer error rates · H6 test a numeric contract with a real consumer"]
  Q --> S --> C --> L
  L --> H1 & H2
  H1 & H2 --> R
  R --> H3 & H4 & H5
  H3 --> H3a
  H3a & H4 & H5 --> F --> U
  classDef gray fill:#f1f3f5,color:#182331,stroke:#89929e
  classDef green fill:#e6f7f3,color:#182331,stroke:#168779
  classDef red fill:#fcecec,color:#182331,stroke:#C44545
  classDef amber fill:#fff5d5,color:#182331,stroke:#D39E00
  classDef blue fill:#eaf3ff,color:#182331,stroke:#397BC4
  class Q,S,C,L,R,F gray
  class H2,H3,H5 green
  class H3a red
  class H4 amber
  class H1,U blue
```

Gray records research steps. Green means supported by evidence here, red means rejected by a counterexample, amber means partially supported, and blue marks unresolved or future work.
