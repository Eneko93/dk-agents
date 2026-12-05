"""Redaction before any API call (architecture §4.6).

`RedactedText` can only be constructed by `redact()`. The LLM gateway accepts nothing else,
so skipping redaction fails at runtime instead of leaking data.

v0 (week 1): CPR numbers and e-mail addresses. Week 3 adds account numbers, IBAN, phone
numbers, a known-names list and role heuristics for GF minutes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_CONSTRUCT_TOKEN = object()

# CPR: ddmmyy-xxxx or ddmmyyxxxx, with a plausible day and month so amounts aren't eaten.
_CPR = re.compile(r"\b(?P<dd>\d{2})(?P<mm>\d{2})\d{2}-?\d{4}\b")
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")


def _is_plausible_cpr(match: re.Match[str]) -> bool:
    return 1 <= int(match["dd"]) <= 31 and 1 <= int(match["mm"]) <= 12


@dataclass(frozen=True, slots=True)
class RedactedText:
    """Text that has been through `redact()`. Only `redact()` can make one."""

    text: str
    # placeholder -> original. Stays on this machine; never sent anywhere.
    mapping: dict[str, str] = field(repr=False, compare=False)
    _token: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._token is not _CONSTRUCT_TOKEN:
            raise TypeError("RedactedText can only be created by dk_agents.shared.redact.redact()")


def redact(text: str) -> RedactedText:
    """Replace personal identifiers with stable placeholders ([CPR_1], [EMAIL_1], ...)."""
    mapping: dict[str, str] = {}
    seen: dict[tuple[str, str], str] = {}

    def placeholder(kind: str, original: str) -> str:
        key = (kind, original)
        if key not in seen:
            n = sum(1 for k, _ in seen if k == kind) + 1
            seen[key] = f"[{kind}_{n}]"
            mapping[seen[key]] = original
        return seen[key]

    def cpr_sub(m: re.Match[str]) -> str:
        return placeholder("CPR", m.group(0)) if _is_plausible_cpr(m) else m.group(0)

    out = _CPR.sub(cpr_sub, text)
    out = _EMAIL.sub(lambda m: placeholder("EMAIL", m.group(0)), out)
    return RedactedText(text=out, mapping=mapping, _token=_CONSTRUCT_TOKEN)
