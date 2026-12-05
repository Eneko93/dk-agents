"""`dk approve ...`: list and show are open to anyone; decide needs a human at a terminal."""

from __future__ import annotations

import sys
from pathlib import Path

import typer

from dk_agents.shared.approval import ApprovalLog
from dk_agents.shared.config import Settings

app = typer.Typer(help="Approval gate: review and decide pending items.", no_args_is_help=True)


def _log() -> ApprovalLog:
    return ApprovalLog(Path(Settings().data_dir) / "approvals" / "log.jsonl")


@app.command("list")
def list_pending() -> None:
    """List pending approval requests."""
    pending = _log().pending()
    if not pending:
        typer.echo("No pending approvals.")
    for r in pending:
        typer.echo(f"{r.id}  {r.item_type:<14} {r.content_sha256[:12]}…  {r.summary}")


@app.command()
def verify() -> None:
    """Check the approval log's hash chain."""
    _log().verify_chain()
    typer.echo("Approval log chain OK.")


@app.command()
def decide(
    request_id: str,
    decision: str = typer.Option(..., help="approve | reject"),
    reason: str = typer.Option("", help="Why (recorded in the log)"),
) -> None:
    """Record a decision. Requires an interactive terminal: agents can't approve (ADR-0007)."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("Refused: decisions need an interactive terminal (a human).", err=True)
        raise typer.Exit(code=2)
    if decision not in ("approve", "reject"):
        typer.echo("decision must be 'approve' or 'reject'", err=True)
        raise typer.Exit(code=2)
    log = _log()
    req = log.get(request_id)
    if req is None:
        typer.echo(f"No request {request_id}", err=True)
        raise typer.Exit(code=1)
    typer.echo(f"{req.item_type}: {req.summary}\ncontent sha256: {req.content_sha256}")
    expected = f"{decision.upper()} {req.content_sha256[:8]}"
    typed = typer.prompt(f"Type '{expected}' to confirm")
    if typed.strip() != expected:
        typer.echo("Confirmation didn't match. Nothing recorded.", err=True)
        raise typer.Exit(code=1)
    log.decide(request_id, decision, reason=reason)  # type: ignore[arg-type]
    typer.echo(f"Recorded: {decision} {request_id}")
