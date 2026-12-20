# ADR-0003 — One LLM gateway for every call

**Status** Accepted, with one addition · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-06

**Eneko's reason:** No budget overshoot, every call logged, and a cost estimate I can see per run and per month.

**Addition (accepted 6 Dec):** Agent SDK costs are client-side estimates, not billing data (Agent SDK cost-tracking docs). Ledger entries from `agent_runner` are marked as estimates, and the ledger is compared with the Anthropic console once a month. **Built (19 Dec):** ledger field `dk.cost_source` = `api_usage` | `sdk_estimate` | `reserved_worst_case`. Also added: prompts over `max_prompt_tokens` (100k) are refused, keeping calls in the standard price tier; prompt-cache tokens are priced conservatively.

## Context
Four obligations apply to every model call: redact first, stay under a hard monthly budget, log cost and purpose, and stay reproducible and testable offline. Scattered calls make each obligation a code-review hope.

## Decision
`dk_agents.shared.llm.gateway` is the only importer of `anthropic` (import contract C2). Pipeline per call:
1. Input must be `RedactedText` / `RedactedDoc`, which only `shared.redact` can construct.
2. Cache lookup: key = sha256(model, prompt id@version, schema@version, input sha).
3. **Budget reservation** at worst case (estimated input + `max_tokens` output). Refuse if it would exceed the monthly cap.
4. Call with retries, backoff and timeout.
5. Append to `data/logs/llm_calls.jsonl` (tokens, cache tokens, cost USD + EUR, task, prompt version, run id).
6. Validate against the schema; one repair retry; otherwise `ValidationFailure` → approval queue.
7. Store in the cache.

Modes: `live`, `record`, `replay` (CI), `off`.

## Research update (5 Dec)
- **Agent SDK coverage:** the Claude Agent SDK runs Claude Code as a subprocess, so its spend never passes through our `anthropic` import. `claude_agent_sdk` is imported only in `shared/llm/agent_runner.py` (contract C2). Before a run: reserve `max_budget_usd` + one worst-case response against the monthly EUR cap (the SDK's cap is checked after each response and can be exceeded by one response; its default is no limit). After: reconcile `ResultMessage.total_cost_usd` into the ledger.
- **OTel GenAI field names** in the ledger (`gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`) so data can move to any OTel backend later.
- **Agent replay** happens at the MCP-tool boundary (recorded tool results); agent loops are evaluated live on a schedule, budget-capped.
- Still no LiteLLM/Langfuse/Braintrust. promptfoo (it has an Agent SDK provider) only if week 6 has time.

## Alternatives considered
- *Decorator on each call site*: easy to forget.
- *Console spend limit only*: coarse, monthly, no per-task visibility, and doesn't stop an expensive call already in flight.

## Consequences
- ✅ Cost per run and per task comes straight from the ledger (a case-study metric).
- ✅ CI runs with no key and no network.
- ⚠️ Pricing in `config.toml` must be checked against Anthropic's pricing page (`verified_on` field).

## Revisit if
Reservation over-estimates block legitimate work (e.g. near the cap). Then switch to a token-count pre-flight call.
