# ADR-0004 — How extraction cites its sources (decided by spike)

**Status** Proposed — default chosen after research (5 Dec); 60-min SPIKE in week 2 confirms · **Date** 2026-12-04 · **Accepted by Eneko on** ____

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

## Research update (5 Dec): default = Option B with block IDs
- Citations and Structured Outputs remain mutually exclusive (HTTP 400 when combined).
- Native citations / `search_result` blocks returned from custom MCP tools inside the Agent SDK have been reported **silently dropped** (claude-agent-sdk-python #574), so Boligtjek's agents can't rely on them.
- **Default for extraction (both projects):** redacted text as a custom-content document, **one block per line** labelled `p{page}:l{line}`; structured JSON `{field, block_id, quote}`; code validates that the block exists and that the NFKC-normalised, whitespace-collapsed quote is in the block; then parses the value.
- **Citations API only for explainer prose** (Rubrik), on the same line blocks.
- **Spike shrunk to 60 min, moved to week 2:** 20 fields from the public tilstandsrapport, measuring only the quote-validation pass rate of JSON vs citations.

## Consequences
Either way, the downstream contract (`ExtractedField[T]`) is identical, so the spike result changes one adapter, not the system.
