"""`dk rubrik ...` (week 2 onwards)."""

import typer

from dk_agents.shared.cli_support import new_app

app = new_app("Rubrik: broker statements → audited Danish tax figures.")


@app.command()
def status() -> None:
    """Show build status."""
    typer.echo("Rubrik: not built yet. See docs/plan.md, week 2.")
