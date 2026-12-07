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
| **Sun 3 Jan** | Boligtjek **ejer** MVP with reviewer + both gates; field accuracy on the public test set | "Field accuracy X% on a labelled set; seeded inconsistencies caught Y/Z" |
| **Sun 17 Jan** | Metrics, use-case canvases, to-be maps, Copilot comparison note, case studies, sanitised public repo | Only logged numbers on the CV |

---

## 3. Priorities: what fits in 42 hours (revised after the 5 Dec research)

Owner: **E** = Eneko does it (counts against his 7 h/week). **C** = Claude builds it in-session; Eneko's *review* time is what's counted. Every money/tax/date unit starts with **Eneko's failing test**.

| Tier | Item | Owner | Eneko h | Job proof |
|---|---|---|---|---|
| **Must** | Foundations: money (tests first), gateway incl. Agent SDK coverage, redaction v1 (DaCy + diff), evidence, approvals, walking skeleton | E tests/review · C build | 6 | Governance, testing |
| Must | Rubrik 2025: rules verified (incl. rubrik numbers), ibflex → `broker_event`, pool fold (E implements), ABIS by year tab, report with lineage, classifier + queue, golden test | E · C | 6.5 | Data pipeline, AI-to-step matching |
| Must | Boligtjek ejer extraction: router, ~25-field schemas, `numbers_dk` (E tests first), line-block extraction + validator, Agent SDK orchestrator + 2 subagents, public test set labelled | E · C | 6 | Multi-agent, document AI |
| Must | Boligtjek rules + cost model: E tests first and implements the cost model; red flags + cross-doc checks; code reviewer; gates #1/#2 | E · C | 5 | Oversight, data product |
| Must | 5–6 skills + Copilot demo + differences table + MAF mapping | E · C | 3 | Claude **and** Copilot |
| Must | Process maps (as-is wk 1, to-be wk 6) + 2 use-case canvases | E | 1.5 | Process mapping |
| Must | Evals (golden, field P/R, citation validity, seeded recall, pass^3, cost/listing) | E · C | 2 | Measured value |
| Must | Case studies, OWASP mapping, sanitised public repo, learning log → stories | E · C | 4 | Documentation |
| | **Must subtotal** | | **34** | |
| **Should** | Down-payment planner + `funding_plan` contract · Rubrik 2026 · Saxo XLSX + cross-broker pool · one stdio MCP server · PROV export | E review · C | 4 | Integration |
| **Buffer** | Held in weeks 4 and 5 (Christmas/New Year) | — | **4** | — |
| **Could** | Andel track · renovation cost ranges · explainer agent · LLM prose reviewer · Docling (2 h time-box) · Azure DI on public docs · promptfoo · demo videos beyond the Copilot one · Streamlit | — | — | — |

**Rubrik revised (6 Dec, research `docs/research/2026-12-06-rubrik-research.md`):** output per country on form 04.012 (454/375/422/452/496/490 + 66), Saxo = reconciliation, 1 July acquisition report added, `legal_status: enacted/proposed` for 2027, Nationalbank FX default, LLM classifier → Should (human queue first), Flex client/MCP/PROV → stretch. **Rubrik now runs in its own project chat** from `docs/rubrik-handoff.md`; that chat owns `rubrik/`, `money.py`, `shared/rules/`, `shared/store/` (decided 6 Dec).

**Scope decision (Eneko, 5 Dec): ejerlejlighed first.** The ejer track is the MVP; andel is Could. Domain reference: `docs/domain/ejerlejlighed.md`. Binding rules: `docs/rules.md`.

**Cut order if behind:** buffer → PROV export → MCP server (CLI only) → Flex v3 client (manual XML) → LLM classifier (human queue) → Saxo reconciliation (trust pre-filled) → MAF mapping shortened → down-payment planner (manual cash figure). **Never cut:** golden test, rule verification, quote validation, approvals, redaction diff, evals.

---

## 4. Six-week plan (specific)

