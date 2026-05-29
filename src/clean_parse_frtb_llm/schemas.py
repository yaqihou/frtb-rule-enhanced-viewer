from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class LlmModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Stage1Summary(LlmModel):
    stage1_output: str
    document_id: str | None = None
    status: str
    counts: dict[str, int]
    validation_status: str | None = None
    checks: list[dict[str, Any]] = Field(default_factory=list)
    checksums: dict[str, str] = Field(default_factory=dict)


class LlmRunRecord(LlmModel):
    schema_version: str = "0.1.0-dev"
    run_id: str
    created_at: str
    stage1_output_path: str
    stage1_input_checksums: dict[str, str]
    orchestrator: str = "agent_harness"
    input_mode: str
    prompt_template_ids: list[str]
    schema_ids: list[str]
    agent_task_dir: str
    agent_result_dir: str
    counts: dict[str, int] = Field(default_factory=dict)
    status: str = "created"


class LlmInputRecord(LlmModel):
    id: str
    document_id: str
    stage1_run_id: str | None = None
    source_node_id: str
    source_snippet_ids: list[str]
    page_numbers: list[int]
    bboxes: list[list[float]]
    input_mode: str
    input_asset_paths: list[str] = Field(default_factory=list)
    stage1_context: dict[str, Any]
    neighbor_snippet_ids: list[str] = Field(default_factory=list)
    prompt_template_id: str
    schema_id: str
    input_sha256: str
    status: Literal["ready", "skipped", "error"] = "ready"
    issues: list[str] = Field(default_factory=list)


class StructureHint(LlmModel):
    type: str
    label: str
    number: str | None = None
    heading: str | None = None
    local_text_span: list[int | None] = Field(default_factory=lambda: [0, None])
    confidence: float = 0.9


class ReferenceCandidate(LlmModel):
    source_text: str
    reference_type: str = "unknown"
    local_text_span: list[int | None] = Field(default_factory=lambda: [None, None])
    target_hint: str | None = None
    confidence: float = 0.5


class RegionQuality(LlmModel):
    confidence: float = 0.9
    missing_or_uncertain_text: bool = False
    notes: list[str] = Field(default_factory=list)


class RegionParsePayload(LlmModel):
    region_kind: str
    visible_text: str
    clean_text: str
    structure: list[StructureHint] = Field(default_factory=list)
    references: list[ReferenceCandidate] = Field(default_factory=list)
    formulas: list[dict[str, Any]] = Field(default_factory=list)
    tables: list[dict[str, Any]] = Field(default_factory=list)
    footnotes: list[dict[str, Any]] = Field(default_factory=list)
    quality: RegionQuality = Field(default_factory=RegionQuality)


class LlmResponseRecord(LlmModel):
    id: str
    input_id: str
    input_sha256: str
    model: str
    provider: str
    created_at: str
    raw_response_path: str
    parsed_payload_path: str | None = None
    status: Literal[
        "valid", "schema_invalid", "json_invalid", "retry_exhausted", "blocked", "cached", "skipped"
    ]
    attempt_count: int = 1
    usage: dict[str, Any] = Field(default_factory=dict)
    latency_ms: int = 0
    issues: list[str] = Field(default_factory=list)


class ParserTaskRecord(LlmModel):
    task_id: str
    parser_agent: str
    instructions_file: str
    input: LlmInputRecord
    expected_response_schema: dict[str, Any]


class ParserResultRecord(LlmModel):
    task_id: str
    input_id: str
    input_sha256: str
    status: Literal["valid", "needs_review", "rejected", "error"]
    payload: RegionParsePayload | None = None
    issues: list[str] = Field(default_factory=list)
    confidence: float | None = None
    notes: list[str] = Field(default_factory=list)


class LlmValidationSummary(LlmModel):
    schema_version: str = "0.1.0-dev"
    status: Literal["pass", "warning", "fail"]
    metrics: dict[str, Any]
    checks: list[dict[str, Any]]
    issue_counts: dict[str, int]


class LlmComparisonSummary(LlmModel):
    schema_version: str = "0.1.0-dev"
    status: Literal["pass", "warning", "fail"]
    metrics: dict[str, Any]
    checks: list[dict[str, Any]]
