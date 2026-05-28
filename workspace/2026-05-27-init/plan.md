---
name: Clean Parse FRTB EU Rules Plan
description: Plan for parsing a consolidated EU legal PDF into page-level Markdown and logical JSON/JSONL structures.
id: 20260527-2240-clean-parse-frtb-eu-rules-plan
version: 2
status: iterating
tags:
    - legal-document-parsing
    - pdf
    - frtb
    - eu-regulation
    - cross-references
context_dependencies:
    - data/original/EU-2026-06-16.pdf
last_updated: 2026-05-27T22:46:05-04:00
---

# Clean Parse FRTB EU Rules Plan

## 1. Goal and Scope

This project aims to parse the consolidated EU Regulation PDF into a structured representation that can be queried, reviewed, and used by downstream applications. The source document is a linear PDF, but the desired output should make its structure explicit: page provenance, legal hierarchy, cross-references, and high-fidelity entities such as tables, formulas, and figures.

The project will parse the full document, not only the FRTB-relevant parts. Amendment and corrigendum markers such as `▼M8`, `▼C2`, and `►M17` are intentionally out of scope as legal metadata. We treat the consolidated text as the target document and do not need to preserve those markers as first-class entities, although raw extraction artifacts may retain them for audit purposes.

For clarity, this plan distinguishes between **physical structure** and **logical structure**:

- **Physical structure** means the observable location and layout relationships in the PDF, such as page number, page label, text block order, bounding boxes, character spans, table regions, and figure or formula locations.
- **Logical structure** means the legal and semantic structure reconstructed from the PDF, such as canonical IDs, parent-child hierarchy, article paths, paragraph/point nesting, normalized text, and resolved references.

The structured output is defined across five dimensions:

1. **Provenance Anchoring**: maintain a reliable mapping from parsed content back to the original PDF page and, where possible, paragraph, character span, and bounding box. This lets a human reviewer jump from any extracted node back to the original page context.
2. **Structural Hierarchy**: convert the linear text flow into a legal document tree. The model should support `Part`, `Title`, `Chapter`, `Section`, `Subsection`, `Article`, `Paragraph`, `Point`, `Subpoint`, `Annex`, and `Footnote` nodes.
3. **Reference Graph**: extract inline references to other articles, paragraphs, points, sections, titles, annexes, footnotes, and external legal acts. Resolved internal references become links in the graph; unresolved or external-only references remain marked for review.
4. **Fidelity Artifacts**: extract high-value non-prose content, especially formulas, tables, figures, and page crops. Tables should be stored in structured JSON, and formulas should be represented as LaTeX when confidence is high enough.
5. **Normalization Layer**: assign stable identifiers, normalize text, track schema versions, and produce query-ready JSON/JSONL records while keeping a page-level Markdown fallback.

## 2. Source Strategy

The pipeline should be **PDF-first**. EUR-Lex HTML or XML can be used as a reference source to help understand structure or validate content, but the PDF remains the center of the design because:

1. it provides the page-number mapping needed for human review;
2. formulas and tables appear to be more extractable from the PDF than from the available EUR-Lex source, where some equations are represented as images;
3. the target user benefits from being able to trace each logical node back to the exact page in the consolidated PDF.

The PDF is therefore the primary extraction source. The HTML source is a supporting reference, not the authoritative representation for this project.

## 3. Technical Approach

### 3.1. Extraction Pipeline

The pipeline should combine deterministic code with page-level LLM assistance:

1. **Page extraction**: use Python PDF libraries such as PyMuPDF, pdfplumber, or PDFMiner to extract text blocks, layout coordinates, page numbers, candidate tables, and candidate formulas page by page.
2. **Page Markdown generation**: produce a cleaned Markdown file for each PDF page. This Markdown acts as a readable replication of the PDF page and a fallback reference, not as the authoritative logical model.
3. **Special entity repair**: use MarkItDown and/or LLM-assisted extraction to improve difficult entities such as equations, tables, and unusual layout fragments. This is especially useful when raw PDF extraction produces fragmented text.
4. **Logical parsing**: parse the page-level extraction into the document hierarchy and assign canonical IDs.
5. **Reference extraction and resolution**: run a second pass after the hierarchy exists, so inline references can be matched against known document nodes.
6. **Validation and issue reporting**: run deterministic checks first, then use LLM or human review for highlighted low-confidence items.

MarkItDown should be treated as a helper rather than the primary parser. It can provide useful Markdown drafts or smarter extraction hints, but it should not be responsible for canonical hierarchy, page spans, formula fidelity, table structure, or cross-reference resolution by itself.

### 3.2. Hierarchy Model

The logical structure should support the hierarchy actually present in the regulation, including:

- `Part`
- `Title`
- `Chapter`
- `Section`
- `Subsection`
- `Article`
- `Paragraph`
- `Point`
- `Subpoint`
- `Annex`
- `Footnote`

Each node should have a stable canonical ID. A representative format is:

```text
eu:575-2013:2026-06-26:part-1:title-1:article-4:paragraph-1:point-1
```

The exact ID grammar can be finalized during implementation, but it should be deterministic, human-readable, and stable across reruns on the same source document.