### Week 1 · 7–13 Dec · Foundations hardening
| Task | Owner | Deliverable | Done when |
|---|---|---|---|
| ✅ Scaffold, CI, contracts C1–C4, gateway v0, redaction v0, evidence, approvals, `dk demo` | C (5 Dec) | 40 tests, pushed | CI green |
| ✅ Agent SDK behind the gateway: `shared/llm/agent_runner.py`, C2 extended to `claude_agent_sdk`, reserve `max_budget_usd` + one response, reconcile `total_cost_usd` | C (5 Dec) | Runner + 9 tests with a fake SDK | import-linter breaks on a direct SDK import ✅ |
| ✅ Ledger fields → OTel GenAI names (legacy lines still readable) | C (5 Dec) | `ledger.py` | Tests green ✅ |
| ✅ Redaction v1: pymupdf page/line extraction, `ocrmypdf -l dan` fallback (pages flagged if not installed), patterns + role heuristics + known names + optional DaCy NER (`--extra ner`) + allowlist, `dk redact diff --request-approval` (originals only to a TTY), `redaction_diff` sign-off gate; fixture PII test | C (5 Dec) | 145 tests total | Fixture PII test fails on a planted e-mail ✅ |
| `money.py`: **failing tests first**, then implementation + 2 properties | **E** (Tue/Wed) | `shared/domain/money.py` | Hand-derived values pass |
| Review gateway + Agent SDK runner; first live call | **E** (Thu) | Answers in learning log | Ledger shows real € cost; second call is a cache hit |
| Review redaction v1 + evidence/approvals | **E** (Fri) | Answers in learning log | You signed off one redaction diff |
| **Rubrik de-risk (~50 min):** 2025 Flex XML downloaded manually (Trades, OpenPositions, CashTransactions, CorporateActions, FinancialInstrumentInformation, ConversionRates; **not** Symbol Summary/Asset Class/Orders) into `DATA_DIR` · ibflex parses it (warning count only) · TastSelv labels 454/375/422/452/496/490 checked · 2025 purchases reported by 1 July 2026? · current ABIS XLSX into `DATA_DIR` | **E** (Sun, home) | Four answers + warning count in the learning log | R1–R3 closed |
| ✅ E-mail emo-info@ens.dk for EMOData access (sent 5 Dec) · download the 2 Sikkerhedsstyrelsen example reports to `eval/boligtjek/public/` | **E** | PDFs in repo | — |
| Accept/reject ADRs (incl. revised 0002/0003/0004 and new 0018); draft D2, D4, D5, D6 | **E** (Mon + Sun) | Signed ADRs | Each has one written reason |
| As-is process maps (both projects, minutes per step) | **E** (Sun) | `docs/process-maps/` | Baseline minutes written down |

### Week 2 · 14–20 Dec · Rubrik MVP (income year 2025)
| Task | Owner | Done when |
|---|---|---|
| Verify 2025 rules on primary pages (thresholds; 04.012 lines — conflict resolved by research: Danish vs foreign depot) → `rule_verified` approvals | **E** (0.75 h) | Rules YAML `verified` with quotes |
| Failing tests first: golden 2025 per country (454/375/422/452/496/490 + 66); buy 10 @100 + fee, buy 10 @120, sell 5; lager start value for an in-year buy; 15 % credit when 30 % withheld; 42 % boundary at exactly 67,500; Danish share at IBKR → 66 | **E** (1.5 h) | Red tests with hand-derived values |
| Rules registry (draft **and** proposed block `--production`), raw store, DuckDB + migrations, ibflex ingest → `broker_event`, Nationalbank FX adapter, ABIS XLSX by year sheet + edition | C · E review (0.5 h) | Re-ingest idempotent; draft/proposed refused |
| **Pool fold implementation** to green + conservation property | **E** (1.5 h) | Your tests pass |
| `dk rubrik report --year 2025`: one 04.012 sheet per country, every figure with lineage; residuals → approval queue (LLM classifier is Should, week 5) | C | Every figure grounded |
| 60-min citations spike on the public tilstandsrapport (20 fields: JSON + block-ID validation vs Citations API) → ADR-0004 decision | E + C (1 h) | ADR-0004 Accepted |
| Golden test vs your 2025 hand calculation | **E** (1 h) | Match to the øre, or every difference explained |
| First 2 skills + 15-min Copilot smoke test | C · **E** (0.25 h) | A skill runs in Copilot |

