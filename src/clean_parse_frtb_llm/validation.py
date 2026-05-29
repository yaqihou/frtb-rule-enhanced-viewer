from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_json

from clean_parse_frtb_llm.schemas import LlmValidationSummary


def validate_llm_output(llm_output: Path) -> LlmValidationSummary:
    checks = []
    for name in ["llm-run.json"]:
        checks.append(_json_check(llm_output / name, name))
    for name in [
        "llm-inputs.jsonl",
        "llm-responses.jsonl",
        "llm-nodes.jsonl",
        "llm-references.jsonl",
        "llm-formulas.jsonl",
        "llm-tables.jsonl",
        "llm-issues.jsonl",
    ]:
        checks.append(_jsonl_check(llm_output / name, name))
    nodes = read_jsonl(llm_output / "llm-nodes.jsonl")
    responses = read_jsonl(llm_output / "llm-responses.jsonl")
    checks.append(_unique_check(nodes))
    checks.append(_provenance_check(nodes))
    checks.append(_response_status_check(responses))
    status = "pass" if all(check["status"] == "pass" for check in checks) else "fail"
    summary = LlmValidationSummary(
        status=status,
        metrics={
            "input_count": len(read_jsonl(llm_output / "llm-inputs.jsonl")),
            "response_count": len(responses),
            "node_count": len(nodes),
            "reference_count": len(read_jsonl(llm_output / "llm-references.jsonl")),
            "formula_count": len(read_jsonl(llm_output / "llm-formulas.jsonl")),
            "table_count": len(read_jsonl(llm_output / "llm-tables.jsonl")),
        },
        checks=checks,
        issue_counts={"info": 0, "warning": 0, "error": 0, "critical": 0},
    )
    write_json(llm_output / "llm-validation-summary.json", summary)
    return summary


def _json_check(path: Path, name: str) -> dict:
    try:
        read_json(path)
    except Exception as exc:
        return {"name": f"json_parseable:{name}", "status": "fail", "severity": "critical", "error": str(exc)}
    return {"name": f"json_parseable:{name}", "status": "pass", "severity": "critical"}


def _jsonl_check(path: Path, name: str) -> dict:
    try:
        read_jsonl(path)
    except Exception as exc:
        return {"name": f"jsonl_parseable:{name}", "status": "fail", "severity": "critical", "error": str(exc)}
    return {"name": f"jsonl_parseable:{name}", "status": "pass", "severity": "critical"}


def _unique_check(nodes: list[dict]) -> dict:
    ids = [node.get("id") for node in nodes]
    status = "pass" if len(ids) == len(set(ids)) else "fail"
    return {"name": "unique_llm_node_ids", "status": status, "severity": "critical"}


def _provenance_check(nodes: list[dict]) -> dict:
    status = "pass" if all(node.get("source", {}).get("snippets") for node in nodes) else "fail"
    return {"name": "llm_provenance_coverage", "status": status, "severity": "error"}


def _response_status_check(responses: list[dict]) -> dict:
    status = "pass" if all(row.get("status") in {"valid", "cached"} for row in responses) else "fail"
    return {"name": "llm_response_status", "status": status, "severity": "error"}
