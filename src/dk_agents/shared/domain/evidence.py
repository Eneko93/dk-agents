"""Evidence and lineage: every figure is a node in a DAG that ends in a source (architecture §4.2).

Pure domain code: no I/O. Persistence (DuckDB tables `evidence`, `lineage`) arrives in week 2.

Grounding rule: a value may be shown as fact only if every path down its lineage ends in a
SourceRecord, a DocSpan or a HumanDecision. Calculations and rules are steps, not sources.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Literal

from dk_agents.errors import DkError

Kind = Literal["source_record", "doc_span", "rule_ref", "calc", "human_decision"]
GROUNDING_KINDS: frozenset[Kind] = frozenset({"source_record", "doc_span", "human_decision"})


def evidence_id(kind: Kind, payload: dict[str, Any]) -> str:
    """Content-addressed id: same content → same id (reproducible, dedupes)."""
    canonical = json.dumps({"kind": kind, **payload}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class Evidence:
    kind: Kind
    payload: dict[str, Any]
    parents: tuple[str, ...] = ()
    id: str = field(init=False)

    def __post_init__(self) -> None:
        # Parents are part of the identity: the same calc over different inputs is different.
        object.__setattr__(
            self, "id", evidence_id(self.kind, {**self.payload, "_parents": list(self.parents)})
        )


def source_record(file_sha256: str, locator: str, raw: dict[str, Any]) -> Evidence:
    return Evidence("source_record", {"file_sha256": file_sha256, "locator": locator, "raw": raw})


def doc_span(doc_sha256: str, page: int, quote: str, line_start: int, line_end: int) -> Evidence:
    return Evidence(
        "doc_span",
        {
            "doc_sha256": doc_sha256,
            "page": page,
            "line_start": line_start,
            "line_end": line_end,
            "quote": quote,
        },
    )


def rule_ref(ruleset: str, rule_id: str, version: str, source_url: str) -> Evidence:
    return Evidence(
        "rule_ref",
        {"ruleset": ruleset, "rule_id": rule_id, "version": version, "source_url": source_url},
    )


def calc(function: str, output: str, inputs: tuple[str, ...], code_version: str) -> Evidence:
    return Evidence(
        "calc", {"function": function, "output": output, "code_version": code_version}, inputs
    )


def human_decision(approval_id: str, original: str | None, edited: str) -> Evidence:
    """A value a human confirmed or corrected (e.g. at gate #1)."""
    return Evidence(
        "human_decision", {"approval_id": approval_id, "original": original, "edited": edited}
    )


class UngroundedError(DkError, ValueError):
    """A figure's lineage doesn't end in sources only."""


class EvidenceGraph:
    def __init__(self) -> None:
        self._nodes: dict[str, Evidence] = {}

    def add(self, ev: Evidence) -> str:
        missing = [p for p in ev.parents if p not in self._nodes]
        if missing:
            raise KeyError(f"Add parents before children; unknown: {missing}")
        self._nodes[ev.id] = ev
        return ev.id

    def __getitem__(self, ev_id: str) -> Evidence:
        return self._nodes[ev_id]

    def __contains__(self, ev_id: object) -> bool:
        return ev_id in self._nodes

    def leaves(self, ev_id: str) -> list[Evidence]:
        node = self._nodes[ev_id]
        if not node.parents:
            return [node]
        out: list[Evidence] = []
        for p in node.parents:
            out.extend(self.leaves(p))
        return out

    def is_grounded(self, ev_id: str) -> bool:
        return all(leaf.kind in GROUNDING_KINDS for leaf in self.leaves(ev_id))

    def require_grounded(self, ev_id: str) -> None:
        bad = [leaf for leaf in self.leaves(ev_id) if leaf.kind not in GROUNDING_KINDS]
        if bad:
            kinds = ", ".join(f"{b.kind}:{b.id}" for b in bad)
            raise UngroundedError(f"{ev_id} rests on non-source leaves: {kinds}")
