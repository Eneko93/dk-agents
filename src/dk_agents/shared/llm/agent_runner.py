"""Claude Agent SDK runs, governed by the gateway (ADR-0002, ADR-0003, rules A3.1-A3.4).

Why this module exists: the Agent SDK runs the Claude Code binary as a subprocess, so its API
spend never passes through our `anthropic` import, and its own `max_budget_usd` (default: no
limit) is checked only after each response. This runner is the only place allowed to import
`claude_agent_sdk` (import-linter C2), and it:

1. accepts only `RedactedText` prompts;
2. reserves `max_budget_usd` + one worst-case response against the monthly EUR cap before the run;
3. runs with least privilege: no built-in tools, only our in-process MCP tools, no settings
   loaded from disk, a strict MCP config, and a permission callback that denies anything else;
4. logs every tool call (PreToolUse hook) and subagent transcript paths (SubagentStop hook);
5. logs the SDK's reported `total_cost_usd` afterwards, marked `sdk_estimate`: it's computed on
   the client, not billing data, so compare the ledger with the Anthropic console monthly
   (ADR-0003). If no result arrives, it logs the reserved worst case (`reserved_worst_case`),
   so the budget errs on the safe side.

Agent loops aren't replayed byte-for-byte (rule A3.10): test the tools at the MCP boundary and
evaluate agents live, budget-capped, on a schedule.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, cast

from claude_agent_sdk import (
    AgentDefinition,
    ClaudeAgentOptions,
    HookContext,
    HookInput,
    HookJSONOutput,
    HookMatcher,
    PermissionResultAllow,
    PermissionResultDeny,
    ToolPermissionContext,
    query,
)

from dk_agents.shared.config import Settings
from dk_agents.shared.llm import budget
from dk_agents.shared.llm.budget import ModelAlias
from dk_agents.shared.llm.errors import (
    GatewayConfigError,
    GatewayError,
    LlmDisabledError,
    ReplayMissError,
)
from dk_agents.shared.llm.ledger import CostSource, Ledger, LedgerEntry
from dk_agents.shared.log import get_logger
from dk_agents.shared.redact import RedactedText

QueryFn = Callable[..., AsyncIterator[Any]]
log = get_logger(__name__)


@dataclass(frozen=True)
class AgentRunSpec:
    name: str
    model_alias: ModelAlias
    prompt_id: str  # versioned, e.g. "boligtjek_orchestrator/v1"
    system_prompt: str
    max_budget_usd: Decimal = Decimal("1.50")
    max_turns: int = 20
    # headroom: the SDK can overshoot its cap by one response
    max_response_tokens: int = 8_000
    agents: dict[str, AgentDefinition] | None = None
    mcp_servers: dict[str, Any] = field(default_factory=dict)
    # only tools whose name starts with this prefix may run (our in-process MCP server)
    allowed_tool_prefix: str = "mcp__dk__"
    allowed_tools: tuple[str, ...] = ()


@dataclass(frozen=True)
class AgentRunResult:
    subtype: str  # "success" | "error_max_turns" | "error_max_budget_usd" | ...
    is_error: bool
    result_text: str | None
    num_turns: int | None
    session_id: str | None
    cost_usd: Decimal
    cost_eur: Decimal
    input_tokens: int
    output_tokens: int
    cost_source: CostSource
    tool_calls: tuple[str, ...]
    denied_tools: tuple[str, ...]
    transcript_paths: tuple[str, ...]
    call_id: str

    @property
    def budget_exhausted(self) -> bool:
        return self.subtype == "error_max_budget_usd"


class AgentRunner:
    def __init__(
        self,
        settings: Settings,
        query_fn: QueryFn | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.settings = settings
        self._query = query_fn or query
        self._clock = clock
        self.ledger = Ledger(settings.ledger_path)

    # ------------------------------------------------------------------ public
    def run_sync(self, spec: AgentRunSpec, prompt: RedactedText, **kw: Any) -> AgentRunResult:
        return asyncio.run(self.run(spec, prompt, **kw))

    async def run(
        self,
        spec: AgentRunSpec,
        prompt: RedactedText,
        *,
        purpose: str,
        run_id: str | None = None,
    ) -> AgentRunResult:
        if not isinstance(prompt, RedactedText):
            raise TypeError("AgentRunner only accepts RedactedText; call shared.redact first")
        mode = self.settings.llm_mode
        if mode == "off":
            raise LlmDisabledError("llm_mode is 'off'. Set LLM_MODE=live to run agents.")
        if mode == "replay":
            raise ReplayMissError(
                "Agent loops aren't replayed. Test tools at the MCP boundary (rule A3.10)."
            )

        model = budget.model_for(self.settings, spec.model_alias)
        price_in, price_out = budget.prices_for(self.settings, model)
        tool_calls: list[str] = []
        denied: list[str] = []
        transcripts: list[str] = []
        # Build options first: a missing API key fails before any budget is reserved.
        options = self.build_options(spec, model, tool_calls, denied, transcripts)

        prompt_tokens = budget.estimate_tokens(prompt.text, spec.system_prompt)
        budget.check_prompt_size(self.settings, prompt_tokens, spec.name)
        headroom_usd = budget.cost_usd(
            prompt_tokens,
            spec.max_response_tokens,
            price_in,
            price_out,
        )
        worst_usd = spec.max_budget_usd + headroom_usd
        budget.reserve(self.settings, self.ledger, self._clock(), worst_usd, spec.name)
        log.info("agent.start", agent=spec.name, model=model, cap_usd=str(spec.max_budget_usd))

        result_msg: Any = None
        try:
            async for message in self._query(prompt=_as_stream(prompt), options=options):
                if _is_result(message):
                    result_msg = message
        finally:  # always record cost, even if the run crashed
            cost_usd, cost_source = _reconcile(result_msg, worst_usd)
            call_id = self._record(spec, model, purpose, run_id, result_msg, cost_usd, cost_source)

        log.info(
            "agent.end",
            agent=spec.name,
            subtype=getattr(result_msg, "subtype", None),
            cost_usd=str(cost_usd),
            cost_source=cost_source,
            tool_calls=len(tool_calls),
            denied=denied,
        )
        if result_msg is None:
            raise GatewayError(
                f"Agent run '{spec.name}' ended without a result; logged the reserved worst "
                f"case (${worst_usd:.4f}) as its cost."
            )
        usage = _usage(result_msg)
        return AgentRunResult(
            subtype=str(result_msg.subtype),
            is_error=bool(getattr(result_msg, "is_error", False)),
            result_text=getattr(result_msg, "result", None),
            num_turns=getattr(result_msg, "num_turns", None),
            session_id=getattr(result_msg, "session_id", None),
            cost_usd=cost_usd,
            cost_eur=budget.to_eur(self.settings, cost_usd),
            input_tokens=usage["input_tokens"],
            output_tokens=usage["output_tokens"],
            cost_source=cost_source,
            tool_calls=tuple(tool_calls),
            denied_tools=tuple(denied),
            transcript_paths=tuple(transcripts),
            call_id=call_id,
        )

    def _record(
        self,
        spec: AgentRunSpec,
        model: str,
        purpose: str,
        run_id: str | None,
        result_msg: Any,
        cost_usd: Decimal,
        cost_source: CostSource,
    ) -> str:
        usage = _usage(result_msg)
        call_id = uuid.uuid4().hex[:12]
        self.ledger.append(
            LedgerEntry(
                ts=self._clock().isoformat(),
                call_id=call_id,
                task=spec.name,
                purpose=purpose,
                model=model,
                prompt_id=spec.prompt_id,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
                cache_read_tokens=usage["cache_read_input_tokens"],
                cache_write_tokens=usage["cache_creation_input_tokens"],
                cost_usd=str(cost_usd),
                cost_eur=str(budget.to_eur(self.settings, cost_usd)),
                cache_hit=False,
                run_id=run_id,
                operation="invoke_agent",
                cost_source=cost_source,
            )
        )
        return call_id

    # ------------------------------------------------------------------ options
    def build_options(
        self,
        spec: AgentRunSpec,
        model: str,
        tool_calls: list[str],
        denied: list[str],
        transcripts: list[str],
    ) -> ClaudeAgentOptions:
        key = self.settings.anthropic_api_key
        if key is None:
            raise GatewayConfigError("ANTHROPIC_API_KEY is not set in .env")

        async def log_tool_use(
            input_data: HookInput, tool_use_id: str | None, ctx: HookContext
        ) -> HookJSONOutput:
            tool_calls.append(str(cast(dict[str, Any], input_data).get("tool_name", "?")))
            return {}

        async def record_transcript(
            input_data: HookInput, tool_use_id: str | None, ctx: HookContext
        ) -> HookJSONOutput:
            data = cast(dict[str, Any], input_data)
            path = data.get("agent_transcript_path") or data.get("transcript_path")
            if path:
                transcripts.append(str(path))
            return {}

        prefix = spec.allowed_tool_prefix

        async def only_our_tools(
            tool_name: str, tool_input: dict[str, Any], ctx: ToolPermissionContext
        ) -> PermissionResultAllow | PermissionResultDeny:
            if tool_name.startswith(prefix):
                return PermissionResultAllow()
            denied.append(tool_name)
            return PermissionResultDeny(message=f"Tool '{tool_name}' is not allowed here.")

        return ClaudeAgentOptions(
            tools=[],  # no built-in tools (file, shell, web)
            allowed_tools=list(spec.allowed_tools),
            mcp_servers=spec.mcp_servers,
            strict_mcp_config=True,  # only the MCP servers we pass, nothing from disk
            setting_sources=[],  # don't load user/project/local settings or hooks
            system_prompt=spec.system_prompt,
            model=model,
            max_turns=spec.max_turns,
            # the SDK takes a float; it's a cap, not a money calculation
            max_budget_usd=float(spec.max_budget_usd),
            agents=spec.agents,
            can_use_tool=only_our_tools,
            hooks={
                "PreToolUse": [HookMatcher(hooks=[log_tool_use])],
                "SubagentStop": [HookMatcher(hooks=[record_transcript])],
            },
            env={"ANTHROPIC_API_KEY": key.get_secret_value()},
        )


_USAGE_KEYS = (
    "input_tokens",
    "output_tokens",
    "cache_read_input_tokens",
    "cache_creation_input_tokens",
)


def _usage(result_msg: Any) -> dict[str, int]:
    raw = (getattr(result_msg, "usage", None) or {}) if result_msg is not None else {}
    return {k: int(raw.get(k, 0) or 0) for k in _USAGE_KEYS}


def _reconcile(result_msg: Any, worst_usd: Decimal) -> tuple[Decimal, CostSource]:
    """The SDK's reported cost if it gave one; otherwise the reserved worst case."""
    reported = getattr(result_msg, "total_cost_usd", None) if result_msg is not None else None
    if reported is None:
        return worst_usd, "reserved_worst_case"
    return Decimal(str(reported)), "sdk_estimate"


def _is_result(message: Any) -> bool:
    return hasattr(message, "total_cost_usd") and hasattr(message, "subtype")


async def _as_stream(prompt: RedactedText) -> AsyncIterator[dict[str, Any]]:
    """Streaming-mode prompt (required by the SDK when a permission callback is used)."""
    yield {"type": "user", "message": {"role": "user", "content": prompt.text}}
