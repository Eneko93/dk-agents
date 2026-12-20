"""Agent SDK runner with a fake SDK: no subprocess, no network, no cost."""  # synthetic-pii-ok

import asyncio
import json
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest
from pydantic import SecretStr

from dk_agents.shared.config import Settings
from dk_agents.shared.llm.agent_runner import AgentRunner, AgentRunSpec
from dk_agents.shared.llm.errors import (
    BudgetExceededError,
    GatewayError,
    LlmDisabledError,
    ReplayMissError,
)
from dk_agents.shared.redact import redact

NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)
SPEC = AgentRunSpec(
    name="boligtjek_orchestrator",
    model_alias="extract",
    prompt_id="boligtjek_orchestrator/v1",
    system_prompt="You coordinate document analysts.",
    max_budget_usd=Decimal("1.50"),
    max_response_tokens=1000,
)


class FakeSDK:
    def __init__(self, result=None, extra_messages=()):
        self.result = result
        self.extra = list(extra_messages)
        self.options = None
        self.prompts: list[dict] = []

    def __call__(self, *, prompt, options):
        self.options = options
        return self._gen(prompt)

    async def _gen(self, prompt):
        async for m in prompt:
            self.prompts.append(m)
        for m in self.extra:
            yield m
        if self.result is not None:
            yield self.result


def ok_result(cost=0.42):
    return SimpleNamespace(
        subtype="success",
        is_error=False,
        result="done",
        num_turns=3,
        session_id="sess-1",
        total_cost_usd=cost,
        usage={"input_tokens": 12000, "output_tokens": 900, "cache_read_input_tokens": 0},
    )


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    monkeypatch.chdir(tmp_path)
    return Settings(
        llm_mode="live",
        model_extract="test-model",
        data_dir=tmp_path / "data",
        monthly_budget_eur=Decimal("20"),
        eur_per_usd=Decimal("1"),
        anthropic_api_key=SecretStr("sk-ant-test"),
        pricing={
            "test-model": {"input_usd_per_mtok": Decimal(3), "output_usd_per_mtok": Decimal(15)}
        },
    )


def run(settings, fake, prompt="Analyse listing X"):
    runner = AgentRunner(settings, query_fn=fake, clock=lambda: NOW)
    return runner, runner.run_sync(SPEC, redact(prompt), purpose="unit test")


def test_raw_string_is_rejected(settings) -> None:
    runner = AgentRunner(settings, query_fn=FakeSDK(ok_result()), clock=lambda: NOW)
    with pytest.raises(TypeError, match="RedactedText"):
        runner.run_sync(SPEC, "raw text", purpose="t")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("mode", "error"), [("off", LlmDisabledError), ("replay", ReplayMissError)]
)
def test_off_and_replay_modes_refuse(settings, mode, error) -> None:
    fake = FakeSDK(ok_result())
    with pytest.raises(error):
        run(settings.model_copy(update={"llm_mode": mode}), fake)
    assert fake.options is None


def test_successful_run_is_logged_as_an_sdk_estimate(settings) -> None:
    runner, result = run(settings, FakeSDK(ok_result(0.42)))
    assert result.subtype == "success"
    assert result.cost_source == "sdk_estimate"
    assert result.cost_usd == Decimal("0.42")
    [entry] = runner.ledger.entries()
    assert entry.operation == "invoke_agent"
    assert entry.cost_eur == "0.42"
    assert entry.cost_source == "sdk_estimate"
    raw = json.loads(runner.ledger.path.read_text(encoding="utf-8").splitlines()[0])
    assert raw["gen_ai.request.model"] == "test-model"
    assert raw["gen_ai.usage.input_tokens"] == 12000
    assert raw["gen_ai.operation.name"] == "invoke_agent"


def test_least_privilege_options(settings) -> None:
    fake = FakeSDK(ok_result())
    run(settings, fake)
    o = fake.options
    assert o.tools == []  # no built-in file/shell/web tools
    assert o.setting_sources == []  # nothing loaded from disk
    assert o.strict_mcp_config is True
    assert o.max_budget_usd == 1.5
    assert o.max_turns == 20
    assert set(o.hooks) == {"PreToolUse", "SubagentStop"}
    deny = asyncio.run(o.can_use_tool("Bash", {"command": "cat data/x"}, None))
    allow = asyncio.run(o.can_use_tool("mcp__dk__get_redacted_page", {}, None))
    assert type(deny).__name__ == "PermissionResultDeny"
    assert type(allow).__name__ == "PermissionResultAllow"


def test_prompt_on_the_wire_is_redacted(settings) -> None:
    fake = FakeSDK(ok_result())
    run(settings, fake, prompt="Sælgers CPR 010180-1234")
    sent = fake.prompts[0]["message"]["content"]
    assert "010180-1234" not in sent
    assert "[CPR_1]" in sent


def test_budget_is_reserved_before_the_run(settings) -> None:
    tight = settings.model_copy(update={"monthly_budget_eur": Decimal("1.00")})
    fake = FakeSDK(ok_result())
    with pytest.raises(BudgetExceededError, match="cap"):  # 1.50 cap + headroom > €1
        run(tight, fake)
    assert fake.options is None


def test_missing_result_logs_the_reserved_worst_case(settings) -> None:
    runner = AgentRunner(settings, query_fn=FakeSDK(result=None), clock=lambda: NOW)
    with pytest.raises(GatewayError, match="without a result"):
        runner.run_sync(SPEC, redact("x"), purpose="t")
    [entry] = runner.ledger.entries()
    assert entry.cost_source == "reserved_worst_case"
    assert Decimal(entry.cost_usd) > Decimal("1.50")  # cap + one-response headroom


def test_budget_exhaustion_is_reported_not_hidden(settings) -> None:
    exhausted = ok_result(1.51)
    exhausted.subtype, exhausted.is_error = "error_max_budget_usd", True
    _, result = run(settings, FakeSDK(exhausted))
    assert result.budget_exhausted
    assert result.is_error


def test_hooks_record_tool_calls_and_transcripts(settings) -> None:
    runner = AgentRunner(settings, query_fn=FakeSDK(ok_result()), clock=lambda: NOW)
    calls, denied, transcripts = [], [], []
    o = runner.build_options(SPEC, "test-model", calls, denied, transcripts)
    asyncio.run(
        o.hooks["PreToolUse"][0].hooks[0]({"tool_name": "mcp__dk__list_documents"}, None, None)
    )
    asyncio.run(
        o.hooks["SubagentStop"][0].hooks[0]({"agent_transcript_path": "/t/a.jsonl"}, None, None)
    )
    assert calls == ["mcp__dk__list_documents"]
    assert transcripts == ["/t/a.jsonl"]
