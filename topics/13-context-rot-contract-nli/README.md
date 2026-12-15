# Does a longer context make a model worse at reading an NDA?

One NDA can be long enough to lose your place. I wanted to know what happens when the document the model needs is sitting among 29 others. Chroma's Context Rot study found that adding context could hurt accuracy, even on simple tasks, and that shuffled text could be easier for models than coherent text. I tried the idea on a job where every right answer could be checked against a lawyer's label. [Context Rot](https://research.trychroma.com/context-rot)

## Same contract, more documents around it

I used ContractNLI. Each question named one NDA and gave the model a statement to classify as entailed, contradicted, or unmentioned. I kept the question, target contract, and key fixed while changing the pack around them. Each set contained 68 questions, drawn from four target contracts. I ran the model with the target alone and among packs of five, fifteen, and thirty contracts.

For the shuffle test, I shuffled the sentences of the other contracts. The target stayed whole and in the same place. I scored the label, checked whether the citation pointed at a gold span, and counted citations to a different contract.

## More contracts increased the token count. Held-out accuracy stayed flat.

![Label accuracy by number of contracts, with in-order and shuffled context](charts/label-right-by-size.svg)

On the main set, the coherent packs scored 75% with the NDA alone, 77% with five, 75% with fifteen, and 74% with thirty. On held-out questions, all four coherent conditions rounded to 80%. The 30-contract pack used about 80,000 input tokens per held-out question. The answer labels held steady in this setup, and the report recorded no citations to the wrong contract.

Shuffling produced small changes. In the held-out fifteen-contract condition, it moved accuracy from 80% to 81% after rounding. The shuffled thirty-contract condition also landed near the coherent result. I could see a higher score for shuffled text in one main-set condition, but I did not see a consistent gain across the two sets and sizes.

## What helped the model keep its place

Every question named the target contract explicitly. Each document and evidence span had an ID, and the response had a place for citations. I would keep those features in a system that asks about one document in a pack. To test a harder search problem, I would make the model locate the relevant contract before asking it to judge the claim.

## Limitations

This was one model, one legal task, and four target contracts per set. The target never moved in the order-versus-shuffle comparison. The model had explicit document identifiers. The author did not mark the spot-check sheet and accepted the published ContractNLI key. One coherent held-out condition had a few rate-limit errors, which the report counts separately. The completed one-worker retries supplied the 30-document results.

## Lessons from building it

A large pack can hit a token-per-minute limit even with modest dollar cost. I kept incomplete runs in the spend records and used only complete runs for the headline comparisons. I also kept the target at the same relative depth as the context grew, so changes in document length would not automatically move the target to a different part of the prompt.

See [the report](results.md) for accuracy, evidence, costs, and failures, and [the design](design/design.md) for the pack construction.
