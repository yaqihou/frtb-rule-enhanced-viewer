# VR01 Full Regeneration

## Commands

- `uv run clean-parse-frtb run-all --pages all --clean`
- `uv run clean-parse-frtb build-viewer --output output`
- `uv run clean-parse-frtb build-review-report --output output --limit 800`
- `uv run ruff check .`
- `uv run pytest`

## Results

- Full parser output regenerated for 895 pages.
- Validation status: `warning`.
- Official interactive viewer regenerated at `output/apps/interactive-viewer.html`.
- Official review report regenerated at `output/apps/review-request-report.html`.
- Ruff passed.
- Pytest passed: 11 tests.

## Notes

- Output now reflects context-aware reference resolution and the updated full-path viewer design.
- Validation remains `warning` because parser-generated review issues are still present and expected at this stage.
