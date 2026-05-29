from __future__ import annotations

from pathlib import Path

import typer
from rich import print as rprint

from clean_parse_frtb.agent_io import merge_agent_results, prepare_agent_inputs
from clean_parse_frtb.constants import DEFAULT_OUTPUT, DEFAULT_PDF
from clean_parse_frtb.correlations import build_correlations
from clean_parse_frtb.document import write_document_record
from clean_parse_frtb.entities import export_entities
from clean_parse_frtb.enrichments import merge_formula_enrichments
from clean_parse_frtb.extraction import extract_pages, inspect_pdf, parse_page_selection
from clean_parse_frtb.hierarchy import build_nodes
from clean_parse_frtb.html_app import build_review_report, build_viewer
from clean_parse_frtb.io_utils import clean_output, read_jsonl, write_jsonl
from clean_parse_frtb.markitdown_probe import build_markitdown_pages
from clean_parse_frtb.markdown import build_markdown_for_output
from clean_parse_frtb.references import build_references
from clean_parse_frtb.snippets import build_geometry_snippets
from clean_parse_frtb.validation import validate_output

app = typer.Typer(no_args_is_help=True, help="Parse consolidated EU FRTB rules from PDF.")


@app.command("inspect-source")
def inspect_source(pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True)) -> None:
    """Inspect the source PDF."""
    rprint(inspect_pdf(pdf))


@app.command("extract-pages")
def extract_pages_command(
    pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True),
    pages: str = typer.Option("all"),
    output: Path = typer.Option(DEFAULT_OUTPUT),
) -> None:
    """Extract page-level JSON artifacts from the PDF."""
    page_count = inspect_pdf(pdf)["page_count"]
    selected = parse_page_selection(pages, page_count) if pages != "prototype" else _prototype_pages(page_count)
    records = extract_pages(pdf, output, selected)
    rprint({"pages_extracted": len(records), "output": str(output / "pages")})


@app.command("build-markdown")
def build_markdown_command(output: Path = typer.Option(DEFAULT_OUTPUT)) -> None:
    """Build page Markdown from page JSON artifacts."""
    issues = build_markdown_for_output(output)
    _append_issues(output, issues)
    rprint({"markdown_issues": len(issues)})


@app.command("build-nodes")
def build_nodes_command(output: Path = typer.Option(DEFAULT_OUTPUT)) -> None:
    """Build logical nodes from page records."""
    nodes, issues = build_nodes(output)
    _append_issues(output, issues)
    rprint({"nodes": len(nodes), "issues": len(issues)})


@app.command("build-entities")
def build_entities_command(output: Path = typer.Option(DEFAULT_OUTPUT)) -> None:
    """Export entity artifacts and entity issues."""
    issues = export_entities(output)
    _append_issues(output, issues)
    rprint({"entity_issues": len(issues)})


@app.command("build-correlations")
def build_correlations_command(output: Path = typer.Option(DEFAULT_OUTPUT)) -> None:
    """Build Annex/correlation records."""
    rows, issues = build_correlations(output)
    _append_issues(output, issues)
    rprint({"correlations": len(rows), "issues": len(issues)})


@app.command("build-references")
def build_references_command(output: Path = typer.Option(DEFAULT_OUTPUT)) -> None:
    """Build inline reference records."""
    refs, issues = build_references(output)
    _append_issues(output, issues)
    rprint({"references": len(refs), "issues": len(issues)})


@app.command("build-snippets")
def build_snippets_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True),
) -> None:
    """Build geometry-first PDF snippet anchors."""
    snippets = build_geometry_snippets(output, pdf)
    rprint({"snippets": len(snippets), "path": str(output / "snippets.jsonl")})


@app.command("validate")
def validate_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True),
) -> None:
    """Validate generated artifacts."""
    summary, _ = validate_output(output, pdf)
    write_document_record(output, pdf, summary)
    rprint(summary.model_dump(mode="json"))


@app.command("prepare-agent-inputs")
def prepare_agent_inputs_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    issues: Path = typer.Option(DEFAULT_OUTPUT / "issues.jsonl"),
    target: str = typer.Option("selected"),
) -> None:
    """Prepare structured harness inputs for repo-local LLM agent definitions."""
    tasks = prepare_agent_inputs(output, issues, target)
    rprint({"agent_tasks": len(tasks), "path": str(output / "agent-inputs")})


