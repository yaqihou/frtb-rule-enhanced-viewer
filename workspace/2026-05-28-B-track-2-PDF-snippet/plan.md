---
name: Geometry-First PDF Snippet Plan
description: Plan for adding PDF.js-ready page and bounding-box anchors as a high-fidelity display and provenance layer for parsed legal nodes.
id: 20260528-1042-pdf-snippet-display-plan
version: 2
status: iterating
tags:
    - pdf
    - pdfjs
    - provenance
    - viewer
    - geometry-anchors
    - legal-document-parsing
context_dependencies:
    - workspace/2026-05-27-init/plan.md
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
    - data/original/EU-2026-06-16.pdf
last_updated: 2026-05-28T10:52:41-04:00
---

# Geometry-First PDF Snippet Plan

## 1. Purpose

The current PDF-first parsing plan already preserves page-level provenance, but the interactive display layer can still suffer when extracted text, formulas, or tables are reconstructed poorly. This plan adds a **geometry-first PDF snippet layer**: for each logical node or special entity, preserve the page and bounding-box metadata needed to show the corresponding region in the original PDF.

The preferred display model is **original PDF + bbox + PDF.js**. The application can keep a PDF sidebar, render the source PDF through PDF.js, and synchronize the active parsed node with the corresponding PDF page region.

This is a display and review workaround, not a replacement for structured parsing.

## 2. Core Idea

Keep the existing extraction pipeline and structured outputs, but strengthen provenance so each node can point back to a page region in the PDF.

For each logical node, table, formula, figure, footnote, or uncertain extraction fragment:

1. Store page-local bounding boxes or spans in a normalized coordinate system.
2. Store enough page metadata for a PDF.js viewer to scroll, zoom, and highlight the region.
3. Link the geometry snippet metadata from `nodes.jsonl`, entity records, page JSON, and issue records.
4. Let the interactive viewer show parsed content and the original PDF region side by side.

No rendered image, cropped PDF, or PDF-to-HTML artifact is required for the first version. The canonical snippet is geometry metadata against the original PDF.

## 3. Design Position

This track should be treated as an enhancement to the existing PDF-first pipeline, especially the provenance and application-readiness parts of `workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md`.

It should not fork the parser architecture. The authoritative logical data remains JSON/JSONL, and the PDF remains the authoritative source for page provenance. Geometry snippets are viewer anchors used for display, review, synchronization, and debugging.

## 4. Scope

### 4.1. In Scope

- Capture bounding boxes for logical nodes where the extraction library can provide reliable coordinates.
- Preserve page dimensions, rotation, coordinate origin, and bbox units needed by PDF.js.
- Support single-page and multi-page nodes.
- Link geometry snippets to nodes, entities, pages, references, and issues where useful.
- Define viewer behavior for a synchronized PDF sidebar.
- Add validation checks for coordinate validity and source-page consistency.
- Preserve the parsed text and structured data even when a PDF anchor is available.

### 4.2. Out of Scope

- Generating image crops, cropped PDFs, SVGs, or PDF-to-HTML snippets in this track.
- Solving all parsing errors by display synchronization alone.
- Replacing hierarchy parsing, reference extraction, formula enrichment, or table extraction.
- Treating geometry snippets as canonical text.
- Performing OCR on snippets unless a later phase explicitly adds it.
- Building the full production interactive viewer in this planning track.

## 5. Data Contract Additions

### 5.1. Output Structure

Extend the planned output tree with geometry snippet metadata only:

```text
output/
    snippets.jsonl
```

`snippets.jsonl` is recommended if snippet metadata becomes reusable across nodes, entities, issues, and viewer state. For a small prototype, snippet metadata may first live inline in node/entity provenance objects, but the long-term contract should support a separate `snippets.jsonl` index.

### 5.2. Provenance Object Extension

Extend the existing provenance object with a `snippets` field that references geometry snippets:

```json
{
  "pages": [12],
  "page_spans": [
    {
      "page_number": 12,
      "text_block_ids": ["p0012-b0004", "p0012-b0005"],
      "bbox": [72.1, 144.5, 510.2, 231.8],
      "bbox_units": "pdf_points",
      "coordinate_origin": "top_left"
    }
  ],
  "snippets": [
    {
      "id": "snippet:node:eu-575-2013-2026-06-26-article-4-paragraph-1:p0012:01",
      "kind": "node",
      "page_number": 12,
      "bbox": [68.1, 140.5, 514.2, 235.8],
      "bbox_units": "pdf_points",
      "coordinate_origin": "top_left",
      "highlight_padding_points": 4,
      "viewer_hint": {
        "preferred_zoom": "page-width",
        "scroll_alignment": "center",
        "highlight_mode": "outline"
      }
    }
  ],
  "source_markdown": ["output/pages/page-0012.md"],
  "source_page_json": ["output/pages/page-0012.json"],
  "extraction_method": "pymupdf_text"
}
```

