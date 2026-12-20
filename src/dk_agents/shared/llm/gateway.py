"""The single choke point for plain LLM calls (ADR-0003, architecture §4.5).

Flow of `Gateway.complete()`:

    RedactedText ─▶ cache? ─hit──────────────────────────────▶ result (cost 0, logged)
                      │miss
                      ▼
               reserve worst case vs monthly cap ─▶ API call ─▶ ledger ─▶ cache ─▶ result

Modes (`llm_mode` in config):
  off     refuse every call (default; CI)
  replay  cache only; a miss is an error (offline tests)
  record  live calls, results cached (build fixtures from public/synthetic docs only)
  live    live calls, results cached

v0 returns plain text. Structured output with one repair retry arrives with the first
structured task (week 2 classifier).
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Protocol, cast

from dk_agents.shared.config import Settings
from dk_agents.shared.llm import budget
from dk_agents.shared.llm.budget import ModelAlias
from dk_agents.shared.llm.errors import (
    BudgetExceededError,
    GatewayConfigError,
    GatewayError,
    LlmDisabledError,
    PromptTooLargeError,
    ReplayMissError,
)
from dk_agents.shared.llm.ledger import Ledger, LedgerEntry
from dk_agents.shared.log import get_logger
from dk_agents.shared.redact import RedactedText

__all__ = [
    "BudgetExceededError",
    "Gateway",
    "GatewayConfigError",
    "GatewayError",
    "LlmDisabledError",
    "LlmResult",
    "LlmTask",
    "PromptTooLargeError",
    "ReplayMissError",
]

log = get_logger(__name__)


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
    """The slice of `anthropic.Anthropic().messages` the gateway uses (fakeable in tests)."""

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
        self.ledger = Ledger(settings.ledger_path)

    def complete(
        self,
        task: LlmTask,
        user: RedactedText,
        *,
        purpose: str,
        run_id: str | None = None,
        force: bool = False,
    ) -> LlmResult:
        """Run one call. `force=True` skips the cache (never the budget check)."""
        if not isinstance(user, RedactedText):
            raise TypeError("Gateway only accepts RedactedText; call shared.redact.redact() first")
        mode = self.settings.llm_mode
        if mode == "off":
            raise LlmDisabledError("llm_mode is 'off'. Set LLM_MODE=live (or record) to call.")

        model = budget.model_for(self.settings, task.model_alias)
        key = _cache_key(model, task, user)
        cached = None if force else self._cache_get(key)
        if cached is not None:
            result = LlmResult(
                text=cached["text"],
                model=model,
                input_tokens=cached["input_tokens"],
                output_tokens=cached["output_tokens"],
                cost_eur=Decimal(0),
                cache_hit=True,
                call_id=_new_id(),
            )
            self._log(task, result, purpose, run_id, cost_usd=Decimal(0))
            return result
        if mode == "replay":
            raise ReplayMissError(f"No cached response for task '{task.name}' (key {key[:12]}).")

        price_in, price_out = budget.prices_for(self.settings, model)
        prompt_tokens = budget.estimate_tokens(user.text, task.system)
        budget.check_prompt_size(self.settings, prompt_tokens, task.name)
        worst_usd = budget.cost_usd(prompt_tokens, task.max_tokens, price_in, price_out)
        budget.reserve(self.settings, self.ledger, self._clock(), worst_usd, task.name)

        response = self._messages().create(
            model=model,
            max_tokens=task.max_tokens,
            messages=[{"role": "user", "content": user.text}],
            **({"system": task.system} if task.system else {}),
        )
        usage = response.usage
        cache_read = getattr(usage, "cache_read_input_tokens", 0) or 0
        cache_write = getattr(usage, "cache_creation_input_tokens", 0) or 0
        actual_usd = budget.cost_usd(
            usage.input_tokens,
            usage.output_tokens,
            price_in,
            price_out,
            cache_read_tokens=cache_read,
            cache_write_tokens=cache_write,
        )
        result = LlmResult(
            text="".join(b.text for b in response.content if getattr(b, "type", "") == "text"),
            model=model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cost_eur=budget.to_eur(self.settings, actual_usd),
            cache_hit=False,
            call_id=_new_id(),
        )
        self._log(task, result, purpose, run_id, actual_usd, cache_read, cache_write)
        self._cache_put(key, result)
        return result

    # ------------------------------------------------------------------ internals
    def _messages(self) -> MessagesClient:
        if self._client is None:
            import anthropic  # lazy: only the gateway talks to the API (contract C2)

            key = self.settings.anthropic_api_key
            if key is None:
                raise GatewayConfigError("ANTHROPIC_API_KEY is not set in .env")
            self._client = cast(
                MessagesClient, anthropic.Anthropic(api_key=key.get_secret_value()).messages
            )
        return self._client

    def _log(
        self,
        task: LlmTask,
        result: LlmResult,
        purpose: str,
        run_id: str | None,
        cost_usd: Decimal,
        cache_read: int = 0,
        cache_write: int = 0,
    ) -> None:
        self.ledger.append(
            LedgerEntry(
                ts=self._clock().isoformat(),
                call_id=result.call_id,
                task=task.name,
                purpose=purpose,
                model=result.model,
                prompt_id=task.prompt_id,
                input_tokens=0 if result.cache_hit else result.input_tokens,
                output_tokens=0 if result.cache_hit else result.output_tokens,
                cache_read_tokens=cache_read,
                cache_write_tokens=cache_write,
                cost_usd=str(cost_usd),
                cost_eur=str(result.cost_eur),
                cache_hit=result.cache_hit,
                run_id=run_id,
            )
        )
        log.info(
            "llm.call",
            task=task.name,
            model=result.model,
            cache_hit=result.cache_hit,
            cost_eur=str(result.cost_eur),
            call_id=result.call_id,
        )

    def _cache_get(self, key: str) -> dict[str, Any] | None:
        path = self.settings.llm_cache_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            data: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.warning("llm.cache_corrupt", path=str(path))  # treated as a miss
            return None
        return data

    def _cache_put(self, key: str, result: LlmResult) -> None:
        cache_dir = self.settings.llm_cache_dir
        cache_dir.mkdir(parents=True, exist_ok=True)
        payload = {
            "text": result.text,
            "model": result.model,
            "input_tokens": result.input_tokens,
            "output_tokens": result.output_tokens,
        }
        (cache_dir / f"{key}.json").write_text(json.dumps(payload, ensure_ascii=False), "utf-8")


def _cache_key(model: str, task: LlmTask, user: RedactedText) -> str:
    material = [model, task.prompt_id, task.system, task.max_tokens, user.text]
    return hashlib.sha256(json.dumps(material, ensure_ascii=False).encode("utf-8")).hexdigest()


def _new_id() -> str:
    return uuid.uuid4().hex[:12]
