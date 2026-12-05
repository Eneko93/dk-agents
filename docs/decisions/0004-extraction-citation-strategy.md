# ADR-0004 — How extraction cites its sources (decided by spike)

**Status** Proposed — SPIKE in week 3 · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Every extracted fact needs file, page and a verbatim quote (handoff rule 3). The Claude API offers **Citations**: with a *custom content* document, each content block we provide is citable as-is and citations return the block index range plus the exact `cited_text`, so pointers are always valid. Citations **can't be combined with Structured Outputs** in the same request (the API returns an error), so field-to-citation mapping must be parsed from free text.

## Options
| | A — Citations API | B — Structured Outputs + string match |
|---|---|---|
| How | One content block per page line (block index → page/line); prompt asks for `field: <cited value>` lines; parse labels + citations | JSON schema with `raw_quote`, `page`, `line_*`; validator does normalised exact match against the page |
| Pointer validity | Guaranteed by the API | Checked by us; mismatches flagged |
| Output parsing | Custom label parsing (fragile?) | Schema-guaranteed shape |
| Portability (Copilot demo) | Claude-specific | Works anywhere |
| Cost | `cited_text` not billed as output | Quotes billed as output |

## Spike (60–90 min, week 3)
Two real documents (one association nøgleoplysningsskema, one årsrapport), the same 12 fields, both options.
Measure: field accuracy, quote validity rate, parse failures, cost per document, code complexity (lines).
**Decision rule:** choose A only if quote validity is ≥5 pp better *and* parse failures ≤1/12; otherwise B.

## Consequences
Either way, the downstream contract (`ExtractedField[T]`) is identical, so the spike result changes one adapter, not the system.
