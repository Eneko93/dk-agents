"""`dk rubrik ...`: IBKR + Saxo → Danish tax figures (week 2 onwards)."""

import typer

app = typer.Typer(
    help="Rubrik: broker statements → audited Danish tax figures.",
    no_args_is_help=True,
)


@app.command()
def status() -> None:
    """Show build status."""
    typer.echo("Rubrik: not built yet. See docs/plan.md, week 2.")
