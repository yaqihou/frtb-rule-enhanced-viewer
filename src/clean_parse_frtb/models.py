from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class FRTBModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextBlock(FRTBModel):
    id: str
    text: str
    bbox: list[float]
    block_no: int
    line_count: int = 0
    confidence: float = 1.0


class EntityCandidate(FRTBModel):
    id: str
    type: Literal["table", "formula", "figure", "footnote"]
    text: str = ""
    bbox: list[float] | None = None
    confidence: float = 0.5
    source_block_ids: list[str] = Field(default_factory=list)
    asset_path: str | None = None
    snippet_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class PageRecord(FRTBModel):
    page_index: int
    page_number: int
    page_label: str | None = None
    width: float
    height: float
    rotation: int
    text_blocks: list[TextBlock]
    tables: list[EntityCandidate] = Field(default_factory=list)
    formulas: list[EntityCandidate] = Field(default_factory=list)
    figures: list[EntityCandidate] = Field(default_factory=list)
    footnotes: list[EntityCandidate] = Field(default_factory=list)
    raw_text: str
    markdown_path: str
    issues: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)


class ProvenanceSpan(FRTBModel):
    page_number: int
    block_ids: list[str] = Field(default_factory=list)
    char_start: int | None = None
    char_end: int | None = None
    bbox: list[float] | None = None
    bbox_units: str = "pdf_points"
    coordinate_origin: str = "top_left"


class Provenance(FRTBModel):
    pages: list[int]
    page_spans: list[ProvenanceSpan] = Field(default_factory=list)
    snippets: list[str] = Field(default_factory=list)
    source_markdown: list[str] = Field(default_factory=list)
    source_page_json: list[str] = Field(default_factory=list)
    extraction_method: str


class GeometrySnippetRecord(FRTBModel):
    id: str
    kind: Literal["node", "table", "formula", "figure", "footnote", "issue_evidence", "page_region"]
    source_node_id: str | None = None
    entity_id: str | None = None
    issue_id: str | None = None
    source_pdf: str
    source_pdf_checksum: str | None = None
    page_number: int
    page_index: int
    page_width: float
    page_height: float
    page_rotation: int
    bbox: list[float]
    bbox_units: str = "pdf_points"
    coordinate_origin: Literal["top_left", "bottom_left"] = "top_left"
    raw_bbox: list[float] | None = None
    raw_coordinate_origin: str | None = None
    text_block_ids: list[str] = Field(default_factory=list)
    line_ids: list[str] = Field(default_factory=list)
    char_spans: list[dict[str, int | None]] = Field(default_factory=list)
    highlight_padding_points: float = 4.0
    viewer_hint: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 1.0
    issues: list[str] = Field(default_factory=list)


class NodeRecord(FRTBModel):
    id: str
    type: str
    label: str
    number: str | None = None
    heading: str | None = None
    path: list[str] = Field(default_factory=list)
    parent_id: str | None = None
    child_ids: list[str] = Field(default_factory=list)
    order: int
    text_original: str
    text_clean: str
    text_render: str = ""
    source: Provenance
    entities: list[str] = Field(default_factory=list)
    references: list[str] = Field(default_factory=list)
    correlations: list[str] = Field(default_factory=list)
    confidence: float = 1.0
    issues: list[str] = Field(default_factory=list)


class ReferenceRecord(FRTBModel):
    id: str
    source_node_id: str
    source_text: str
    source_start: int | None = None
    source_end: int | None = None
    normalized_text: str
    reference_type: str
    target_candidates: list[dict[str, Any]] = Field(default_factory=list)
    target_id: str | None = None
    target_external: dict[str, Any] | None = None
    status: Literal["resolved_internal", "external_unresolved", "ambiguous", "unresolved"]
    confidence: float
    source: Provenance | dict[str, Any]
    issues: list[str] = Field(default_factory=list)


class CorrelationRecord(FRTBModel):
    id: str
    table_id: str
    annex_id: str | None = None
    row_index: int
    current_reference: str
    current_node_id: str | None = None
    legacy_reference: str
    legacy_act: dict[str, Any] = Field(default_factory=dict)
    source: Provenance
    confidence: float = 0.5
    issues: list[str] = Field(default_factory=list)


class FormulaEnrichmentRecord(FRTBModel):
    id: str
    node_id: str
    entity_ids: list[str] = Field(default_factory=list)
    source_block_ids: list[str] = Field(default_factory=list)
    source_page: int
    source: Provenance
    raw_text: str
    latex: str
    markdown: str
    explanation: str | None = None
    confidence: float
    method: Literal["llm_candidate", "llm_reviewed", "manual_reviewed"]
    status: Literal["candidate", "reviewed", "accepted", "rejected"] = "candidate"
    issues: list[str] = Field(default_factory=list)


class IssueRecord(FRTBModel):
    id: str
    severity: Literal["info", "warning", "error", "critical"]
    type: str
    source_page: int | None = None
    node_id: str | None = None
    entity_id: str | None = None
    reference_id: str | None = None
    description: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    status: Literal["open", "reviewed", "accepted", "fixed", "wont_fix"] = "open"


class DocumentRecord(FRTBModel):
    schema_version: str
    document_id: str
    source_pdf: dict[str, Any]
    supporting_sources: list[dict[str, Any]] = Field(default_factory=list)
    pipeline: dict[str, Any]
    outputs: dict[str, str]
    counts: dict[str, Any]
    validation: dict[str, Any] = Field(default_factory=dict)


class ValidationSummary(FRTBModel):
    schema_version: str
    status: Literal["pass", "warning", "fail"]
    metrics: dict[str, Any]
    checks: list[dict[str, Any]]
    issue_counts: dict[str, int]


class AgentTask(FRTBModel):
    id: str
    task_type: Literal["parse_repair", "validation_review"]
    instructions_file: str
    inputs: dict[str, Any]
    expected_output_schema: dict[str, Any]


class AgentResult(FRTBModel):
    task_id: str
    status: Literal["accepted", "needs_review", "rejected"]
    findings: list[dict[str, Any]] = Field(default_factory=list)
    proposed_issues: list[IssueRecord] = Field(default_factory=list)
    proposed_formula_enrichments: list[FormulaEnrichmentRecord] = Field(default_factory=list)
    proposed_patches: list[dict[str, Any]] = Field(default_factory=list)
