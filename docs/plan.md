# dk-agents — Build and Learning Plan

**Window** 7 Dec 2026 – 17 Jan 2027 · **Budget** 7 h/week deep work (cap 8 h) ≈ 42 h · **Version** 1, 4 Dec 2026
**Companion docs** `architecture.md` (how it's built) · `decisions/` (ADRs) · `learning-log.md` (what you learned)

> **Decided 4 Dec (Eneko):** dk-agents is the only deep-technical focus for these six weeks. WindEtAl M2 resumes **after** dk-agents (default Mon 18 Jan). Life Planning re-sets the Q4 goal on Sunday 6 Dec.

---

## 1. Why these projects exist

They're personal tools first: tax season and the 2027 apartment search. They're also **evidence for three roles**, so every week has to produce something a hiring manager can see.

| Role | Status | What they need to see | Strongest proof in dk-agents |
|---|---|---|---|
| **AIP Management** — AI, Data & Automation Specialist | **Applying ~mid-Dec, rolling review** → earliest interviews likely late Dec / Jan | Claude **and** Copilot hands-on · multi-agent · shared skills · process mapping · data readiness + governance · human oversight · measured value | Boligtjek multi-agent workflow with approvals · skills running in both Claude Code and Copilot · process maps + use-case canvases · cost and accuracy metrics |
| **Vestas** — AI Innovation Engineer NCE | Interview done 1 Dec, awaiting feedback | Users, feasibility, data readiness, integrations, testing, documentation | Process maps with minutes · usage log · evals · ADRs |
| **GN Group** — Data Innovation Engineer | Applied 3 Dec | Data pipelines and products · Azure is a plus · scoping loose problems | Rubrik ingest → DuckDB → lineage · data model · (Azure only if done) |

**Rolling review is the key fact.** The AIP application goes out after week 1, so what exists on 14 Dec is what they see. The plan front-loads visible artefacts.

---

## 2. Evidence timeline

| Checkpoint | Must exist | What you can say |
|---|---|---|
| **Sun 13 Dec**, before the AIP application | Private repo: architecture, accepted ADRs, as-is process maps (minutes per step), walking skeleton running, budget-capped LLM gateway, approval log | "In progress since Dec 2026: deterministic engine, LLM at the edges, human approval, cost-capped. Here's the architecture." |
| **Sun 27 Dec**, first plausible interview | Rubrik 2025 golden result · Boligtjek multi-agent spike on a public document · 2 skills running in Copilot | "Golden-year match X/Y lines; here's a cited report produced by an orchestrator + subagents" |
| **Sun 3 Jan** | Boligtjek andel MVP with reviewer + both gates; field accuracy on 5 public docs | "Field accuracy X% on a labelled set; seeded inconsistencies caught Y/Z" |
| **Sun 17 Jan** | Metrics, use-case canvases, to-be maps, Copilot comparison note, case studies, sanitised public repo | Only logged numbers on the CV |

---

## 3. Priorities: what fits in 42 hours

| Tier | Item | Hours | Job proof |
|---|---|---|---|
| **Must** | Foundations + walking skeleton (money, gateway, evidence, approval, rules registry, CI) | 7 | Governance, testing |
| Must | Rubrik MVP 2025 (Flex → events → ABIS → lager → dividends → rubrik lines → golden) + classifier + queue | 7 | Data pipeline, AI-to-step matching |
| Must | Boligtjek andel MVP: docreader/OCR/redact/`numbers_dk` · schemas · **Agent SDK orchestrator + andel worker** · consistency · 10 red flags · gate #1 | 9.5 | Multi-agent, document AI, oversight |
| Must | Reviewer (deterministic + LLM) + gate #2 | 2 | Human oversight |
| Must | ≥5 skills (SKILL.md) + Copilot demo + comparison note | 3.5 | Claude **and** Copilot, shared skills |
| Must | Process maps (as-is week 1, to-be week 6) + 2 use-case canvases | 2 | Process mapping, value vs feasibility |
| Must | Evals: golden, field accuracy, seeded inconsistencies, red-flag recall | 2 | Measured value |
| Must | Case studies, README, sanitised repo | 3 | Documentation |
| | **Must subtotal** | **36** | |
| **Should** | Loans + cost model + down-payment planner + `funding_plan` contract | 4 | Integration, data product |
| Should | Rubrik 2026 run (once the statement is out) + Saxo **exports** | 2 | Real use |
| | **Should subtotal** | **6** | **Total 42 h, zero slack** |
| **Could** (only if ahead) | Ejerlejlighed track + building engineer · explainer agent · broker MCP server · Azure demo (D10) · demo videos · Streamlit | — | — |

**Scope cut vs the handoff (needs your OK):** the **ejerlejlighed track and building engineer move to "Could"**, to be built when real ejer listings arrive in 2027. Reasons: they repeat the andel pattern (no new skill or job evidence), and they're what pushed week 5 to 10–12 h. The architecture makes them an additive worker later.

**Revised cut order if behind:** demo videos → explainer → Saxo exports (use Saxo's reported figures) → cost model sensitivity table → Copilot comparison note shortened to a recording. **Never cut:** golden test, reviewer, approvals, evals, process maps.

---

## 4. Six-week plan

| Week | Build (deep blocks) | New concept you learn by building | Reading (nightly slot / first 20 min of a block) | Decisions | Done when |
|---|---|---|---|---|---|
| **1** · 7–13 Dec | Repo + CI + import contracts · `money.py` **tests first** · gateway v0 · evidence + approval v0 · `dk demo` walking skeleton · Flex Query set up · as-is process maps | Budget-capped gateway; content-hash approvals; property tests | Building effective agents · Demystifying evals · Agent Skills spec | **D1–D6** (Sun) | Tests green; one live call logged with € cost; evidence pack + approval demo; maps drafted |
| **2** · 14–20 Dec | Flex XML → events → DuckDB · ABIS 2025 · lager · dividends + withholding · core rubrik lines · classifier + queue · golden test · first 2 SKILL.md + **15-min Copilot smoke test** · README v0 | Event-sourced fold; rule verification; first skill | Writing tools for agents · hypothesis docs (properties) | **D13** | Golden match or every difference explained; a skill runs in Copilot |
| **3** · 21–27 Dec *(Christmas)* | docreader + OCR · redact · `numbers_dk` · andel schemas · **citation spike (ADR-0004)** · **Agent SDK spike: orchestrator + andel subagent (ADR-0002)** | Subagents with restricted tools; in-process MCP tools; prompt injection | Multi-agent research system · Agent SDK subagents docs · OWASP LLM Top 10 | **D1 confirm**, D7, D8, D12 | One public doc → cited facts via orchestrator + subagent; both spikes decided |
| **4** · 28 Dec–3 Jan *(New Year)* | Consistency checks · 10 red flags · gate #1 · reviewer (both stages) · gate #2 · label 5 public PDFs · seeded inconsistencies | Golden sets, pass@k / pass^k, seeded-error evals | Effective context engineering · MCP spec (tools section only) | D9, D14 | 5 cited reports; field accuracy and detection rate measured |
| **5** · 4–10 Jan | **Should block:** loans + cost model + planner → funding plan · Rubrik 2026 · Saxo exports · finish ≥5 skills · stdio docs MCP server (wraps the in-process tools) | Annuity/F-kort maths; contract tests | Copilot Studio governance (MS Learn module) · EU AI Act timeline summary | D10, D11 | One listing report with monthly cost + funding option, sourced |
| **6** · 11–17 Jan | Copilot demo + comparison note · final evals in CI · to-be maps + 2 canvases · case studies · sanitised public repo · learning log → interview stories | Writing for non-technical readers | — (review own learning log) | D5 publish | Case studies with logged metrics only |

**Holiday weeks 3–4:** decide on Sunday 20 Dec whether they're 7 h, more (still ≤8 h), or less. If less, week 4's labelling moves to week 5 and the Should block shrinks first.

---

## 5. Week 1, day by day (draft for Sunday's Life Planning handoff)

> **Status 5 Dec:** started early. Done: scaffold, CI, import contracts C1–C4, gateway v0, redaction v0, evidence + renderer + evidence pack, approval log + CLI, `dk demo` walking skeleton (38 tests). **Mon** becomes: fix the pre-commit filename + verify hooks + GitHub CI green (≤30 min) and the first 30 min of the money tests. **Thu/Fri** become active review per `docs/reviews/week1-review.md`, including the first live call. **Tue/Wed money tests are unchanged and yours.**

Data rule: **anything touching `data/` (statements, tokens, personal documents) happens on your own machine, never on a work laptop.** Week-1 weekday tasks use synthetic values only.

| Day | Hrs | Task (one per block) | Exit criterion |
|---|---|---|---|
| Mon | 1 | Scaffold: `uv init` (src layout), ruff, pytest, pre-commit + gitleaks, import-linter contracts C1–C4, `.gitignore data/`, meta-test "data/ untracked" | `uv run pytest` green; gitleaks blocks a fake key commit |
| Tue | 1 | **You write** `money.py` tests first: same-currency rule, FX convert with source, annuity value **hand-derived** (e.g. 1,000,000 DKK, 4%, 30y monthly), rounding at declared points | ≥6 failing tests, every expected value derived by hand |
| Wed | 1 | Implement `money.py` to green + 2 hypothesis properties (schedule sums to principal; FX round-trip) | All green; you can say what each property protects against |
| Thu | 1 | Gateway v0: config model aliases, `RedactedText` type, ledger, budget reservation, one live call | Ledger line with € cost; a test proves the cap refuses |
| Fri | 1 | Evidence + approval v0 + `dk demo` walking skeleton | Evidence pack Markdown generated; `decide` refuses without a TTY |
| Sat | 0 | Off | — |
| Sun | 2 | (a) 20′ IBKR Flex Query + 2025 XML into `data/` · (b) 40′ accept/reject the 13 ADRs; **you draft D2, D4, D5, D6** · (c) 30′ as-is process maps for both projects, minutes per step · (d) 30′ recall + Life Planning handoff | ADRs signed or rejected with one reason each; two maps; recall scored |

**Stop rule (end of Wed):** if `money.py` isn't green, Thu becomes money + gateway ledger only (no live call). The walking skeleton moves to Sun (b), and the D-ADRs move to Mon of week 2.

---

## 6. Learning roadmap (handoff §2B)

The method follows this project's rules: every concept arrives when the code needs it; every block ends with output; recall happens on Sundays from the learning log.

**Level check (Sunday 6 Dec, 15 min, no notes):** answer the diagnostic question for each row in 2–3 sentences. If you can't, the row's "current" level drops one step and the build task gets a smaller first step.

| # | Technology | Self-assessed now | Diagnostic question | Target by 17 Jan (observable) | Week | Build task that teaches it | Primary resource |
|---|---|---|---|---|---|---|---|
| 1 | Claude API: tool use + structured outputs | Daily user; built the Windar agent | When would you use structured outputs instead of a tool call to get JSON, and what feature can't be combined with them? | Gateway with schema validation, retries, caching, cost ledger | 1, 3 | `shared/llm`, extraction tasks | Anthropic API docs |
| 2 | Agent SDK / subagents | New | What does a subagent gain from context isolation, and when is one agent better than several? | Orchestrator + ≥2 subagents with restricted tools, and an ADR explaining when *not* to use them | 3 | Boligtjek orchestrator spike → MVP | Agent SDK subagents docs; multi-agent research system |
| 3 | Agent Skills | New | What loads into context when a skill is *available* vs *used*? | 5 SKILL.md files, tested, reused unchanged in Copilot | 2, 5 | `.claude/skills/` | agentskills.io spec |
| 4 | MCP servers | Uses (GitLab); hasn't built one | What's the difference between an MCP tool and a resource, and how do you keep a token out of the model's context? | In-process MCP tools (week 3) + a stdio server (week 5), read-only, path-sandboxed | 3, 5 | `get_redacted_page`, `submit_extraction`; docs server | MCP spec; Writing effective tools |
| 5 | LLM evaluation | ML model evals (icing) | pass@k vs pass^k: which one matters for a tax tool, and why? | Golden set + seeded-error eval + regression evals in CI | 2, 4, 6 | `eval/`, GitHub Actions | Demystifying evals |
| 6 | LLM security | Basic | Name 3 OWASP LLM risks this project faces and the control for each | Threat model (architecture §8) + a seeded prompt-injection document in the eval set | 3 | Redaction, tool restriction, TTY approvals | OWASP LLM Top 10 |
| 7 | Copilot agent mode + skills | Coding only | How does Copilot find a project skill? | Same skills run in both tools; 1-page comparison | 2, 6 | Smoke test, then demo | VS Code Agent Skills docs |
| 8 | Copilot Studio / M365 governance | None | What's an environment and a DLP policy for? | 1-page talking points (concepts only; no employer tenant) | 5 | Reading slot | MS Learn: Copilot Studio security and governance |
| 9 | Azure basics | Azure DevOps only | — | Only if D10 = yes; never claimed otherwise | 5–6 (Could) | Sanitised demo | MS Learn Azure Fundamentals |
| 10 | Document AI / PDF + OCR | Some | Why does a scanned PDF return empty text, and how do you detect it? | Text + OCR fallback with per-page detection | 3 | `shared/docs` | pdfplumber / ocrmypdf docs |
| 11 | Data modelling + lineage | Strong | — (apply, don't study) | Lineage from source row to rubrik line, shown in the README | 1–2 | Evidence graph | DuckDB docs |
| 12 | Property-based testing | Some pytest | What's a property, and why does it find bugs examples miss? | ≥6 properties across money + pools | 1–2 | `money.py`, pools | hypothesis docs |
| 13 | Process mapping + canvases | Informal | — | As-is and to-be maps + 2 one-page canvases | 1, 6 | `docs/process-maps/` | Own template |
| 14 | Governance artefacts | Basic | What does the EU AI Act require of a personal decision aid like this? (Trick: probably nothing; know why) | Data inventory + light risk assessment in the README | 5–6 | README governance section | Omnibus summaries; EDPB Opinion 28/2024 |
| 15 | Danish domain rules | Partial; limited Danish | Lager vs realisation: which applies to an ABIS ETF? | Every rule used is `verified` with a source quote | 2, 3 | Rules YAML | skat.dk, Bolius, boligejer.dk |

---

## 7. Reading plan (Reading track, not the deep budget)

Rules: no standalone reading blocks · read in the nightly slot or the first 20 min of the block that uses it · **every reading ends with 3 recall answers written in `learning-log.md`.**

| When | Read | 3 recall questions (answer from memory the next morning) |
|---|---|---|
| Sat 5 – Sun 6 Dec | **Building effective agents** | 1. Define workflow vs agent; which is Rubrik? · 2. Name four workflow patterns and map one to Boligtjek · 3. What does "agent-computer interface" mean, and what's one rule for tool design? |
| Mon 7 – Tue 8 Dec | **Demystifying evals for AI agents** | 1. Capability vs regression evals: one example of each for dk-agents · 2. pass@k vs pass^k: which matters for extraction you'll act on, and why? · 3. Code-based vs model-based graders: which fits field accuracy? |
| Wed 9 – Thu 10 Dec | **Agent Skills specification** | 1. Required frontmatter fields · 2. Progressive disclosure: what loads when? · 3. Why put deterministic work in `scripts/` instead of instructions? |
| Week 2 | **Writing effective tools for agents** | 1. Why fewer, higher-level tools? · 2. How should a tool's response be shaped for token efficiency? · 3. How would you evaluate the explainer's tools? |
| Week 3 | Multi-agent research system · Agent SDK subagents docs · OWASP LLM Top 10 | Questions written into the log at reading time |
| Week 4 | Effective context engineering · MCP spec (tools) | ″ |
| Week 5 | Copilot Studio security and governance · EU AI Act timeline summary | ″ |

**Feynman check (each Sunday, 3 sentences aloud):**
Wk 1: *Why does the LLM never write a number?* · Wk 2: *What's lager taxation, and why does the ABIS list matter?* · Wk 3: *What do subagents buy you here, and what would be over-engineering?* · Wk 4: *What does 95% field accuracy mean, and what doesn't it tell you?* · Wk 5: *How does selling a lager-taxed ETF differ in tax cost from selling a share?*

---

## 8. Decision calendar (handoff §2C ↔ ADRs)

Working agreement: **you draft the ADRs marked "you"; I critique.** For the 13 I already drafted, you accept or reject each with one written reason. That counts as the architecture practice.

| D | Decision | Decide by | ADR | Drafts |
|---|---|---|---|---|
| D1 | Orchestration | Wk 1 (provisional), wk 3 (after spike) | ADR-0002 (revised) | Claude, you accept |
| D2 | Model tiering | Wk 1 | new ADR-0014 | **you** |
| D3 | Storage | Wk 1 | ADR-0008 | Claude, you accept |
| D4 | Eval tooling | Wk 1 | new ADR-0015 | **you** |
| D5 | Repo visibility | Wk 1 / publish wk 6 | new ADR-0016 | **you** |
| D6 | Saxo data source | Wk 1 | new ADR-0017 | **you** |
| D7 | OCR engine | Wk 3 | new | **you** |
| D8 | UI | Wk 3 | new | **you** |
| D9 | MCP timing | Wk 4 | partly settled: in-process tools wk 3, stdio wk 5 | **you** |
| D10 | Azure | Wk 5 | new | **you** |
| D11 | Copilot route | Wk 5 | new | **you** |
| D12 | Output language | Wk 3 | new | **you** |
| D13 | Rule verification process | Wk 2 | ADR-0005 + `rules/README.md` checklist | Claude, you accept |
| D14 | Joint vs solo | Wk 4 | new | **you** |

Also accept or reject: ADR-0001, 0003, 0004, 0006, 0007, 0009–0013.

---

## 9. Learning log protocol (`docs/learning-log.md`)

- **End of every block (3 min):** one row: concept · what it is (≤3 lines) · why it matters for the job · a common mistake · where it's applied (file) · one recall question.
- **Sunday:** recall 2–3 rows from last week cold. Rows you miss get re-spaced (asked again next Sunday), not skipped.
- **Week 6:** turn the log into **one interview story per §2A requirement** (situation → decision → evidence → number).

---

## 10. Open questions, asked one at a time from the next turn

Handoff §11 Q1–Q9, plus: **IBKR base currency** (affects FX design) and **confirming your levels** (§6 diagnostics, Sunday).

*Decision aid, not tax, legal or mortgage advice.*
