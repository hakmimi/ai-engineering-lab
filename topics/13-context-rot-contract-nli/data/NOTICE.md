# Data notice

Topic 13 downloads nothing. It reads topic 02's `data/` (unchanged): the 60 NDAs drawn from **ContractNLI**
(Koreeda & Manning, 2021, https://stanfordnlp.github.io/contract-nli/, **CC BY 4.0**), the 17 statements, and the
lawyers' labels and evidence spans, which only the scoring code reads.

`choices.json` (made by `python -m contextrot.packs`, seed 2026) holds ids only: the 4 target NDAs per set, each
target's random order of the other 29 NDAs (a pack of k NDAs takes the first k−1), and the target's place per pack size.
