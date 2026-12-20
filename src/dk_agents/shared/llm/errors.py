"""Gateway errors: every refusal says why (shared by the chat gateway and the agent runner)."""

from dk_agents.errors import DkError


class GatewayError(DkError):
    """Base class for gateway refusals."""


class LlmDisabledError(GatewayError):
    """`llm_mode` doesn't allow live calls."""


class BudgetExceededError(GatewayError):
    """The worst case of this call would exceed the monthly cap."""


class GatewayConfigError(GatewayError):
    """A model, price or API key is missing from the configuration."""


class PromptTooLargeError(GatewayError):
    """The prompt is over `max_prompt_tokens` (keeps calls in the standard price tier)."""


class ReplayMissError(GatewayError):
    """Replay mode, and no cached response exists."""
