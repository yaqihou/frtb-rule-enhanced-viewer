# LLM Validation Review Agent

## Purpose

Review deterministic validation findings and decide whether they represent parser defects, acceptable dev-version limitations, or candidates for a follow-up parsing pass.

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

- Deterministic validation results are authoritative unless the task evidence proves a false positive.
- Keep unresolved or ambiguous references visible; do not suppress them just because they are expected.
- Report whether the issue should be fixed by parser code, agent-assisted repair, or manual legal review.
- Every finding must include source page, node, entity, or reference anchors when available.
- Do not propose broad schema changes from a single issue.

## Output

Return only JSON matching the task's `expected_output_schema`:

```json
{
  "task_id": "agent-task-00001",
  "status": "needs_review",
  "findings": [
    {
      "type": "validation_triage",
      "source_page": 12,
      "confidence": 0.7,
      "recommendation": "Keep issue open for final multi-pass parse."
    }
  ],
  "proposed_issues": [],
  "proposed_patches": []
}
```