### 5.3. Snippet Record

If using `snippets.jsonl`, each record should include:

- `id`: stable snippet ID.
- `kind`: `node`, `table`, `formula`, `figure`, `footnote`, `issue_evidence`, or `page_region`.
- `source_node_id`: node ID when applicable.
- `entity_id`: formula/table/figure/footnote ID when applicable.
- `issue_id`: issue ID when the snippet exists as review evidence.
- `source_pdf`: source PDF path or document manifest reference.
- `source_pdf_checksum`: checksum copied from `document.json` or referenced through the document manifest.
- `page_number`: one-based page number.
- `page_index`: zero-based page index.
- `page_width`: PDF page width in points after normalization.
- `page_height`: PDF page height in points after normalization.
- `page_rotation`: page rotation used when normalizing the bbox.
- `bbox`: `[x0, y0, x1, y1]` in PDF points after normalization.
- `bbox_units`: usually `pdf_points`.
- `coordinate_origin`: explicitly `top_left` or `bottom_left`.
- `raw_bbox`: extractor-native bbox when useful for debugging.
- `raw_coordinate_origin`: extractor-native origin when different from normalized coordinates.
- `text_block_ids`: contributing page block IDs where available.
- `line_ids`: contributing line IDs where available.
- `char_spans`: character spans where available.
- `highlight_padding_points`: viewer-side expansion around the bbox.
- `viewer_hint`: optional hint object for scroll alignment, zoom, and highlight style.
- `confidence`: coordinate confidence.
- `issues`: linked issue IDs if the geometry may be incomplete, oversized, or misaligned.

The record should not include `asset_path`, `render_dpi`, `mime_type`, or other generated render targets in the first version.

### 5.4. Stable ID Rule

Snippet IDs should be deterministic but should not become logical legal IDs. A practical grammar is:

```text
snippet:<kind>:<source-id-or-page>:p<page-number>:<ordinal-or-hash>
```

Example:

```text
snippet:node:eu-575-2013-2026-06-26-article-4-paragraph-1:p0012:01
```

The ID identifies a source PDF region, not a generated file.

## 6. Coordinate Rules

### 6.1. Coordinate Normalization

PDF libraries and PDF.js may use different coordinate systems. The pipeline should normalize coordinates before storing snippets and document the transform needed by the viewer.

Rules:

- Store page `width`, `height`, and `rotation` in every page JSON.
- Normalize all snippet boxes to the same origin convention, preferably top-left for web viewer compatibility.
- Preserve the raw extractor bbox when useful for debugging.
- Clip padded boxes to the page boundary at viewer time or validation time.
- Record the extraction method that produced each box.
- Add tests for rotated pages and non-standard page crop boxes if they appear in the source PDF.

### 6.2. Bounding Box Aggregation

Logical nodes may include several text blocks or lines. The geometry snippet should usually use the union of relevant boxes.

Rules:

- For a paragraph or point on one page, use the union of its line/block boxes plus small highlight padding.
- For a table, use the detected table region rather than the union of each cell unless table detection is poor.
- For a formula, prefer the formula candidate region; if unavailable, use the union of nearby symbol/text blocks.
- For a footnote, use the footnote region or bottom-page block cluster.
- For multi-page nodes, create one ordered snippet record per page span rather than one artificial combined region.

### 6.3. Highlight Padding Policy

Viewer highlights should include enough surrounding context to avoid clipped ascenders, descenders, superscripts, footnote markers, and table borders.

Recommended defaults:

- Text nodes: 3 to 6 PDF points.
- Formulas: 6 to 12 PDF points.
- Tables: 8 to 16 PDF points.
- Issue evidence snippets: configurable, often larger than normal node snippets.

Padding should be stored as metadata and applied by the viewer or a shared geometry utility. The stored `bbox` should remain the normalized source region; the padded box can be derived.

## 7. PDF.js Viewer Behavior

The future interactive reader should use PDF.js as the source-faithful display layer.

Recommended layout:

