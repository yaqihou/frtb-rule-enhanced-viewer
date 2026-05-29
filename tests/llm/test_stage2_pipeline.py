from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_json, write_jsonl
from clean_parse_frtb_llm.comparison import compare_outputs
from clean_parse_frtb_llm.config import LlmSettings
from clean_parse_frtb_llm.input_builder import build_inputs
from clean_parse_frtb_llm.merge import merge_outputs
from clean_parse_frtb_llm.region_runner import run_regions
from clean_parse_frtb_llm.schemas import ParserResultRecord, RegionParsePayload
from clean_parse_frtb_llm.stage1_loader import load_stage1_artifacts
from clean_parse_frtb_llm.validation import validate_llm_output


def test_stage1_loader_summarizes_required_artifacts(tmp_path: Path) -> None:
    stage1_output = _stage1_fixture(tmp_path / "stage1")

    artifacts = load_stage1_artifacts(stage1_output)
    summary = artifacts.summary()

    assert summary.status == "ready"
    assert summary.document_id == "eu:575-2013:2026-06-26"
    assert summary.counts["nodes"] == 4
    assert summary.counts["snippets"] == 2
    assert set(summary.checksums) == {
        "document.json",
        "nodes.jsonl",
        "references.jsonl",
        "snippets.jsonl",
        "issues.jsonl",
        "validation-summary.json",
    }


def test_prototype_pipeline_builds_article_115_and_325_candidates(tmp_path: Path) -> None:
    stage1_output = _stage1_fixture(tmp_path / "stage1")
    llm_output = tmp_path / "llm"
    settings = _settings(tmp_path)

    inputs = build_inputs(stage1_output, llm_output, "prototype", settings)
    responses = run_regions(llm_output, llm_output / "llm-inputs.jsonl", settings, resume=False)
    merge_counts = merge_outputs(llm_output)
    validation = validate_llm_output(llm_output)
    comparison = compare_outputs(stage1_output, llm_output, tmp_path / "comparison")

    assert [record.source_node_id for record in inputs] == [
        "eu:575-2013:2026-06-26:article-115",
        "eu:575-2013:2026-06-26:article-325",
    ]
    assert [record.status for record in responses] == ["valid", "valid"]
    assert merge_counts == {"nodes": 2, "references": 4, "issues": 0}
    assert validation.status == "pass"
    assert comparison.status == "pass"

    llm_nodes = read_jsonl(llm_output / "llm-nodes.jsonl")
    assert {node["number"] for node in llm_nodes} == {"115", "325"}
    assert all(node["source"]["snippets"] for node in llm_nodes)
    assert read_json(llm_output / "llm-validation-summary.json")["metrics"]["node_count"] == 2
    assert (llm_output / settings.agent_task_dir / "tasks.jsonl").exists()


def test_pipeline_ingests_harness_parser_result(tmp_path: Path) -> None:
    stage1_output = _stage1_fixture(tmp_path / "stage1")
    llm_output = tmp_path / "llm"
    settings = _settings(tmp_path)
    inputs = build_inputs(stage1_output, llm_output, "articles:325", settings)
    result_dir = llm_output / settings.agent_result_dir
    result_dir.mkdir(parents=True)
    payload = RegionParsePayload(
        region_kind="legal_text",
        visible_text="Article 325 visible text",
        clean_text="Article 325 clean text",
        structure=[],
        references=[],
    )
    write_json(
        result_dir / "parser-task-00001.json",
        ParserResultRecord(
            task_id="parser-task-00001",
            input_id=inputs[0].id,
            input_sha256=inputs[0].input_sha256,
            status="valid",
            payload=payload,
            confidence=0.95,
        ),
    )

    responses = run_regions(llm_output, llm_output / "llm-inputs.jsonl", settings, resume=False)
    merge_counts = merge_outputs(llm_output)

    assert [response.provider for response in responses] == ["agent_harness"]
    assert responses[0].parsed_payload_path is not None
    assert merge_counts == {"nodes": 1, "references": 0, "issues": 0}


def _settings(tmp_path: Path) -> LlmSettings:
    return LlmSettings(
        input_mode="text_with_bbox",
        orchestrator="agent_harness",
        agent_task_dir=tmp_path / "agent-tasks",
        agent_result_dir=tmp_path / "agent-results",
        verbose=False,
    )


def _stage1_fixture(root: Path) -> Path:
    pages = root / "pages"
    pages.mkdir(parents=True)
    write_json(pages / "page-0168.json", {"page_number": 168})
    write_json(pages / "page-0464.json", {"page_number": 464})
    (pages / "page-0168.md").write_text("# Page 168\n", encoding="utf-8")
    (pages / "page-0464.md").write_text("# Page 464\n", encoding="utf-8")

    write_json(
        root / "document.json",
        {
            "document_id": "eu:575-2013:2026-06-26",
            "pipeline": {"run_id": "stage1-test"},
        },
    )
    write_jsonl(root / "nodes.jsonl", _stage1_nodes())
    write_jsonl(root / "references.jsonl", [])
    write_jsonl(root / "snippets.jsonl", _stage1_snippets())
    write_jsonl(root / "issues.jsonl", [])
    write_json(
        root / "validation-summary.json",
        {
            "status": "pass",
            "metrics": {"node_count": 4, "reference_count": 0, "page_json_count": 2},
            "checks": [{"name": "fixture", "status": "pass", "severity": "critical"}],
        },
    )
    return root


def _stage1_nodes() -> list[dict]:
    return [
        {
            "id": "eu:575-2013:2026-06-26:article-115",
            "type": "article",
            "label": "Article 115",
            "number": "115",
            "heading": "Exposures to regional governments or local authorities",
            "child_ids": ["eu:575-2013:2026-06-26:article-115:paragraph-1"],
            "source": {"snippets": ["snippet:node:article-115:p0168:01"]},
            "text_clean": "Article 115 text refers to Article 464.",
            "text_original": "Article 115 text refers to Article 464.",
        },
        {
            "id": "eu:575-2013:2026-06-26:article-115:paragraph-1",
            "type": "paragraph",
            "label": "1.",
            "number": "1",
            "child_ids": [],
            "text_clean": "Paragraph evidence for Article 115.",
        },
        {
            "id": "eu:575-2013:2026-06-26:article-325",
            "type": "article",
            "label": "Article 325",
            "number": "325",
            "heading": "Approaches for calculating own funds requirements for market risk",
            "child_ids": ["eu:575-2013:2026-06-26:article-325:paragraph-1"],
            "source": {"snippets": ["snippet:node:article-325:p0464:01"]},
            "text_clean": "Article 325 text refers to Article 337.",
            "text_original": "Article 325 text refers to Article 337.",
        },
        {
            "id": "eu:575-2013:2026-06-26:article-325:paragraph-1",
            "type": "paragraph",
            "label": "1.",
            "number": "1",
            "child_ids": [],
            "text_clean": "Paragraph evidence for Article 325.",
        },
    ]


def _stage1_snippets() -> list[dict]:
    return [
        {
            "id": "snippet:node:article-115:p0168:01",
            "source_node_id": "eu:575-2013:2026-06-26:article-115",
            "page_number": 168,
            "bbox": [10.0, 20.0, 30.0, 40.0],
        },
        {
            "id": "snippet:node:article-325:p0464:01",
            "source_node_id": "eu:575-2013:2026-06-26:article-325",
            "page_number": 464,
            "bbox": [50.0, 60.0, 70.0, 80.0],
        },
    ]
