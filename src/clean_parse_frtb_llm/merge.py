from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_json, write_jsonl

from clean_parse_frtb_llm.schemas import LlmInputRecord, LlmResponseRecord, RegionParsePayload


def merge_outputs(llm_output: Path) -> dict[str, int]:
    inputs = {row["id"]: LlmInputRecord.model_validate(row) for row in read_jsonl(llm_output / "llm-inputs.jsonl")}
    nodes = []
    refs = []
    issues = []
    pages: dict[int, list[dict]] = {}
    for row in read_jsonl(llm_output / "llm-responses.jsonl"):
        response = LlmResponseRecord.model_validate(row)
        if response.status not in {"valid", "cached"}:
            continue
        record = inputs[response.input_id]
        payload = _read_payload(response)
        node = _candidate_node(record, response, payload)
        nodes.append(node)
        for idx, ref in enumerate(payload.references, start=1):
            refs.append(_candidate_reference(node, ref.model_dump(mode="json"), idx))
        for page_number in record.page_numbers:
            pages.setdefault(page_number, []).append(node)
    write_jsonl(llm_output / "llm-nodes.jsonl", nodes)
    write_jsonl(llm_output / "llm-references.jsonl", refs)
    write_jsonl(llm_output / "llm-formulas.jsonl", [])
    write_jsonl(llm_output / "llm-tables.jsonl", [])
    write_jsonl(llm_output / "llm-issues.jsonl", issues)
    _write_pages(llm_output, pages)
    return {"nodes": len(nodes), "references": len(refs), "issues": len(issues)}


def _candidate_node(
    record: LlmInputRecord, response: LlmResponseRecord, payload: RegionParsePayload
) -> dict:
    context = record.stage1_context
    return {
        "id": f"llm:{record.source_node_id}",
        "stage1_node_id": record.source_node_id,
        "type": context.get("node_type_hint"),
        "label": context.get("label"),
        "number": context.get("number"),
        "heading": context.get("heading_hint"),
        "text_visible": payload.visible_text,
        "text_clean": payload.clean_text,
        "source": {
            "pages": record.page_numbers,
            "snippets": record.source_snippet_ids,
            "bboxes": record.bboxes,
            "llm_input_id": record.id,
            "llm_response_id": response.id,
            "extraction_method": f"stage2_{response.provider}_llm",
        },
        "structure": [hint.model_dump(mode="json") for hint in payload.structure],
        "confidence": payload.quality.confidence,
        "issues": [],
    }


def _read_payload(response: LlmResponseRecord) -> RegionParsePayload:
    if response.parsed_payload_path:
        return RegionParsePayload.model_validate(read_json(Path(response.parsed_payload_path)))
    raw = read_json(Path(response.raw_response_path))
    payload = raw.get("payload") if isinstance(raw, dict) and "payload" in raw else raw
    return RegionParsePayload.model_validate(payload)


def _candidate_reference(node: dict, ref: dict, index: int) -> dict:
    return {
        "id": f"llm-ref-{index:04d}:{node['id']}",
        "source_node_id": node["id"],
        "stage1_source_node_id": node["stage1_node_id"],
        "source_text": ref["source_text"],
        "reference_type": ref["reference_type"],
        "target_hint": ref.get("target_hint"),
        "status": "unresolved",
        "confidence": ref.get("confidence", 0.5),
    }


def _write_pages(llm_output: Path, pages: dict[int, list[dict]]) -> None:
    pages_dir = llm_output / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    for page_number, nodes in sorted(pages.items()):
        write_json(pages_dir / f"page-{page_number:04d}.llm.json", {"page_number": page_number, "nodes": nodes})
        markdown = [f"# LLM Page {page_number:04d}"]
        for node in nodes:
            markdown.append(f"\n## {node['label']}\n\n{node['text_clean']}")
        (pages_dir / f"page-{page_number:04d}.llm.md").write_text(
            "\n".join(markdown) + "\n", encoding="utf-8"
        )
