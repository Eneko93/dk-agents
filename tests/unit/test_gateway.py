"""Gateway behaviour with a fake client: no network, no key, no cost.  synthetic-pii-ok"""

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from pydantic import SecretStr

from dk_agents.shared.config import Settings
from dk_agents.shared.llm import budget
from dk_agents.shared.llm.gateway import (
    BudgetExceededError,
    Gateway,
    GatewayConfigError,
    LlmDisabledError,
    LlmTask,
    PromptTooLargeError,
    ReplayMissError,
)
from dk_agents.shared.llm.ledger import LedgerEntry
from dk_agents.shared.redact import redact
from tests_support import FakeMessages

MODEL = "test-model"
TASK = LlmTask(name="demo", model_alias="explain", prompt_id="demo/v1", max_tokens=100)
NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


@pytest.fixture
def settings(tmp_path, monkeypatch) -> Settings:
    monkeypatch.chdir(tmp_path)  # no real config.toml / .env
    return Settings(
        llm_mode="live",
        model_explain=MODEL,
        data_dir=tmp_path / "data",
        monthly_budget_eur=Decimal("1"),
        eur_per_usd=Decimal("1"),
        pricing={MODEL: {"input_usd_per_mtok": Decimal("3"), "output_usd_per_mtok": Decimal("15")}},
    )


def make(settings: Settings, fake: FakeMessages | None = None) -> tuple[Gateway, FakeMessages]:
    fake = fake or FakeMessages()
    return Gateway(settings, client=fake, clock=lambda: NOW), fake


def test_raw_string_is_rejected(settings) -> None:
    gw, _ = make(settings)
    with pytest.raises(TypeError, match="RedactedText"):
        gw.complete(TASK, "unredacted text", purpose="test")  # type: ignore[arg-type]


def test_off_mode_refuses(settings) -> None:
    gw, fake = make(settings.model_copy(update={"llm_mode": "off"}))
    with pytest.raises(LlmDisabledError):
        gw.complete(TASK, redact("hi"), purpose="test")
    assert fake.calls == []


def test_missing_model_or_price_is_refused(settings) -> None:
    gw, _ = make(settings.model_copy(update={"model_explain": None}))
    with pytest.raises(GatewayConfigError, match="model_explain"):
        gw.complete(TASK, redact("hi"), purpose="test")
    gw, _ = make(settings.model_copy(update={"pricing": {}}))
    with pytest.raises(GatewayConfigError, match="No price"):
        gw.complete(TASK, redact("hi"), purpose="test")


def test_successful_call_is_logged_with_exact_decimal_cost(settings) -> None:
    gw, fake = make(settings)
    result = gw.complete(TASK, redact("Hej, CPR 010180-1234"), purpose="unit test")

    assert result.text == "ok"
    assert "010180-1234" not in fake.calls[0]["messages"][0]["content"]  # redacted on the wire
    # 1000 in x $3/M + 50 out x $15/M = $0.003 + $0.00075 = $0.00375
    assert result.cost_eur == Decimal("0.00375")
    [entry] = gw.ledger.entries()
    assert entry.cost_eur == "0.00375"
    assert entry.task == "demo"
    assert entry.purpose == "unit test"


def test_second_identical_call_is_a_free_cache_hit(settings) -> None:
    gw, fake = make(settings)
    gw.complete(TASK, redact("same input"), purpose="test")
    again = gw.complete(TASK, redact("same input"), purpose="test")
    assert again.cache_hit
    assert again.cost_eur == 0
    assert len(fake.calls) == 1
    assert [e.cache_hit for e in gw.ledger.entries()] == [False, True]


def test_budget_reservation_refuses_before_calling(settings) -> None:
    gw, fake = make(settings)
    gw.ledger.append(  # €0.9995 already spent this month; cap is €1
        LedgerEntry(
            ts=NOW.isoformat(),
            call_id="x",
            task="earlier",
            purpose="seed",
            model=MODEL,
            prompt_id="p",
            input_tokens=0,
            output_tokens=0,
            cache_read_tokens=0,
            cache_write_tokens=0,
            cost_usd="0.9995",
            cost_eur="0.9995",
            cache_hit=False,
        )
    )
    # worst case = 100 max_tokens x $15/M = $0.0015 output alone → over the cap
    with pytest.raises(BudgetExceededError, match="cap"):
        gw.complete(TASK, redact("hi"), purpose="test")
    assert fake.calls == []


def test_last_months_spend_does_not_count(settings) -> None:
    gw, fake = make(settings)
    gw.ledger.append(
        LedgerEntry(
            ts="2026-11-30T23:59:00+00:00",
            call_id="x",
            task="old",
            purpose="seed",
            model=MODEL,
            prompt_id="p",
            input_tokens=0,
            output_tokens=0,
            cache_read_tokens=0,
            cache_write_tokens=0,
            cost_usd="5",
            cost_eur="5",
            cache_hit=False,
        )
    )
    gw.complete(TASK, redact("hi"), purpose="test")
    assert len(fake.calls) == 1


def test_replay_mode_serves_cache_and_refuses_misses(settings) -> None:
    gw_live, _ = make(settings)
    gw_live.complete(TASK, redact("recorded"), purpose="record")

    gw_replay, fake = make(settings.model_copy(update={"llm_mode": "replay"}))
    assert gw_replay.complete(TASK, redact("recorded"), purpose="test").cache_hit
    with pytest.raises(ReplayMissError):
        gw_replay.complete(TASK, redact("never recorded"), purpose="test")
    assert fake.calls == []


def test_api_key_never_reaches_the_ledger(settings) -> None:
    s = settings.model_copy(update={"anthropic_api_key": SecretStr("sk-ant-secret-value")})
    gw, _ = make(s)
    gw.complete(TASK, redact("hi"), purpose="test")
    assert "sk-ant-secret-value" not in gw.ledger.path.read_text(encoding="utf-8")


def test_oversized_prompt_is_refused_before_any_call(settings) -> None:
    gw, fake = make(settings.model_copy(update={"max_prompt_tokens": 10}))
    with pytest.raises(PromptTooLargeError, match="max_prompt_tokens"):
        gw.complete(TASK, redact("word " * 100), purpose="test")
    assert fake.calls == []


def test_corrupt_cache_entry_is_treated_as_a_miss(settings) -> None:
    gw, fake = make(settings)
    gw.complete(TASK, redact("hello"), purpose="test")
    for entry in settings.llm_cache_dir.glob("*.json"):
        entry.write_text("{not json", encoding="utf-8")
    result = gw.complete(TASK, redact("hello"), purpose="test")
    assert not result.cache_hit
    assert len(fake.calls) == 2


def test_cache_tokens_are_priced_conservatively() -> None:
    plain = budget.cost_usd(1000, 0, Decimal(3), Decimal(15))
    cached = budget.cost_usd(0, 0, Decimal(3), Decimal(15), cache_read_tokens=1000)
    written = budget.cost_usd(0, 0, Decimal(3), Decimal(15), cache_write_tokens=1000)
    assert cached == plain  # never below the input price
    assert written == 2 * plain  # never below the highest write rate