### Week 3 · 21–27 Dec · Boligtjek ejer extraction (Christmas: plan 6 h)
| Task | Owner | Done when |
|---|---|---|
| Field list for ~25 buyer-relevant fields (price, ejerudgift, fællesudgift, damage counts by colour, el-rapport findings, energy class, ejerforening loans, planned works, vedtægter maintenance clauses) | **E** (1 h) | Pydantic schemas reviewed |
| Deterministic doc-type router + one test per type | C | Router tests green |
| `numbers_dk`: **failing tests first** (Danish formats, t.kr., negatives) + round-trip property | **E** (1 h) · C impl | Property passes |
| Line-block extraction (`p{page}:l{line}`) + `submit_extraction` validator (block exists, normalised quote ∈ block, parse) | C | 100 % of returned fields valid or rejected |
| Agent SDK orchestrator + building-engineer + ejerforening subagents; in-process tools only; depth 1; `max_turns`, `max_budget_usd`, `setting_sources=[]`; hooks → run stamp | C · **E** review + first run (1.5 h) | Public docs run under the per-listing cap; transcripts saved |
| Label the public test set (golden fields) | **E** (1.5 h) | Labels in `eval/boligtjek/` |
| D7 (OCR), D8 (UI), D12 (language) ADRs | **E** (0.5 h) | Signed |

### Week 4 · 28 Dec–3 Jan · Rules, cost model, link (New Year; 1.5 h buffer)
| Task | Owner | Done when |
|---|---|---|
| Failing tests first: monthly realkredit payment with bidrag by LTV band (Totalkredit 1 Jul 2026 sheet as the example), kurs/kursfradrag proceeds, F-kort vs fixed, bank top-up loan, ejendomsværdiskat (0.51/1.4 % on value − 20 %), Copenhagen grundskyld | **E** (1.5 h) | Red tests, hand-derived |
| **Implement the cost model** to green (rates from YAML, `draft` until verified) | **E** (1.5 h) | Tests pass |
| Cross-document checks + ~10 ejer red-flag predicates; seeded-inconsistency fixtures | C · **E** review (1 h) | Seeded fixtures trigger the expected flags |
| Deterministic reviewer; gates #1/#2; report assembly (no bare digits in prose) | C | Report renders; reviewer passes |
| Down-payment planner: E writes Δtax tests first; `enacted` (89,600) and `proposed` (95,000) 2027 scenarios; timing labels (shares vs lager funds) → `funding_plan.v1` contract → Boligtjek financing | C · **E** (1 h) | Contract tests both sides |
| Buffer | — (1.5 h) | — |

### Week 5 · 4–10 Jan · 2026 data, Saxo, skills, MCP (1.5 h buffer)
| Task | Owner | Done when |
|---|---|---|
| 2026 rule versions + ABIS 2026 tab verified; run 2026 | **E** (1 h) | Report for 2026 |
| Saxo XLSX parser → `broker_event` → **reconciliation** vs pre-filled values + ISIN intersection; **you write the cross-broker test first** · 1 July acquisition-report CSV (2026 buys) · *Should:* Haiku-tier classifier suggestions for residuals (~30 labelled ISINs) | **E** (1.25 h) · C | Diff report; shared ISIN pooled; CSV has the 5 required fields |
| 5–6 skills; `skills-ref validate` in CI; with/without-skill evals | C · **E** runs evals (1 h) | Skills validate; pass rates recorded |
| One stdio MCP server (read-only, redacted, strict schemas); test with Claude Code + MCP inspector | C · **E** (0.75 h) | Test asserts no CPR/e-mail in outputs |
| First real listing through the pipeline (if you have one): redaction diff sign-off → report | **E** (1 h) | Real-use log entry #1 |
| D10 (Azure: expected "no"), D11 (Copilot route) | **E** (0.25 h) | Signed |
| Buffer | — (1.5 h) | — |

