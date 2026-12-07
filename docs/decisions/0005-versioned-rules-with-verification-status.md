# ADR-0005 — Rules live in versioned YAML with a verification status

**Status** Accepted, extended with legal status · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** I want both enacted and proposed values, to see the outlook as well as the law in force.

## Context
Thresholds (share income 27%/42% split, ASK ceiling), rubrik numbers, ABIS lists, treaty withholding rates, tilstandsrapport validity, and lending and deduction rules change by year. The handoff values come from prior research and are explicitly "verify before encoding". Hard-coded constants silently go stale, which makes a good interview story *only if* the system catches it.

## Decision
- Each ruleset is a YAML file `<ruleset>@<version>.yaml`. Each rule has `id, value (string → Decimal), unit, valid_from, valid_to, status: draft|verified, source_url, source_quote, verified_on, verified_by`.
- Lookup by `(id, income_year)`; gaps or overlaps raise an error.
- **Legal status (added 2026-12-07):** each rule also carries `legal_status: enacted | proposed`. `status` answers *"has it been checked on the source?"*; `legal_status` answers *"is it law?"*. A proposed value (e.g. the 2027 share-income threshold of 95,000 from the 12 Nov 2026 tax agreement, vs 89,600 enacted) is stored as a named `scenario`, **never runs in production**, and is shown side by side with the enacted value in the down-payment planner (rule A5.5).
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
