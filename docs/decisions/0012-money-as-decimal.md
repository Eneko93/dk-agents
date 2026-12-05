# ADR-0012 — Money is Decimal with explicit currency; rounding only at declared points

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Binary floats can't represent øre exactly. Mixed-currency arithmetic is a classic silent bug with USD/EUR/DKK holdings. Tax forms have their own rounding conventions.

## Decision
- `Money(amount: Decimal, currency)`, frozen; same-currency arithmetic only; conversion only via `FxRate` (with source and date), which emits evidence.
- YAML values are strings → Decimal (no YAML floats).
- Rounding happens only at declared points (per-transaction DKK conversion; per-rubrik-line output), with mode and precision from the rules registry (**VERIFY** SKAT convention).
- Meta-test: an AST scan forbids `float(` and float literals in money paths under `*.domain`.

## Consequences
- ✅ Property tests (FX round-trip, pool sums) are exact, not approximate.
- ⚠️ pandas/DuckDB columns for money use `DECIMAL(18,4)` / Python `Decimal` objects at the domain boundary, which is slower but irrelevant at this data size.
