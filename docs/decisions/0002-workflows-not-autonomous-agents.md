# ADR-0002 — Orchestration (handoff D1): plain SDK for Rubrik, Agent SDK subagents for Boligtjek

**Status** Accepted (week-3 spike still confirms the Boligtjek part) · **Accepted by Eneko on** 2026-12-06

**Eneko's reason:** Start simple: Rubrik's path is fixed, so a workflow. Boligtjek's subagents read different documents in parallel with separate contexts, and building them is a deliberate learning goal; scale up only if needed. Honest note: a parallel workflow would also work; the fallback and the "> 3× plain-SDK cost" revisit trigger stay.

## Context
"Building effective agents" separates *workflows* (code-defined paths with LLM steps) from *agents* (the model directs its own process). Rubrik's path is fixed and mostly deterministic. Boligtjek's document reading benefits from delegation: different document families, different expertise, isolated contexts.

The job goal matters too. The target role explicitly asks for **multi-agent setups**, and the Agent SDK is a "New" skill in the learning plan. The first draft of this ADR rejected the Agent SDK because its calls would bypass our gateway (redaction, budget, ledger). That risk is real but can be designed around.

The Agent SDK lets each subagent's `tools` array be restricted to a named subset, and custom tools can be served from an **in-process MCP server** inside our Python app. Subagents can't spawn their own subagents.

## Decision
| Project | Orchestration | Why |
|---|---|---|
| **Rubrik** | Plain `anthropic` SDK through our gateway (ADR-0003). One real tool loop: the explainer | Few LLM calls; deterministic path; nothing to delegate |
| **Boligtjek** | **Claude Agent SDK**: an orchestrator with **two** subagents: building engineer (tilstandsrapport, el-rapport, energimærke) and ejerforening analyst (vedtægter, regnskab, budget, referater). **The reviewer is deterministic code**; an LLM prose reviewer is optional | Real, parallel, read-only delegation (the profile where multi-agent pays off); fewer tokens; a meaningful eval |

**Safety design for the Boligtjek agents:**
1. **No built-in file, shell or web tools** for any agent. Their only tools come from our in-process MCP server: `list_documents(listing)`, `get_redacted_page(doc, page)`, `submit_extraction(doc, fields[])`.
2. `get_redacted_page` returns **redacted text only**, so redaction still happens before any model sees content.
3. `submit_extraction` runs our validators (quote match, `numbers_dk` parse, plausibility) and returns errors for the agent to fix. **Values are still parsed by code** (ADR-0001).
4. Budget: an outer reservation in our ledger before each run, plus the SDK's own usage/cost reporting written into the ledger after (**SPIKE**: confirm which usage and budget fields the current SDK exposes).
5. The orchestrator assembles a draft; the deterministic reviewer stage and both approval gates stay in our code.

## Research update (5 Dec)
- Multi-agent systems use ~15× chat tokens (single agents ~4×); they pay off mainly for parallel, read-only work. Hence two subagents and a code reviewer.
- The SDK runs Claude Code as a subprocess, so its calls bypass an anthropic-only gateway. The gateway now owns `claude_agent_sdk` too (ADR-0003).
- Run options: `tools=[]` (no built-ins), in-process MCP tools only, subagent spawn depth 1, `max_turns≈20`, `max_budget_usd` per listing (start $1.50), `setting_sources=[]`, a `PreToolUse` hook logging calls, a `SubagentStop` hook writing transcript paths to the run stamp.
- Microsoft Agent Framework 1.0 (Apr 2026) is the Microsoft equivalent; map to it in the case study, don't port.

## Week-3 spike (90 min): pass criteria
- (a) Agents can't reach any built-in file, shell or web tool (test by asking them to read `data/` directly).
- (b) Run cost lands in `llm_calls.jsonl`.
- (c) One public nøgleoplysningsskema → facts that pass validators.

**If any criterion fails:** fall back to a code orchestrator with plain-SDK workers. The rest of the architecture is unchanged.

## Alternatives considered
- *Plain SDK everywhere* (first draft): safest and cheapest, but weaker multi-agent evidence and no Agent SDK learning.
- *Agent SDK everywhere*: Rubrik has nothing to delegate; it would be agent theatre.
- *Claude Code only* (skills + slash commands): hard to evaluate and to demo as a product (handoff D1 note).

## Consequences
- ✅ The multi-agent claim is genuine and explainable, including why Rubrik *doesn't* use it.
- ✅ The MCP tools built for the subagents also become the stdio docs server (D9), so the work is reused.
- ⚠️ Two call paths (gateway and SDK) for cost tracking; the spike checks they reconcile.
- ⚠️ The SDK depends on a bundled Claude Code runtime; pin the version in `uv.lock`.

## Revisit if
The SDK can't report usage reliably, or subagent runs cost >3× a plain-SDK equivalent on the same document.
