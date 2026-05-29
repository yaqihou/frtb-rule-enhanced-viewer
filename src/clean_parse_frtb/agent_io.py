from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import ensure_dir, read_json, read_jsonl, write_json, write_jsonl
from clean_parse_frtb.models import AgentTask, FormulaEnrichmentRecord, IssueRecord


AGENT_RESULT_SCHEMA = {
    "type": "object",
    "required": [
        "task_id",
        "status",
        "findings",
        "proposed_issues",
        "proposed_formula_enrichments",
        "proposed_patches",
    ],
    "properties": {
        "task_id": {"type": "string"},
        "status": {"enum": ["accepted", "needs_review", "rejected"]},
        "findings": {"type": "array", "items": {"type": "object"}},
        "proposed_issues": {"type": "array", "items": {"type": "object"}},
        "proposed_formula_enrichments": {"type": "array", "items": {"type": "object"}},
        "proposed_patches": {"type": "array", "items": {"type": "object"}},
    },
}


def prepare_agent_inputs(output: Path, issues_path: Path, target: str = "selected") -> list[AgentTask]:
    agent_inputs = ensure_dir(output / "agent-inputs")
    issues = [IssueRecord.model_validate(row) for row in read_jsonl(issues_path)]
    if target == "selected":
        selected = [issue for issue in issues if issue.severity in {"warning", "error", "critical"}]
    else:
        selected = issues
    tasks: list[AgentTask] = []
    nodes = read_jsonl(output / "nodes.jsonl")
    references = read_jsonl(output / "references.jsonl")
    for issue in selected[:100]:
        page_payload = None
        if issue.source_page:
            page_json = output / "pages" / f"page-{issue.source_page:04d}.json"
            page_md = output / "pages" / f"page-{issue.source_page:04d}.md"
            markitdown_md = output / "markitdown-pages" / f"page-{issue.source_page:04d}.md"
            page_payload = {
                "page_json": read_json(page_json) if page_json.exists() else None,
                "page_markdown": page_md.read_text(encoding="utf-8") if page_md.exists() else None,
                "markitdown_markdown": markitdown_md.read_text(encoding="utf-8")
                if markitdown_md.exists()
                else None,
            }
        related_nodes = [node for node in nodes if node.get("id") == issue.node_id][:5]
        related_entity = _find_entity(output, issue.entity_id, issue.source_page)
        if not related_nodes and related_entity:
            related_nodes = _nodes_for_entity_page(nodes, issue.source_page)
        task_type = "parse_repair" if "formula" in issue.type or "table" in issue.type else "validation_review"
        instruction = "agents/llm-parse-repair.md" if task_type == "parse_repair" else "agents/llm-validation-review.md"
        task = AgentTask(
            id=f"agent-task-{len(tasks) + 1:05d}",
            task_type=task_type,  # type: ignore[arg-type]
            instructions_file=instruction,
            inputs={
                "issue": issue.model_dump(mode="json"),
                "page": page_payload,
                "related_nodes": related_nodes,
                "related_entity": related_entity,
                "related_references": [
                    ref for ref in references if ref.get("id") == issue.reference_id
                ][:5],
            },
            expected_output_schema=AGENT_RESULT_SCHEMA,
        )
        tasks.append(task)
        write_json(agent_inputs / f"{task.id}.json", task)
    write_jsonl(agent_inputs / "tasks.jsonl", tasks)
    return tasks


def merge_agent_results(output: Path, agent_results: Path) -> list[IssueRecord]:
    merged: list[IssueRecord] = []
    existing = [IssueRecord.model_validate(row) for row in read_jsonl(output / "issues.jsonl")]
    seen = {issue.id for issue in existing}
    enrichments = [
        FormulaEnrichmentRecord.model_validate(row)
        for row in read_jsonl(output / "formula-enrichments.jsonl")
    ]
    enrichment_by_id = {record.id: record for record in enrichments}
    for result_path in sorted(agent_results.glob("*.json")):
        result = read_json(result_path)
        for proposed in result.get("proposed_issues", []):
            issue = IssueRecord.model_validate(proposed)
            if issue.id not in seen:
                merged.append(issue)
                seen.add(issue.id)
        for proposed in result.get("proposed_formula_enrichments", []):
            record = FormulaEnrichmentRecord.model_validate(proposed)
            enrichment_by_id[record.id] = record
    write_jsonl(output / "issues.jsonl", [*existing, *merged])
    write_jsonl(
        output / "formula-enrichments.jsonl",
        sorted(enrichment_by_id.values(), key=lambda record: (record.source_page, record.node_id, record.id)),
    )
    return merged


def _find_entity(output: Path, entity_id: str | None, source_page: int | None) -> dict | None:
    if not entity_id or not source_page:
        return None
    page_json = output / "pages" / f"page-{source_page:04d}.json"
    if not page_json.exists():
        return None
    page = read_json(page_json)
    for key in ("formulas", "tables", "figures", "footnotes"):
        for entity in page.get(key, []):
            if entity.get("id") == entity_id:
                return entity
    return None


def _nodes_for_entity_page(nodes: list[dict], source_page: int | None) -> list[dict]:
    if source_page is None:
        return []
    page_nodes = [
        node
        for node in nodes
        if source_page in node.get("source", {}).get("pages", [])
        and node.get("type") in {"article", "paragraph", "point", "subpoint"}
    ]
    return page_nodes[:10]
