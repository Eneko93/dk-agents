# ADR-0003 — One LLM gateway for every call

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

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

## Alternatives considered
- *Decorator on each call site*: easy to forget.
- *Console spend limit only*: coarse, monthly, no per-task visibility, and doesn't stop an expensive call already in flight.

## Consequences
- ✅ Cost per run and per task comes straight from the ledger (a case-study metric).
- ✅ CI runs with no key and no network.
- ⚠️ Pricing in `config.toml` must be checked against Anthropic's pricing page (`verified_on` field).

## Revisit if
Reservation over-estimates block legitimate work (e.g. near the cap). Then switch to a token-count pre-flight call.
