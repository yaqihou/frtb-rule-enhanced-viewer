from __future__ import annotations

from pathlib import Path

from clean_parse_frtb.io_utils import read_json, read_jsonl, write_json

from clean_parse_frtb_llm.schemas import LlmComparisonSummary


def compare_outputs(stage1_output: Path, llm_output: Path, comparison_output: Path) -> LlmComparisonSummary:
    comparison_output.mkdir(parents=True, exist_ok=True)
    stage1_validation = read_json(stage1_output / "validation-summary.json")
    llm_validation = read_json(llm_output / "llm-validation-summary.json")
    llm_nodes = read_jsonl(llm_output / "llm-nodes.jsonl")
    stage1_node_ids = {node["id"] for node in read_jsonl(stage1_output / "nodes.jsonl")}
    covered = [node for node in llm_nodes if node.get("stage1_node_id") in stage1_node_ids]
    checks = [
        {
            "name": "llm_nodes_map_to_stage1_nodes",
            "status": "pass" if len(covered) == len(llm_nodes) else "fail",
            "severity": "critical",
        }
    ]
    summary = LlmComparisonSummary(
        status="pass" if all(check["status"] == "pass" for check in checks) else "fail",
        metrics={
            "stage1_node_count": stage1_validation.get("metrics", {}).get("node_count", 0),
            "stage2_node_count": llm_validation.get("metrics", {}).get("node_count", 0),
            "stage1_reference_count": stage1_validation.get("metrics", {}).get("reference_count", 0),
            "stage2_reference_count": llm_validation.get("metrics", {}).get("reference_count", 0),
            "covered_stage1_node_count": len(covered),
        },
        checks=checks,
    )
    write_json(llm_output / "llm-comparison-summary.json", summary)
    write_json(comparison_output / "llm-comparison-summary.json", summary)
    return summary
