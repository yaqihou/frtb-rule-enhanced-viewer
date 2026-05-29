from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_json, write_jsonl

from clean_parse_frtb_llm.config import LlmSettings
from clean_parse_frtb_llm.schemas import (
    LlmInputRecord,
    LlmResponseRecord,
    ParserResultRecord,
    ReferenceCandidate,
    RegionParsePayload,
    RegionQuality,
    StructureHint,
)


def run_regions(llm_output: Path, inputs_path: Path, settings: LlmSettings, resume: bool) -> list[LlmResponseRecord]:
    input_rows = [LlmInputRecord.model_validate(row) for row in read_jsonl(inputs_path)]
    result_dir = llm_output / settings.agent_result_dir
    if result_dir.exists() and any(result_dir.glob("*.json")):
        responses = ingest_agent_results(llm_output, input_rows, result_dir)
        write_jsonl(llm_output / "llm-responses.jsonl", responses)
        return responses
    existing = _existing_valid_responses(llm_output) if resume else {}
    responses: list[LlmResponseRecord] = []
    for record in input_rows:
        cached = existing.get(record.id)
        if cached and cached.input_sha256 == record.input_sha256:
            responses.append(cached.model_copy(update={"status": "cached"}))
            continue
        responses.append(_run_mock_region(record, llm_output, settings))
    write_jsonl(llm_output / "llm-responses.jsonl", responses)
    return responses


def ingest_agent_results(
    llm_output: Path, inputs: list[LlmInputRecord], result_dir: Path
) -> list[LlmResponseRecord]:
    by_id = {record.id: record for record in inputs}
    responses: list[LlmResponseRecord] = []
    payload_dir = llm_output / "parsed-payloads"
    for result_path in sorted(result_dir.glob("*.json")):
        result = ParserResultRecord.model_validate(read_json(result_path))
        record = by_id.get(result.input_id)
        if record is None:
            continue
        if result.input_sha256 != record.input_sha256:
            responses.append(_error_response(record, result_path, "input hash mismatch"))
            continue
        parsed_payload_path = None
        status = "valid" if result.status == "valid" and result.payload is not None else "schema_invalid"
        if status == "valid" and result.payload is not None:
            parsed_payload_path = payload_dir / f"{_safe_id(record.id)}.json"
            write_json(parsed_payload_path, result.payload)
        responses.append(
            LlmResponseRecord(
                id=f"llm-response:{record.id.removeprefix('llm-input:')}",
                input_id=record.id,
                input_sha256=record.input_sha256,
                model="agent-harness",
                provider="agent_harness",
                created_at=datetime.now(UTC).isoformat(),
                raw_response_path=str(result_path),
                parsed_payload_path=str(parsed_payload_path) if parsed_payload_path else None,
                status=status,
                issues=result.issues,
            )
        )
    return responses


def _error_response(record: LlmInputRecord, result_path: Path, issue: str) -> LlmResponseRecord:
    return LlmResponseRecord(
        id=f"llm-response:{record.id.removeprefix('llm-input:')}",
        input_id=record.id,
        input_sha256=record.input_sha256,
        model="agent-harness",
        provider="agent_harness",
        created_at=datetime.now(UTC).isoformat(),
        raw_response_path=str(result_path),
        status="schema_invalid",
        issues=[issue],
    )


def _run_mock_region(
    record: LlmInputRecord, llm_output: Path, settings: LlmSettings
) -> LlmResponseRecord:
    started = perf_counter()
    payload = _mock_payload(record)
    raw_dir = llm_output / settings.agent_result_dir / "mock-raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{_safe_id(record.id)}.json"
    write_json(raw_path, payload)
    return LlmResponseRecord(
        id=f"llm-response:{record.id.removeprefix('llm-input:')}",
        input_id=record.id,
        input_sha256=record.input_sha256,
        model="mock-agent-harness",
        provider="mock_agent_harness",
        created_at=datetime.now(UTC).isoformat(),
        raw_response_path=str(raw_path),
        status="valid",
        usage={"input_tokens": 0, "output_tokens": 0},
        latency_ms=int((perf_counter() - started) * 1000),
    )


def _mock_payload(record: LlmInputRecord) -> RegionParsePayload:
    context = record.stage1_context
    text = context.get("text_clean") or context.get("text_original") or ""
    structure = [
        StructureHint(
            type=str(context.get("node_type_hint") or "unknown"),
            label=str(context.get("label") or ""),
            number=context.get("number"),
            heading=context.get("heading_hint"),
            local_text_span=[0, len(text)],
            confidence=0.95,
        )
    ]
    for child in context.get("children", []):
        child_text = child.get("text_clean", "")
        structure.append(
            StructureHint(
                type=str(child.get("type") or "unknown"),
                label=str(child.get("label") or ""),
                number=child.get("number"),
                local_text_span=[None, None],
                confidence=0.9 if child_text else 0.75,
            )
        )
    references = _simple_reference_candidates(text)
    return RegionParsePayload(
        region_kind="legal_text",
        visible_text=text,
        clean_text=text,
        structure=structure,
        references=references,
        quality=RegionQuality(confidence=0.9, notes=["offline mock parser from Stage 1 evidence"]),
    )


def _simple_reference_candidates(text: str) -> list[ReferenceCandidate]:
    import re

    refs = []
    for match in re.finditer(r"Article\s+[0-9]+[a-zA-Z]*", text):
        refs.append(
            ReferenceCandidate(
                source_text=match.group(0),
                reference_type="article",
                local_text_span=[match.start(), match.end()],
                target_hint=match.group(0),
                confidence=0.75,
            )
        )
    return refs


def _existing_valid_responses(llm_output: Path) -> dict[str, LlmResponseRecord]:
    responses = {}
    for row in read_jsonl(llm_output / "llm-responses.jsonl"):
        response = LlmResponseRecord.model_validate(row)
        if response.status in {"valid", "cached"}:
            responses[response.input_id] = response
    return responses


def _safe_id(value: str) -> str:
    return value.replace(":", "-").replace("/", "-")
