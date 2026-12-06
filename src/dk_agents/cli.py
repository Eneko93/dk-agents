"""`dk`: the single command-line entry point. Skills and MCP servers call into this.

Global options:  -v / -vv  more log output on stderr · --debug  full tracebacks on errors.
"""

import os

import typer

from dk_agents import DISCLAIMER, __version__
from dk_agents.boligtjek.cli import app as bolig_app
from dk_agents.rubrik.cli import app as rubrik_app
from dk_agents.shared import log as logging_setup
from dk_agents.shared.approval.cli import app as approve_app
from dk_agents.shared.cli_support import friendly_errors, new_app
from dk_agents.shared.redact.cli import app as redact_app

app = new_app(f"dk-agents: Rubrik + Boligtjek. {DISCLAIMER}")
app.add_typer(rubrik_app, name="rubrik")
app.add_typer(bolig_app, name="bolig")
app.add_typer(approve_app, name="approve")
app.add_typer(redact_app, name="redact")


@app.callback()
def main(
    verbose: int = typer.Option(0, "--verbose", "-v", count=True, help="-v info, -vv debug"),
    debug: bool = typer.Option(False, "--debug", help="Show full tracebacks on errors"),
    log_json: bool = typer.Option(False, "--log-json", help="Log as JSON lines"),
) -> None:
    if debug:
        os.environ["DK_DEBUG"] = "1"
    logging_setup.configure(verbose, json=log_json)


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(f"dk-agents {__version__}")


@app.command()
@friendly_errors
def demo(
    export: bool = typer.Option(False, "--export", help="Export, if this exact report is approved"),
) -> None:
    """Walking skeleton: synthetic page → redact → evidence → render → approval → export."""
    from dk_agents import demo as demo_mod
    from dk_agents.shared.config import Settings
    from dk_agents.shared.llm.gateway import Gateway

    settings = Settings()
    gateway = Gateway(settings) if settings.llm_mode != "off" else None
    if export:
        typer.echo(f"Exported: {demo_mod.export(settings, gateway)}")
        return
    result = demo_mod.run(settings, gateway)
    typer.echo(result.report)
    typer.echo(f"Evidence pack: {result.pack_path}")
    typer.echo(result.llm_note)
    if result.approval_id is None:
        typer.echo("Already approved. Run: uv run dk demo --export")
    else:
        typer.echo(
            f"Approval requested: {result.approval_id}. In your own terminal run:\n"
            f'  uv run dk approve decide {result.approval_id} --decision approve --reason "..."\n'
            "then: uv run dk demo --export"
        )
