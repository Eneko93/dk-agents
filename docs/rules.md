# dk-agents — Project rules

**Status:** v1, 5 Dec 2026. Built from the architecture, the ADRs and the research of 5 Dec (`docs/research/2026-12-05-architecture-research.md`).
**Who follows these:** Eneko, Claude Code, GitHub Copilot, and any agent working in this repo (`CLAUDE.md` / `AGENTS.md` point here).
**How to change a rule:** open a PR that edits this file and, if the rule is architectural, the matching ADR. A rule marked **[enforced]** has a test, contract or hook; change that too.

> Part A rules are binding engineering rules. Part B is a catalogue of **domain values**, all `draft` until Eneko verifies them against the primary source and they move into the versioned rules YAML (ADR-0005). Part B is not tax, legal or mortgage advice.

---

## Part A — Engineering rules

### A1. Numbers and correctness
| # | Rule | Why | Enforced by |
|---|---|---|---|
| A1.1 | Money, tax, dates and units come from tested Python. The LLM never computes or states a number. | LLM arithmetic looks plausible and is wrong (5 Dec: 5,038.64 vs 5,039.05) | ADR-0001; reviewer digit check **[enforced]** |
| A1.2 | Extraction returns `{field, block_id, quote}`; **code** parses the value from the quote. No valid quote, no value. | Values can't be hallucinated past validation | `submit_extraction` validator (week 3) |
| A1.3 | LLM prose refers to values only as `{{ev:<id>}}`; the renderer inserts them. | Makes A1.1 checkable | `render.py` + `unreferenced_digits` **[enforced]** |
| A1.4 | `Decimal` everywhere; DuckDB money columns `DECIMAL(38,10)` **plus** the raw source string. No floats in money paths. | Exactness; audit back to source text | ADR-0012; AST meta-test (week 2) |
| A1.5 | Every Danish number parser gets a hypothesis round-trip property: `parse(format(x)) == x` (e.g. `1.234.567,89`, `kr. 2.500`, `−3.000`). | Number formats are the most common silent bug | Property tests (week 3) |
| A1.6 | A figure is shown only if every lineage leaf is a source (SourceRecord, DocSpan, HumanDecision). | Auditability | `EvidenceGraph.require_grounded` **[enforced]** |
| A1.7 | Unknown or unsupported case → explicit "needs manual review". Never guess; totals state what they exclude. | Silent skips are the worst money bug | Code review + tests |

### A2. Personal data and privacy
| # | Rule | Why | Enforced by |
|---|---|---|---|
| A2.1 | **Never send a personal PDF or page image to any model.** Native PDF and vision input send unredacted pixels. Extract text locally (pymupdf; `ocrmypdf -l dan` for scans), redact, then send **text only**. | Image input bypasses redaction (research §6) | ADR-0018; gateway accepts only `RedactedText` **[enforced]** |
| A2.2 | Redaction = regex (CPR, e-mail, phone, account numbers) + local Danish NER (DaCy) + an allowlist of public entities. Before the **first** API call per document, Eneko signs off a redaction diff (`dk redact diff <pdf> --request-approval`, then `dk approve decide`). Originals are shown only in an interactive terminal. | NER alone misses names (DaCy person F1 ≈ 0.74–0.86 across domains) | Redaction-diff approval type (week 1) |
| A2.3 | Third parties' data (sellers, board members, agents) is redacted too, even for personal use. | Their data isn't yours to send | Same as A2.2 |
| A2.4 | Personal files live in `DATA_DIR` **outside the repo**; `data/` is gitignored as a fallback. | Neither git nor any tool with repo access can reach them | `.env` `DATA_DIR`; meta-test **[enforced]** |
| A2.5 | Never paste personal documents, CPR numbers, account numbers or e-mail addresses into any chat (claude.ai, Claude Code, Copilot). | Prompts are data leaving the machine | Habit + Claude Code deny rules |
| A2.6 | Test fixtures are synthetic or official public examples only; e-mails use `.invalid`. A CI test greps fixtures for CPR patterns. | The public repo must be clean | CPR-grep test (week 1) |
| A2.7 | Cloud OCR (Mistral, Azure Document Intelligence) runs **only on public documents**, never on a real listing. | Privacy beats accuracy | Code review |
| A2.8 | Assume the stricter reading of Anthropic retention: API inputs/outputs kept up to 30 days by default; no EU data residency on the first-party API; ZDR needs a sales agreement. Re-check before relying on it. | Docs have been inconsistent | README data-flow section |

