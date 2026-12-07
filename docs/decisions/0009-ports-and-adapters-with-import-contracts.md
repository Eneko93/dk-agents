# ADR-0009 — src layout, ports and adapters, layers enforced by import-linter

**Status** Accepted · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** Keeps everything well organised and makes the rules impossible to break silently: CI fails if a layer imports what it shouldn't.

## Context
The handoff layout puts `shared/`, `rubrik/` and `boligtjek/` at the top level with `model/` folders mixing logic and I/O. Eneko already works in the *Architecture Patterns with Python* style (WindEtAl ADR-001).

## Decision
- One package `src/dk_agents/` with `shared`, `rubrik`, `boligtjek`, `mcp`, and one `dk` CLI (typer).
- Per project: `domain/` (pure) · `adapters/` (I/O) · `agents/` (LLM task definitions) · `services/` (use cases) · `cli.py`.
- `import-linter` contracts in CI:
  - **C1** `*.domain` ↛ adapters/services/agents/`shared.llm`/`shared.store`/`anthropic`/`httpx`/`duckdb`
  - **C2** only `shared.llm` imports `anthropic`
  - **C3** `rubrik` ↮ `boligtjek`
  - **C4** layers: entrypoints → services → (agents, adapters) → domain

## Consequences
- ✅ "LLM never computes money" holds structurally, not just by convention.
- ✅ Domain tests are fast and need no fixtures beyond data classes.
- ⚠️ Slightly more files than the handoff layout; worth it.
