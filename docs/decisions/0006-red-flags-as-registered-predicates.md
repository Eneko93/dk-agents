# ADR-0006 — Red-flag and consistency rules: YAML parameters, Python predicates

**Status** Accepted · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** I want these rules in place for my specific case, with thresholds I can change over time without touching code.

## Context
The handoff wants red-flag rules in YAML with a "condition evaluated in code". The condition could be a Python string run with `eval`, a mini expression language, or named functions.

## Decision
YAML holds `id, check (predicate name), params, severity, question, source, status`. Python holds `@predicate("name")` pure functions that receive **confirmed facts** and params and return `CheckResult(triggered, evidence_fact_ids, detail)`. Unknown predicate names fail at load time.

## Alternatives
- *`eval` of YAML strings*: code execution from data files; untyped; hard to test.
- *Mini DSL (e.g. JSONLogic)*: another language to learn and debug; overkill for about 20 rules.

## Consequences
- ✅ Each predicate is unit-tested once; many rules reuse it with different params.
- ✅ Thresholds stay editable without code changes; sources sit next to them.
- ⚠️ A genuinely new kind of rule needs a new predicate (code + test). That's acceptable and intended.
