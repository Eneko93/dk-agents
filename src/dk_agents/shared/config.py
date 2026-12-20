"""Settings: non-secret defaults in config.toml, secrets in .env (or the environment).

Precedence (highest first): environment variables → .env → config.toml → defaults below.
Secrets are SecretStr, so they never appear in repr() or logs.
All file locations derive from `data_dir` here, so there's exactly one place to look.
"""

from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

LlmMode = Literal["off", "replay", "record", "live"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        toml_file="config.toml",
        extra="ignore",
    )

    # Model aliases (never hard-code model IDs; verify names in Anthropic's docs)
    model_classify: str | None = None
    model_extract: str | None = None
    model_explain: str | None = None

    # Cost control (ADR-0003)
    monthly_budget_eur: Decimal = Field(default=Decimal("20"), gt=0)
    llm_mode: LlmMode = "off"
    eur_per_usd: Decimal = Field(default=Decimal("0.90"), gt=0)  # VERIFY occasionally
    # model id -> {"input_usd_per_mtok": "...", "output_usd_per_mtok": "..."} (strings → Decimal)
    pricing: dict[str, dict[str, Decimal]] = Field(default_factory=dict)
    # Larger prompts are refused: some models bill a higher tier above ~100k input tokens,
    # and no prompt in this project should be anywhere near that size.
    max_prompt_tokens: int = Field(default=100_000, gt=0)

    # Personal data lives here, outside the repo (rule A2.4)
    data_dir: Path = Path("data")

    # Redaction (rule A2.2): local NER model for names; VERIFY the name for your DaCy version
    ner_model: str = "medium"

    # Secrets (from .env only; never committed)
    anthropic_api_key: SecretStr | None = None
    ibkr_flex_token: SecretStr | None = None
    ibkr_query_id: SecretStr | None = None

    # ------------------------------------------------------------------ derived paths
    @property
    def ledger_path(self) -> Path:
        return self.data_dir / "logs" / "llm_calls.jsonl"

    @property
    def llm_cache_dir(self) -> Path:
        return self.data_dir / "cache" / "llm"

    @property
    def approvals_path(self) -> Path:
        return self.data_dir / "approvals" / "log.jsonl"

    @property
    def known_names_path(self) -> Path:
        return self.data_dir / "redact" / "names.txt"

    @property
    def demo_dir(self) -> Path:
        return self.data_dir / "demo"

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            TomlConfigSettingsSource(settings_cls),
        )
