# IR01 Geometry Snippets And PDF.js Viewer

## Scope

- Added geometry-first PDF snippet anchors to the parser output.
- Overhauled the generated interactive viewer to include a PDF.js sidebar synchronized from parsed nodes to source PDF locations.

## Implemented

- Added `GeometrySnippetRecord` and provenance `snippets` links in `models.py`.
- Added bbox metadata to node provenance spans during hierarchy construction.
- Added `snippets.py` to build `snippets.jsonl` from node page spans and page-level entity candidates.
- Added `build-snippets` CLI command and included geometry snippet generation in `run-all`.
- Added `snippets.jsonl` to `document.json` outputs/counts.
- Added validation for geometry snippet parseability, node references, page bounds, coordinate metadata, and bbox shape.
- Added viewer payload support for snippet records and source PDF path resolution.
- Reworked the interactive viewer right panel into an original-PDF sidebar with PDF.js loading, page rendering, and bbox overlay highlighting.
- Added node-level `Show in PDF` actions and active-node synchronization to the PDF sidebar.
- Updated tests for geometry snippet serialization, viewer payload/rendering, and validation fixtures.

## Validation

- `uv run ruff check .` passed.
- `uv run pytest` passed: 21 tests.
- Targeted page 474 pipeline passed with warning status: `uv run clean-parse-frtb run-all --pages 474 --clean --output /tmp/opencode/frtb-geometry-page474`.
- Targeted output produced `snippets.jsonl` with formula geometry anchors for page 474.
- Geometry validation check passed on the targeted output.
- Viewer sample build passed: `uv run clean-parse-frtb build-viewer --output /tmp/opencode/frtb-geometry-page474 --destination /tmp/opencode/frtb-geometry-viewer.html`.

## Deviations

- No image crops, cropped PDFs, or PDF-to-HTML artifacts were generated. The implementation follows the geometry-first decision.
- The PDF.js sidebar loads the PDF by URL/path from the document manifest and also exposes an override input. Browser local-file restrictions may require serving the HTML/PDF from a local web server.
- The targeted validation command with the full PDF path reports page coverage as critical because only page 474 was generated; geometry snippet integrity itself passes.

## Known Limitations

- The viewer currently supports parsed-node-to-PDF synchronization. Reverse synchronization from PDF selection/click back to parsed nodes is not implemented.
- The overlay assumes normalized top-left PDF-point coordinates. Rotated or unusual crop-box pages should be tested before relying on the viewer for full-document review.
- Targeted page 474 did not produce logical nodes beyond the document root, so the sample snippets are entity anchors rather than node anchors.

## Next Gate

- Review the generated viewer behavior with a multi-page sample that includes logical article/paragraph nodes, then decide whether to regenerate the full `output/` tree with snippets enabled.
