# IR03 Interactive Viewer Redesign

## Scope

- Redesigned the generated interactive viewer around the new PDF panel.
- Made the PDF panel the primary review surface with a default width greater than half of the workbench.
- Removed the separate related clauses sidebar because references are available inside each node card.

## Implemented

- Replaced the three-column viewer shell with a left navigation sidebar plus a two-pane review workbench.
- Added a draggable divider between the PDF panel and parsed node cards.
- Set the PDF panel default to `56%` of the workbench with drag bounds from `42%` to `72%`.
- Changed node card layout to a row-oriented stack: one card per row, with references rendered as horizontal rows inside each card.
- Kept `Show in PDF` actions on every card with geometry snippets.
- Made outgoing references, incoming references, inline production references, and candidate references clickable.
- Removed the `Related Clauses` panel and associated sidebar shell.
- Added focused tests for the new layout markers and removed-panel assertion.

## Validation

- `uv run ruff check src/clean_parse_frtb/html_app.py tests/test_html_app.py` passed.
- `uv run pytest tests/test_html_app.py` passed: 3 tests.
- `uv run ruff check .` passed.
- `uv run pytest` passed: 22 tests.
- Rebuilt both viewer artifacts:
  - `uv run clean-parse-frtb build-viewer --output output --mode dev`
  - `uv run clean-parse-frtb build-viewer --output output --mode prod`
- Checked generated inline JavaScript syntax with Node for both regenerated viewer files.

## Deviations

- The old viewer CSS/JS helper functions remain in `html_app.py` but are no longer used by `_viewer_html`. This was kept to minimize risk while landing the redesign.
- The review report was not rebuilt because this change only affects the interactive viewer.

## Known Limitations

- PDF.js still depends on browser access to the source PDF path. A local web server may be needed for browser file-access restrictions.
- Resizing the PDF panel rerenders the active page when a PDF and active snippet are loaded; very rapid dragging may feel heavy on slower browsers.
