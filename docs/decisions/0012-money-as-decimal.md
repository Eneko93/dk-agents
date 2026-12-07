# ADR-0012 — Money is Decimal with explicit currency; rounding only at declared points

**Status** Accepted, with three updates from the 6 Dec research · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** Accuracy on decimals matters more than slightly more verbose code.

## Context
Binary floats can't represent øre exactly. Mixed-currency arithmetic is a classic silent bug with USD/EUR/DKK holdings. Tax forms have their own rounding conventions.

## Decision
- `Money(amount: Decimal, currency)`, frozen; same-currency arithmetic only; conversion only via `FxRate` (with source and date), which emits evidence.
- YAML values are strings → Decimal (no YAML floats).
- Rounding happens only at declared points (per-transaction DKK conversion; per-rubrik-line output), with mode and precision from the rules registry (**VERIFY** SKAT convention).
- Meta-test: an AST scan forbids `float(` and float literals in money paths under `*.domain`.

## Updates (accepted 2026-12-07, from `docs/research/2026-12-06-rubrik-research.md`)
- **Storage:** money columns are `DECIMAL(38,10)` **plus** the raw source string (replaces `DECIMAL(18,4)`); a value with more than 10 decimals is rejected, not rounded. Round-trip test Python → DuckDB → Python.
- **Context:** every calculation runs in one `decimal.localcontext()` (prec ≥ 34) with the `FloatOperation` and `InvalidOperation` traps on, so mixing a float and a Decimal raises immediately.
- **Rounding convention:** whole-kroner entry for taxpayers is **unconfirmed**; the mode stays a `draft` rule until verified.

## Consequences
- ✅ Property tests (FX round-trip, pool sums) are exact, not approximate.
- ⚠️ DuckDB money columns use `DECIMAL(38,10)` and Python `Decimal` objects at the domain boundary: slower, irrelevant at this data size.
