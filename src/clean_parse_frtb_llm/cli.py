from __future__ import annotations

from pathlib import Path

import typer
from rich import print as rprint

from clean_parse_frtb_llm.comparison import compare_outputs
from clean_parse_frtb_llm.config import load_settings
from clean_parse_frtb_llm.input_builder import build_inputs as build_stage2_inputs
from clean_parse_frtb_llm.merge import merge_outputs
from clean_parse_frtb_llm.region_runner import run_regions as run_stage2_regions
from clean_parse_frtb_llm.stage1_loader import load_stage1_artifacts
from clean_parse_frtb_llm.validation import validate_llm_output

app = typer.Typer(no_args_is_help=True, help="Run Stage 2 LLM parsing over Stage 1 FRTB outputs.")


@app.command("inspect-config")
def inspect_config() -> None:
    """Print redacted Stage 2 LLM configuration."""
    settings = load_settings()
    rprint(settings.redacted())


@app.command("inspect-stage1")
def inspect_stage1(stage1_output: Path = typer.Option(Path("output"))) -> None:
    """Inspect Stage 1 output artifacts for Stage 2 readiness."""
    artifacts = load_stage1_artifacts(stage1_output)
    rprint(artifacts.summary().model_dump(mode="json"))


@app.command("build-inputs")
def build_inputs(
    stage1_output: Path = typer.Option(Path("output")),
    llm_output: Path = typer.Option(Path("output-llm-prototype")),
    pages: str = typer.Option("prototype"),
) -> None:
    """Build Stage 2 LLM input records from Stage 1 artifacts."""
    settings = load_settings()
    inputs = build_stage2_inputs(stage1_output, llm_output, pages, settings)
    rprint({"llm_output": str(llm_output), "inputs": len(inputs), "status": "inputs_built"})


@app.command("run-regions")
def run_regions(
    llm_output: Path = typer.Option(Path("output-llm-prototype")),
    inputs: Path = typer.Option(Path("output-llm-prototype/llm-inputs.jsonl")),
    resume: bool = typer.Option(False, "--resume/--no-resume"),
) -> None:
    """Ingest harness parser results or run the offline mock parser."""
    settings = load_settings()
    responses = run_stage2_regions(llm_output, inputs, settings, resume)
    rprint({"llm_output": str(llm_output), "responses": len(responses), "status": "regions_run"})


@app.command("merge")
def merge(llm_output: Path = typer.Option(Path("output-llm-prototype"))) -> None:
    """Merge valid region payloads into candidate Stage 2 outputs."""
    counts = merge_outputs(llm_output)
    rprint({"llm_output": str(llm_output), "counts": counts, "status": "merged"})


@app.command("validate")
def validate(llm_output: Path = typer.Option(Path("output-llm-prototype"))) -> None:
    """Validate candidate Stage 2 outputs."""
    summary = validate_llm_output(llm_output)
    rprint(summary.model_dump(mode="json"))


@app.command("compare")
def compare(
    stage1_output: Path = typer.Option(Path("output")),
    llm_output: Path = typer.Option(Path("output-llm-prototype")),
    comparison_output: Path = typer.Option(Path("output-comparison")),
) -> None:
    """Compare Stage 2 candidate outputs against Stage 1 baseline."""
    summary = compare_outputs(stage1_output, llm_output, comparison_output)
    rprint(summary.model_dump(mode="json"))


@app.command("run-all")
def run_all(
    stage1_output: Path = typer.Option(Path("output")),
    llm_output: Path = typer.Option(Path("output-llm-full")),
    pages: str = typer.Option("all"),
    resume: bool = typer.Option(False, "--resume/--no-resume"),
) -> None:
    """Run the Stage 2 pipeline end to end."""
    settings = load_settings()
    inputs_path = llm_output / "llm-inputs.jsonl"
    inputs = build_stage2_inputs(stage1_output, llm_output, pages, settings)
    responses = run_stage2_regions(llm_output, inputs_path, settings, resume)
    merge_counts = merge_outputs(llm_output)
    validation_summary = validate_llm_output(llm_output)
    rprint(
        {
            "llm_output": str(llm_output),
            "inputs": len(inputs),
            "responses": len(responses),
            "merge_counts": merge_counts,
            "validation_status": validation_summary.status,
            "status": "complete",
        }
    )
