from decimal import Decimal

import pytest

from dk_agents.shared.config import Settings


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    """Run in an empty folder so the real .env / config.toml can't leak into tests."""
    monkeypatch.chdir(tmp_path)
    for var in ("ANTHROPIC_API_KEY", "MONTHLY_BUDGET_EUR", "MODEL_EXTRACT", "LLM_MODE"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path


def test_defaults_are_safe(isolated) -> None:
    s = Settings()
    assert s.monthly_budget_eur == Decimal("20")
    assert isinstance(s.monthly_budget_eur, Decimal)
    assert s.llm_mode == "off"  # nothing calls the API unless explicitly enabled


def test_toml_then_env_precedence(isolated, monkeypatch) -> None:
    (isolated / "config.toml").write_text(
        'monthly_budget_eur = "15"\nmodel_extract = "from-toml"\n', encoding="utf-8"
    )
    assert Settings().monthly_budget_eur == Decimal("15")
    monkeypatch.setenv("MODEL_EXTRACT", "from-env")
    assert Settings().model_extract == "from-env"


def test_secrets_never_appear_in_repr(isolated, monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-should-not-leak")
    s = Settings()
    assert "sk-ant-should-not-leak" not in repr(s)
    assert s.anthropic_api_key is not None
    assert s.anthropic_api_key.get_secret_value() == "sk-ant-should-not-leak"
