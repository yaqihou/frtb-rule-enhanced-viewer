# IR02 Formula Enrichment Overlay

## Scope

- Added a dedicated overlay path for LLM/manual formula repairs instead of trying to force OCR/PDF text extraction to produce canonical formula notation.
- Targeted the observed formula issue at `PART THREE > TITLE IV > CHAPTER 1 > Article 325f > 7.`.

## Implemented

- Added `FormulaEnrichmentRecord` to the data model.
- Added `output/formula-enrichments.jsonl` as the overlay file for corrected formula notation.
- Added `merge-formula-enrichments` CLI command.
- Added formula enrichment validation for target node/page existence and non-empty notation.
- Extended agent result schema with `proposed_formula_enrichments`.
- Added related entity/page context to parse-repair agent tasks.
- Updated the interactive viewer to display LLM formula enrichments on affected nodes.
- Added a candidate enrichment for Article 325f paragraph 7 in `workspace/2026-05-28-polish/article-325f-formula-enrichment.jsonl` and merged it into `output/formula-enrichments.jsonl`.

## Candidate Formula

```latex
K_b = \sqrt{\max\left(0, \sum_k WS_k^2 + \sum_{k \ne l} \rho_{kl} WS_k WS_l\right)}
```

## Notes

- This enrichment is marked `candidate`, not `accepted`, so review remains explicit.
- Raw extracted page/node text remains unchanged.
- Provenance points to page 474 and the source blocks used for reconstruction.

## Deviation

- The current candidate was created from the visible PDF extraction context and legal prose in the page artifact, not from a separate external LLM harness run. The overlay format now supports harness-produced enrichments going forward.
