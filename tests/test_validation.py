from pathlib import Path

from clean_parse_frtb.io_utils import write_json, write_jsonl
from clean_parse_frtb.models import FormulaEnrichmentRecord, NodeRecord, Provenance
from clean_parse_frtb.validation import validate_output


def test_validation_reports_path_and_label_errors(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    article_id = f"{doc_id}:article-4"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            child_ids=[article_id],
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=article_id,
            type="article",
            label="Article Four",
            number="4",
            parent_id=doc_id,
            path=[],
            order=1,
            text_original="Definitions",
            text_clean="Definitions",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
    ]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)
    write_jsonl(tmp_path / "references.jsonl", [])
    write_jsonl(tmp_path / "snippets.jsonl", [])
    write_jsonl(tmp_path / "correlation-tables.jsonl", [])
    write_jsonl(tmp_path / "issues.jsonl", [])

    summary, issues = validate_output(tmp_path)
    failed_checks = {check["name"] for check in summary.checks if check["status"] == "fail"}

    assert summary.status == "warning"
    assert "node_path_consistency" in failed_checks
    assert "node_label_id_consistency" in failed_checks
    assert any(issue.id == "issue-validation-node_path_consistency" for issue in issues)
    assert any(issue.id == "issue-validation-node_label_id_consistency" for issue in issues)


def test_validation_accepts_formula_enrichment(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    node_id = f"{doc_id}:article-325f:paragraph-7"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            child_ids=[node_id],
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=node_id,
            type="paragraph",
            label="7.",
            number="7",
            parent_id=doc_id,
            path=[doc_id],
            order=1,
            text_original="Formula text",
            text_clean="Formula text",
            source=Provenance(pages=[474], extraction_method="test"),
        ),
    ]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)
    write_jsonl(tmp_path / "references.jsonl", [])
    write_jsonl(tmp_path / "snippets.jsonl", [])
    write_jsonl(tmp_path / "correlation-tables.jsonl", [])
    write_jsonl(tmp_path / "issues.jsonl", [])
    write_jsonl(tmp_path / "formula-enrichments.jsonl", [
        FormulaEnrichmentRecord(
            id="formula-enrichment-p0474-formula-008",
            node_id=node_id,
            entity_ids=["p0474-formula-008"],
            source_block_ids=["p0474-b0012"],
            source_page=474,
            source=Provenance(pages=[474], extraction_method="llm_formula_repair"),
            raw_text="K b raw",
            latex="K_b = 1",
            markdown="$$K_b = 1$$",
            confidence=0.8,
            method="llm_candidate",
        )
    ])
    pages = tmp_path / "pages"
    pages.mkdir()
    write_json(pages / "page-0474.json", {"page_number": 474})

    summary, _ = validate_output(tmp_path)
    checks = {check["name"]: check["status"] for check in summary.checks}

    assert checks["formula_enrichment_integrity"] == "pass"
