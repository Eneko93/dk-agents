# dk-agents — working agreement for AI coding agents

This file is read by Claude Code. `AGENTS.md` holds the same content for GitHub Copilot and other agents.
**Read `docs/rules.md` before any change: its Part A rules are binding.**
Architecture: `docs/architecture.md` · Roadmap: `docs/roadmap.md` · Decisions: `docs/decisions/` · Research: `docs/research/` · Domain: `docs/domain/` · Lessons: `docs/engineering-playbook.md`

## Engineering rules (non-negotiable)
1. Numbers, dates, money, tax and units come from deterministic, tested Python, never from the LLM. LLM output may *refer* to values (`{{fact:id}}`), never state them (ADR-0001).
2. The LLM is used only at the edges: reading documents, classifying ambiguous items, explaining results.
3. Every extracted fact carries a citation (file, page, verbatim quote). Uncited claims are flagged, never shown as fact.
4. Anything advice-like or irreversible stops at an approval gate. **Agents never approve**: `dk approve decide` is for Eneko, in his own terminal (ADR-0007).
5. Tests first for money and tax maths. **Eneko writes the first failing test**; the agent may suggest cases and critique, but doesn't write the first test of a new money/tax unit.
6. No personal data in the repo or in any prompt. Statements, listing documents, labels and outputs live in `DATA_DIR`, which is outside the repo (`data/` stays gitignored as a fallback). Never read, print, log or paste anything from it, and never paste tokens, account numbers, CPR numbers or e-mail addresses. Test fixtures are synthetic only (e-mails use the reserved `.invalid` domain).

## Architecture guardrails
- Respect the import contracts in `pyproject.toml` (domain is pure; Rubrik ↮ Boligtjek; layered packages).
- Only `dk_agents.shared.llm` may import `anthropic` or `claude_agent_sdk` (the Agent SDK runs a subprocess that would bypass the budget cap).
- Never send a personal PDF or page image to a model: local text extraction → redaction → text only (ADR-0018).
- Tax rules, thresholds and rubrik numbers live in versioned YAML with source URL, quote and `status`. Never state a rate or threshold from memory.
- Money is `Decimal`, never `float`.
- Unsupported cases → explicit "needs manual review", never a guess.

## Definition of done for any change
```
uv run ruff check . && uv run ruff format --check .
uv run mypy                # strict type checking of src/
uv run lint-imports
uv run pytest -q
```
All four must pass. Add a line to `docs/learning-log.md` when a new concept was used.

## Code style
- Small functions with one job; module docstring says what the module is for and how data flows.
- Raise a `DkError` subclass for expected failures (clear message, no traceback in the CLI);
  let real bugs raise normally.
- Log events with `get_logger(__name__)` and dotted names (`llm.call`); never log prompt or
  document text. Run `dk -v ...` to see INFO logs, `dk --debug ...` for tracebacks.
- File locations come from `Settings` properties (`ledger_path`, `approvals_path`, ...).
- Typer apps are created with `new_app()` (no local variables in tracebacks).

## Outputs
Every report or exported file carries: *Decision aid, not tax, legal or mortgage advice.*