### 3.3. Cross-Reference Extraction

Cross-reference extraction should use a two-pass design:

1. **Node inventory pass**: parse and store all structural nodes, including their canonical IDs, labels, paths, page anchors, and parent-child relationships.
2. **Reference resolution pass**: extract inline references and try to resolve them against the known node inventory.

ANNEX IV contains a correlation table mapping references in this Regulation to earlier external directives, including Directive 2006/48/EC and Directive 2006/49/EC. This table should be parsed as a supporting reference dataset and used to improve external-reference detection and review. It should not replace inline reference extraction, but it can help normalize legacy references and explain why a current Regulation article corresponds to an external directive article.

References should support at least these statuses:

- `resolved_internal`: the reference points to a known node in the parsed document.
- `external_unresolved`: the reference points to another legal act or source outside the parsed document.
- `ambiguous`: multiple internal targets are possible.
- `unresolved`: the target cannot be confidently resolved.

This design accepts incomplete resolution as a normal outcome. Unresolved, ambiguous, and low-confidence references should be captured in a centralized review report rather than silently dropped.

## 4. Data Contract and Storage

The project should use JSON and/or JSONL files without introducing a database dependency. Markdown is a fallback and review layer; JSON is the authoritative logical data layer.

Recommended output structure:

```text
output/
    document.json
    nodes.jsonl
    references.jsonl
    correlation-tables.jsonl
    issues.jsonl
    pages/
        page-0001.md
        page-0001.json
    assets/
        page-crops/
        tables/
        formulas/
```

Recommended node fields:

- `id`: canonical stable node ID.
- `type`: node type, such as `article`, `paragraph`, `point`, or `footnote`.
- `label`: human-readable label, such as `Article 4` or `(a)`.
- `path`: ordered list of ancestor labels or IDs.
- `parent_id`: parent node ID, if any.
- `child_ids`: ordered list of child node IDs.
- `text_original`: extracted source text before cleanup.
- `text_clean`: normalized text used for search and downstream applications.
- `source`: provenance object with page number, page label, character span, bounding box, and source Markdown file.
- `entities`: formulas, tables, figures, footnotes, or other extracted special entities attached to the node.
- `references`: inline references found inside the node.
- `correlations`: related entries from Annex IV or other correlation tables, where available.
- `confidence`: extraction confidence or quality signal.
- `issues`: linked issue IDs for items needing review.

Recommended issue fields:

- `id`
- `severity`
- `type`
- `source_page`
- `node_id`
- `description`
- `evidence`
- `status`

This gives the project a centralized place to track unresolved references, low-confidence formulas, uncertain table extraction, page reconstruction mismatches, and other human-review items.

## 5. Validation Strategy

Validation should combine deterministic code checks with LLM-assisted or human-in-the-loop review.

Code-based validation should cover:

- page coverage ratio;
- uniqueness and stability of node IDs;
- parent-child hierarchy consistency;
- article and annex count checks;
- text reconstruction diffs between extracted content and page-level source text;
- table and formula extraction coverage;
- reference extraction counts by status;
- coverage of parsed correlation-table rows from Annex IV;
- presence of provenance anchors for every logical node.

LLM-assisted or human review should focus on highlighted items, including:

- low-confidence formulas;
- complex or malformed tables;
- ambiguous references;
- unresolved references;
- pages with poor text reconstruction scores;
- nodes where the hierarchy parser made a non-obvious decision.

## 6. Expected Output

### 6.1. Data Parsing Pipeline

The pipeline should take the PDF as input and produce a structured JSON/JSONL representation with page references, hierarchy, cross-references, high-fidelity entities, and a centralized issue report. The core story is that we are converting a linear legal PDF into a richer representation where the legal structure is explicit and every important extracted item can still be traced back to the original page.

### 6.2. Page-Level Markdown Reference

For each page, the pipeline should produce a cleaned Markdown file that approximates the PDF page in plain text. This gives reviewers a readable fallback and helps debug extraction decisions, but it does not replace the canonical JSON model.

### 6.3. Application Layer

Once the structured data is available, we can build applications on top of it.

The first application is an interactive reader. Instead of reading plain extracted text, users can navigate through the hierarchy and cross-references. Expected features include clickable inline references, floating previews, jump-to-target navigation, collapsible sections, a table of contents, search, highlighted results, and a related-clauses side panel based on the reference graph.

The second application is a visualization tool. It should use the hierarchy and reference graph to help users explore relationships between parts, titles, chapters, sections, articles, paragraphs, annexes, and cross-referenced clauses.

## 7. Initial Implementation Milestones

1. Define the JSON schema and canonical ID grammar.
2. Build a small extraction prototype on representative pages, including pages with plain text, tables, formulas, footnotes, and dense cross-references.
3. Generate page-level Markdown and page-level JSON for the prototype pages.
4. Parse the hierarchy and produce `nodes.jsonl`.
5. Parse Annex IV correlation tables and produce `correlation-tables.jsonl`.
6. Run the second-pass reference extractor and produce `references.jsonl`.
7. Add deterministic validation checks and produce `issues.jsonl`.
8. Review the issue report, tune extraction rules, and then run the full-document parse.