### Week 6 · 11–17 Jan · Evaluate, demo, document, publish
| Task | Owner | Done when |
|---|---|---|
| `dk eval report`: golden year, field P/R, citation validity, seeded recall, pass^3 over 3 runs, cost/listing, interventions/run | C · **E** runs (1 h) | Table in README with trial counts |
| Copilot portability: same skills in VS Code Copilot agent mode; 3-min video; differences table | **E** (1 h) | Video + table committed |
| MAF / Copilot Studio mapping page | **E** (0.5 h) | `docs/case-studies/maf-mapping.md` |
| PROV-JSON lineage export | C | `dk lineage export` works |
| Two case studies + OWASP LLM Top-10 mapping + threat model + to-be maps + canvases | **E** (C drafts) (2.5 h) | Only logged numbers |
| Sanitised public repo (synthetic/public fixtures, squashed history, gitleaks full scan, licence) | **E** + C (1 h) | gitleaks clean; no real names/addresses/accounts |
| Learning log → one interview story per job requirement | **E** (1 h) | Stories table filled |

---

## 5. Week 1, day by day (draft for Sunday's Life Planning handoff)

Data rule: anything touching `DATA_DIR` (statements, tokens, listings) happens on your own machine, never on a work laptop. Claude builds the week-1 code items by Wednesday; your blocks are tests, review and decisions.

| Day | Hrs | Task (one per block) | Exit criterion |
|---|---|---|---|
| Mon | 1 | ✅ All 14 ADRs accepted with reasons (0002/0003/0004/0018 on 6 Dec; 0001, 0005–0013 on 7 Dec). Follow-ups: weekly approvals anchor + `dk approve anchor` (C, gateway review); deny rule for `dk approve decide` in `.claude/settings.json` (E, by hand) | 14 ADRs signed, each with one reason |
| Tue | 1 | `money.py` **failing tests first** (same-currency rule, FX with source, annuity hand-derived, rounding at declared points) | ≥6 red tests, every value derived by hand |
| Wed | 1 | `money.py` to green + 2 hypothesis properties | Green; you can say what each property protects |
| Thu | 1 | Review gateway + Agent SDK runner (`docs/reviews/week1-review.md`); first live call | Ledger shows a real € cost; second call is a cache hit |
| Fri | 1 | Review redaction v1 + evidence/approvals; sign off a redaction diff on the public tilstandsrapport | One `redaction_diff` approval in the log |
| Sat | 0 | Off | — |
| Sun | 2 | (a) 20′ Flex Query + 2025 XML → `DATA_DIR` · (b) 10′ download 2 example PDFs if not done (EMOData e-mail ✅ 5 Dec) · (c) 40′ draft D2/D4/D5/D6 + accept/reject remaining ADRs · (d) 20′ as-is process maps · (e) 30′ recall + Life Planning handoff | ADRs signed; maps drafted; recall scored |

**Stop rule (end of Wed):** if `money.py` isn't green, Thu's live call moves to Sun (c), and the D-ADRs move to Mon of week 2.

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
| 15 | Danish domain rules | Partial; limited Danish | Lager vs realisation: which applies to an ABIS ETF? · What replaced K0–K3/UN in tilstandsrapporter? | Every rule used is `verified` with a source quote | 2, 3 | Rules YAML; `docs/domain/ejerlejlighed.md` | skat.dk, Bolius, Sikkerhedsstyrelsen |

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
| D1 | Orchestration | Wk 1 (provisional), wk 3 (after spike) | ADR-0002 (revised twice: 2 subagents, code reviewer) | Claude, you accept |
| — | Text-only extraction for personal docs | Wk 1 | **ADR-0018 (new, from research)** | Claude, you accept |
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
