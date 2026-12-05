# ADR-0001 — The LLM never produces numbers

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Both projects output money, dates and tax figures that Eneko will act on (TastSelv entries, bids, loan choices). LLMs make arithmetic and transcription errors that look plausible. The handoff's rule 1 says numbers come from tested Python, but a rule written only in prose doesn't stop a prompt or a report template from slipping a model-written number through.

## Decision
1. **Extraction:** the LLM returns `field`, `raw_quote`, `page`, `line span`. Code (`numbers_dk.parse_amount`) produces the value from the quote. No quote, no value.
2. **Reports:** LLM prose refers to values only via references (`{{fact:<id>}}`, `{{calc:<id>}}`); the renderer inserts formatted values.
3. **Check:** the reviewer's first, deterministic stage flags any digit in LLM prose outside a reference (allow-list: 4-digit years, rubrik codes, K0–K3/UN).
4. **Structure:** domain packages can't import the LLM client (ADR-0009, contract C1).

## Alternatives considered
- *Let the LLM extract values and cross-check them against the quote*: two sources of truth; the check is fuzzy.
- *Trust prompt instructions ("never compute")*: not verifiable.

## Consequences
- ✅ Rule 1 becomes testable with a regex and an import contract.
- ✅ Number-format bugs (t.kr., `1.234,5`) are fixed once in a parser with unit tests.
- ⚠️ Prose is slightly stiffer (no "about 12%" unless that's a calculated, referenced value).
- ⚠️ `numbers_dk` must be strong; budget ~1.5 h in week 3.

## Revisit if
The digit allow-list grows past ~5 patterns, or the reviewer produces more than 1 false flag per report on average.
