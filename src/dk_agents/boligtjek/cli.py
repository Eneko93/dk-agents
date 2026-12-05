"""`dk bolig ...`: listing documents → cited red-flag report (week 3 onwards)."""

import typer

app = typer.Typer(
    help="Boligtjek: listing documents → cited red-flag report.",
    no_args_is_help=True,
)


@app.command()
def status() -> None:
    """Show build status."""
    typer.echo("Boligtjek: not built yet. See docs/plan.md, week 3.")
