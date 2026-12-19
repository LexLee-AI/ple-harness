## Direct-answers contract (harness)

The harness extracted your task instruction into a numbered requirements ledger (A1 … An, listed in your state line). Before you finish you MUST answer every ledger item explicitly.

Write one file `direct_answers.md` next to your main deliverable (same folder), and copy the same block into the top of your main memo, right after its title. Format, one line per ledger item, no omissions:

```
# Direct answers
A1: <one complete declarative sentence that answers the item> | Basis: <document name + section/clause/page/cell> | Confidence: high|med|low
A2: ...
```

Rules for every line:
- **Stand alone.** A reviewer who reads only that line must see the answer. Never write "see section 3.2" or "as discussed above" as the answer: state the value / the document that governs / the decision, then cite the section.
- **Prefer the exact token.** Put the number, zone id, clause number, document name or decision word in the sentence exactly as the record writes it (rounded per the instruction).
- **Conflict item** (kind conflict): name both conflicting values / documents, say which governs and why (revision date, as-built, superseded rule), and the effect on the answer.
- **Disposition item** (kind disposition): start with the decision word — approve / reject / conditional / cannot be determined — then the clause it rests on, then what would change the conclusion.
- **Scope / caveat item** (kind scope, caveat): say exactly what is not established and why.
- **If the record does not determine the item**, say so in the answer sentence: "The record does not establish X because …". A wrong or vague line costs more than an honest "not determinable".
- `Basis` must name a record you actually opened (file name plus section, clause, sheet/cell or page). Never cite a document you did not read.
- `Confidence` is high / med / low. Use low when the basis is an inference.
- The block is a floor, not a replacement: your memo body must still contain the reasoning and the same answers in context. Do not shorten the memo to fit the block.
- If the ledger grows (A{n+1} …), answer the new items the same way and add them to both copies.