- Main parsed-content pane: hierarchy, normalized text, references, rendered tables, and enriched formulas.
- PDF sidebar pane: original source PDF rendered by PDF.js.
- Active-node synchronization: when the user focuses or clicks a parsed node, the PDF sidebar navigates to the snippet page and highlights the bbox.
- Review mode: show parsed text and the highlighted original PDF region side by side.

Recommended sync behavior:

- On parsed-node activation, find the node's first snippet or best-ranked snippet.
- Navigate PDF.js to `page_number`.
- Convert normalized PDF-point coordinates to the PDF.js viewport coordinate system for the current zoom.
- Scroll the highlighted bbox into view using `viewer_hint.scroll_alignment` or a default center alignment.
- Draw an overlay rectangle over the PDF.js page layer rather than modifying the PDF itself.
- For multi-page nodes, show ordered highlights and allow next/previous page-region navigation.

Recommended fallback behavior:

- If a node has valid geometry snippets, show the highlighted PDF region.
- If a node lacks a snippet but has page provenance, navigate to the source page without a precise highlight.
- If neither snippet nor usable page provenance exists, show parsed text and surface a missing-provenance issue.

Reverse synchronization from PDF selection back to parsed nodes is useful but can be deferred. It requires mapping PDF.js text-layer positions or clicked coordinates back to snippet bboxes and may be less reliable than parsed-node-to-PDF synchronization.

## 8. Implementation Plan

### Phase 1: Prototype Coordinate Capture

Goal: confirm that the primary PDF extractor can produce reliable text block and line bounding boxes on representative pages.

Tasks:

- Select prototype pages that include plain text, formulas, tables, footnotes, and dense legal hierarchy transitions.
- Extract block-level and line-level bounding boxes.
- Normalize coordinates into the chosen convention.
- Add bbox data to prototype `pages/page-NNNN.json` records.
- Inspect a few boxes against the source PDF page in a PDF viewer.

Acceptance criteria:

- Each prototype page has page dimensions, rotation, text block IDs, and normalized bboxes.
- At least one article/paragraph, one formula, one table, and one footnote candidate has a usable bbox.
- Coordinate origin and units are explicitly recorded.

### Phase 2: Geometry Snippet Index

Goal: emit stable geometry snippet records without generating rendered assets.

Tasks:

- Implement snippet record creation from page spans and entity regions.
- Assign deterministic snippet IDs.
- Store page number, bbox, page dimensions, rotation, source PDF reference, and confidence.
- Write `snippets.jsonl` or inline snippet metadata for prototype records.
- Link snippet IDs from node/entity/issue provenance.

Acceptance criteria:

- Prototype snippets exist as metadata records for selected nodes/entities.
- Re-running the same extraction produces stable snippet IDs and geometry metadata.
- The metadata is sufficient for a PDF.js viewer to locate and highlight the source region.

### Phase 3: Node and Entity Integration

Goal: attach geometry snippets to logical records without disrupting canonical parsing.

Tasks:

- Extend node provenance to include snippet references.
- Attach snippets to formulas, tables, figures, footnotes, and low-confidence layout fragments.
- For multi-page nodes, attach ordered per-page snippets.
- Add issue evidence snippets for low-confidence parsing cases.
- Ensure snippets do not change `text_original`, `text_clean`, hierarchy IDs, or reference extraction logic.

Acceptance criteria:

- `nodes.jsonl` records can reference snippet IDs or inline snippet metadata.
- Special entities can reference their original PDF regions.
- Issues for low-confidence formulas/tables include geometry evidence where available.

### Phase 4: Geometry Validation Checks

Goal: make snippet quality measurable and reviewable.

Tasks:

- Validate that snippet page numbers exist in the PDF and match page JSON records.
- Validate that bbox coordinates are inside page boundaries after normalization.
- Validate that snippet records include source PDF checksum or manifest linkage.
- Validate that linked snippet IDs exist when referenced from nodes, entities, or issues.
- Flag missing snippets for node/entity types where snippets are expected.

Acceptance criteria:

- Validation summary includes snippet counts by kind.
- Missing snippet records, invalid bboxes, and page mismatches become `issues.jsonl` records.
- Geometry validation can run independently after extraction.

### Phase 5: PDF.js Viewer Contract Draft

Goal: define the minimum API/data contract needed by a later interactive reader.

Tasks:

- Document how a viewer locates snippet metadata from a node ID.
- Document the coordinate transform between stored PDF points and PDF.js viewport coordinates.
- Define active-node-to-PDF-sidebar synchronization behavior.
- Define fallback behavior when only page-level provenance exists.
- Define expected highlight style, zoom, and scroll alignment.

