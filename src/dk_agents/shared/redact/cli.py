"""`dk redact diff <pdf>`: see what will be redacted before anything is sent (rule A2.2).

Originals are printed **only to an interactive terminal** (a human). When an agent or a pipe
runs this command, it gets counts and redacted lines only, so names never reach a model through
the command's output.
"""

from __future__ import annotations

import sys
from pathlib import Path

import typer

from dk_agents.shared.approval import ApprovalLog
from dk_agents.shared.cli_support import friendly_errors, new_app
from dk_agents.shared.config import Settings
from dk_agents.shared.docs.reader import extract_document
from dk_agents.shared.redact import RedactedDocument, redact_document
from dk_agents.shared.redact.ner import load_detector
from dk_agents.shared.redact.signoff import ITEM_TYPE

app = new_app("Redaction: preview and sign off before any API call.")


def _known_names(path: Path) -> list[str]:
    if not path.exists():
        return []
    return [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _print(rdoc: RedactedDocument, ner_status: str, *, show_originals: bool) -> None:
    replacements = ", ".join(f"{k}={v}" for k, v in rdoc.counts.items()) or "none"
    typer.echo(f"Document: {rdoc.source_name}  sha256 {rdoc.doc_sha256[:12]}…")
    typer.echo(f"Lines: {len(rdoc.lines)}  changed: {len(rdoc.changed_lines())}")
    typer.echo(f"Replacements: {replacements}")
    typer.echo(f"Names: {ner_status}")
    if rdoc.needs_ocr_pages:
        typer.echo(f"Pages needing OCR (not extracted): {list(rdoc.needs_ocr_pages)}")
    if not show_originals:
        typer.echo("(Not a terminal: originals hidden; showing redacted lines only.)")
    for ln in rdoc.changed_lines():
        if show_originals:
            typer.echo(f"{ln.block_id:>9}  {ln.original}\n{'':>9}→ {ln.redacted}")
        else:
            typer.echo(f"{ln.block_id:>9}  {ln.redacted}")


@app.command()
@friendly_errors
def diff(
    pdf: Path = typer.Argument(..., exists=True, dir_okay=False, help="PDF to check"),
    names_file: Path | None = typer.Option(None, help="One name per line (default: DATA_DIR)"),
    no_ner: bool = typer.Option(False, "--no-ner", help="Skip loading the NER model"),
    request_approval: bool = typer.Option(
        False, "--request-approval", help="Create a redaction_diff approval request"
    ),
) -> None:
    """Show the redaction diff for one document."""
    settings = Settings()
    detector, ner_status = (
        (None, "NER skipped (--no-ner)") if no_ner else load_detector(settings.ner_model)
    )
    rdoc = redact_document(
        extract_document(pdf),
        known_names=_known_names(names_file or settings.known_names_path),
        detector=detector,
    )
    _print(rdoc, ner_status, show_originals=sys.stdout.isatty())

    if request_approval:
        summary = f"Redaction of {rdoc.source_name}: {sum(rdoc.counts.values())} replacements"
        req = ApprovalLog(settings.approvals_path).request(ITEM_TYPE, rdoc.content, summary)
        typer.echo(
            f"Approval requested: {req.id}. Check every line above, then in your terminal:\n"
            f'  uv run dk approve decide {req.id} --decision approve --reason "..."'
        )
