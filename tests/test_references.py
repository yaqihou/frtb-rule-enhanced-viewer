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
    assert refs[0].source_start == 4
    assert refs[0].source_end == 13
    assert issues == []


def test_relative_paragraph_reference_prefers_same_article(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    article_2 = f"{doc_id}:article-2"
    article_325g = f"{doc_id}:article-325g"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=article_2,
            type="article",
            label="Article 2",
            number="2",
            parent_id=doc_id,
            path=[doc_id],
            order=1,
            text_original="Scope",
            text_clean="Scope",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=f"{article_2}:paragraph-2",
            type="paragraph",
            label="2.",
            number="2",
            parent_id=article_2,
            path=[doc_id, article_2],
            order=2,
            text_original="Global earlier paragraph.",
            text_clean="Global earlier paragraph.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=article_325g,
            type="article",
            label="Article 325g",
            number="325g",
            parent_id=doc_id,
            path=[doc_id],
            order=3,
            text_original="Sensitivities",
            text_clean="Sensitivities",
            source=Provenance(pages=[474], extraction_method="test"),
        ),
        NodeRecord(
            id=f"{article_325g}:paragraph-2",
            type="paragraph",
            label="2.",
            number="2",
            parent_id=article_325g,
            path=[doc_id, article_325g],
            order=4,
            text_original="Local target paragraph.",
            text_clean="Local target paragraph.",
            source=Provenance(pages=[474], extraction_method="test"),
        ),
        NodeRecord(
            id=f"{article_325g}:paragraph-3",
            type="paragraph",
            label="3.",
            number="3",
            parent_id=article_325g,
            path=[doc_id, article_325g],
            order=5,
            text_original="Calculate the value in accordance with paragraph 2.",
            text_clean="Calculate the value in accordance with paragraph 2.",
            source=Provenance(pages=[474], extraction_method="test"),
        ),
    ]
    nodes[0].child_ids = [article_2, article_325g]
    nodes[1].child_ids = [f"{article_2}:paragraph-2"]
    nodes[3].child_ids = [f"{article_325g}:paragraph-2", f"{article_325g}:paragraph-3"]

    write_jsonl(tmp_path / "nodes.jsonl", nodes)
    refs, issues = build_references(tmp_path)

    assert refs[0].status == "resolved_internal"
    assert refs[0].target_id == f"{article_325g}:paragraph-2"
    assert refs[0].target_candidates[0]["reason"] == "same_article"
    assert issues == []


def test_reference_resolution_skips_resolved_self_reference(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    article_id = f"{doc_id}:article-248"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=article_id,
            type="article",
            label="Article 248",
            number="248",
            parent_id=doc_id,
            path=[doc_id],
            order=1,
            text_original="Article 248\nExposure Value",
            text_clean="Article 248 Exposure Value",
            text_render="Article 248\nExposure Value",
            source=Provenance(pages=[338], extraction_method="test"),
        ),
    ]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)

    refs, issues = build_references(tmp_path)

    assert refs == []
    assert issues == []


def test_article_paragraph_reference_is_single_inline_reference(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    article_4 = f"{doc_id}:article-4"
    paragraph_1 = f"{article_4}:paragraph-1"
    article_5 = f"{doc_id}:article-5"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=article_4,
            type="article",
            label="Article 4",
            number="4",
            parent_id=doc_id,
            path=[doc_id],
            order=1,
            text_original="Definitions",
            text_clean="Definitions",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=paragraph_1,
            type="paragraph",
            label="1.",
            number="1",
            parent_id=article_4,
            path=[doc_id, article_4],
            order=2,
            text_original="Definitions paragraph.",
            text_clean="Definitions paragraph.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=article_5,
            type="article",
            label="Article 5",
            number="5",
            parent_id=doc_id,
            path=[doc_id],
            order=3,
            text_original="See Article 4(1).",
            text_clean="See Article 4(1).",
            source=Provenance(pages=[2], extraction_method="test"),
        ),
    ]
    nodes[0].child_ids = [article_4, article_5]
    nodes[1].child_ids = [paragraph_1]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)

    refs, issues = build_references(tmp_path)

    assert len(refs) == 1
    assert refs[0].source_text == "Article 4(1)"
    assert refs[0].reference_type == "article_paragraph"
    assert refs[0].target_id == paragraph_1
    assert refs[0].source_start == 4
    assert refs[0].source_end == 16
    assert issues == []


def test_point_of_article_paragraph_reference_is_single_inline_reference(tmp_path: Path) -> None:
    doc_id = "eu:575-2013:2026-06-26"
    article_4 = f"{doc_id}:article-4"
    paragraph_1 = f"{article_4}:paragraph-1"
    point_1 = f"{paragraph_1}:point-1"
    article_5 = f"{doc_id}:article-5"
    nodes = [
        NodeRecord(
            id=doc_id,
            type="document",
            label="doc",
            order=0,
            text_original="",
            text_clean="",
            source=Provenance(pages=[], extraction_method="test"),
        ),
        NodeRecord(
            id=article_4,
            type="article",
            label="Article 4",
            number="4",
            parent_id=doc_id,
            path=[doc_id],
            order=1,
            text_original="Definitions",
            text_clean="Definitions",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=paragraph_1,
            type="paragraph",
            label="1.",
            number="1",
            parent_id=article_4,
            path=[doc_id, article_4],
            child_ids=[point_1],
            order=2,
            text_original="Definitions paragraph.",
            text_clean="Definitions paragraph.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=point_1,
            type="point",
            label="(1)",
            number="1",
            parent_id=paragraph_1,
            path=[doc_id, article_4, paragraph_1],
            order=3,
            text_original="Credit institution definition.",
            text_clean="Credit institution definition.",
            source=Provenance(pages=[1], extraction_method="test"),
        ),
        NodeRecord(
            id=article_5,
            type="article",
            label="Article 5",
            number="5",
            parent_id=doc_id,
            path=[doc_id],
            order=4,
            text_original="See point (1) of Article 4(1).",
            text_clean="See point (1) of Article 4(1).",
            source=Provenance(pages=[2], extraction_method="test"),
        ),
    ]
    nodes[0].child_ids = [article_4, article_5]
    nodes[1].child_ids = [paragraph_1]
    write_jsonl(tmp_path / "nodes.jsonl", nodes)

    refs, issues = build_references(tmp_path)

    assert len(refs) == 1
    assert refs[0].source_text == "point (1) of Article 4(1)"
    assert refs[0].reference_type == "point_article_paragraph"
    assert refs[0].target_id == point_1
    assert refs[0].source_start == 4
    assert refs[0].source_end == 29
    assert issues == []
