# Knowledge-aware retrieval routing

Knowledge is a derived synthesis layer. It may guide discovery, framing and cross-paper synthesis, but it is never substituted for original paper evidence.

Discovery starts with **`02vault/_index` → Analytical Notes** for every normal literature question. Knowledge may then help organize the identified papers. Evidence remains traceable from any Knowledge claim through its Analytical Note to targeted Fulltext and optional PDF.

| Query type | Primary layer | Evidence follow-up | Fulltext required? | PDF required? | Allowed scope |
| --- | --- | --- | --- | --- | --- |
| Paper-specific | Analytical Note | Linked Fulltext | Only for methods, variables, precise result or quote | Only for page/formula/table/figure/OCR | One identified paper |
| Concept | Analytical Notes | Optional Knowledge concept/theme, then source Notes and targeted Fulltext for a precise definition | Conditional | Conditional | Identified Notes and relevant Knowledge nodes |
| Method | Analytical Notes | Optional Knowledge method, then source Notes and targeted Fulltext for parameters/implementation | Conditional | Conditional | Identified Notes and relevant Knowledge nodes |
| Relationship | Analytical Notes | Optional Knowledge relation, then claim-linked Notes and targeted Fulltext for direction/threshold/mechanism | Conditional | Conditional | Relevant relation and evidence chain |
| Controversy | Analytical Notes | Optional Knowledge controversy/relation, then competing Notes and targeted Fulltext | Conditional | Conditional | Directly competing/conditional evidence only |
| Research direction / gap | Analytical Notes | Optional Knowledge synthesis and gap maturity; ground recommendations in source Notes | Usually no | No, unless an exact source issue arises | Identified Notes and relevant Knowledge structure |
| Exact source | Analytical Note | Targeted Fulltext with surrounding context | Yes | Only for page, formula, table, figure or OCR verification | One resolved paper |

## Non-negotiable rules

- Begin normal paper discovery in `02vault` and its `_index` pages; do not default to a vault-wide `03fulltext` scan.
- Knowledge can identify concepts, relations, controversies, gaps and candidate papers, but paper identity and evidence interpretation must return to the actual Analytical Note.
- `04resources` plans, resource lists and reproduction summaries are research support, not paper records or a substitute for the `02vault` reading layer; exclude them from literature counts and ordinary paper indexes.
- A Fulltext search inherits the Note and claim context and is restricted to the resolved paper(s).
- A direct fulltext-wide search is allowed only when the user explicitly requests it or Notes/Knowledge cannot recall sufficient candidates; label it supplementary recall and then resolve each candidate through its Note.
- Never fabricate an original definition, quotation, coefficient, formula, or method parameter from a Note or Knowledge page.
- If the chain lacks evidence, answer that the current Vault evidence is insufficient rather than filling the gap from general model knowledge.
