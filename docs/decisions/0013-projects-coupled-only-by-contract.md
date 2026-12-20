# ADR-0013 — Rubrik and Boligtjek couple only through a versioned JSON contract

**Status** Accepted, with one field added · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** I want the two projects kept separate, never importing from one another; the JSON file is the only link.

## Context
Boligtjek needs "cash available after tax" from Rubrik. Direct imports would make each project impossible to demo, test or publish alone.

## Decision
- `contracts/funding_plan.v1.schema.json` (JSON Schema). Rubrik writes `data/shared/funding_plan.json` only after approval; Boligtjek reads it (directly, or via the MCP tool `get_portfolio_cash()`).
- Fields added to the handoff example: `schema_version`, `run_id`, `rules_version`, `content_sha256`, `approval_id`, `price_snapshot_date`, `valid_until` (default 14 days), per-option `income_years`.
- **Added 2026-12-07:** `rules_scenario: enacted | proposed`, so a bid always states which tax law it assumed (ADR-0005).
- Boligtjek **rejects** unapproved, hash-mismatched, expired or unknown-version plans and says why in the report.
- Contract tests on both sides validate against the same schema file.

## Consequences
- ✅ Each project stands alone; the integration is explicit and testable.
- ✅ Stale market values can't silently feed a bid decision.
- ⚠️ A schema change needs a version bump and both sides updated together.
