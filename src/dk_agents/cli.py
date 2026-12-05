"""`dk`: the single command-line entry point. Skills and MCP servers call into this."""

import typer

from dk_agents import DISCLAIMER, __version__
from dk_agents.boligtjek.cli import app as bolig_app
from dk_agents.rubrik.cli import app as rubrik_app
from dk_agents.shared.approval import NotApprovedError
from dk_agents.shared.approval.cli import app as approve_app

app = typer.Typer(help=f"dk-agents: Rubrik + Boligtjek. {DISCLAIMER}", no_args_is_help=True)
app.add_typer(rubrik_app, name="rubrik")
app.add_typer(bolig_app, name="bolig")
app.add_typer(approve_app, name="approve")


@app.command()
def version() -> None:
    """Print the installed version."""
    typer.echo(f"dk-agents {__version__}")


@app.command()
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
        try:
            path = demo_mod.export(settings, gateway)
        except NotApprovedError as e:
            typer.echo(f"Blocked: {e}", err=True)
            raise typer.Exit(code=1) from e
        typer.echo(f"Exported: {path}")
        return
    result = demo_mod.run(settings, gateway)
    typer.echo(result.report)
    typer.echo(f"Evidence pack: {result.pack_path}")
    typer.echo(result.llm_note)
    typer.echo(
        f"Approval requested: {result.approval_id}. In your own terminal run:\n"
        f"  uv run dk approve decide {result.approval_id} --decision approve\n"
        "then: uv run dk demo --export"
    )
