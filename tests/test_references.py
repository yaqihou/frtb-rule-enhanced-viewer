from pathlib import Path

from clean_parse_frtb.io_utils import write_jsonl
from clean_parse_frtb.models import NodeRecord, Provenance
from clean_parse_frtb.references import build_references


def test_reference_resolution_internal(tmp_path: Path) -> None:
    nodes = [
        NodeRecord(
            id="eu:575-2013:2026-06-26",
            type="document",
            label="doc",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id="eu:575-2013:2026-06-26:article-4",
            type="article",
            label="Article 4",
            number="4",
            parent_id="eu:575-2013:2026-06-26",
            order=1,
            text_original="Definitions",
            text_clean="Definitions",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id="eu:575-2013:2026-06-26:article-5",
            type="article",
            label="Article 5",
            number="5",
            parent_id="eu:575-2013:2026-06-26",
            order=2,
            text_original="See Article 4.",
            text_clean="See Article 4.",
            source=Provenance(pages=[2], extraction_method="test"),
        ),
    ]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)
    refs, issues = build_references(tmp_path)
    assert refs[0].status == "resolved_internal"
    assert refs[0].target_id == "eu:575-2013:2026-06-26:article-4"
    assert issues == []
