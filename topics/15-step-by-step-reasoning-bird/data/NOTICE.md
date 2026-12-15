# Data notice

The questions, hints, gold SQL, and difficulty tags in `heldout.json` are a subset of BIRD Mini-Dev, distributed under CC BY-SA 4.0. The subset shares that license. `examples.json` contains only source question IDs. [BIRD Mini-Dev](https://github.com/bird-bench/mini_dev)

The draw uses seed 2026 and the databases from topic 05. The draw leaves out every question from topic 05's two sets and topic 11's new set. The source question text, hints, and SQL are preserved. Rebuild with `python -m stepbystep.run --raw PATH --build` using the same pinned SQLite dataset described in the [topic 05 data notice](../../05-evaluator-optimizer-text-to-sql/data/NOTICE.md).
