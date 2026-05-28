---
name: Extraction Stack Decision
description: Decision record for the initial PDF extraction stack.
id: 20260528-0116-extraction-stack
version: 1
status: draft
tags:
    - decision-record
    - pdf
    - extraction
context_dependencies:
    - workspace/2026-05-27-init/IP01-clean-parse-frtb-eu-rules.md
last_updated: 2026-05-28T01:16:07-04:00
---

# Extraction Stack Decision

## Decision

Use PyMuPDF as the initial primary PDF extractor. It provides page count, dimensions, ordered text blocks, spans, and bounding boxes with a small dependency surface.

The EUR-Lex HTML file remains a reference source for later comparison, not the authoritative parser input.

## Trade-Offs

- PyMuPDF is sufficient for dev-version page extraction and provenance anchors.
- Table and formula extraction are candidate-based in the first implementation; low-confidence candidates are surfaced as issues rather than silently normalized.
- pdfplumber or dedicated table/OCR tooling can be added later if validation shows repeated table/formula failures.