### A3. LLM calls, agents and cost
| # | Rule | Why | Enforced by |
|---|---|---|---|
| A3.1 | Only `dk_agents.shared.llm` may import `anthropic` **or `claude_agent_sdk`**. | The Agent SDK runs Claude Code as a subprocess, so its spend bypasses an anthropic-only gateway | import-linter C2 **[enforced]** (Agent SDK added week 1) |
| A3.2 | Before each agent run, reserve `max_budget_usd` **+ one worst-case response** against the monthly EUR cap; after it, reconcile `ResultMessage.total_cost_usd` into the ledger. | The SDK's cap is checked after each response and can be exceeded by one response | `gateway/agent_runner.py` (week 1) |
| A3.3 | Ledger fields use OpenTelemetry GenAI names (`gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`). | Portable to any OTel backend later, with no new tool now | Ledger schema (week 1) |
| A3.4 | Agent SDK runs use: built-in tools off (`tools=[]`), in-process MCP tools only, subagent depth 1, `max_turns≈20`, `max_budget_usd` per listing (start at $1.50), `setting_sources=[]`, `PreToolUse` hook logging every call, `SubagentStop` hook writing transcript paths to the run stamp. | Least privilege, bounded cost, nothing loaded implicitly | `agent_runner.py` options + test (week 3) |
| A3.5 | Boligtjek = orchestrator + **two** subagents (building engineer; ejerforening analyst). The **reviewer is deterministic code**; an LLM reviewer for prose is optional. Rubrik stays a plain workflow. | Multi-agent costs ~15× chat tokens; it pays off only for parallel, read-only work | ADR-0002 |
| A3.6 | Default extraction: custom-content document, **one block per line** labelled `p{page}:l{line}`, structured JSON `{field, block_id, quote}`, validated in code (block exists; NFKC-normalised, whitespace-collapsed quote ∈ block). Citations API only for **explainer prose**. | Citations and Structured Outputs can't be combined in one request | ADR-0004 |
| A3.7 | Don't rely on native citations / `search_result` blocks inside Agent SDK tools (reported silently dropped). | Known SDK issue | ADR-0004 |
| A3.8 | Document text and tool outputs are untrusted input (a referat can contain injected instructions). Agents have no side-effecting tools. | OWASP LLM01 prompt injection | A3.4 options |
| A3.9 | Model IDs and prices come from `config.toml` (with `pricing_verified_on`); unpriced models are refused. | Budget cap can't work without prices | Gateway **[enforced]** |
| A3.10 | Agent replay tests run at the **MCP-tool boundary** (recorded tool results); stochastic agent loops are evaluated live, budget-capped, on a schedule. | Byte-identical agent replay isn't realistic | Test layout (week 3) |

### A4. Data model
| # | Rule | Why |
|---|---|---|
| A4.1 | Rubrik ingests into an append-only `broker_event` table (trade, dividend, withholding, fee, FX conversion, corporate action) keyed by `(broker, account, broker_txn_id, raw_sha256)`. | Idempotent re-ingest; event-sourced lineage |
| A4.2 | Average-cost pools are keyed by **ISIN across all brokers and accounts** (free depots). Recompute from scratch each run as a fold ordered by trade date + stable tiebreak. | skat.dk: the average method applies to the whole holding regardless of depot, Danish or foreign |
| A4.3 | ASK holdings use a **separate pool namespace**. | ASK is taxed separately |
| A4.4 | Every currency leg (amount **and** fees) is converted to DKK at the transaction date; the rate **and its source** are stored as evidence. **Default source: Danmarks Nationalbank reference rates** (cached file, content-addressed); IBKR ConversionRates is a cross-check. Annual averages are not used. | DJV C.B.2.1.5.2: trade-date conversion; a central-bank source is the most defensible (research 6 Dec) |
| A4.5 | ABIS lookups use ISIN **and the income-year tab**, and record which ABIS file version decided each classification. | The list changes several times a year |
| A4.6 | Raw inputs are stored content-addressed and immutable; derived tables are rebuildable; outputs are stamped with run id + code/rule/prompt versions. | Reproducibility (ADR-0008) |
| A4.7 | Use `ibflex` (pinned) to parse IBKR Flex XML; keep the raw XML. Use `defusedxml` for any direct XML parsing and `openpyxl` for XLSX (ABIS list, Saxo exports). No `pint`: money is `Money(Decimal, ccy)`. | Less custom parsing; safe XML |

