import json

import pytest
from typer.testing import CliRunner

from dk_agents.cli import app
from dk_agents.shared.approval import ApprovalLog, ChainBrokenError, NotApprovedError


@pytest.fixture
def log(tmp_path) -> ApprovalLog:
    return ApprovalLog(tmp_path / "approvals" / "log.jsonl")


def test_request_is_pending_and_not_approved(log) -> None:
    req = log.request("funding_plan", "content v1", summary="plan")
    assert [r.id for r in log.pending()] == [req.id]
    with pytest.raises(NotApprovedError):
        log.assert_approved("funding_plan", "content v1")


def test_approval_binds_to_exact_content(log) -> None:
    req = log.request("funding_plan", "content v1", summary="plan")
    log.decide(req.id, "approve", reason="checked")
    log.assert_approved("funding_plan", "content v1")
    with pytest.raises(NotApprovedError):
        log.assert_approved("funding_plan", "content v2 (one number changed)")
    with pytest.raises(NotApprovedError):
        log.assert_approved("other_type", "content v1")


def test_rejection_does_not_approve(log) -> None:
    req = log.request("report", "x", summary="r")
    log.decide(req.id, "reject", reason="wrong debt figure")
    with pytest.raises(NotApprovedError):
        log.assert_approved("report", "x")


def test_edit_requires_a_value(log) -> None:
    req = log.request("report", "x", summary="r")
    with pytest.raises(ValueError, match="edited_value"):
        log.decide(req.id, "edit")


def test_tampering_breaks_the_chain(log) -> None:
    req = log.request("report", "x", summary="r")
    log.decide(req.id, "reject", reason="no")
    lines = log.path.read_text(encoding="utf-8").splitlines()
    forged = json.loads(lines[1])
    forged["decision"] = "approve"  # someone flips the decision by hand
    log.path.write_text("\n".join([lines[0], json.dumps(forged)]) + "\n", encoding="utf-8")
    with pytest.raises(ChainBrokenError):
        log.verify_chain()
    with pytest.raises(ChainBrokenError):
        log.assert_approved("report", "x")


def test_cli_decide_refuses_without_a_terminal(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    req = ApprovalLog(tmp_path / "data" / "approvals" / "log.jsonl").request("r", "x", "s")
    result = CliRunner().invoke(app, ["approve", "decide", req.id, "--decision", "approve"])
    assert result.exit_code == 2
    assert "interactive terminal" in result.output
