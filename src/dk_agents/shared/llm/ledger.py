"""Append-only cost ledger: one JSON line per LLM call or agent run (architecture §4.5, rule A3.3).

JSON keys follow the OpenTelemetry GenAI semantic conventions where one exists
(`gen_ai.request.model`, `gen_ai.usage.input_tokens`, ...), so the data can be shipped to any
OTel backend later. Project-specific fields use the `dk.` namespace. The cache-token key names
follow the newer semconv attributes; VERIFY against the current spec before exporting.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

PROVIDER = "anthropic"

# Where a cost figure comes from (ADR-0003). Only "api_usage" is billing-grade; the Agent SDK
# reports a client-side estimate; a run without a result logs the reserved worst case.
CostSource = Literal["api_usage", "sdk_estimate", "reserved_worst_case"]

# python field -> JSON key
_KEYS: dict[str, str] = {
    "ts": "timestamp",
    "call_id": "dk.call_id",
    "operation": "gen_ai.operation.name",
    "task": "dk.task",
    "purpose": "dk.purpose",
    "model": "gen_ai.request.model",
    "prompt_id": "dk.prompt_id",
    "input_tokens": "gen_ai.usage.input_tokens",
    "output_tokens": "gen_ai.usage.output_tokens",
    "cache_read_tokens": "gen_ai.usage.cache_read.input_tokens",
    "cache_write_tokens": "gen_ai.usage.cache_creation.input_tokens",
    "cost_usd": "dk.cost_usd",
    "cost_eur": "dk.cost_eur",
    "cache_hit": "dk.cache_hit",
    "run_id": "dk.run_id",
    "cost_source": "dk.cost_source",
}
_FIELDS_BY_KEY = {v: k for k, v in _KEYS.items()}


@dataclass(frozen=True)
class LedgerEntry:
    ts: str  # ISO 8601, UTC
    call_id: str
    task: str
    purpose: str
    model: str
    prompt_id: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    cost_usd: str  # Decimal as string, never float
    cost_eur: str
    cache_hit: bool
    run_id: str | None = None
    operation: str = "chat"  # "chat" (gateway call) | "invoke_agent" (Agent SDK run)
    cost_source: CostSource = "api_usage"

    def to_json(self) -> str:
        record: dict[str, Any] = {"gen_ai.provider.name": PROVIDER}
        record.update({_KEYS[f.name]: getattr(self, f.name) for f in fields(self)})
        return json.dumps(record, ensure_ascii=False)

    @classmethod
    def from_json(cls, line: str) -> LedgerEntry:
        raw = json.loads(line)
        kwargs: dict[str, Any] = {}
        for key, value in raw.items():
            if key in _FIELDS_BY_KEY:
                kwargs[_FIELDS_BY_KEY[key]] = value
            elif key in _KEYS:  # legacy v0 lines used the python field names
                kwargs[key] = value
        legacy = raw.get("dk.reconciled", raw.get("reconciled"))  # before cost_source existed
        if legacy is not None and "cost_source" not in kwargs:
            kwargs["cost_source"] = _legacy_cost_source(bool(legacy), kwargs.get("operation"))
        return cls(**kwargs)


def _legacy_cost_source(reconciled: bool, operation: str | None) -> CostSource:
    if not reconciled:
        return "reserved_worst_case"
    return "sdk_estimate" if operation == "invoke_agent" else "api_usage"


class Ledger:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, entry: LedgerEntry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(entry.to_json() + "\n")

    def entries(self) -> list[LedgerEntry]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [LedgerEntry.from_json(line) for line in f if line.strip()]

    def month_spend_eur(self, now: datetime) -> Decimal:
        month = now.strftime("%Y-%m")
        return sum(
            (Decimal(e.cost_eur) for e in self.entries() if e.ts.startswith(month)),
            start=Decimal("0"),
        )
