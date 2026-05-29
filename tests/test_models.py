from clean_parse_frtb.models import GeometrySnippetRecord, IssueRecord, NodeRecord, Provenance


def test_node_record_serializes_required_fields() -> None:
    node = NodeRecord(
        id="eu:575-2013:2026-06-26:article-4",
        type="article",
        label="Article 4",
        number="4",
        order=1,
        text_original="Definitions",
        text_clean="Definitions",
        source=Provenance(pages=[1], extraction_method="test"),
    )
    data = node.model_dump(mode="json")
    assert data["id"].endswith("article-4")
    assert data["source"]["pages"] == [1]


def test_issue_record_defaults_open() -> None:
    issue = IssueRecord(
        id="issue-1",
        severity="warning",
        type="validation_failure",
        description="Example",
    )
    assert issue.status == "open"


def test_geometry_snippet_record_serializes_pdf_anchor() -> None:
    snippet = GeometrySnippetRecord(
        id="snippet:node:article-4:p0001:01",
        kind="node",
        source_node_id="eu:575-2013:2026-06-26:article-4",
        source_pdf="data/original/EU-2026-06-16.pdf",
        page_number=1,
        page_index=0,
        page_width=595,
        page_height=842,
        page_rotation=0,
        bbox=[72, 100, 300, 160],
    )
    data = snippet.model_dump(mode="json")
    assert data["coordinate_origin"] == "top_left"
    assert data["bbox_units"] == "pdf_points"
    assert data["source_node_id"].endswith("article-4")
