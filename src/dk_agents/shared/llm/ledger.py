"""Append-only cost ledger: one JSON line per LLM call (architecture §4.5, step 5)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path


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


class Ledger:
    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, entry: LedgerEntry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")

    def entries(self) -> list[LedgerEntry]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [LedgerEntry(**json.loads(line)) for line in f if line.strip()]

    def month_spend_eur(self, now: datetime) -> Decimal:
        month = now.strftime("%Y-%m")
        return sum(
            (Decimal(e.cost_eur) for e in self.entries() if e.ts.startswith(month)),
            start=Decimal("0"),
        )
