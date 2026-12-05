"""The single choke point for LLM calls (ADR-0003, architecture §4.5).

Every call: redacted input only → cache → budget reservation at worst case → call →
ledger → cache store. Modes:
  off     refuse every call (default; CI)
  replay  cache only; a miss is an error (offline tests)
  record  live calls, results cached (build fixtures from public/synthetic docs only)
  live    live calls, results cached

v0 (week 1) returns plain text. Schema validation with one repair retry arrives with the
first structured task (week 2 classifier).
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, Protocol

from dk_agents.shared.config import Settings
from dk_agents.shared.llm.ledger import Ledger, LedgerEntry
from dk_agents.shared.redact import RedactedText

ModelAlias = Literal["classify", "extract", "explain"]
MTOK = Decimal(1_000_000)
# Conservative: Danish text tokenises worse than English, so assume ~3 chars per token.
CHARS_PER_TOKEN_ESTIMATE = 3


class GatewayError(RuntimeError):
    """Base class: every refusal says why."""


class LlmDisabledError(GatewayError):
    pass


class BudgetExceededError(GatewayError):
    pass


class GatewayConfigError(GatewayError):
    pass


class ReplayMissError(GatewayError):
    pass


@dataclass(frozen=True)
class LlmTask:
    name: str
    model_alias: ModelAlias
    prompt_id: str  # e.g. "demo/v1": part of the cache key and the ledger
    max_tokens: int
    system: str | None = None


@dataclass(frozen=True)
class LlmResult:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    cost_eur: Decimal
    cache_hit: bool
    call_id: str


class MessagesClient(Protocol):
    """The slice of anthropic.Anthropic().messages the gateway uses (fakeable in tests)."""

    def create(self, **kwargs: Any) -> Any: ...


class Gateway:
    def __init__(
        self,
        settings: Settings,
        client: MessagesClient | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.settings = settings
        self._client = client
        self._clock = clock
        logs = settings.data_dir / "logs"
        self.ledger = Ledger(logs / "llm_calls.jsonl")
        self.cache_dir: Path = settings.data_dir / "cache" / "llm"

    # ------------------------------------------------------------------ public
    def complete(
        self,
        task: LlmTask,
        user: RedactedText,
        *,
        purpose: str,
        run_id: str | None = None,
        force: bool = False,
    ) -> LlmResult:
        if not isinstance(user, RedactedText):
            raise TypeError("Gateway only accepts RedactedText; call shared.redact.redact() first")

        mode = self.settings.llm_mode
        if mode == "off":
            raise LlmDisabledError("llm_mode is 'off'. Set LLM_MODE=live (or record) to call.")

        model = self._model_for(task.model_alias)
        key = self._cache_key(model, task, user)
        cached = None if force else self._cache_get(key)
        if cached is not None:
            return self._record_cache_hit(task, model, cached, purpose, run_id)
        if mode == "replay":
            raise ReplayMissError(f"No cached response for task '{task.name}' (key {key[:12]}).")

        price_in, price_out = self._prices_for(model)
        self._reserve_budget(task, user, price_in, price_out)

        response = self._client_or_default().create(
            model=model,
            max_tokens=task.max_tokens,
            messages=[{"role": "user", "content": user.text}],
            **({"system": task.system} if task.system else {}),
        )
        text = "".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        )
        usage = response.usage
        cost_usd = self._cost_usd(usage, price_in, price_out)
        result = LlmResult(
            text=text,
            model=model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_eur=self._to_eur(cost_usd),
            cache_hit=False,
            call_id=uuid.uuid4().hex[:12],
        )
        self._log(task, result, purpose, run_id, usage, cost_usd)
        self._cache_put(key, result)
        return result

    # ------------------------------------------------------------------ config
    def _model_for(self, alias: ModelAlias) -> str:
        model = getattr(self.settings, f"model_{alias}")
        if not model:
            raise GatewayConfigError(
                f"model_{alias} is not set. Fill it in config.toml from Anthropic's models page."
            )
        return model

    def _prices_for(self, model: str) -> tuple[Decimal, Decimal]:
        p = self.settings.pricing.get(model)
        if p is None:
            raise GatewayConfigError(
                f"No price for '{model}' in config.toml [pricing]. Unpriced calls are refused "
                "because the budget cap can't be enforced without a price."
            )
        return Decimal(p["input_usd_per_mtok"]), Decimal(p["output_usd_per_mtok"])

    def _client_or_default(self) -> MessagesClient:
        if self._client is None:
            import anthropic  # imported lazily: only the gateway talks to the API (contract C2)

            key = self.settings.anthropic_api_key
            if key is None:
                raise GatewayConfigError("ANTHROPIC_API_KEY is not set in .env")
            self._client = anthropic.Anthropic(api_key=key.get_secret_value()).messages
        return self._client

    # ------------------------------------------------------------------ budget
    def _reserve_budget(
        self, task: LlmTask, user: RedactedText, price_in: Decimal, price_out: Decimal
    ) -> None:
        chars = len(user.text) + len(task.system or "")
        est_in = math.ceil(chars / CHARS_PER_TOKEN_ESTIMATE)
        worst_usd = (Decimal(est_in) * price_in + Decimal(task.max_tokens) * price_out) / MTOK
        worst_eur = self._to_eur(worst_usd)
        spent = self.ledger.month_spend_eur(self._clock())
        cap = self.settings.monthly_budget_eur
        if spent + worst_eur > cap:
            raise BudgetExceededError(
                f"Refused: spent €{spent:.4f} this month; worst case for '{task.name}' is "
                f"€{worst_eur:.4f}; cap is €{cap}. Raise monthly_budget_eur or wait."
            )

    def _cost_usd(self, usage: Any, price_in: Decimal, price_out: Decimal) -> Decimal:
        # v0 bills cache reads/writes at the input price (conservative). Refine when prompt
        # caching is used (week 3).
        tokens_in = (
            usage.input_tokens
            + (getattr(usage, "cache_read_input_tokens", 0) or 0)
            + (getattr(usage, "cache_creation_input_tokens", 0) or 0)
        )
        return (Decimal(tokens_in) * price_in + Decimal(usage.output_tokens) * price_out) / MTOK

    def _to_eur(self, usd: Decimal) -> Decimal:
        return usd * self.settings.eur_per_usd

    # ------------------------------------------------------------------ ledger
    def _log(
        self,
        task: LlmTask,
        result: LlmResult,
        purpose: str,
        run_id: str | None,
        usage: Any,
        cost_usd: Decimal,
    ) -> None:
        self.ledger.append(
            LedgerEntry(
                ts=self._clock().isoformat(),
                call_id=result.call_id,
                task=task.name,
                purpose=purpose,
                model=result.model,
                prompt_id=task.prompt_id,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                cache_read_tokens=getattr(usage, "cache_read_input_tokens", 0) or 0,
                cache_write_tokens=getattr(usage, "cache_creation_input_tokens", 0) or 0,
                cost_usd=str(cost_usd),
                cost_eur=str(result.cost_eur),
                cache_hit=result.cache_hit,
                run_id=run_id,
            )
        )

    def _record_cache_hit(
        self, task: LlmTask, model: str, cached: dict[str, Any], purpose: str, run_id: str | None
    ) -> LlmResult:
        result = LlmResult(
            text=cached["text"],
            model=model,
            input_tokens=cached["input_tokens"],
            output_tokens=cached["output_tokens"],
            cost_eur=Decimal("0"),
            cache_hit=True,
            call_id=uuid.uuid4().hex[:12],
        )
        self.ledger.append(
            LedgerEntry(
                ts=self._clock().isoformat(),
                call_id=result.call_id,
                task=task.name,
                purpose=purpose,
                model=model,
                prompt_id=task.prompt_id,
                input_tokens=0,
                output_tokens=0,
                cache_read_tokens=0,
                cache_write_tokens=0,
                cost_usd="0",
                cost_eur="0",
                cache_hit=True,
                run_id=run_id,
            )
        )
        return result

    # ------------------------------------------------------------------ cache
    def _cache_key(self, model: str, task: LlmTask, user: RedactedText) -> str:
        material = json.dumps(
            [model, task.prompt_id, task.system, task.max_tokens, user.text], ensure_ascii=False
        )
        return hashlib.sha256(material.encode("utf-8")).hexdigest()

    def _cache_get(self, key: str) -> dict[str, Any] | None:
        path = self.cache_dir / f"{key}.json"
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def _cache_put(self, key: str, result: LlmResult) -> None:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "text": result.text,
            "model": result.model,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
        }
        (self.cache_dir / f"{key}.json").write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
