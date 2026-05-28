from pathlib import Path

from clean_parse_frtb.html_app import build_review_report, build_viewer
from clean_parse_frtb.io_utils import write_json, write_jsonl
from clean_parse_frtb.models import IssueRecord, NodeRecord, Provenance, ReferenceRecord


def _sample_output(path: Path) -> None:
    doc = {"document_id": "eu:575-2013:2026-06-26", "counts": {"nodes": 2}}
    nodes = [
        NodeRecord(
            id="eu:575-2013:2026-06-26",
            type="document",
            label="Document",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id="eu:575-2013:2026-06-26:article-4",
            type="article",
            label="Article 4",
            heading="Definitions",
            number="4",
            parent_id="eu:575-2013:2026-06-26",
            order=1,
            text_original="See Article 5.",
            text_clean="See Article 5.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
    ]
    refs = [
        ReferenceRecord(
            id="ref-1",
            source_node_id="eu:575-2013:2026-06-26:article-4",
            source_text="Article 5",
            normalized_text="article 5",
            reference_type="article",
            target_id=None,
            status="unresolved",
            confidence=0.2,
            source=Provenance(pages=[1], extraction_method="test"),
        )
    ]
    issues = [
        IssueRecord(
            id="issue-1",
            severity="warning",
            type="unresolved_reference",
            source_page=1,
            node_id="eu:575-2013:2026-06-26:article-4",
            reference_id="ref-1",
            description="Reference is unresolved.",
        )
    ]
    write_json(path / "document.json", doc)
    write_jsonl(path / "nodes.jsonl", nodes)
    write_jsonl(path / "references.jsonl", refs)
    write_jsonl(path / "issues.jsonl", issues)


def test_build_viewer_html(tmp_path: Path) -> None:
    _sample_output(tmp_path)
    destination = build_viewer(tmp_path)
    html = destination.read_text(encoding="utf-8")
    assert "EU FRTB Rules" in html
    assert "app-data" in html
    assert "Article 4" in html


def test_build_review_report_html(tmp_path: Path) -> None:
    _sample_output(tmp_path)
    destination = build_review_report(tmp_path, limit=10)
    html = destination.read_text(encoding="utf-8")
    assert "Review Request Report" in html
    assert "Reference is unresolved" in html
    assert "Human-in-the-loop validation" in html
