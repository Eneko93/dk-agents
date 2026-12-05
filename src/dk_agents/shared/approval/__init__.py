"""Approval gate (ADR-0007): approvals bind to exact content, the log is hash-chained.

- `request()` records what is proposed and the sha256 of the exact artifact.
- `decide()` appends approve / edit / reject. The CLI only allows it from an interactive terminal.
- `assert_approved()` is what exporters call: it passes only for the same content hash.
- `verify_chain()` detects edited or deleted lines.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

Decision = Literal["approve", "edit", "reject"]
GENESIS = "0" * 64


def content_sha256(content: str | bytes) -> str:
    data = content.encode("utf-8") if isinstance(content, str) else content
    return hashlib.sha256(data).hexdigest()


class NotApprovedError(PermissionError):
    pass


class ChainBrokenError(ValueError):
    pass


@dataclass(frozen=True)
class ApprovalRequest:
    id: str
    item_type: str
    content_sha256: str
    summary: str
    created_at: str


class ApprovalLog:
    def __init__(self, path: Path) -> None:
        self.path = path

    # ------------------------------------------------------------------ writing
    def _lines(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def _append(self, record: dict[str, Any]) -> None:
        lines = self._lines()
        prev = lines[-1]["line_sha256"] if lines else GENESIS
        body = {**record, "prev_sha256": prev}
        body["line_sha256"] = content_sha256(json.dumps(body, sort_keys=True, ensure_ascii=False))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(body, sort_keys=True, ensure_ascii=False) + "\n")

    def request(self, item_type: str, content: str | bytes, summary: str) -> ApprovalRequest:
        req = ApprovalRequest(
            id=uuid.uuid4().hex[:8],
            item_type=item_type,
            content_sha256=content_sha256(content),
            summary=summary,
            created_at=datetime.now(UTC).isoformat(),
        )
        self._append({"type": "request", **req.__dict__})
        return req

    def decide(
        self,
        request_id: str,
        decision: Decision,
        *,
        reason: str = "",
        edited_value: str | None = None,
        decided_by: str = "eneko",
    ) -> None:
        if self.get(request_id) is None:
            raise KeyError(f"No approval request {request_id}")
        if decision == "edit" and edited_value is None:
            raise ValueError("An 'edit' decision needs edited_value")
        self._append(
            {
                "type": "decision",
                "request_id": request_id,
                "decision": decision,
                "reason": reason,
                "edited_value": edited_value,
                "decided_by": decided_by,
                "decided_at": datetime.now(UTC).isoformat(),
            }
        )

    # ------------------------------------------------------------------ reading
    def get(self, request_id: str) -> ApprovalRequest | None:
        for line in self._lines():
            if line["type"] == "request" and line["id"] == request_id:
                return ApprovalRequest(**{k: line[k] for k in ApprovalRequest.__dataclass_fields__})
        return None

    def pending(self) -> list[ApprovalRequest]:
        lines = self._lines()
        decided = {line["request_id"] for line in lines if line["type"] == "decision"}
        return [
            ApprovalRequest(**{k: line[k] for k in ApprovalRequest.__dataclass_fields__})
            for line in lines
            if line["type"] == "request" and line["id"] not in decided
        ]

    def assert_approved(self, item_type: str, content: str | bytes) -> None:
        self.verify_chain()
        sha = content_sha256(content)
        lines = self._lines()
        request_ids = {
            line["id"]
            for line in lines
            if line["type"] == "request"
            and line["item_type"] == item_type
            and line["content_sha256"] == sha
        }
        latest: dict[str, str] = {}
        for line in lines:
            if line["type"] == "decision" and line["request_id"] in request_ids:
                latest[line["request_id"]] = line["decision"]
        if "approve" not in latest.values():
            raise NotApprovedError(
                f"No approval for this exact {item_type} (sha256 {sha[:12]}…). "
                "Run `dk approve list` and decide in your own terminal."
            )

    def verify_chain(self) -> None:
        prev = GENESIS
        for n, line in enumerate(self._lines(), start=1):
            claimed = line.get("line_sha256")
            body = {k: v for k, v in line.items() if k != "line_sha256"}
            actual = content_sha256(json.dumps(body, sort_keys=True, ensure_ascii=False))
            if line.get("prev_sha256") != prev or claimed != actual:
                raise ChainBrokenError(f"Approval log tampered or corrupted at line {n}")
            prev = claimed
