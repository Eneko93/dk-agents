import json
from datetime import date

import pytest
from typer.testing import CliRunner

from dk_agents.cli import app
from dk_agents.shared.approval import Anchor, ApprovalLog, ChainBrokenError, NotApprovedError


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


def test_malformed_log_line_is_a_clear_chain_error(log) -> None:
    log.request("report", "x", summary="r")
    with log.path.open("a", encoding="utf-8") as f:
        f.write("{not json\n")
    with pytest.raises(ChainBrokenError, match="line 2 is not valid JSON"):
        log.verify_chain()


def test_edit_does_not_approve_the_original(log) -> None:
    req = log.request("report", "v1", summary="r")
    log.decide(req.id, "edit", reason="debt figure wrong", edited_value="v2")
    assert not log.is_approved("report", "v1")


def test_decided_by_defaults_to_the_os_user(log) -> None:
    req = log.request("report", "x", summary="r")
    log.decide(req.id, "approve", reason="ok")
    last = json.loads(log.path.read_text(encoding="utf-8").splitlines()[-1])
    assert last["decided_by"]


def test_every_decision_needs_a_reason(log) -> None:
    req = log.request("report", "x", summary="r")
    with pytest.raises(ValueError, match="reason"):
        log.decide(req.id, "approve", reason="  ")


def test_anchor_catches_truncation_and_rewrite(log, tmp_path) -> None:
    req = log.request("report", "x", "s")
    log.decide(req.id, "approve", reason="ok")
    anchor = log.head(today=date(2026, 12, 19))
    log.verify_anchor(anchor)  # unchanged log passes

    lines = log.path.read_text(encoding="utf-8").splitlines()
    log.path.write_text(lines[0] + "\n", encoding="utf-8")  # truncated: still a valid chain
    log.verify_chain()
    with pytest.raises(ChainBrokenError, match="truncated"):
        log.verify_anchor(anchor)

    log.path.unlink()  # rewritten from scratch: valid chain, different hashes
    other = log.request("report", "y", "s")
    log.decide(other.id, "approve", reason="ok")
    with pytest.raises(ChainBrokenError, match="rewritten"):
        log.verify_anchor(anchor)


def test_anchor_file_round_trip_ignores_documentation(log, tmp_path) -> None:
    log.request("report", "x", "s")
    anchor = log.head(today=date(2026, 12, 19))
    path = tmp_path / "anchor.md"
    path.write_text(f"# Anchor\nSome prose 2026 here.\n\n{anchor.to_line()}\n", encoding="utf-8")
    assert Anchor.latest(path) == anchor


def test_cli_anchor_then_verify(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    ApprovalLog(tmp_path / "data" / "approvals" / "log.jsonl").request("r", "x", "s")
    anchor_file = tmp_path / "anchor.md"
    runner = CliRunner()
    added = runner.invoke(app, ["approve", "anchor", "--file", str(anchor_file)])
    assert added.exit_code == 0, added.output
    checked = runner.invoke(app, ["approve", "verify", "--anchor", str(anchor_file)])
    assert checked.exit_code == 0, checked.output
    assert "matches the anchor" in checked.output
