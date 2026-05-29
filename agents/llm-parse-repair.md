# LLM Parse Repair Agent

## Purpose

Review a low-confidence page, table, formula, or hierarchy fragment produced by the deterministic parser and return structured repair suggestions. Do not rewrite canonical JSON directly.

## Inputs

The harness provides one JSON task with:

- `task_id`
- `issue`
- `page.page_json`
- `page.page_markdown`
- `page.markitdown_markdown`, when the optional `probe-markitdown` comparison artifact exists
- `related_nodes`
- `related_entity`, when the issue targets a formula/table candidate
- `related_references`
- `expected_output_schema`

## Rules

- Treat the PDF-derived page JSON and Markdown as the source context for this task.
- If `page.markitdown_markdown` is present, compare it against `page.page_markdown` for formula/table reconstruction quality and cite which source supports the proposed repair.
- Preserve page provenance in every finding.
- Do not invent missing legal text.
- If a formula or table is uncertain, return a proposed issue rather than a confident repair.
- For formula repair, prefer a `proposed_formula_enrichments` record over a text patch. Preserve the raw extraction in `raw_text` and put corrected mathematical notation in both `latex` and display-ready `markdown`.
- Suggested patches must be small and address one field or entity at a time.
- Do not change canonical IDs unless the issue is explicitly about duplicate or malformed IDs.

## Output

Return only JSON matching the task's `expected_output_schema`:

```json
{
  "task_id": "agent-task-00001",
  "status": "needs_review",
  "findings": [
    {
      "type": "formula_repair",
      "source_page": 1,
      "entity_id": "p0001-formula-001",
      "confidence": 0.42,
      "description": "Formula text appears fragmented; keep as issue for manual review."
    }
  ],
  "proposed_issues": [],
  "proposed_formula_enrichments": [
    {
      "id": "formula-enrichment-p0474-formula-008",
      "node_id": "eu:575-2013:2026-06-26:article-325f:paragraph-7",
      "entity_ids": ["p0474-formula-008"],
      "source_block_ids": ["p0474-b0017", "p0474-b0015", "p0474-b0012", "p0474-b0014", "p0474-b0013", "p0474-b0016"],
      "source_page": 474,
      "source": {
        "pages": [474],
        "page_spans": [],
        "source_markdown": ["output/pages/page-0474.md"],
        "source_page_json": ["output/pages/page-0474.json"],
        "extraction_method": "llm_formula_repair"
      },
      "raw_text": "raw OCR/PDF text used for the repair",
      "latex": "K_b = \\sqrt{\\max\\left(0, \\sum_k WS_k^2 + \\sum_{k\\ne l} \\rho_{kl} WS_k WS_l\\right)}",
      "markdown": "$$K_b = \\sqrt{\\max\\left(0, \\sum_k WS_k^2 + \\sum_{k\\ne l} \\rho_{kl} WS_k WS_l\\right)}$$",
      "explanation": "Reconstructed from the paragraph 7 formula and accompanying prose stating the square-root quantity is floored at zero.",
      "confidence": 0.82,
      "method": "llm_candidate",
      "status": "candidate",
      "issues": []
    }
  ],
  "proposed_patches": []
}
```
