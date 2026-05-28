from clean_parse_frtb.models import IssueRecord, NodeRecord, Provenance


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
