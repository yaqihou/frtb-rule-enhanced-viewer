# VR03 Interactive Viewer Redesign

## Scope

- Validated the redesigned interactive viewer generation and regenerated dev/prod viewer artifacts.

## Commands Run

- `uv run ruff check src/clean_parse_frtb/html_app.py tests/test_html_app.py`
- `uv run pytest tests/test_html_app.py`
- `uv run ruff check .`
- `uv run pytest`
- `uv run clean-parse-frtb build-viewer --output output --mode dev`
- `uv run clean-parse-frtb build-viewer --output output --mode prod`
- `node -e "const fs=require('fs'); for (const file of ['output/apps/interactive-viewer.html','output/apps/interactive-viewer-prod.html']) { const html=fs.readFileSync(file,'utf8'); const scripts=[...html.matchAll(/<script>([\\s\\S]*?)<\\/script>/g)].map(m=>m[1]); new Function(scripts.at(-1)); console.log(file+' ok'); }"`

## Generated Artifacts

- `output/apps/interactive-viewer.html`
- `output/apps/interactive-viewer-prod.html`

## Check Results

- Full lint passed.
- Full test suite passed: 22 tests.
- Generated JavaScript syntax check passed for both viewer files.
- Artifact scan confirmed:
  - `PDF-first review` is present.
  - `splitHandle` is present.
  - `--pdf-width:56%` is present.
  - `candidate-link` is present.
  - `Outgoing References` and `Incoming References` are rendered by card logic.
  - `Related Clauses` is absent.

## Result

- The interactive viewer now uses a PDF-first, adjustable two-pane workbench with clickable in-card references and no related-clauses sidebar.
