# IR03 MathJax Formula Rendering

## Scope

- Updated the standalone interactive viewer so formula enrichments render as math instead of verbatim markdown/code text.

## Implemented

- Added MathJax configuration and CDN script to `output/apps/interactive-viewer.html` generation.
- Changed formula enrichment rendering from `<pre>` to display-math content in a `.formula-math` container.
- Kept explanatory terms as normal text below the rendered formula.

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed: 13 tests.
- `uv run clean-parse-frtb build-viewer --output output` rebuilt the official viewer.

## Note

- The standalone viewer now needs network access to `cdn.jsdelivr.net` for MathJax rendering. If offline rendering is required, vendor MathJax locally or use a bundled renderer in a later pass.
