# IR01 Polish Parser And Viewer

## Scope

- Addressed findings from `observations.md` for formula repair workflow, viewer path clarity, context-aware reference resolution, and deterministic hierarchy validation.

## Implemented

- Added context-aware internal reference scoring in `references.py`.
- Relative paragraph references now prefer siblings under the current article before falling back to global candidates.
- Viewer payload now includes full node path labels and reference source/target paths.
- Viewer rendering no longer jumps ambiguous/unresolved references to the first global candidate; it displays candidate paths and reasons instead.
- Validation now checks bidirectional parent/child links, stored path consistency, and label/ID suffix consistency.
- Added optional `probe-markitdown` command that writes MarkItDown page Markdown under `output/markitdown-pages/` when MarkItDown is installed.
- Agent parse-repair tasks now include optional `page.markitdown_markdown` comparison context when available.
- Updated parser repair agent instructions to compare PyMuPDF and MarkItDown page markdown when both exist.
- Added durable repo instruction that ad hoc review findings must be converted into parser logic, validation checks, agent task inputs, or repo instructions.

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed, 11 tests.
- Targeted page 474 pipeline passed with warning status: `uv run clean-parse-frtb run-all --pages 474 --clean --output /tmp/opencode/frtb-polish-page474`.
- Viewer sample build passed: `uv run clean-parse-frtb build-viewer --output output --destination /tmp/opencode/frtb-viewer.html`.
- Review report sample build passed: `uv run clean-parse-frtb build-review-report --output output --destination /tmp/opencode/frtb-review.html --limit 20`.

## Deviations

- MarkItDown was added as an optional probe path, not a mandatory dependency. This keeps the primary parser stable while allowing page-level comparison before committing to a dependency and lockfile change.
- Full 895-page output regeneration was not run in this checkpoint; only targeted page 474 and app sample builds were run.

## Next Gate

- Await approval before a full-document regeneration/validation pass and optional MarkItDown dependency decision.
