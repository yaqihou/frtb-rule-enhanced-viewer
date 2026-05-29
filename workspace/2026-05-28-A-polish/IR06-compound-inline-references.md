# IR06 Compound Inline References

## Scope

- Improved inline reference extraction so article/paragraph and point/article/paragraph references are captured as one span and resolved to the most specific modeled node where possible.

## Implemented

- Added compound reference patterns for:
  - `Article 4(1)` as `article_paragraph`.
  - `point (d) of Article 430(1)` as `point_article_paragraph`.
  - `Article 36(1), point (d)` as `article_paragraph_point`.
- Added overlap suppression so longer compound references prevent shorter nested matches from creating duplicate links.
- Added compound resolution that walks article -> paragraph -> point child relationships.
- Added external-act context detection so compound references followed by `of Directive ...` or `of Regulation ...` are captured as one span but classified as external.
- Added numeric point hierarchy parsing for definition nodes such as `Article 4(1), point (1)`.
- Added tests for numeric point modeling and compound reference resolution.

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed: 20 tests.
- `uv run clean-parse-frtb run-all --pages all --clean` regenerated all 895 pages.
- `uv run clean-parse-frtb merge-formula-enrichments --output output --enrichments workspace/2026-05-28-polish/article-325f-formula-enrichment.jsonl` restored the formula overlay.
- `uv run clean-parse-frtb validate --output output` completed with status `warning`.
- Rebuilt:
  - `output/apps/interactive-viewer.html`
  - `output/apps/interactive-viewer-prod.html`
  - `output/apps/review-request-report.html`

## Metrics After Regeneration

- Nodes: 7,034.
- References: 7,667.
- Resolved internal references: 4,347.
- Compound references:
  - `article_paragraph`: 2,281.
  - `point_article_paragraph`: 365.
  - `article_paragraph_point`: 171.
- Formula enrichments: 1.

## Targeted Checks

- `Article 4(1)` resolves to `eu:575-2013:2026-06-26:article-4:paragraph-1`.
- Internal point references such as `point (d) of Article 430(1)` resolve to `eu:575-2013:2026-06-26:article-430:paragraph-1:point-d`.
- `eu:575-2013:2026-06-26:article-4:paragraph-1:point-1` now exists as a numeric point node.
- The literal `point (1) of Article 4(1)` occurrence in the PDF is followed by `of Directive 2014/65/EU`; it is captured as one span and classified `external_unresolved` rather than incorrectly linking to the CRR Article 4 definition.

## Known Remaining Work

- Reference range expressions such as `points (a) to (d) of Article 8(1)` are still not expanded into multiple target references.
- Cross-act target resolution remains unresolved by design; external references are preserved for later handling.
