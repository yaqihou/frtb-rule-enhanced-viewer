# IR05 MathJax Legal Parentheses Fix

## Scope

- Fixed the production and dev viewers so legal references such as `Article 129(1)` remain plain text and are not interpreted as MathJax inline math.

## Implemented

- Updated the viewer MathJax configuration emitted by `src/clean_parse_frtb/html_app.py` to preserve escaped inline delimiters as JavaScript string values.
- Removed dollar-sign inline math delimiters from the viewer config so formula rendering is limited to explicit `\(...\)` inline math and display math blocks.
- Rebuilt both generated viewers:
  - `output/apps/interactive-viewer.html`
  - `output/apps/interactive-viewer-prod.html`

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed: 17 tests.
- `uv run clean-parse-frtb build-viewer --output output --mode dev` rebuilt the dev viewer.
- `uv run clean-parse-frtb build-viewer --output output --mode prod` rebuilt the production viewer.
- Targeted production app-data check confirmed `eu:575-2013:2026-06-26:article-243:paragraph-2:point-i` still contains `Article 129(1)` in `text_render`.
- Targeted generated HTML check confirmed the production viewer contains `inlineMath:[["\\\\(","\\\\)"]]`.

## Known Remaining Work

- This fixes the MathJax/legal-parentheses collision only. It does not address discontinuous paragraph text modeling or generalized table enrichment.
