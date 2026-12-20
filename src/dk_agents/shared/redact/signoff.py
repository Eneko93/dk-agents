"""Gate: no redacted document is sent before Eneko has signed off its redaction diff."""

from __future__ import annotations

from dk_agents.shared.approval import ApprovalLog
from dk_agents.shared.redact import RedactedDocument

ITEM_TYPE = "redaction_diff"


def assert_signed_off(log: ApprovalLog, rdoc: RedactedDocument) -> None:
    """Raises NotApprovedError unless this exact redacted content was approved."""
    log.assert_approved(ITEM_TYPE, rdoc.content)
