"""Walking skeleton (plan §11.1): one thin path through every shared component.  synthetic-pii-ok

synthetic page → redact → quotes checked against the page → evidence (DocSpan → Calc)
→ optional LLM prose with references (gateway) → render → evidence pack → approval → export

Export copies the report file that was approved, byte for byte. It never rebuilds the report,
so what you approved is exactly what leaves (ADR-0007).

The data is SYNTHETIC. The number parsing and the calculation here are demo placeholders;
the real ones are `numbers_dk` (week 3) and tested domain code that Eneko writes first.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from dk_agents import DISCLAIMER
from dk_agents.errors import DkError
from dk_agents.shared.approval import ApprovalLog, content_sha256
from dk_agents.shared.config import Settings
from dk_agents.shared.domain.evidence import EvidenceGraph, calc, doc_span
from dk_agents.shared.llm.gateway import Gateway, LlmTask
from dk_agents.shared.redact import RedactedText, redact
from dk_agents.shared.report.evidence_pack import evidence_pack
from dk_agents.shared.report.render import render, unreferenced_digits

SAMPLE_PAGE = """Ejerforeningen Eksempelgården (SYNTETISK EKSEMPEL)
Ejerforeningens årsrapport 2025, side 4
Foreningens samlede gæld: 12.345.678 kr.
Samlet boligareal: 2.450 m²
Kontakt: formand@eksempel.invalid, CPR 010180-1234"""
DOC_SHA = content_sha256(SAMPLE_PAGE)
ITEM_TYPE = "demo_report"

SUMMARY_TASK = LlmTask(
    name="demo_summary",
    model_alias="explain",
    prompt_id="demo_summary/v1",
    max_tokens=200,
    system=(
        "You write one plain-English sentence for a home buyer. Never write digits. "
        "Refer to figures only with the exact reference tokens you are given, e.g. {{ev:...}}."
    ),
)


class QuoteMismatchError(DkError, ValueError):
    """A quote the demo relies on isn't on the page."""


@dataclass(frozen=True)
class DemoResult:
    report: str
    pack: str
    report_path: Path
    pack_path: Path
    approval_id: str | None  # None when this exact report is already approved
    llm_note: str


def _find_line(page: RedactedText, quote: str) -> int:
    """1-based line number of a verbatim quote in the redacted page; error if absent."""
    for n, line in enumerate(page.text.splitlines(), start=1):
        if quote in line:
            return n
    raise QuoteMismatchError(f"Quote not found on page: {quote!r}")


def _demo_parse_int(raw: str) -> Decimal:
    """Placeholder until numbers_dk (week 3): '12.345.678' → 12345678."""
    return Decimal(raw.replace(".", ""))


def _demo_format_dk(value: Decimal, decimals: int) -> str:
    """Placeholder until numbers_dk (week 3): 5039.05 → '5.039,05'. Format the number only;
    units are appended afterwards (swapping separators over 'kr./m²' broke the unit)."""
    us = f"{value:,.{decimals}f}"  # '5,039.05'
    return us.replace(",", "\x00").replace(".", ",").replace("\x00", ".")


def build(settings: Settings, gateway: Gateway | None = None) -> tuple[str, str, str]:
    """Return (report_markdown, evidence_pack_markdown, llm_note). Deterministic for a cache."""
    page = redact(SAMPLE_PAGE)
    graph = EvidenceGraph()

    debt_quote, area_quote = "12.345.678 kr.", "2.450 m²"
    debt = graph.add(doc_span(DOC_SHA, 4, debt_quote, *[_find_line(page, debt_quote)] * 2))
    area = graph.add(doc_span(DOC_SHA, 4, area_quote, *[_find_line(page, area_quote)] * 2))

    debt_value = _demo_parse_int(debt_quote.removesuffix(" kr."))
    area_value = _demo_parse_int(area_quote.removesuffix(" m²"))
    per_m2 = (debt_value / area_value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    debt_per_m2 = graph.add(
        calc("demo.debt_per_m2", str(per_m2), (debt, area), code_version="demo-v0")
    )

    values = {
        debt: f"{_demo_format_dk(debt_value, 0)} kr.",
        area: f"{_demo_format_dk(area_value, 0)} m²",
        debt_per_m2: f"{_demo_format_dk(per_m2, 2)} kr./m²",
    }

    template_prose = (
        f"The association reports total debt of {{{{ev:{debt}}}}} over {{{{ev:{area}}}}}, "
        f"which is {{{{ev:{debt_per_m2}}}}}."
    )
    prose, llm_note = template_prose, "LLM off: template sentence used."
    if gateway is not None and settings.llm_mode != "off":
        prompt = redact(
            "Write one sentence summarising the association's debt load using these tokens: "
            f"total debt {{{{ev:{debt}}}}}, residential area {{{{ev:{area}}}}}, "
            f"debt per square metre {{{{ev:{debt_per_m2}}}}}."
        )
        result = gateway.complete(SUMMARY_TASK, prompt, purpose="walking skeleton demo")
        stray = unreferenced_digits(result.text)
        if stray:
            llm_note = f"LLM prose rejected (bare numbers {stray}); template sentence used."
        else:
            prose = result.text.strip()
            llm_note = f"LLM prose accepted (cache hit: {result.cache_hit})."

    report = "\n".join(
        [
            "# Demo report: Eksempelgården (synthetic)",
            "",
            render(prose, values, graph),
            "",
            f"*{DISCLAIMER}*",
            "",
        ]
    )
    pack = evidence_pack(
        graph,
        [("Total debt", debt), ("Residential area", area), ("Debt per m²", debt_per_m2)],
        title="Eksempelgården demo",
    )
    return report, pack, llm_note


def run(settings: Settings, gateway: Gateway | None = None) -> DemoResult:
    report, pack, llm_note = build(settings, gateway)
    out = settings.demo_dir
    out.mkdir(parents=True, exist_ok=True)
    report_path, pack_path = out / "report.md", out / "evidence_pack.md"
    report_path.write_text(report, encoding="utf-8")
    pack_path.write_text(pack, encoding="utf-8")
    return DemoResult(
        report, pack, report_path, pack_path, _approval_id(settings, report), llm_note
    )


def _approval_id(settings: Settings, report: str) -> str | None:
    """Reuse a pending request for the same content; None if it's already approved."""
    approvals = ApprovalLog(settings.approvals_path)
    if approvals.is_approved(ITEM_TYPE, report):
        return None
    sha = content_sha256(report)
    for req in approvals.pending():
        if req.content_sha256 == sha:
            return req.id
    return approvals.request(ITEM_TYPE, report, summary="Walking-skeleton demo report").id


class NoReportError(DkError, FileNotFoundError):
    """There's no demo report to export yet."""


def export(settings: Settings) -> Path:
    """Copy the last report to `exported/`, only if those exact bytes were approved."""
    source = settings.demo_dir / "report.md"
    if not source.exists():
        raise NoReportError("No demo report yet. Run `uv run dk demo` first.")
    report = source.read_text(encoding="utf-8")
    ApprovalLog(settings.approvals_path).assert_approved(ITEM_TYPE, report)
    target = settings.demo_dir / "exported" / "report.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(report, encoding="utf-8")
    return target
