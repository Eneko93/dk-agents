"""`dk bolig ...` (week 3 onwards)."""

import typer

from dk_agents.shared.cli_support import new_app

app = new_app("Boligtjek: listing documents → cited red-flag report.")


@app.command()
def status() -> None:
    """Show build status."""
    typer.echo("Boligtjek: not built yet. See docs/plan.md, week 3.")
