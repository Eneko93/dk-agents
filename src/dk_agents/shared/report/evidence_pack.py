"""Evidence pack: the lineage behind each reported figure, as reviewer-ready Markdown."""

from __future__ import annotations

from collections.abc import Iterable

from dk_agents.shared.domain.evidence import Evidence, EvidenceGraph

_LABEL = {
    "source_record": "Source row",
    "doc_span": "Document quote",
    "rule_ref": "Rule",
    "calc": "Calculation",
    "human_decision": "Human decision",
}


def _describe(ev: Evidence) -> str:
    p = ev.payload
    match ev.kind:
        case "doc_span":
            return f'p. {p["page"]}, lines {p["line_start"]}-{p["line_end"]}: "{p["quote"]}"'
        case "source_record":
            return f"{p['locator']} in file {p['file_sha256'][:12]}…"
        case "rule_ref":
            return f"{p['ruleset']}@{p['version']}#{p['rule_id']} ({p['source_url']})"
        case "calc":
            return f"`{p['function']}` → {p['output']} (code {p['code_version']})"
        case _:
            return str(p)


def _walk(graph: EvidenceGraph, ev_id: str, depth: int, lines: list[str]) -> None:
    ev = graph[ev_id]
    lines.append(f"{'  ' * depth}- **{_LABEL[ev.kind]}** `{ev.id}`: {_describe(ev)}")
    for parent in ev.parents:
        _walk(graph, parent, depth + 1, lines)


def evidence_pack(graph: EvidenceGraph, figures: Iterable[tuple[str, str]], title: str) -> str:
    """figures: (label, evidence_id) pairs, in report order."""
    lines = [f"# Evidence pack: {title}", ""]
    for label, ev_id in figures:
        status = "grounded" if graph.is_grounded(ev_id) else "**NOT GROUNDED — do not show**"
        lines += [f"## {label} ({status})", ""]
        _walk(graph, ev_id, 0, lines)
        lines.append("")
    lines.append("*Decision aid, not tax, legal or mortgage advice.*")
    return "\n".join(lines) + "\n"