### A5. Rules governance
| # | Rule |
|---|---|
| A5.1 | Every threshold, rate, rubrik number and list lives in versioned YAML with `source_url`, verbatim `source_quote`, `valid_from`/`valid_to`, `status`. Never state a rate from memory. **[enforced: draft rules block production runs]** |
| A5.2 | Moving a rule from `draft` to `verified` is an **approval** (type `rule_verified`, mandatory `reason`), made by Eneko in his terminal. |
| A5.3 | Values from secondary sources (finance blogs, agents' guides) stay `draft` until checked on the primary source (skat.dk / info.skat.dk, the 04.012 form, Sikkerhedsstyrelsen, Finanstilsynet, the lender's price sheet). |
| A5.4 | When two sources disagree, record both in the YAML comment and keep `draft` until resolved. |
| A5.5 | Every rule also has `legal_status: enacted / proposed`. A **proposed** law (e.g. a tax agreement not yet passed) is stored as a named scenario, never runs in production, and is shown side by side with the enacted value where it matters (the down-payment planner). **[enforced: week 2]** |
| A5.6 | Before declaring two sources in conflict, check whether each describes a different context (e.g. Danish vs foreign depot). Key the rule by that context. |

### A6. Skills, MCP and tooling
| # | Rule |
|---|---|
| A6.1 | Skills live only in `.claude/skills/` (Copilot reads it natively). 5–6 skills, thin wrappers over the `dk` CLI. |
| A6.2 | Skill frontmatter: `name` (kebab-case, 1–64 chars, = directory name) and `description` (what + when, ≤1024 chars); body ≤500 lines; references one level deep; no Claude-only fields (e.g. `context: fork`). Validate with `skills-ref validate` in CI. |
| A6.3 | Each skill gets 2–3 eval prompts run with and without the skill; record the pass rate. |
| A6.4 | The approval skill can only **show** status; deciding stays TTY-only (ADR-0007). |
| A6.5 | One MCP server, stdio, read-only (`readOnlyHint`), redacted outputs only, strict schemas (`additionalProperties: false`), credentials from env, no token passthrough. No HTTP transport or auth, documented as a deliberate threat-model choice. Built last (week 5) as a thin adapter over the in-process tool functions. |

### A7. Evaluation and claims
| # | Rule |
|---|---|
| A7.1 | Code graders first; model graders only for subjective qualities; humans calibrate. Separate capability and regression suites. |
| A7.2 | Report pass@k **and** pass^k with the trial count (at 75 % per-trial success, pass^3 ≈ 42 %). |
| A7.3 | Citation validity target is 100 %; any failure is a bug, not a metric. |
| A7.4 | Read transcripts of failed runs before changing prompts. |
| A7.5 | Only measured, logged numbers go on the CV and in case studies. |
| A7.6 | Governance language: "aligned with" EU AI Act Art. 14 oversight concepts and NIST AI RMF, never "compliant". |
| A7.7 | Microsoft evidence = the same skills demonstrated in Copilot + a written Microsoft Agent Framework mapping. No Azure deployment; optional Azure Document Intelligence run on public documents only. |

---

## Part B — Domain rules catalogue (all `draft` until verified)

Columns: the value as found, where it came from, and what's needed to verify. "Primary" means the source is the authority itself; "secondary" means a summary that must be checked.

### B1. Rubrik (investment tax) — updated 6 Dec after research (`docs/research/2026-12-06-rubrik-research.md`)
Confidence: H = primary source read · M = primary partly read or strong secondary consensus · L = secondary or inferred.

