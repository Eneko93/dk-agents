from typer.testing import CliRunner

from dk_agents import __version__
from dk_agents.cli import app

runner = CliRunner()


def test_version_command() -> None:
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_subcommands_are_mounted() -> None:
    for sub in ("rubrik", "bolig"):
        result = runner.invoke(app, [sub, "status"])
        assert result.exit_code == 0, sub
