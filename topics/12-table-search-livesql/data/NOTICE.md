# Data notice

Topic 12 stores no data of its own except `next3_summary.json` (table ids only, made by `python -m tablesearch.control`).
It reads topic 06's data folder, unchanged:

- **LiveSQLBench-Large-v1** (BIRD team @ HKU + Google Cloud), https://huggingface.co/datasets/birdsql/livesqlbench-large-v1,
  **CC BY 4.0**, pinned at `a418e108d5cbb4cf9b783a928eff5e924ad2460d`: questions, schemas, column descriptions.
- **SQL-Schema-Retrieval**, `livesqlbench_large_table` (Zeng et al., Snowflake), https://huggingface.co/datasets/Snowflake/SQL-Schema-Retrieval,
  pinned at `e60c65cf9aeab052f0747902d31db1807099fa23`: which tables each question needs. As in topic 06, `key.json` is
  **not committed**, to respect the BIRD team's choice to keep gold SQL out of training data.
- Embeddings (`text-embedding-3-small`) come from topic 06's git-ignored cache.
