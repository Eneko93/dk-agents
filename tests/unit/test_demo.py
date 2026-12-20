"""The walking skeleton end to end (plan §11.1), with the LLM off and with a fake LLM."""

# synthetic-pii-ok: fixtures below are invented

from decimal import Decimal

import pytest

from dk_agents import demo
from dk_agents.shared.approval import ApprovalLog, NotApprovedError
from dk_agents.shared.config import Settings
from dk_agents.shared.llm.gateway import Gateway
from tests_support import FakeMessages


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    monkeypatch.chdir(tmp_path)
    return Settings(data_dir=tmp_path / "data")


def test_end_to_end_with_llm_off(settings) -> None:
    result = demo.run(settings)

    # 12,345,678 / 2,450 = 5,039.0522… → 5,039.05 (Claude first wrote 5,038.64 from memory: wrong)
    assert "12.345.678 kr." in result.report
    assert "5.039,05 kr./m²" in result.report
    assert "010180-1234" not in result.report + result.pack  # nothing personal leaks
    assert "Debt per m² (grounded)" in result.pack
    assert "Decision aid" in result.report

    with pytest.raises(NotApprovedError):
        demo.export(settings)
    log = ApprovalLog(settings.data_dir / "approvals" / "log.jsonl")
    log.decide(result.approval_id, "approve", reason="test")
    assert demo.export(settings).read_text(encoding="utf-8") == result.report


def test_rerun_does_not_duplicate_the_approval_request(settings) -> None:
    first = demo.run(settings)
    second = demo.run(settings)
    assert first.approval_id == second.approval_id


def test_llm_prose_with_bare_numbers_is_rejected(settings) -> None:
    s = settings.model_copy(
        update={
            "llm_mode": "live",
            "model_explain": "m",
            "eur_per_usd": Decimal("1"),
            "pricing": {
                "m": {"input_usd_per_mtok": Decimal(3), "output_usd_per_mtok": Decimal(15)}
            },
        }
    )
    fake = FakeMessages(text="The debt is about 12 million kroner.")
    result = demo.run(s, Gateway(s, client=fake))
    assert "rejected" in result.llm_note
    assert "about 12 million" not in result.report


def test_rerun_after_approval_creates_no_new_request(settings) -> None:
    first = demo.run(settings)
    log = ApprovalLog(settings.approvals_path)
    log.decide(first.approval_id, "approve", reason="test")
    again = demo.run(settings)
    assert again.approval_id is None
    assert log.pending() == []


def test_export_without_a_report_is_a_clear_error(settings) -> None:
    with pytest.raises(demo.NoReportError, match="dk demo"):
        demo.export(settings)


def test_export_copies_exactly_what_was_approved(settings) -> None:
    result = demo.run(settings)
    ApprovalLog(settings.approvals_path).decide(result.approval_id, "approve", reason="test")
    assert demo.export(settings).read_bytes() == result.report_path.read_bytes()


def test_editing_the_approved_report_blocks_export(settings) -> None:
    result = demo.run(settings)
    ApprovalLog(settings.approvals_path).decide(result.approval_id, "approve", reason="test")
    result.report_path.write_text(result.report.replace("debt", "loans"), encoding="utf-8")
    with pytest.raises(NotApprovedError):
        demo.export(settings)
