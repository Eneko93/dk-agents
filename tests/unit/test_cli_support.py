"""CLI safety and debuggability: clean errors, no locals in tracebacks, scrubbed logs."""

import json

import pytest
import structlog
import typer
from typer.testing import CliRunner

from dk_agents.cli import app
from dk_agents.errors import DkError
from dk_agents.shared import log as logging_setup
from dk_agents.shared.cli_support import friendly_errors, new_app


def test_apps_never_show_locals_in_tracebacks() -> None:
    assert new_app("x").pretty_exceptions_show_locals is False
    assert app.pretty_exceptions_show_locals is False


def test_dk_errors_become_one_line_messages(monkeypatch) -> None:
    monkeypatch.delenv("DK_DEBUG", raising=False)

    @friendly_errors
    def boom() -> None:
        raise DkError("budget cap reached")

    with pytest.raises(typer.Exit) as exc:
        boom()
    assert exc.value.exit_code == 1


def test_debug_mode_keeps_the_traceback(monkeypatch) -> None:
    monkeypatch.setenv("DK_DEBUG", "1")

    @friendly_errors
    def boom() -> None:
        raise DkError("budget cap reached")

    with pytest.raises(DkError):
        boom()


def test_other_exceptions_are_not_swallowed(monkeypatch) -> None:
    monkeypatch.delenv("DK_DEBUG", raising=False)

    @friendly_errors
    def bug() -> None:
        raise KeyError("a real bug")

    with pytest.raises(KeyError):
        bug()


def test_export_before_approval_is_a_clean_error(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DK_DEBUG", raising=False)
    runner = CliRunner()
    no_report = runner.invoke(app, ["demo", "--export"])
    assert no_report.exit_code == 1
    assert "Error: No demo report yet" in no_report.output

    assert runner.invoke(app, ["demo"]).exit_code == 0
    unapproved = runner.invoke(app, ["demo", "--export"])
    assert unapproved.exit_code == 1
    assert "Error: No approval for this exact demo_report" in unapproved.output
    assert "Traceback" not in no_report.output + unapproved.output


def test_log_scrubber_masks_secrets(capsys) -> None:
    logging_setup.configure(1, json=True)
    logging_setup.get_logger("t").info(
        "llm.call",
        api_key="sk-ant-should-not-appear",
        url="https://x.invalid/SendRequest?t=SECRET123&q=9",
        note="key sk-ant-abc123 inside text",
    )
    record = json.loads(capsys.readouterr().err.strip().splitlines()[-1])
    assert record["api_key"] == "***"
    assert "SECRET123" not in record["url"]
    assert "q=9" in record["url"]
    assert "sk-ant-abc123" not in record["note"]
    structlog.reset_defaults()


def test_default_verbosity_hides_info(capsys) -> None:
    logging_setup.configure(0)
    logging_setup.get_logger("t").info("quiet.event")
    assert "quiet.event" not in capsys.readouterr().err
    structlog.reset_defaults()
