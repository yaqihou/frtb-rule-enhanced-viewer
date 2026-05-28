from pathlib import Path

from clean_parse_frtb.agent_io import prepare_agent_inputs
from clean_parse_frtb.io_utils import write_jsonl
from clean_parse_frtb.models import IssueRecord


def test_prepare_agent_inputs_creates_tasks(tmp_path: Path) -> None:
    output = tmp_path
    write_jsonl(output / "issues.jsonl", [
        IssueRecord(
            id="issue-1",
            severity="warning",
            type="formula_extraction_low_confidence",
            source_page=None,
            description="Needs review",
        )
    ])
    write_jsonl(output / "nodes.jsonl", [])
    write_jsonl(output / "references.jsonl", [])
    tasks = prepare_agent_inputs(output, output / "issues.jsonl")
    assert len(tasks) == 1
    assert tasks[0].task_type == "parse_repair"
    assert (output / "agent-inputs" / "tasks.jsonl").exists()
