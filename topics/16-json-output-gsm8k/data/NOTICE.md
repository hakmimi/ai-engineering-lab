# Data notice (topic 16)

## GSM8K

Karl Cobbe, Vineet Kosaraju, Mohammad Bavarian, et al. "Training Verifiers to Solve Math Word Problems."
arXiv 2110.14168, 2021. https://github.com/openai/grade-school-math

- Licence: MIT ("Copyright (c) 2021 OpenAI", repo `LICENSE`).
- File: `grade_school_math/data/test.jsonl` at commit `3101c7d5072418e28b9008a6636bde82a006892c`,
  https://raw.githubusercontent.com/openai/grade-school-math/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/test.jsonl
- Downloaded 2026-12-15 to `data/raw/test.jsonl` (git-ignored): 749,738 bytes, 1,319 rows,
  SHA-256 `3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14`.
- What changed: nothing in the text. 160 rows were drawn (`sets.json`); their questions are copied to
  `gsm8k_questions.json` and the number after `####` in each solution to `key.json`.

## Last Letter Concatenation

Hugging Face dataset `ChilleD/LastLetterConcat`, revision `c0f589d202da25681aaec76272ee5b67ae88bd08` (2023-05-11),
the version used by Tam et al. (2024) and the .txt "Say What You Mean" notebooks. The task comes from Wei et al.,
"Chain-of-Thought Prompting Elicits Reasoning in Large Language Models" (2022).

- Licence: **none stated** (no dataset card). Decided at stop 2: used, but **none of its text is in git**. Only row
  numbers (`sets.json`) and checksums are committed; questions and answers are read from `data/raw/` at run time.
- Files, downloaded 2026-12-15 (git-ignored):
  - `data/raw/lastletter-test.json` from
    https://huggingface.co/datasets/ChilleD/LastLetterConcat/resolve/c0f589d202da25681aaec76272ee5b67ae88bd08/test.json:
    22,945 bytes, 150 rows, SHA-256 `60495b96896bc6fc0b7f758cc209af2ea976334562670e40c6c31f81d35b06ec`.
  - `data/raw/lastletter-train.json` from
    https://huggingface.co/datasets/ChilleD/LastLetterConcat/resolve/c0f589d202da25681aaec76272ee5b67ae88bd08/train.json:
    53,433 bytes, 350 rows, SHA-256 `50726a0d6fd1382e7c2bef27a8414351a5e47bdc561798450750f482961e4bf8`.
- Key check (`build_log.json`): 485 of 500 published answers equal the last letters of the quoted words split at
  spaces. The other 15 hold a two-word name: the key takes one letter per name.
  The key is not changed; 4 of these rows are in our sets (2 main, 2 held-out).

To rebuild: download the three files to `data/raw/` under these names, then `python -m jsonfmt.build_data`.
