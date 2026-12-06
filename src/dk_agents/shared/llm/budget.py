"""Model lookup, pricing and budget reservation, shared by the gateway and the agent runner.

ADR-0003 / rule A3.2: before any call, reserve the *worst case* against the monthly EUR cap,
so a single call can't push spend over it. Actual cost is logged after the call.
"""

from __future__ import annotations

import math
from datetime import datetime
from decimal import Decimal
from typing import Literal

from dk_agents.shared.config import Settings
from dk_agents.shared.llm.errors import BudgetExceededError, GatewayConfigError
from dk_agents.shared.llm.ledger import Ledger

ModelAlias = Literal["classify", "extract", "explain"]

MTOK = Decimal(1_000_000)
# Conservative: Danish text tokenises worse than English, so assume ~3 chars per token.
CHARS_PER_TOKEN_ESTIMATE = 3


def model_for(settings: Settings, alias: ModelAlias) -> str:
    model: str | None = getattr(settings, f"model_{alias}")
    if not model:
        raise GatewayConfigError(
            f"model_{alias} is not set. Fill it in config.toml from Anthropic's models page."
        )
    return model


def prices_for(settings: Settings, model: str) -> tuple[Decimal, Decimal]:
    """(input, output) USD per million tokens. Unpriced models are refused."""
    p = settings.pricing.get(model)
    if p is None:
        raise GatewayConfigError(
            f"No price for '{model}' in config.toml [pricing]. Unpriced calls are refused "
            "because the budget cap can't be enforced without a price."
        )
    return Decimal(p["input_usd_per_mtok"]), Decimal(p["output_usd_per_mtok"])


def estimate_tokens(*texts: str | None) -> int:
    return math.ceil(sum(len(t or "") for t in texts) / CHARS_PER_TOKEN_ESTIMATE)


def cost_usd(
    input_tokens: int, output_tokens: int, price_in: Decimal, price_out: Decimal
) -> Decimal:
    return (Decimal(input_tokens) * price_in + Decimal(output_tokens) * price_out) / MTOK


def to_eur(settings: Settings, usd: Decimal) -> Decimal:
    return usd * settings.eur_per_usd


def reserve(
    settings: Settings, ledger: Ledger, now: datetime, worst_usd: Decimal, label: str
) -> None:
    """Refuse unless this month's spend plus the worst case fits under the cap."""
    worst_eur = to_eur(settings, worst_usd)
    spent = ledger.month_spend_eur(now)
    cap = settings.monthly_budget_eur
    if spent + worst_eur > cap:
        raise BudgetExceededError(
            f"Refused: spent €{spent:.4f} this month; worst case for '{label}' is "
            f"€{worst_eur:.4f}; cap is €{cap}. Raise monthly_budget_eur or wait."
        )
