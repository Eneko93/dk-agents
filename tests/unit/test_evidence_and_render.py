import pytest

from dk_agents.shared.domain.evidence import (
    EvidenceGraph,
    UngroundedError,
    calc,
    doc_span,
    human_decision,
    rule_ref,
)
from dk_agents.shared.report.evidence_pack import evidence_pack
from dk_agents.shared.report.render import RenderError, render, unreferenced_digits


def _graph():
    g = EvidenceGraph()
    q = g.add(doc_span("a" * 64, 4, "12.345.678 kr.", 3, 3))
    r = g.add(rule_ref("dk-housing", "debt_per_m2_watch", "2026.1", "https://example.org"))
    c = g.add(calc("f", "5038.64", (q,), "v0"))
    c_with_rule = g.add(calc("g", "1", (q, r), "v0"))
    return g, q, r, c, c_with_rule


def test_ids_are_content_addressed() -> None:
    a = doc_span("a" * 64, 4, "same quote", 1, 1)
    b = doc_span("a" * 64, 4, "same quote", 1, 1)
    c = doc_span("a" * 64, 5, "same quote", 1, 1)
    assert a.id == b.id != c.id
    assert len(a.id) == 16


def test_calc_identity_depends_on_its_inputs() -> None:
    g, q, *_ = _graph()
    other = g.add(doc_span("b" * 64, 1, "x", 1, 1))
    assert calc("f", "1", (q,), "v0").id != calc("f", "1", (other,), "v0").id


def test_parents_must_exist_first() -> None:
    with pytest.raises(KeyError):
        EvidenceGraph().add(calc("f", "1", ("deadbeefdeadbeef",), "v0"))


def test_grounding() -> None:
    g, q, r, c, c_with_rule = _graph()
    assert g.is_grounded(q)
    assert g.is_grounded(c)
    assert not g.is_grounded(r)  # a rule alone is not a source of a figure
    assert not g.is_grounded(c_with_rule)  # rule leaf: v0 counts rules as non-grounding leaves
    with pytest.raises(UngroundedError):
        g.require_grounded(r)


def test_render_injects_values_and_refuses_unknown_or_ungrounded() -> None:
    g, q, r, _, _ = _graph()
    assert render(f"Debt {{{{ev:{q}}}}}.", {q: "12.345.678 kr."}, g) == "Debt 12.345.678 kr.."
    with pytest.raises(RenderError):
        render("{{ev:0000000000000000}}", {}, g)
    with pytest.raises(UngroundedError):
        render(f"{{{{ev:{r}}}}}", {r: "x"}, g)


def test_unreferenced_digits_flags_bare_numbers_only() -> None:
    _, q, *_ = _graph()
    assert unreferenced_digits(f"Debt is {{{{ev:{q}}}}} since 2019.") == []
    assert unreferenced_digits("Debt is about 12.3 million.") == ["12.3"]


def test_evidence_pack_marks_ungrounded_figures() -> None:
    g, _, r, c, _ = _graph()
    pack = evidence_pack(g, [("Debt per m²", c), ("Bare rule", r)], title="t")
    assert "Debt per m² (grounded)" in pack
    assert "NOT GROUNDED" in pack
    assert '"12.345.678 kr."' in pack


def test_human_decision_is_a_grounding_source() -> None:
    g = EvidenceGraph()
    h = g.add(human_decision("ab12cd34", original="12.345.678 kr.", edited="12.354.678 kr."))
    c = g.add(calc("f", "x", (h,), "v0"))
    assert g.is_grounded(c)
