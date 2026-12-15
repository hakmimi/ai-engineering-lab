# Can a SQL agent check its answer before it sends it?

In the earlier BIRD experiment, I gave an agent a SQL tool and watched how rarely it ran its final query before answering. This time I put the check at the point where the agent submits an answer. I also tried giving it the actual table names up front.

Anthropic describes this sort of tool design as poka-yoke, or making common mistakes harder to make. Its article gives a file-editing example. I wanted to see if the same idea would carry over to SQL. [Building effective agents](https://www.anthropic.com/research/building-effective-agents)

## Two ways to catch a bad query

I compared one prompt, the original free agent, and three versions of that agent. One got the real table names, one had to pass a query execution check before submitting, and one got both. The check returned an error to the agent when the query failed, giving it a chance to try again. A query that ran could still answer the wrong question.

I used 60 BIRD Mini-Dev questions on the main databases and 60 newly drawn questions on separate databases. Each level ran three times. A query was right if it returned the same rows as the benchmark query.

## The check helped most on new databases

![Accuracy by setup on the main and new held-out sets](charts/right-by-level.svg)

On the main set, the free agent got 46% right. Real names brought it to 52%, and the execution check to 51%. The largest repeat-to-repeat spread on the main set was nine points, so I would hesitate to read much into the ranking there.

On new databases, the free agent got 55% right. Real names brought it to 62%, and the execution check to 67%. The combination also landed at 67% after rounding. The checked agent returned matching results on all three repeats for 62% of the comparable questions, up from 34% for the free agent.

The clearest change was in queries that failed to run. On the held-out set, the report counted SQL errors in 21% of the free agent's answers, 1% with real names, and 0% with either checked setup. Giving the agent the right names addressed much of that problem. Running the query at submission caught the rest in this experiment.

## What I would keep

I would make real identifiers easy to copy and put execution checks where the answer is accepted. I would still score the returned rows separately. The tool can tell me that the database ran the query. The benchmark tells me whether it returned what the question asked for.

## Limitations

This was one model and one SQLite benchmark. The held-out set has 60 questions, and repeats sometimes moved by nine points. API errors were counted separately. The author did not spot-check the answers and used BIRD's published key as-is.

## Lessons from building it

BIRD Mini-Dev lists two question IDs twice. The data builder deduplicates IDs before drawing the held-out set, and the runner rejects repeats of the same ID. The report also distinguishes a query the agent chose to run from a query the submission check ran on its behalf.

See [the experiment report](results.md) for the full breakdown and [the design](design/design.md) for the four agent conditions.
