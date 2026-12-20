"""Ledger lines: OpenTelemetry key names, exact decimals, and readable old lines."""

import json

from dk_agents.shared.llm.ledger import LedgerEntry


def _entry(**overrides) -> LedgerEntry:
    base = {
        "ts": "2026-12-19T10:00:00+00:00",
        "call_id": "c1",
        "task": "t",
        "purpose": "p",
        "model": "m",
        "prompt_id": "t/v1",
        "input_tokens": 1,
        "output_tokens": 2,
        "cache_read_tokens": 0,
        "cache_write_tokens": 0,
        "cost_usd": "0.001176",
        "cost_eur": "0.00105840",
        "cache_hit": False,
    }
    return LedgerEntry(**{**base, **overrides})


def test_round_trip_keeps_cost_source_and_exact_decimals() -> None:
    entry = _entry(operation="invoke_agent", cost_source="sdk_estimate")
    line = entry.to_json()
    assert json.loads(line)["dk.cost_source"] == "sdk_estimate"
    assert LedgerEntry.from_json(line) == entry


def test_lines_written_before_cost_source_are_mapped() -> None:
    def legacy(reconciled: bool, operation: str) -> LedgerEntry:
        record = json.loads(_entry(operation=operation).to_json())
        del record["dk.cost_source"]
        record["dk.reconciled"] = reconciled
        return LedgerEntry.from_json(json.dumps(record))

    assert legacy(True, "chat").cost_source == "api_usage"
    assert legacy(True, "invoke_agent").cost_source == "sdk_estimate"
    assert legacy(False, "invoke_agent").cost_source == "reserved_worst_case"
