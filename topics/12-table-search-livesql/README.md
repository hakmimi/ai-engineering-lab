# What happens when table search returns ten more candidates?

A SQL model can only pick the right tables if it gets to see them. In the [previous experiment](https://hakmimi.github.io/Blog/posts/text-to-sql-table-retrieval/), I gave a model 20 candidates and asked it to pick seven. I went back to the same questions and tried a larger shortlist. I also wanted to know whether mixing keyword and embedding search would help, and whether foreign keys had done anything beyond supplying three extra tables.

## Give the model 30 tables and ask it to keep seven

I used the same 173 main and 159 held-out LiveSQLBench questions as before. The table key came from the benchmark. I counted a question as covered only when the final list contained every table it needed.

The paid comparison widened the embedding shortlist from 20 to 30. The model still picked seven. Separately, I measured how often the full shortlist contained every needed table before a model saw it. That gave me a cheap way to compare embedding search, keyword search with BM25, and the hybrid ranking.

## Ten extra candidates helped

![Share of questions for which each method found every needed table](charts/all-found-by-level.svg)

On the main set, the share of questions with every table rose from 52% to 60%. On the held-out set it rose from 55% to 63%, with a search ceiling of 65%. The model used most of the headroom created by the larger list. On held-out questions needing at least three tables, coverage went from 38% to 51%. The held-out first-repeat cost per question went from $0.00149 to $0.00209, and mean time rose from 10.48 to 11.37 seconds.

## Hybrid had a weaker shortlist here

![Share of questions with every needed table in the shortlist before the model picks](charts/ceiling-by-list-size.svg)

At 30 candidates, embedding search had a held-out ceiling of 65%. The hybrid reached 56%, and BM25 reached 23%. I measured those ceilings directly and skipped the paid hybrid reranking runs. The result applies to this ranking method and these table descriptions.

The foreign-key comparison was stronger. Starting from the same saved answers, I added three tables from search or three tables connected by foreign keys. On held-out questions, the search additions reached 64% coverage and the foreign-key additions reached 78%. Both used the same extra slots.

## What I would measure first

Before paying to rerank a bigger list, I would measure how often that list already has every table. For questions that cross several tables, I would also test whether the schema's foreign keys can fill gaps in the first pass.

## Limitations

This measures table coverage on one benchmark. The baseline was saved from the earlier experiment, and the model, embedding setup, and table descriptions were reused. The hybrid was evaluated at shortlist time. We reused the answer key from the earlier spot-check.

## Lessons from building it

A shortlist ceiling and the final pick answer two different questions. Recording both showed how much of the extra headroom survived reranking. Reusing the exact same model output for the two three-table additions also kept the comparison about where the extra tables came from.

See [the experiment report](results.md) for the full results and [the dataset notice](data/NOTICE.md) for credits.
