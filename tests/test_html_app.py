from pathlib import Path

from clean_parse_frtb.html_app import build_review_report, build_viewer
from clean_parse_frtb.io_utils import write_json, write_jsonl
from clean_parse_frtb.models import (
    FormulaEnrichmentRecord,
    GeometrySnippetRecord,
    IssueRecord,
    NodeRecord,
    Provenance,
    ReferenceRecord,
)


def _sample_output(path: Path) -> None:
    doc = {
        "document_id": "eu:575-2013:2026-06-26",
        "source_pdf": {"path": "data/original/EU-2026-06-16.pdf", "page_count": 1},
        "counts": {"nodes": 2},
    }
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
            id="eu:575-2013:2026-06-26:title-1",
            type="title",
            label="TITLE I",
            heading="Subject matter",
            number="I",
            parent_id="eu:575-2013:2026-06-26",
            path=["eu:575-2013:2026-06-26"],
            order=1,
            text_original="Subject matter",
            text_clean="Subject matter",
            source=Provenance(
                pages=[1],
                snippets=["snippet:node:title-1:p0001:01"],
                extraction_method="test",
            ),
        ),
        NodeRecord(
            id="eu:575-2013:2026-06-26:article-4",
            type="article",
            label="Article 4",
            heading="Definitions",
            number="4",
            parent_id="eu:575-2013:2026-06-26:title-1",
            path=["eu:575-2013:2026-06-26", "eu:575-2013:2026-06-26:title-1"],
            order=2,
            text_original="See Article 5.",
            text_clean="See Article 5.",
            text_render="See Article 5.",
            source=Provenance(
                pages=[1],
                snippets=["snippet:node:article-4:p0001:01"],
                extraction_method="test",
            ),
        ),
        NodeRecord(
            id="eu:575-2013:2026-06-26:article-5",
            type="article",
            label="Article 5",
            heading="Target",
            number="5",
            parent_id="eu:575-2013:2026-06-26:title-1",
            path=["eu:575-2013:2026-06-26", "eu:575-2013:2026-06-26:title-1"],
            order=3,
            text_original="Target.",
            text_clean="Target.",
            text_render="Target.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
    ]
    snippets = [
        GeometrySnippetRecord(
            id="snippet:node:title-1:p0001:01",
            kind="node",
            source_node_id="eu:575-2013:2026-06-26:title-1",
            source_pdf="data/original/EU-2026-06-16.pdf",
            page_number=1,
            page_index=0,
            page_width=595,
            page_height=842,
            page_rotation=0,
            bbox=[72, 100, 300, 140],
        ),
        GeometrySnippetRecord(
            id="snippet:node:article-4:p0001:01",
            kind="node",
            source_node_id="eu:575-2013:2026-06-26:article-4",
            source_pdf="data/original/EU-2026-06-16.pdf",
            page_number=1,
            page_index=0,
            page_width=595,
            page_height=842,
            page_rotation=0,
            bbox=[72, 150, 420, 220],
        ),
    ]
    nodes[0].child_ids = ["eu:575-2013:2026-06-26:title-1"]
    nodes[1].child_ids = ["eu:575-2013:2026-06-26:article-4", "eu:575-2013:2026-06-26:article-5"]
    refs = [
        ReferenceRecord(
            id="ref-1",
            source_node_id="eu:575-2013:2026-06-26:article-4",
            source_text="Article 5",
            source_start=4,
            source_end=13,
            normalized_text="article 5",
            reference_type="article",
            target_id="eu:575-2013:2026-06-26:article-5",
            target_candidates=[
                {"id": "eu:575-2013:2026-06-26:article-5", "score": 0.55}
            ],
            status="resolved_internal",
            confidence=0.85,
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
    enrichments = [
        FormulaEnrichmentRecord(
            id="formula-enrichment-1",
            node_id="eu:575-2013:2026-06-26:article-4",
            entity_ids=["p0001-formula-001"],
            source_block_ids=["p0001-b0001"],
            source_page=1,
            source=Provenance(pages=[1], extraction_method="llm_formula_repair"),
            raw_text="K b raw",
            latex="K_b = 1",
            markdown="$$K_b = 1$$",
            confidence=0.8,
            method="llm_candidate",
        )
    ]
    write_json(path / "document.json", doc)
    write_jsonl(path / "nodes.jsonl", nodes)
    write_jsonl(path / "snippets.jsonl", snippets)
    write_jsonl(path / "references.jsonl", refs)
    write_jsonl(path / "formula-enrichments.jsonl", enrichments)
    write_jsonl(path / "issues.jsonl", issues)


def test_build_viewer_html(tmp_path: Path) -> None:
    _sample_output(tmp_path)
    destination = build_viewer(tmp_path)
    html = destination.read_text(encoding="utf-8")
    assert "EU FRTB Rules" in html
    assert "app-data" in html
    assert "Article 4" in html
    assert "TITLE I Subject matter > Article 4 Definitions" in html
    assert "candidate-list" in html
    assert "LLM Formula Enrichment" in html
    assert "$$K_b = 1$$" in html
    assert "tex-svg.js" in html
    assert "formula-math" in html
    assert 'inlineMath:[["\\\\(","\\\\)"]]' in html
    assert "Original PDF" in html
    assert "PDF-first review" in html
    assert "splitHandle" in html
    assert "--pdf-width:56%" in html
    assert "pdfjs-dist" in html
    assert "Show in PDF" in html
    assert "Outgoing References" in html
    assert "Incoming References" in html
    assert "candidate-link" in html
    assert "Related Clauses" not in html
    assert "snippet:node:article-4:p0001:01" in html


def test_build_production_viewer_uses_inline_links(tmp_path: Path) -> None:
    _sample_output(tmp_path)
    destination = build_viewer(tmp_path, mode="prod")
    html = destination.read_text(encoding="utf-8")

    assert "interactive-viewer-prod.html" in str(destination)
    assert "Production viewer" in html
    assert "inline-ref" in html
    assert "const IS_PROD=true" in html


def test_build_review_report_html(tmp_path: Path) -> None:
    _sample_output(tmp_path)
    destination = build_review_report(tmp_path, limit=10)
    html = destination.read_text(encoding="utf-8")
    assert "Review Request Report" in html
    assert "Reference is unresolved" in html
    assert "Human-in-the-loop validation" in html
