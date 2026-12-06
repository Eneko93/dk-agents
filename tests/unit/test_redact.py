"""Redaction v1. All values below are synthetic.  synthetic-pii-ok"""

import pytest

from dk_agents.shared.docs.reader import DocumentText, Line, PageText
from dk_agents.shared.redact import RedactedText, Redactor, redact, redact_document


# ------------------------------------------------------------------ v0 behaviour (kept)
def test_cpr_with_and_without_hyphen_is_replaced() -> None:
    r = redact("Sælger: CPR 010180-1234, købers 0202851234.")
    assert "010180-1234" not in r.text
    assert "0202851234" not in r.text
    assert "[CPR_1]" in r.text
    assert "[CPR_2]" in r.text


def test_same_value_gets_the_same_placeholder() -> None:
    r = redact("010180-1234 ... igen 010180-1234")
    assert r.text.count("[CPR_1]") == 2
    assert r.mapping == {"[CPR_1]": "010180-1234"}


def test_amounts_and_impossible_dates_are_not_eaten() -> None:
    text = "Gæld 991399-1234 og 001299-1234; samlet 12.345.678 kr.; kontantpris 3.450.000 kr."
    assert redact(text).text == text


def test_email_is_replaced() -> None:
    r = redact("Kontakt formand@andelsforening.invalid for referat.")
    assert "formand@andelsforening.invalid" not in r.text
    assert "[EMAIL_1]" in r.text


def test_mapping_never_appears_in_repr() -> None:
    assert "010180-1234" not in repr(redact("CPR 010180-1234"))


def test_cannot_construct_redacted_text_directly() -> None:
    with pytest.raises(TypeError, match="only be created by"):
        RedactedText(text="pretend this is safe", mapping={})


# ------------------------------------------------------------------ v1 patterns
@pytest.mark.parametrize(
    ("text", "kind", "gone"),
    [
        ("Tlf. 12 34 56 78", "PHONE", "12 34 56 78"),
        ("Ring på +45 87654321", "PHONE", "87654321"),
        ("Reg.nr. 1234 kontonr. 0012345678", "ACCOUNT", "0012345678"),
        ("Kontonr: 1234-1234567890", "ACCOUNT", "1234-1234567890"),
        ("IBAN DK50 0040 0440 1162 43", "IBAN", "DK50 0040 0440 1162 43"),
        ("Adresse: Eksempelvej 12, 3. tv", "ADDRESS", "Eksempelvej 12, 3. tv"),
    ],
)
def test_v1_patterns(text, kind, gone) -> None:
    r = redact(text)
    assert gone not in r.text
    assert f"[{kind}_1]" in r.text


def test_plain_numbers_without_context_are_kept() -> None:
    text = "Matrikel 12345678 · BBR-areal 78 m² · Lb. nr. H-18-02260-0371"
    assert redact(text).text == text


# ------------------------------------------------------------------ names
def test_role_heuristics_catch_names() -> None:
    r = redact("Sælger: Mette Testesen. Referent: Ole Eksempel-Jensen, dirigent v/ Anna Prøve")
    for name in ("Mette Testesen", "Ole Eksempel-Jensen", "Anna Prøve"):
        assert name not in r.text
    assert r.text.startswith("Sælger: [PERSON_1]")


def test_allowlisted_public_entities_are_kept() -> None:
    assert redact("Administrator: Totalkredit").text == "Administrator: Totalkredit"


def test_known_names_list() -> None:
    r = redact("Bestyrelsen takkede Lars Fiktivsen for indsatsen.", known_names=["Lars Fiktivsen"])
    assert "Lars Fiktivsen" not in r.text
    assert "[PERSON_1]" in r.text


class FakeNer:
    name = "fake"

    def find_people(self, text):
        i = text.find("Karen Opdigt")
        return [(i, i + len("Karen Opdigt"))] if i >= 0 else []


def test_pluggable_ner_detector() -> None:
    r = redact("Indkaldelse sendt af Karen Opdigt i går.", detector=FakeNer())
    assert "Karen Opdigt" not in r.text
    assert "[PERSON_1]" in r.text


# ------------------------------------------------------------------ documents
def _doc() -> DocumentText:
    def line(p, n, t):
        return Line(p, n, t, (0, 0, 0, 0))

    return DocumentText(
        doc_sha256="a" * 64,
        source_name="referat.pdf",
        pages=(
            PageText(
                1,
                (
                    line(1, 1, "Referat af generalforsamling"),
                    line(1, 2, "Dirigent: Mette Testesen"),
                ),
                "text",
            ),
            PageText(2, (line(2, 1, "Mette Testesen takkede for valget."),), "text"),
        ),
    )


def test_document_placeholders_are_stable_across_lines() -> None:
    rdoc = redact_document(_doc(), known_names=["Mette Testesen"])
    assert rdoc.lines[1].redacted == "Dirigent: [PERSON_1]"
    assert rdoc.lines[2].redacted == "[PERSON_1] takkede for valget."
    assert [ln.block_id for ln in rdoc.changed_lines()] == ["p1:l2", "p2:l1"]
    assert rdoc.blocks()[0] == ("p1:l1", "Referat af generalforsamling")


def test_document_content_hash_changes_with_redaction() -> None:
    with_names = redact_document(_doc(), known_names=["Mette Testesen"])
    without = redact_document(_doc())  # role heuristic still catches p1:l2, not p2:l1
    assert with_names.content_sha256 != without.content_sha256
    assert "Mette Testesen" in without.content  # the diff is how a human catches this
    assert isinstance(with_names.to_redacted_text(), RedactedText)


def test_redactor_counts() -> None:
    r = Redactor()
    r.redact_str("CPR 010180-1234, tlf. 12345678, a@b.invalid")
    assert r.counts() == {"CPR": 1, "PHONE": 1, "EMAIL": 1}