| id | Value | Valid | Source | Conf. | To verify / note |
|---|---|---|---|---|---|
| `rubrik_foreign_depot` | Form 04.012, **one per country**: **454** listed shares · **375** ABIS funds (lager, share income) · **422** non-ABIS funds (lager, capital income) · **452** gross dividends · **496** treaty-capped credit · **490** year-end market value · 430 capital-income dividends · 450/451 unlisted | 2025 (form ed. 2026.01) | Skattestyrelsen form 04.012 | H | Re-check the 2026 edition (early 2027); confirm labels in TastSelv |
| `rubrik_danish_shares` | Danish listed shares → **66** (also when held at IBKR, unless registered in Værdipapirsystemet) | ongoing | skat.dk | H | — |
| `rubrik_danish_depot` | Saxo (Danish depot) results pre-filled into 30/38/66/345; dividends 63 (452/496 for no-treaty/no-fixed-rate countries) | ongoing | skat.dk; bilag 04.068 | H | Rubrik **reconciles**, doesn't report |
| ~~conflict 66/38 vs 454/375/422~~ | **Resolved:** Danish-depot layout vs foreign-depot form; both correct for their case | — | research 6 Dec | H | Story candidate (learning log) |
| `share_income_rates` | 27 % up to the threshold, 42 % above | 2025–27 | skat.dk (via summaries) | M | Read the skat.dk page directly |
| `share_income_threshold` | 67,500 (2025) · 79,400 (2026; married 158,800) · **89,600 enacted** (2027; married 179,200) | 2025–27 | Skatte- og Vækstministeriet, PSL § 20 amounts 2026-27 | M | Verify per year |
| `share_income_threshold` (proposed) | **95,000** (2027), 113,300 (2028) — 12 Nov 2026 tax agreement; bill expected Feb 2027 | 2027–28 | secondary | M | `legal_status: proposed` |
| `average_method_scope` | Per company over the **total holding**, all depots incl. foreign; partial sale proportional | ongoing | DJV C.B.2.1.7.3; ABL § 24, § 26 | H | Quote into YAML |
| `trade_costs` | Brokerage **added to cost**; sale costs **deducted from proceeds**; custody fees not | ongoing | DJV C.B.2.1.5.1 | H | — |
| `same_day_order` | No rule found → execution timestamp, then broker trade id | — | — | L | Documented assumption |
| `lager_start_value` | In-year purchase starts at purchase price; in-year sale ends at sale price; value = market price | ongoing | ABL § 23 stk. 2, 8 | H | ABL now LBK 849/2026: re-check § numbers |
| `abis_list` | XLSX, per-year sheets, re-issued in-year (latest seen 3 Nov 2026); on the sheet → 375, not → 422, accumulating or not | per year | skat.dk IFPA page | H | Store content-addressed + publication date |
| `loss_listed` | Listed-share losses only against listed share income (incl. ABIS gains) → spouse → indefinite carry-forward | ongoing | DJV C.B.2 | M | — |
| `loss_non_abis` | Negative capital income | ongoing | Sparinvest guide | M | Find primary |
| `foreign_purchase_report_deadline` | Loss deductible only if ISIN, number, date, cost incl. fees and price reported by **1 July** of the following year (self-reported purchases); no dispensation | ongoing | ABL § 14, § 19 D; skat.dk | H | Feature: acquisition-report export |
| `dividend_credit` | Gross DKK; credit ≤ treaty rate (US 15 % with W-8BEN); excess reclaimed abroad | ongoing | 04.012; DJV C.F.8.2.2.10.3.2 | H / M | Treaty table per country in YAML |
| `fx_conversion` | Acquisition at acquisition-date rate; disposal at disposal-date rate | ongoing | DJV C.B.2.1.5.2 | H | Source: Nationalbank (A4.4) |
| `rounding` | Whole kroner for taxpayer entries **unconfirmed** | — | reporter guide (analogy) | L | Mode lives in YAML |
| `ask_tax` | 17 %, lager; bank computes and pays | 2025–27 | skat.dk "Aktiesparekonto" | H | — |
| `ask_ceiling` | 166,200 (2025) · 174,200 (2026) · 179,300 (2027 enacted) · 257,300 (2027 proposed) | 2025–27 | skat.dk (2026/27); secondary | H / M | `legal_status` |
| `ask_pools` | Separate from free-depot pools | — | inferred | L | Confirm in DJV |
| `saxo_reporting` | Saxo reports trades, dividends and ASK tax automatically | ongoing | Saxo help centre; secondary | M | — |

