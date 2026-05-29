from __future__ import annotations

from typer.testing import CliRunner

from clean_parse_frtb_llm.cli import app


def test_stage2_cli_help() -> None:
    result = CliRunner().invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "inspect-stage1" in result.output
    assert "run-all" in result.output


def test_inspect_config_uses_redacted_settings(monkeypatch) -> None:
    monkeypatch.setenv("FRTB_LLM_SKIP_DOTENV", "1")
    monkeypatch.setenv("FRTB_LLM_AGENT_RESULT_DIR", "custom-results")

    result = CliRunner().invoke(app, ["inspect-config"])

    assert result.exit_code == 0
    assert "custom-results" in result.output