@app.command("merge-agent-results")
def merge_agent_results_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    agent_results: Path = typer.Option(DEFAULT_OUTPUT / "agent-results"),
) -> None:
    """Merge proposed issue records from harness agent results."""
    merged = merge_agent_results(output, agent_results)
    rprint({"merged_issues": len(merged)})


@app.command("merge-formula-enrichments")
def merge_formula_enrichments_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    enrichments: Path = typer.Option(..., exists=True, readable=True),
) -> None:
    """Merge reviewed LLM/manual formula enrichments into the output overlay layer."""
    merged = merge_formula_enrichments(output, enrichments)
    rprint({"formula_enrichments": len(merged), "path": str(output / "formula-enrichments.jsonl")})


@app.command("build-viewer")
def build_viewer_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    destination: Path | None = typer.Option(None),
    mode: str = typer.Option("dev", help="Viewer mode: dev or prod."),
) -> None:
    """Build a standalone interactive HTML viewer from parser output."""
    path = build_viewer(output, destination, mode)
    rprint({"viewer": str(path)})


@app.command("build-review-report")
def build_review_report_command(
    output: Path = typer.Option(DEFAULT_OUTPUT),
    destination: Path | None = typer.Option(None),
    limit: int = typer.Option(500, min=1),
) -> None:
    """Build a standalone HTML human review request report."""
    path = build_review_report(output, destination, limit)
    rprint({"review_report": str(path)})


@app.command("probe-markitdown")
def probe_markitdown_command(
    pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True),
    pages: str = typer.Option(..., help="Comma-separated pages/ranges to convert with MarkItDown."),
    output: Path = typer.Option(DEFAULT_OUTPUT),
) -> None:
    """Generate optional MarkItDown page Markdown for extraction comparison."""
    page_count = inspect_pdf(pdf)["page_count"]
    selected = parse_page_selection(pages, page_count)
    generated = build_markitdown_pages(pdf, output, selected)
    rprint({"markitdown_pages": len(generated), "paths": [str(path) for path in generated]})


@app.command("run-all")
def run_all(
    pdf: Path = typer.Option(DEFAULT_PDF, exists=True, readable=True),
    output: Path = typer.Option(DEFAULT_OUTPUT),
    pages: str = typer.Option("all"),
    clean: bool = typer.Option(False, "--clean/--no-clean"),
) -> None:
    """Run the dev parser pipeline end-to-end."""
    if clean:
        clean_output(output)
    page_count = inspect_pdf(pdf)["page_count"]
    selected = parse_page_selection(pages, page_count) if pages != "prototype" else _prototype_pages(page_count)
    extracted = extract_pages(pdf, output, selected)
    issues = []
    issues.extend(build_markdown_for_output(output))
    write_jsonl(output / "formula-enrichments.jsonl", [])
    issues.extend(export_entities(output))
    _, hierarchy_issues = build_nodes(output)
    issues.extend(hierarchy_issues)
    _, correlation_issues = build_correlations(output)
    issues.extend(correlation_issues)
    _, reference_issues = build_references(output)
    issues.extend(reference_issues)
    build_geometry_snippets(output, pdf)
    _append_issues(output, issues)
    summary, _ = validate_output(output, pdf if pages == "all" else None)
    write_document_record(output, pdf, summary)
    rprint(
        {
            "pages_extracted": len(extracted),
            "validation_status": summary.status,
            "output": str(output),
        }
    )


def _append_issues(output: Path, issues: list) -> None:
    existing = read_jsonl(output / "issues.jsonl")
    seen = {row["id"] for row in existing if "id" in row}
    new = [issue for issue in issues if issue.id not in seen]
    write_jsonl(output / "issues.jsonl", [*existing, *new])


def _prototype_pages(page_count: int) -> list[int]:
    candidates = [1, 2, 10, 25, 50, 100, 150, page_count - 5, page_count - 2, page_count]
    return sorted({page for page in candidates if 1 <= page <= page_count})