### B2. Boligtjek (ejerlejlighed)
| id | Value | Valid | Source | Type | To verify |
|---|---|---|---|---|---|
| `tilstand_grade_scale` | Colour scale since 1 Oct 2020: **red** (≈ old K3), **yellow** (≈ K2), **grey** (≈ K1), **black / question mark** (≈ UN); K0 dropped | since 2020-10-01 | Sikkerhedsstyrelsen guidance *Skade og vurdering*; secondary for the colour mapping | primary + secondary | Confirm the "mulige skader" symbol on the official example report |
| `tilstand_validity` | 6 months | ongoing | secondary (TÜV SÜD; Bolius) | secondary | Find it in the law or bekendtgørelse |
| `elrapport_validity` | < 1 year before the buyer receives it | ongoing | BEK 626/2017 | primary | Quote § into YAML |
| `energimaerke_validity` | 10 years; for ejerlejligheder the whole building is labelled; the ejerforening provides it | ongoing | Bolius; borger.dk; BEK on energimærkning | primary + secondary | Quote the BEK |
| `energimaerke_classes` | A2020, A2015, A2010, B, C, D, E, F, G | ongoing | Energistyrelsen | primary | — |
| `energimaerke_api` | EMOData (e.g. `SearchEnergyLabelBBR`), access on request to emo-info@ens.dk | — | ens.dk | primary | Request access in week 1; PDF extraction is the fallback |
| `min_down_payment` | 5 % of price (good-practice guidance, not statute) | since 2015 | Finanstilsynet guidance (via Bolius) | secondary | Find the guidance text |
| `realkredit_max_ltv` | 80 % for owner-occupied homes | ongoing | Finanstilsynet / CRR | primary | — |
| `bidrag_totalkredit` | Fixed: 0.45 % (0–40 % LTV), 0.85 % (40–60 %), 1.20 % (>60 %). F-kort: 0.50 / 1.05 / 1.55 %. F1–F2: 0.75 / 1.30 / 1.90 %. Interest-only surcharge on the share above 60 %: 0.65 % | from 2026-07-01 | Totalkredit price sheet | primary (one lender) | Use your own bank's sheet when you have a quote; compare with Nykredit / Realkredit Danmark |
| `realkredit_fees_totalkredit` | Kursfradrag 0.20 points at payout; afregningsprovision 0.15 % (min DKK 150); lånesagsgebyr up to DKK 4,000 | from 2026-07-01 | Totalkredit price sheet | primary (one lender) | Same |
| `tinglysning_pantebrev` | 1.25 % of the pantebrev + DKK 1,825 | — | research (secondary) | secondary | Verify on tinglysning.dk / skat.dk |
| `bond_proceeds` | Proceeds = nominal × kurs/100 − fees; a series is open only while its kurs < 100 | — | research | secondary | Confirm with the lender |
| `ejendomsvaerdiskat` | 0.51 % up to the threshold, 1.4 % above, on (assessed value − 20 %) | 2024+ | Bolius; Skatteministeriet | primary + secondary | — |
| `ejendomsvaerdiskat_threshold` | **Conflict:** DKK 9.2m (2024 per Bolius; 2025 per research) vs DKK 9,007,000 (2026–27 per research) | 2024–27 | Bolius vs research | conflict | Verify per year on skat.dk / vurderingsportalen.dk |
| `grundskyld_kbh` | 5.1 ‰ (2024–26) on 80 % of grundværdi; municipal rates capped at 2024 levels through 2028 | 2024–28 | research (secondary) | secondary | Verify on kk.dk / vurderingsportalen.dk |
| `skatterabat_new_buyers` | Buyers after 1 Jan 2024 get **no** skatterabat; the salgsopstilling may show the seller's rabat | since 2024 | Bolius; Skatteministeriet fact sheet | primary + secondary | Quote the fact sheet |

*Decision aid, not tax, legal or mortgage advice.*