Acceptance criteria:

- A future viewer can render the original PDF and highlight source regions from the generated output tree.
- The contract does not require reparsing the PDF in the frontend.
- The contract does not require pre-rendered snippet assets.

## 9. Validation Matrix

| Area | Check | Failure Severity | Output Location |
| --- | --- | --- | --- |
| Coordinate shape | Bbox has four numeric values and valid ordering | error | `issues.jsonl` |
| Page boundary | Normalized bbox is within page dimensions | error | `issues.jsonl` |
| Page consistency | Snippet page matches page JSON and source PDF page count | error | `issues.jsonl` |
| Snippet references | Nodes/entities/issues reference existing snippet IDs | error | `issues.jsonl` |
| Coordinate metadata | Units, origin, page dimensions, and rotation are present | error | `issues.jsonl` |
| ID reproducibility | Same input metadata yields same snippet ID | warning | `validation-summary.json` |
| Coverage | Expected node/entity kinds have snippet references | warning | `validation-summary.json`, `issues.jsonl` |
| Multi-page handling | Multi-page nodes have ordered per-page snippets | warning | `issues.jsonl` |
| Source traceability | Snippet links to PDF checksum/run metadata | warning | `validation-summary.json` |

## 10. Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| Bboxes do not align with visual PDF content | Viewer highlights the wrong region | Normalize coordinates carefully, test page rotation, compare highlights manually on prototype pages |
| PDF.js coordinate transform differs from extractor coordinates | Highlight overlays may be shifted or scaled incorrectly | Store page dimensions, rotation, origin, and raw bbox; validate with a small PDF.js prototype |
| Text extraction splits one logical node into many blocks | Node region may be too small or fragmented | Use bbox union plus highlight padding; allow multiple snippets per node |
| Multi-page clauses are awkward to display | User may miss part of the original content | Store ordered per-page snippets and show next/previous region controls |
| Tables or formulas have incomplete detected regions | Important symbols or borders may be outside the highlight | Use larger padding and create low-confidence issues with geometry evidence |
| Geometry display hides parser defects | Users may trust broken structured data because the PDF highlight looks right | Keep validation issues visible and treat snippets as display evidence, not parsing correctness |
| Frontend cannot access the source PDF path directly | PDF.js sidebar cannot load the source | Define a stable PDF serving strategy before application implementation |

## 11. Open Decisions

- Should geometry snippets be generated for every logical node, only high-value entities, or only low-confidence/review items?
- Should snippet metadata live inline in provenance objects, in `snippets.jsonl`, or both?
- Should the normalized coordinate origin be top-left for viewer compatibility or bottom-left to match PDF conventions?
- How should PDF.js load the source PDF in the final application: static file, API endpoint, local file bridge, or bundled asset?
- Should full-page rendered thumbnails be generated later for performance, while keeping geometry metadata canonical?
- How should snippets be handled when the source PDF page has rotation or non-standard crop boxes?
- Should reverse synchronization from PDF click/selection back to parsed nodes be included in the first viewer version?

## 12. Recommended Starting Decision

For the first implementation pass, keep the scope narrow:

- Generate geometry snippets for prototype pages only.
- Generate geometry snippets for formulas, tables, footnotes, and selected paragraph/point nodes.
- Store snippet metadata in `snippets.jsonl` and reference snippet IDs from node/entity provenance.
- Use the original PDF plus PDF.js as the display layer.
- Do not generate image crops, cropped PDFs, PDF-to-HTML snippets, or render targets in this track.

This gives enough evidence to validate the synchronization model without committing to a large asset-generation strategy.

## 13. Definition of Done

This track is complete when:

- Prototype page extraction includes normalized bounding boxes.
- Geometry snippets can be generated from those bounding boxes.
- Node/entity/issue records can link to snippet metadata.
- Geometry validation checks run and report missing or invalid anchors.
- The PDF.js viewer contract is clear enough for a future sidebar implementation.
- The plan clearly distinguishes source-faithful display from structured parsing correctness.
- Remaining parser issues are still represented through `issues.jsonl` and validation records.

## 14. Key Limitation

Geometry snippets solve the **original content display and synchronization** problem, but they do not solve the underlying parsing problem.

The parser is still needed for hierarchy, search, graph-building, inline reference detection, reference resolution, formula normalization, table structure, and downstream inference. Geometry snippets should therefore be used as reliable visual anchors and review aids while structured extraction continues to improve independently.
