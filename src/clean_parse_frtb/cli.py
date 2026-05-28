from __future__ import annotations

from pathlib import Path

import typer

app = typer.Typer(no_args_is_help=True, help="Parse consolidated EU FRTB rules from PDF.")


@app.command("inspect-source")
def inspect_source(pdf: Path = typer.Option(..., exists=True, readable=True)) -> None:
    """Inspect the source PDF."""
    typer.echo(f"source: {pdf}")


@app.command("run-all")
def run_all(
    pdf: Path = typer.Option(..., exists=True, readable=True),
    output: Path = typer.Option(Path("output")),
) -> None:
    """Placeholder until the parser pipeline is implemented."""
    typer.echo(f"would parse {pdf} into {output}")
