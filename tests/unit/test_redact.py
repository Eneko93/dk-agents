import pytest

from dk_agents.shared.redact import RedactedText, redact


def test_cpr_with_and_without_hyphen_is_replaced() -> None:
    r = redact("Sælger: CPR 010180-1234, købers 0202851234.")
    assert "010180-1234" not in r.text
    assert "0202851234" not in r.text
    assert "[CPR_1]" in r.text and "[CPR_2]" in r.text


def test_same_value_gets_the_same_placeholder() -> None:
    r = redact("010180-1234 ... igen 010180-1234")
    assert r.text.count("[CPR_1]") == 2
    assert r.mapping == {"[CPR_1]": "010180-1234"}


def test_amounts_and_impossible_dates_are_not_eaten() -> None:
    # month 13 and day 00 aren't valid CPR dates; amounts must survive for extraction
    text = "Gæld 991399-1234 og 001299-1234; samlet 12.345.678 kr."
    assert redact(text).text == text


def test_email_is_replaced() -> None:
    r = redact("Kontakt formand@andelsforening.invalid for referat.")
    assert "formand@andelsforening.invalid" not in r.text
    assert "[EMAIL_1]" in r.text


def test_mapping_never_appears_in_repr() -> None:
    r = redact("CPR 010180-1234")
    assert "010180-1234" not in repr(r)


def test_cannot_construct_redacted_text_directly() -> None:
    with pytest.raises(TypeError, match="only be created by"):
        RedactedText(text="pretend this is safe", mapping={})
