"""`dk approve ...`: anyone can list and verify; only a human at a terminal decides (ADR-0007)."""

from __future__ import annotations

import sys
from enum import StrEnum

import typer

from dk_agents.shared.approval import ApprovalLog
from dk_agents.shared.cli_support import friendly_errors, new_app
from dk_agents.shared.config import Settings
from dk_agents.shared.log import get_logger

app = new_app("Approval gate: review and decide pending items.")
log = get_logger(__name__)


class Choice(StrEnum):
    approve = "approve"
    reject = "reject"


def _log() -> ApprovalLog:
    return ApprovalLog(Settings().approvals_path)


@app.command("list")
@friendly_errors
def list_pending() -> None:
    """List pending approval requests."""
    pending = _log().pending()
    if not pending:
        typer.echo("No pending approvals.")
    for r in pending:
        typer.echo(f"{r.id}  {r.item_type:<14} {r.content_sha256[:12]}…  {r.summary}")


@app.command()
@friendly_errors
def verify() -> None:
    """Check the approval log's hash chain."""
    _log().verify_chain()
    typer.echo("Approval log chain OK.")


@app.command()
@friendly_errors
def decide(
    request_id: str,
    decision: Choice = typer.Option(..., help="approve or reject"),
    reason: str = typer.Option("", help="Why (required; prompted if missing)"),
) -> None:
    """Record a decision. Refused unless run in an interactive terminal (agents can't approve)."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        typer.echo("Refused: decisions need an interactive terminal (a human).", err=True)
        raise typer.Exit(code=2)
    approvals = _log()
    req = approvals.get(request_id)
    if req is None:
        typer.echo(f"No request {request_id}", err=True)
        raise typer.Exit(code=1)

    typer.echo(f"{req.item_type}: {req.summary}\ncontent sha256: {req.content_sha256}")
    expected = f"{decision.value.upper()} {req.content_sha256[:8]}"
    if typer.prompt(f"Type '{expected}' to confirm").strip() != expected:
        typer.echo("Confirmation didn't match. Nothing recorded.", err=True)
        raise typer.Exit(code=1)
    while not reason.strip():
        reason = typer.prompt("Reason (recorded in the log)")

    approvals.decide(request_id, decision.value, reason=reason)
    log.info("approval.decision", request_id=request_id, decision=decision.value)
    typer.echo(f"Recorded: {decision.value} {request_id}")
