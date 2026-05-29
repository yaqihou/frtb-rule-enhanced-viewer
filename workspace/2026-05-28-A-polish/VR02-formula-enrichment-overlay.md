# VR02 Formula Enrichment Overlay

## Commands

- `uv run clean-parse-frtb merge-formula-enrichments --output output --enrichments workspace/2026-05-28-polish/article-325f-formula-enrichment.jsonl`
- `uv run ruff check .`
- `uv run pytest`
- `uv run clean-parse-frtb validate --output output`
- `uv run clean-parse-frtb build-viewer --output output`
- `uv run clean-parse-frtb build-review-report --output output --limit 800`

## Results

- Ruff passed.
- Pytest passed: 13 tests.
- Output validation status: `warning`.
- `formula_enrichment_count`: 1.
- `formula_enrichment_integrity`: pass.
- Official viewer rebuilt at `output/apps/interactive-viewer.html`.
- Official review report rebuilt at `output/apps/review-request-report.html`.

## Remaining Warnings

- Overall validation remains `warning` because existing parser review issues remain open.
- `node_label_id_consistency` remains warning-level failed due existing ID/label edge cases unrelated to the formula enrichment overlay.
