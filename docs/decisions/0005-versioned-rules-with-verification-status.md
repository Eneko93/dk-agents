# ADR-0005 — Rules live in versioned YAML with a verification status

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Thresholds (share income 27%/42% split, ASK ceiling), rubrik numbers, ABIS lists, treaty withholding rates, tilstandsrapport validity, and lending and deduction rules change by year. The handoff values come from prior research and are explicitly "verify before encoding". Hard-coded constants silently go stale, which makes a good interview story *only if* the system catches it.

## Decision
- Each ruleset is a YAML file `<ruleset>@<version>.yaml`. Each rule has `id, value (string → Decimal), unit, valid_from, valid_to, status: draft|verified, source_url, source_quote, verified_on, verified_by`.
- Lookup by `(id, income_year)`; gaps or overlaps raise an error.
- **Production runs refuse draft rules.** `--allow-draft` is for development only and watermarks outputs "DRAFT RULES — NOT VERIFIED".
- Meta-test: every `verified` rule id is referenced by ≥1 test.
- List-type data (ABIS list) is stored as a file with sha256, URL and download date, referenced by a rule.

## Alternatives
- *Python constants module*: no source, no validity window, no status.
- *Database table*: less reviewable in git diffs.

## Consequences
- ✅ "Verify before encoding" becomes a guard, not a reminder.
- ✅ Year-over-year changes are a git diff with a source quote: the governance interview story.
- ⚠️ Verifying sources takes real time. Budget about 45 min in week 2 for the 2025 rules Rubrik needs.
