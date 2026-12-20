# Roadmap

**Window** 14 Dec 2026 – 24 Jan 2027 · about 7 h/week · ✅ done · 🔨 planned
Decisions behind each step: [`decisions/`](decisions/) · How the code works: [`how-it-works.md`](how-it-works.md)

## Done ✅
- Architecture, research and 14 accepted ADRs (decision records with reasons and revisit triggers)
- Shared foundation, tested (see [`how-it-works.md`](how-it-works.md)):
  - LLM gateway: redacted input only, monthly budget cap, cost ledger, cache, offline replay
  - Redaction (CPR, IBAN, account numbers, e-mail, phone, names) with a human-reviewed diff
  - Evidence graph and renderer: numbers come from code, prose only references them
  - Approvals: bound to content hashes, hash-chained, terminal-only
  - PDF reader with OCR fallback; CLI with safe error handling and logging
- First live model run: €0.001 per call, repeats served from cache at €0, every call in the cost ledger
- Approvals anchored in git weekly (catches a rewritten or shortened log)
- As-is process maps (steps and risks; times measured on first real use)
- Quality gates: strict typing, architecture import rules, secret scanning, 190+ tests

## Planned 🔨
| Week | Rubrik (investment tax) | Boligtjek (flat purchase) |
|---|---|---|
| 14–20 Dec | — | ✅ First live run · ✅ process maps · public release |
| 21–27 Dec | Money type (tests first); data checks. **2025 tax year:** ingest IBKR statements → event log; ABIS classification; average-cost and lager gains; dividends with treaty-capped credit; form 04.012 lines per country with lineage; golden test vs a timed hand calculation | — |
| 28 Dec–3 Jan | — | **Extraction:** orchestrator + two subagents (building engineer, owners'-association analyst); ~25 facts, each with a verified quote; test set = public example reports + synthetic association documents |
| 4–10 Jan | Down-payment planner (enacted vs proposed 2027 rules) → versioned JSON contract | **Cost model** (mortgage, lender margin, fees, taxes), ~10 red-flag rules, code-based reviewer, approval gates, report |
| 11–17 Jan | 2026 tax year; Saxo reconciliation; 1 July purchase report | Agent Skills; read-only MCP server |
| 18–24 Jan | Evals and case study | Evals (field precision/recall, quote validity, seeded-error detection, pass^3, cost per run); Claude Code + GitHub Copilot portability demo; case study |

**Never cut:** golden tests, rule verification against primary sources, human approvals, evals.
