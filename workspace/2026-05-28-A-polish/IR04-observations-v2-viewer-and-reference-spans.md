# IR04 Observations V2 Viewer And Reference Spans

## Scope

- Implemented the first pass of `observations-v2.md` focused on viewer usability, inline reference navigation, self-reference filtering, render text preservation, and page header/footer filtering.

## Implemented

- Added `ReferenceRecord.source_start` and `ReferenceRecord.source_end` offsets for inline reference text.
- Reference extraction now searches `text_render` when present, preserving offsets against render-friendly text.
- Resolved self-references are skipped, preventing heading text such as `Article 248 Exposure Value` from creating an outgoing reference to itself.
- Added `NodeRecord.text_render` to preserve line breaks for viewer rendering while keeping `text_clean` normalized for matching/search.
- Added page header/footer filtering for strings like `02013R0575 — EN — 26.06.2026 — 021.001 — 338` during hierarchy ingestion.
- Split viewer output into:
  - Dev viewer: `output/apps/interactive-viewer.html`, keeps debug reference blocks and candidate details.
  - Production viewer: `output/apps/interactive-viewer-prod.html`, uses inline links for resolved outgoing references and only shows incoming references when present.
- Rebuilt review report at `output/apps/review-request-report.html`.

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed: 17 tests.
- `uv run clean-parse-frtb run-all --pages all --clean` regenerated 895 pages.
- `uv run clean-parse-frtb validate --output output` completed with status `warning`.
- `formula_enrichment_integrity`: pass.

## Metrics After Regeneration

- Nodes: 6,808.
- References: 8,017.
- Resolved internal references: 4,137.
- Formula enrichments: 1.

## Known Remaining Work

- Discontinuous text such as `article-243 paragraph-1` still needs a data model decision. The likely direction is ordered content segments under the same logical parent, but that affects node schema, rendering, reference spans, and validation. It should be handled as a separate implementation phase.
- Table enrichment is not yet generalized like formula enrichment.
- Whole-document automatic LLM enrichment orchestration is not yet implemented; the existing agent input/result path can be extended for batch tasks.
