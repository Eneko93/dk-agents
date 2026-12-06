"""`dk redact diff`: originals never reach a non-terminal; sign-off gates sending."""

# synthetic-pii-ok: fixtures below are invented

import pytest
from typer.testing import CliRunner

from dk_agents.cli import app
from dk_agents.shared.approval import ApprovalLog, NotApprovedError
from dk_agents.shared.config import Settings
from dk_agents.shared.docs.reader import extract_document
from dk_agents.shared.redact import redact_document
from dk_agents.shared.redact.signoff import assert_signed_off
from tests_support import make_pdf

LINES = ["Tilstandsrapport (syntetisk)", "Sælger: Mette Testesen", "Tlf. 12 34 56 78"]


@pytest.fixture
def pdf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    return make_pdf(tmp_path / "tilstand.pdf", [LINES])


def test_non_terminal_output_hides_originals(pdf) -> None:
    result = CliRunner().invoke(app, ["redact", "diff", str(pdf), "--no-ner"])
    assert result.exit_code == 0, result.output
    assert "Mette Testesen" not in result.output
    assert "12 34 56 78" not in result.output
    assert "[PERSON_1]" in result.output
    assert "[PHONE_1]" in result.output
    assert "originals hidden" in result.output


def test_request_approval_then_sign_off_gates_sending(pdf, tmp_path) -> None:
    result = CliRunner().invoke(app, ["redact", "diff", str(pdf), "--no-ner", "--request-approval"])
    assert result.exit_code == 0, result.output
    log = ApprovalLog(tmp_path / "data" / "approvals" / "log.jsonl")
    [req] = log.pending()
    assert req.item_type == "redaction_diff"

    rdoc = redact_document(extract_document(pdf))
    with pytest.raises(NotApprovedError):
        assert_signed_off(log, rdoc)
    log.decide(req.id, "approve", reason="checked every line")
    assert_signed_off(log, rdoc)


def test_known_names_file_from_data_dir(pdf, tmp_path) -> None:
    names = Settings().data_dir / "redact" / "names.txt"
    names.parent.mkdir(parents=True)
    names.write_text("Synthetic Navnesen\n", encoding="utf-8")
    other = make_pdf(tmp_path / "ref.pdf", [["Synthetic Navnesen deltog også."]])
    result = CliRunner().invoke(app, ["redact", "diff", str(other), "--no-ner"])
    assert "Synthetic Navnesen" not in result.output
    assert "[PERSON_1]" in result.output
