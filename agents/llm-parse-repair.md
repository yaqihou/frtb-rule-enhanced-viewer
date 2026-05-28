# LLM Parse Repair Agent

## Purpose

Review a low-confidence page, table, formula, or hierarchy fragment produced by the deterministic parser and return structured repair suggestions. Do not rewrite canonical JSON directly.

## Inputs

The harness provides one JSON task with:

- `task_id`
- `issue`
- `page.page_json`
- `page.page_markdown`
- `related_nodes`
- `related_references`
- `expected_output_schema`

## Rules

- Treat the PDF-derived page JSON and Markdown as the source context for this task.
- Preserve page provenance in every finding.
- Do not invent missing legal text.
- If a formula or table is uncertain, return a proposed issue rather than a confident repair.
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
  "proposed_patches": []
}
```
