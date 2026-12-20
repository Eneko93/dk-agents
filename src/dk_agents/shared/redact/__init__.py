"""Redaction before any API call (architecture §4.6, ADR-0018, rules A2.1-A2.3).

`RedactedText` can only be constructed here. The LLM gateway and the agent runner accept
nothing else, so skipping redaction fails at runtime instead of leaking data.

v1 layers, applied in order on each text:
1. Patterns: CPR, IBAN, account numbers (in context), phone numbers (in context), e-mail,
   street addresses.
2. Names: role heuristics ("Sælger: …", "Formand: …", "v/ …"), a known-names list, and an
   optional NER detector (DaCy/spaCy, local). Public entities on the allowlist are kept.

Placeholders are stable within one `Redactor` (one document): the same value always gets the
same placeholder, so cross-references keep working. The mapping stays on this machine.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from dk_agents.shared.docs.reader import DocumentText

_CONSTRUCT_TOKEN = object()

_CPR = re.compile(r"\b(?P<dd>\d{2})(?P<mm>\d{2})\d{2}-?\d{4}\b")
_IBAN = re.compile(r"\bDK\d{2}(?:\s?\d{4}){3}\s?\d{2}\b")
_ACCOUNT = re.compile(
    r"(?i)\b(?:reg\.?\s*nr\.?|registreringsnr\.?|konto(?:nr|nummer)?\.?)\s*[:.]?\s*"
    r"(?P<num>\d{4}[\s-]?\d{6,10})\b"
)
_PHONE = re.compile(
    r"(?i)(?:\b(?:tlf|telefon|mobil|mob|phone)\.?\s*[:.]?\s*(?P<n1>(?:\+45\s?)?(?:\d{2}\s?){3}\d{2})\b)"
    r"|(?P<n2>\+45\s?(?:\d{2}\s?){3}\d{2})\b"
)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_ADDRESS = re.compile(
    r"\b[A-ZÆØÅ][a-zæøå]+(?:vej|gade|allé|alle|plads|boulevard|stræde|vænge|torv|park)"
    r"\s+\d+[A-Za-z]?(?:,\s*\d+\.?\s*(?:tv|th|mf)\.?)?"
)
_NAME_WORD = r"[A-ZÆØÅ][a-zæøåéü]+(?:-[A-ZÆØÅ][a-zæøåéü]+)?"
_ROLE_NAME = re.compile(
    r"(?P<role>\b(?:Sælger|Sælgere|Køber|Købere|Formand|Næstformand|Referent|Dirigent|Kasserer|"
    r"Bestyrelsesmedlem|Administrator|Ejendomsmægler|Mægler|Kontaktperson|Att)\b\.?\s*[:.]?\s*"
    r"|\bv/\s*)"
    rf"(?P<name>{_NAME_WORD}(?:\s+{_NAME_WORD}){{1,3}})"
)

DEFAULT_ALLOWLIST: frozenset[str] = frozenset(
    {
        "sikkerhedsstyrelsen",
        "erhvervsstyrelsen",
        "energistyrelsen",
        "skattestyrelsen",
        "vurderingsstyrelsen",
        "totalkredit",
        "nykredit",
        "realkredit danmark",
        "københavns kommune",
        "frederiksberg kommune",
        "bolius",
    }
)


class NameDetector(Protocol):
    """Finds person names; returns (start, end) character spans."""

    name: str

    def find_people(self, text: str) -> list[tuple[int, int]]: ...


def _is_plausible_cpr(match: re.Match[str]) -> bool:
    return 1 <= int(match["dd"]) <= 31 and 1 <= int(match["mm"]) <= 12


@dataclass(frozen=True, slots=True)
class RedactedText:
    """Text that has been through redaction. Only this module can make one."""

    text: str
    # placeholder -> original. Stays on this machine; never sent anywhere.
    mapping: dict[str, str] = field(repr=False, compare=False)
    _token: object = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._token is not _CONSTRUCT_TOKEN:
            raise TypeError(
                "RedactedText can only be created by dk_agents.shared.redact (redact() or "
                "a Redactor)"
            )


class Redactor:
    """Redacts many texts with one stable placeholder mapping (one per document)."""

    def __init__(
        self,
        *,
        known_names: Iterable[str] = (),
        detector: NameDetector | None = None,
        allowlist: Iterable[str] = DEFAULT_ALLOWLIST,
    ) -> None:
        self.mapping: dict[str, str] = {}
        self._seen: dict[tuple[str, str], str] = {}
        self._counts: dict[str, int] = {}
        self.known_names = sorted({n.strip() for n in known_names if n.strip()}, key=len)[::-1]
        self.detector = detector
        self.allowlist = {a.lower() for a in allowlist}

    # ------------------------------------------------------------------ placeholders
    def _placeholder(self, kind: str, original: str) -> str:
        key = (kind, original)
        if key not in self._seen:
            self._counts[kind] = self._counts.get(kind, 0) + 1
            self._seen[key] = f"[{kind}_{self._counts[kind]}]"
            self.mapping[self._seen[key]] = original
        return self._seen[key]

    def counts(self) -> dict[str, int]:
        return dict(self._counts)

    def _allowed(self, value: str) -> bool:
        return value.strip().lower() in self.allowlist

    # ------------------------------------------------------------------ redaction
    def redact_str(self, text: str) -> str:
        out = _CPR.sub(
            lambda m: self._placeholder("CPR", m.group(0)) if _is_plausible_cpr(m) else m.group(0),
            text,
        )
        out = _IBAN.sub(lambda m: self._placeholder("IBAN", m.group(0)), out)
        out = _ACCOUNT.sub(lambda m: self._sub_group(m, "num", "ACCOUNT"), out)
        out = _PHONE.sub(self._sub_phone, out)
        out = _EMAIL.sub(lambda m: self._placeholder("EMAIL", m.group(0)), out)
        out = _ADDRESS.sub(lambda m: self._placeholder("ADDRESS", m.group(0)), out)
        out = _ROLE_NAME.sub(self._sub_role_name, out)
        for name in self.known_names:
            pattern = re.compile(rf"(?i)\b{re.escape(name)}\b")
            if pattern.search(out):  # only allocate a placeholder for names that occur
                out = pattern.sub(self._placeholder("PERSON", name), out)
        if self.detector is not None:
            out = self._apply_detector(out)
        return out

    def redact(self, text: str) -> RedactedText:
        return RedactedText(
            text=self.redact_str(text), mapping=dict(self.mapping), _token=_CONSTRUCT_TOKEN
        )

    def _sub_group(self, m: re.Match[str], group: str, kind: str) -> str:
        start, end = m.span(group)
        s0 = m.start()
        whole = m.group(0)
        return whole[: start - s0] + self._placeholder(kind, m.group(group)) + whole[end - s0 :]

    def _sub_phone(self, m: re.Match[str]) -> str:
        group = "n1" if m.group("n1") else "n2"
        return self._sub_group(m, group, "PHONE")

    def _sub_role_name(self, m: re.Match[str]) -> str:
        name = m.group("name")
        if self._allowed(name):
            return m.group(0)
        return m.group("role") + self._placeholder("PERSON", name)

    def _apply_detector(self, text: str) -> str:
        if self.detector is None:
            return text
        spans = sorted(self.detector.find_people(text), reverse=True)
        for start, end in spans:
            value = text[start:end]
            if value.startswith("[") or self._allowed(value):  # already redacted / public
                continue
            text = text[:start] + self._placeholder("PERSON", value) + text[end:]
        return text


def redact(
    text: str, *, known_names: Iterable[str] = (), detector: NameDetector | None = None
) -> RedactedText:
    """One-off redaction with a fresh mapping."""
    return Redactor(known_names=known_names, detector=detector).redact(text)


# ---------------------------------------------------------------------- documents
@dataclass(frozen=True)
class RedactedLine:
    block_id: str
    original: str  # local only: shown to a human in a TTY, never sent anywhere
    redacted: str

    @property
    def changed(self) -> bool:
        return self.original != self.redacted


@dataclass(frozen=True)
class RedactedDocument:
    doc_sha256: str
    source_name: str
    lines: tuple[RedactedLine, ...]
    counts: dict[str, int]
    detector: str | None
    needs_ocr_pages: tuple[int, ...]

    @property
    def content(self) -> str:
        """The exact redacted content that would be sent; approvals bind to its hash."""
        return "\n".join(f"{ln.block_id}\t{ln.redacted}" for ln in self.lines)

    @property
    def content_sha256(self) -> str:
        return hashlib.sha256(self.content.encode("utf-8")).hexdigest()

    def changed_lines(self) -> list[RedactedLine]:
        return [ln for ln in self.lines if ln.changed]

    def blocks(self) -> list[tuple[str, str]]:
        """(block_id, redacted text) pairs for custom-content documents (ADR-0004)."""
        return [(ln.block_id, ln.redacted) for ln in self.lines]

    def to_redacted_text(self) -> RedactedText:
        return RedactedText(text=self.content, mapping={}, _token=_CONSTRUCT_TOKEN)


def redact_document(
    doc: DocumentText,
    *,
    known_names: Iterable[str] = (),
    detector: NameDetector | None = None,
) -> RedactedDocument:
    r = Redactor(known_names=known_names, detector=detector)
    lines = tuple(RedactedLine(ln.block_id, ln.text, r.redact_str(ln.text)) for ln in doc.lines())
    return RedactedDocument(
        doc_sha256=doc.doc_sha256,
        source_name=doc.source_name,
        lines=lines,
        counts=r.counts(),
        detector=detector.name if detector else None,
        needs_ocr_pages=tuple(doc.needs_ocr()),
    )
