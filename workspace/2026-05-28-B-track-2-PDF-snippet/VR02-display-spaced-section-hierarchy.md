# VR02 Display-Spaced Section Hierarchy

## Scope

- Validated the full-document output after correcting display-spaced `Section` and `Subsection` heading recognition.
- Regenerated canonical output, PDF snippet data, interactive viewers, and review report.

## Commands Run

- `uv run ruff check src/clean_parse_frtb/hierarchy.py tests/test_hierarchy.py`
- `uv run pytest tests/test_hierarchy.py`
- `uv run ruff check .`
- `uv run pytest`
- `uv run clean-parse-frtb run-all --pages all --clean`
- `uv run clean-parse-frtb validate --output output`
- `uv run clean-parse-frtb build-viewer --output output --mode dev`
- `uv run clean-parse-frtb build-viewer --output output --mode prod`
- `uv run clean-parse-frtb build-review-report --output output --limit 500`

## Validation Summary

- Overall status: `warning`.
- PDF pages: 895.
- Page JSON files: 895.
- Page Markdown files: 895.
- Nodes: 6,851.
- References: 7,672.
- Geometry snippets: 10,625.
- Formula enrichments: 0.
- Issues: 5,869 warnings and 771 info records.

## Node Metrics

- `document`: 1.
- `part`: 11.
- `title`: 21.
- `chapter`: 33.
- `section`: 76.
- `subsection`: 43.
- `article`: 984.
- `paragraph`: 2,119.
- `point`: 3,169.
- `subpoint`: 387.
- `annex`: 7.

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

## Targeted Hierarchy Check

- Article 18 is now nested under `Chapter 2 > Section 2`.
- `section-2` source page is page 46, with geometry provenance for the display-spaced section heading and section title blocks.
- `article-18` path includes `section-2`, and `article-18` is listed in `section-2.child_ids`.

## Reference Metrics

- `resolved_internal`: 4,331.
- `ambiguous`: 1,679.
- `unresolved`: 891.
- `external_unresolved`: 771.

## Snippet Metrics

- `node`: 7,206.
- `table`: 1,009.
- `formula`: 2,252.
- `footnote`: 158.

## Known Limitations

- Overall status remains `warning` due to `node_label_id_consistency`.
- Formula enrichments remain empty after the clean full run.
- Display-spaced section text is preserved in raw and render fields by design; only hierarchy recognition uses collapsed heading candidates.

## Result

- The structural hierarchy fix is validated and included in regenerated outputs and review artifacts.
