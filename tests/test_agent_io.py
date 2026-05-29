from pathlib import Path

from clean_parse_frtb.agent_io import merge_agent_results, prepare_agent_inputs
from clean_parse_frtb.io_utils import ensure_dir, write_json, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, Provenance


def test_prepare_agent_inputs_creates_tasks(tmp_path: Path) -> None:
    output = tmp_path
    write_jsonl(output / "issues.jsonl", [
        IssueRecord(
            id="issue-1",
            severity="warning",
            type="formula_extraction_low_confidence",
            source_page=1,
            entity_id="p0001-formula-001",
            description="Needs review",
        )
    ])
    pages = ensure_dir(output / "pages")
    write_json(
        pages / "page-0001.json",
        {
            "page_number": 1,
            "raw_text": "raw",
            "formulas": [{"id": "p0001-formula-001", "text": "K b raw"}],
        },
    )
    (pages / "page-0001.md").write_text("# page", encoding="utf-8")
    markitdown_pages = ensure_dir(output / "markitdown-pages")
    (markitdown_pages / "page-0001.md").write_text("# markitdown page", encoding="utf-8")
    write_jsonl(output / "nodes.jsonl", [
        NodeRecord(
            id="node-1",
            type="paragraph",
            label="1.",
            number="1",
            order=1,
            text_original="raw",
            text_clean="raw",
            source=Provenance(pages=[1], extraction_method="test"),
        )
    ])
    write_jsonl(output / "references.jsonl", [])
    tasks = prepare_agent_inputs(output, output / "issues.jsonl")
    assert len(tasks) == 1
    assert tasks[0].task_type == "parse_repair"
    assert tasks[0].inputs["page"]["markitdown_markdown"] == "# markitdown page"
    assert tasks[0].inputs["related_entity"]["id"] == "p0001-formula-001"
    assert tasks[0].inputs["related_nodes"][0]["id"] == "node-1"
    assert (output / "agent-inputs" / "tasks.jsonl").exists()


def test_merge_agent_results_writes_formula_enrichments(tmp_path: Path) -> None:
    write_jsonl(tmp_path / "issues.jsonl", [])
    results = ensure_dir(tmp_path / "agent-results")
    write_json(
        results / "result.json",
        {
            "task_id": "agent-task-1",
            "status": "needs_review",
            "findings": [],
            "proposed_issues": [],
            "proposed_formula_enrichments": [
                {
                    "id": "formula-enrichment-1",
                    "node_id": "node-1",
                    "entity_ids": ["p0001-formula-001"],
                    "source_block_ids": ["p0001-b0001"],
                    "source_page": 1,
                    "source": {"pages": [1], "extraction_method": "llm_formula_repair"},
                    "raw_text": "K b raw",
                    "latex": "K_b = 1",
                    "markdown": "$$K_b = 1$$",
                    "confidence": 0.8,
                    "method": "llm_candidate",
                }
            ],
            "proposed_patches": [],
        },
    )

    merged = merge_agent_results(tmp_path, results)
    enrichments = (tmp_path / "formula-enrichments.jsonl").read_text(encoding="utf-8")

    assert merged == []
    assert "formula-enrichment-1" in enrichments
