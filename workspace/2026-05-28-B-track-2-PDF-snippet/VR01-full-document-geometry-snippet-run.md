# VR01 Full Document Geometry Snippet Run

## Scope

- Ran the full-document parser over `data/original/EU-2026-06-16.pdf` after adding geometry-first PDF snippets and PDF.js viewer synchronization.
- Regenerated the canonical `output/` tree and HTML review artifacts.

## Commands Run

- `uv run clean-parse-frtb run-all --pages all --clean`
- `uv run clean-parse-frtb validate --output output`
- `uv run clean-parse-frtb build-viewer --output output --mode dev`
- `uv run clean-parse-frtb build-viewer --output output --mode prod`
- `uv run clean-parse-frtb build-review-report --output output --limit 500`

## Generated Artifacts

- `output/document.json`
- `output/validation-summary.json`
- `output/nodes.jsonl`
- `output/references.jsonl`
- `output/snippets.jsonl`
- `output/correlation-tables.jsonl`
- `output/issues.jsonl`
- `output/pages/page-NNNN.json`
- `output/pages/page-NNNN.md`
- `output/apps/interactive-viewer.html`
- `output/apps/interactive-viewer-prod.html`
- `output/apps/review-request-report.html`

## Validation Summary

- Overall status: `warning`.
- PDF pages: 895.
- Page JSON files: 895.
- Page Markdown files: 895.
- Nodes: 7,034.
- References: 7,667.
- Geometry snippets: 10,774.
- Issues: 6,619.

## Check Results

Passed critical/error checks:

- `page_coverage`
- `jsonl_parseable:nodes.jsonl`
- `jsonl_parseable:references.jsonl`
- `jsonl_parseable:snippets.jsonl`
- `jsonl_parseable:correlation-tables.jsonl`
- `jsonl_parseable:issues.jsonl`
- `jsonl_parseable:formula-enrichments.jsonl`
- `unique_node_ids`
- `parent_child_consistency`
- `node_path_consistency`
- `provenance_coverage`
- `reference_target_integrity`
- `geometry_snippet_integrity`
- `formula_enrichment_integrity`

Failed warning check:

- `node_label_id_consistency`

## Snippet Metrics

Snippet count by kind:

- `node`: 7,355.
- `table`: 1,009.
- `formula`: 2,252.
- `footnote`: 158.

The `geometry_snippet_integrity` check passed, which means snippet records are parseable, page references are valid, bboxes are in bounds, coordinate metadata is present, and node snippet links resolve.

## Reference Metrics

Reference count by status:

- `resolved_internal`: 4,347.
- `ambiguous`: 1,658.
- `unresolved`: 891.
- `external_unresolved`: 771.

## Known Limitations

- Overall status remains `warning` because `node_label_id_consistency` still fails and parser review queues remain open.
- Formula enrichments were reset to zero by the full clean run; reviewed formula overlay data should be re-merged if needed.
- PDF.js viewer loading depends on browser access to the source PDF path. If direct file loading is blocked, serve the generated HTML and PDF from a local web server.
- The viewer supports parsed-node-to-PDF synchronization. Reverse PDF-selection-to-node synchronization remains future work.

## Result

Full-scale geometry snippet generation is viable. The regenerated output now includes source-PDF geometry anchors and updated interactive/review reports for the full document.
