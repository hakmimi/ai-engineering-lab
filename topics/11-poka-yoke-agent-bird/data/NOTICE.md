# Data notice

All data comes from **BIRD Mini-Dev** (the BIRD-SQL team, https://github.com/bird-bench/mini_dev), licensed
**CC BY-SA 4.0**: questions, hints, gold SQL and databases, unchanged.

- **Main set:** topic 05's `main.json` (60 questions on 6 databases), reused as it is, as in topics 07 and 09.
- **New held-out set** (`new.json`): 60 questions drawn by `python -m pokayoke.data` from the BIRD Mini-Dev questions
  that no earlier topic used, on the 5 held-out databases (card_games, financial, student_club, superhero, toxicology).
  Seed 2026, 18 simple / 30 moderate / 12 challenging, the same mix as before. `build_log.json` records the pool.
  BIRD Mini-Dev lists question ids 137 and 138 twice (identical rows); each id is kept once before drawing.
- The SQLite databases are read from topic 05's git-ignored `data/raw/`.

The gold SQL is used only by the scoring code; no prompt contains it.
