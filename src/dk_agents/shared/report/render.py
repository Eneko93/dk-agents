"""Reports: numbers come from references, never from free text (ADR-0001).

Templates and LLM prose write `{{ev:<evidence-id>}}`. The renderer looks up the value and
inserts it, after checking the reference is grounded. `unreferenced_digits()` is the
deterministic first stage of the reviewer: digits outside a reference are flagged.
"""

from __future__ import annotations

import re
from collections.abc import Mapping

from dk_agents.errors import DkError
from dk_agents.shared.domain.evidence import EvidenceGraph

REF = re.compile(r"\{\{ev:(?P<id>[0-9a-f]{16})\}\}")
# Allowed bare numbers in prose: 4-digit years, rubrik codes are added when Rubrik needs them.
_ALLOWED = re.compile(r"\b(19|20)\d{2}\b")
_DIGIT_RUN = re.compile(r"\d[\d.,]*")


class RenderError(DkError, ValueError):
    """A reference is unknown or has no formatted value."""


def render(template: str, values: Mapping[str, str], graph: EvidenceGraph) -> str:
    def sub(m: re.Match[str]) -> str:
        ev_id = m["id"]
        if ev_id not in graph:
            raise RenderError(f"Unknown evidence id {ev_id}")
        graph.require_grounded(ev_id)
        if ev_id not in values:
            raise RenderError(f"No formatted value for {ev_id}")
        return values[ev_id]

    return REF.sub(sub, template)


def unreferenced_digits(prose: str) -> list[str]:
    """Digit runs in prose that aren't inside a {{ev:...}} reference or on the allow-list."""
    stripped = _ALLOWED.sub("", REF.sub("", prose))  # drop references first, then years
    return _DIGIT_RUN.findall(stripped)
