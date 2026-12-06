# Rubrik — Handoff for a dedicated project chat (v2)

**Written** 6 Dec 2026 (v2: after the Rubrik research pass) · **Repo** `dk-agents` (private, GitHub `Eneko93/dk-agents`), local path `C:\Users\Eneko Oskoz\dev\dk-agents`, last push `916effa`
**What this is:** everything a new chat needs to carry on with **Rubrik**: purpose, current state, architecture, verified rules, plan, technologies, learning plan, lessons, open questions. It stands on its own; the repo docs it points to hold the detail.
**Companion file:** `docs/research/2026-12-06-rubrik-research.md` (sources and confidence for every rule). Upload both to the new project's knowledge.
**Not advice.** Rubrik is a decision aid for building software, not tax advice.

---

## 0. Instructions for Claude in the new chat

### 0.1 Working agreement (binding)
| # | Rule |
|---|---|
| W1 | **Eneko originates architecture and tests; Claude critiques.** ADRs stay *Proposed* until Eneko accepts them with one written reason. |
| W2 | **Eneko writes the first failing test for any money, tax or date maths**, with hand-derived expected values. Claude never supplies the expected value (story #1, §7). |
| W3 | Flag an issue **once**, then move on. |
| W4 | Deliverables in Markdown; prefer tables. Concise and scannable. |
| W5 | Rubrik hours come out of the **same 7 h/week dk-agents budget** (cap 8 h) as Boligtjek. No extra hours exist for this chat. |
| W6 | **Stretch work only after the 2025 golden test is green.** |
| W7 | Act as learning coach too: every block ends with output (a test, code, an explanation or recall answers). End every turn with one next action or a sharp question. |

### 0.2 Privacy rules (non-negotiable)
Eneko's words: *"cpr numbers and email adresses, i dont want to put that online btw, or in claude."*

| # | Rule |
|---|---|
| P1 | Personal data lives in `DATA_DIR` = `C:\Users\Eneko Oskoz\dk-data`, **outside the repo**. `data/` is gitignored as a fallback. |
| P2 | Never paste or upload statements, Flex XML, TastSelv screenshots with personal data, CPR numbers, account numbers or e-mail addresses into any chat. Never stage files from `DATA_DIR` or `data/`. Ask for **structure** (column names, synthetic examples, warning counts), never content. |
| P3 | Test fixtures are synthetic only; e-mails use the `.invalid` domain. A meta-test greps fixtures for CPR-like numbers and real e-mails. |
| P4 | Secrets (Anthropic key, IBKR Flex token) only in `.env`, never in logs. The Flex token travels in a URL; the log scrubber masks `t=` / `token=`. |
| P5 | Personal financial data is handled only on Eneko's own machine, never a work laptop. |
| P6 | Agents never approve. Decisions need an interactive terminal (`dk approve decide`). |
| P7 | Protected files (`.pre-commit-config.yaml`, `.github/workflows/*`, `.claude/*`) can't be written by remote tools; send them to Eneko. **Browsers drop the leading dot on download**: tell him to rename, and rely on `tests/meta/test_tooling_config.py` to catch it. |

### 0.3 Start of each session
1. Ask Eneko to `git pull` and run `uv run pytest -q` (all green) before touching code.
2. Check §9 (open questions) and §5 (this week's tasks).
3. If the session changes `src/dk_agents/shared/` outside Rubrik's owned modules, follow §10.

---

## 1. What Rubrik is and why it exists

**Rubrik:** IBKR (Flex XML) + Saxo (XLSX export) → the Danish tax figures for **form 04.012** (foreign income, one form per country), every figure traceable to a source row; a **Saxo reconciliation** against Skattestyrelsen's pre-filled values; a **1 July acquisition report**; and a **down-payment planner** showing the tax cost of raising cash for the 2027 apartment. Eneko types the numbers into TastSelv himself.

| Role | Status (6 Dec) | What Rubrik proves |
|---|---|---|
| AIP Management, AI, Data & Automation Specialist | Applying mid-Dec, rolling review | Matching AI to the right step (LLM only where lookup fails), governance, human approval, measured value |
| Vestas, AI Innovation Engineer | Interview 1 Dec, awaiting feedback | Data readiness, testing, documentation, ADRs |
| GN Group, Data Innovation Engineer | Applied 3 Dec | **Data pipeline and data product**: ingest → DuckDB → lineage, data contract |

**Sibling:** Boligtjek (Copenhagen ejerlejlighed documents → cited red flags + true monthly cost) continues in the original chat. The two couple **only** through `contracts/funding_plan.v1.schema.json` (§3.9).

**Out of scope:** filing, trading/order endpoints, portal scraping, options/futures/margin/crypto ("handle manually"), joint-taxation optimisation.

---

## 2. Current state (6 Dec 2026)

**Repo health:** pushed `916effa`. ruff + mypy strict (42 files) + 4 import contracts + 169 tests green; gitleaks pre-commit + CI.
**Open fix:** the new pre-commit file was saved as `pre-commit-config.yaml` (no dot), so the active `.pre-commit-config.yaml` lacks the mypy hook. Fix: `Move-Item -Force pre-commit-config.yaml .pre-commit-config.yaml`, commit, push. The new meta-test `test_tooling_config.py` fails until this is done.

| Exists (usable by Rubrik) | Where | Notes |
|---|---|---|
| Settings (TOML + `.env`, SecretStr, paths from `DATA_DIR`) | `shared/config.py` | Model aliases and prices empty in `config.toml`; gateway refuses unpriced models |
| Logging with secret scrubber, `-v/-vv/--debug/--log-json` | `shared/log.py`, `shared/cli_support.py` | Tracebacks never print locals |
| One error base `DkError` | `errors.py` | New Rubrik errors inherit it |
| LLM gateway (redacted input only, off/replay/record/live, worst-case budget reservation, OTel ledger, cache) | `shared/llm/` | Classifier + explainer go through `Gateway.complete()` |
| Evidence graph + renderer + evidence pack | `shared/domain/evidence.py`, `shared/report/` | Lineage backbone; `{{ev:id}}` rendering |
| Approvals (content-hash bound, hash-chained, TTY-only, reason mandatory) | `shared/approval/` | Gates: residual classification, final sheet, funding plan, `rule_verified` |
| Rubrik CLI stub (`dk rubrik status`) | `rubrik/cli.py` | Empty `domain/ adapters/ services/ agents/ rules/` |

| Not built yet | Owner | When |
|---|---|---|
| `shared/domain/money.py` | **Eneko: tests first**, then implements | Week 1 Tue/Wed |
| `shared/rules/registry.py` (+ `legal_status`) | Claude builds, Eneko reviews | Week 2 |
| `shared/store/` (raw store, DuckDB, migrations, runs) | Claude builds, Eneko reviews | Week 2 |
| Everything under `rubrik/` | §5 | Weeks 2, 4, 5, 6 |

---

## 3. Architecture (Rubrik view)

Full design: `docs/architecture.md` §2–5, §7–9. Where it disagrees with `docs/rules.md` or this file, **rules.md and this file win** (both updated 6 Dec).

### 3.1 Core idea: deterministic spine, LLM at the edges (ADR-0001)
- Code computes every number (Decimal, tested). The LLM **classifies** only residual instruments (MVP: a human queue instead) and **explains** figures. It never writes a number.
- Prose refers to values as `{{ev:<id>}}`; the renderer inserts them; any bare digit outside a placeholder fails (allow-list: years, rubrik codes).
- **Rubrik is a workflow, not an agent** (ADR-0002).

### 3.2 Layers and import contracts (ADR-0009)
```
 entrypoints   rubrik/cli.py (`dk rubrik …`) · (stretch) mcp server · skill scripts
 services      ingest · compute · reconcile · plan · explain · acquisition_report
 agents        classifier · explainer (only via the gateway)
 adapters      flex_xml (ibflex) · saxo_export (openpyxl) · abis (openpyxl) · fx_nationalbank · repo (DuckDB)
 domain        pure: events · classify · pools · lager · dividends · rubrik_map · planner
```
C1 domain stays pure (no adapters, services, agents, `shared.llm`, `shared.store`, `anthropic`, `httpx`, `duckdb`) · C2 only `shared.llm` imports the Anthropic SDKs · C3 `rubrik` ↮ `boligtjek` · C4 entrypoints → services → (agents, adapters) → domain.

### 3.3 Pipeline
| # | Stage | Kind | Input → output | Gate |
|---|---|---|---|---|
| 1 | Fetch | Adapter | **Manual Flex XML** → raw store (`<sha256>.xml`). Stretch: own Flex v3 client | — |
| 2 | Parse + normalise | Deterministic | ibflex / Saxo XLSX → append-only `broker_event`, each row with a `SourceRecord` | — |
| 3 | Classify | Deterministic → queue | `(ISIN, income_year)` → ABIS sheet for that year (edition hash stored) → regime; residuals → approval queue (Should: Haiku-tier LLM suggestion first) | residual → approval |
| 4 | Tax engine | Deterministic | Events + regimes + rules → pools, realised gains, lager gains, dividends, withholding cap, year-end market value → `tax_lines` | — |
| 5 | Rubrik mapping | Deterministic | `tax_lines` → **one 04.012 sheet per country** (454/375/422/452/496/490, plus 66 for Danish shares at IBKR) + evidence pack | Final sheet approval |
| 6 | Saxo reconciliation | Deterministic | Saxo events → diff vs pre-filled values; **ISIN intersection with IBKR** flagged | Review |
| 7 | Acquisition report | Deterministic | Foreign-depot purchases → CSV of ISIN, number, date, cost incl. fees, price, for the 1 July deadline | — |
| 8a | Explainer | LLM tool loop | Question → read-only tools → prose with `{{ev:id}}` | Read-only |
| 8b | Down-payment planner | Deterministic + LLM prose | Target net cash + date → 2–4 options costed by the **same engine**, under `enacted` and `proposed` rules | Approval → `funding_plan.json` |

### 3.4 Canonical event model (`rubrik/domain/events.py`)
```
Instrument(isin, symbol, name, asset_category, currency, listing_exchange, issuer_country, domicile)
Trade(event_id, broker, account, depot_type, regime, isin, executed_at, trade_date, settle_date, side,
      qty, price: Money, fees: Money, fx: FxRate, broker_trade_id, source: EvidenceId)
CashEvent(event_id, broker, depot_type, regime, isin|None, pay_date,
          type: dividend|withholding|interest|fee|return_of_capital, amount: Money, fx: FxRate, country, source)
CorporateAction(event_id, broker, isin, date, type, raw, source)        # always → NeedsReview
PositionSnapshot(broker, depot_type, regime, isin, date, qty, market_value: Money, fx: FxRate, source)
```
`depot_type` ∈ {`foreign`, `danish`} · `regime` ∈ {`free`, `ask`}. Idempotency key: `(broker, account, broker_txn_id, raw_sha256)`. `issuer_country`: from Flex FinancialInstrumentInformation if present, otherwise ISIN prefix with a review flag (**VERIFY**).

### 3.5 Classification `(ISIN, income_year)`
| Order | Rule | Result | Rubrik (foreign depot) |
|---|---|---|---|
| 1 | Option / future / crypto / CFD | `unsupported` → handle manually | — |
| 2 | On the ABIS sheet for that year | `abis` (lager, share income) | 375 |
| 3 | Investment company not on the sheet | `non_abis` (lager, capital income) | 422 |
| 4 | Listed share, foreign issuer | `listed_share` (realisation) | 454 |
| 5 | Listed share, Danish issuer | `danish_listed_share` | 66 |
| 6 | Anything else / conflicting | approval queue (Should: LLM suggestion `{classification, confidence, reason, citation}`) | — |

### 3.6 Tax engine (`rubrik/domain/`)
- **Pure fold:** `state' = apply(state, event, rules)`; events sorted by `(executed_at, broker_trade_id)` — documented assumption (no SKAT rule found). Same event log → identical output hash.
- **Average-cost pools** keyed by **ISIN across all brokers and depots**; ASK separate. Buy: cost += price × qty + fees (FX per leg at trade date). Partial sale: `cost_out = pool_cost × qty_sold / pool_qty`; gain = proceeds − sale fees − cost_out.
- **Lager:** `gain = end_value − start_value (+ sales − purchases)`; in-year buy starts at purchase price, in-year sale ends at sale price; value = market price.
- **Dividends:** gross DKK at pay-date FX → 452; credit = `min(withheld, treaty_rate × gross)` → 496; excess = reclaim note.
- **Market value:** year-end value of foreign-depot holdings per country → 490.
- **Losses:** listed-share losses only against share income → spouse → carry forward; non-ABIS losses are negative capital income; **any loss on a lot not reported by 1 July is flagged non-deductible**.
- **Progression:** 27 % / 42 % at the year's threshold (planner only).
- **Fail closed:** unknown instrument, corporate action, missing FX → `NeedsReview`; totals say "excluding N items".

### 3.7 Down-payment planner: tax cost = engine delta
For each candidate sell set: simulate sale events, rerun the same engine, report `Δtax` **under `enacted` and `proposed` rules** for 2027. Candidates: lowest-gain realisation lots · lager funds (sale timing barely matters: value change is taxed yearly anyway) · ASK withdrawal (tax effect modelled as zero, flagged) · **splitting realised-share sales across 2026/2027** (each person's threshold resets 1 January). Each option labels which holdings respond to timing. The LLM writes only trade-off prose with references.

### 3.8 Explainer, fetch client, MCP
- **Explainer tools** (read-only, no raw SQL): `get_tax_line(year, country, rubrik)` · `get_lineage(evidence_id, depth)` · `get_rule(rule_id, year)` · `list_events(isin, year, type?)`. Max 8 calls; cites evidence ids; English or Spanish.
- **Flex v3 client (stretch):** ~40 lines of `httpx`: `https://ndcdyn.interactivebrokers.com/AccountManagement/FlexWebService/SendRequest?t=…&q=…&v=3` → reference → `/GetStatement`. Token from `.env`, never logged. Don't use ibflex's bundled client.
- **MCP (stretch):** target spec **2026-07-28** (stateless; no initialize handshake). Read-only, redacted, tokens never returned, no order endpoints (ADR-0011).

### 3.9 Integration contract: `funding_plan.v1` (ADR-0013)
Written only after approval. Fields: `schema_version: "1"`, `run_id`, `rules_version`, **`rules_scenario: enacted|proposed`**, `content_sha256`, `approval_id`, `price_snapshot_date`, `valid_until` (14 days), per-option `income_years`. Decimals serialised as strings. Contract tests on both sides validate against the same schema file; a change = new version file.

### 3.10 Data model (DuckDB, `DATA_DIR/rubrik/rubrik.duckdb`)
| Table | Contents |
|---|---|
| `broker_event` | Append-only; money `DECIMAL(38,10)` **plus** raw source string; `CHECK` constraints on sign/qty |
| `instruments` | ISIN, issuer country, domicile, asset category, classification per year + ABIS edition hash |
| `fx_rates` | `(date, ccy, rate, source, source_sha256)` from the cached Nationalbank file |
| `pool_states` | `(isin, regime, event_seq, qty, avg_cost_dkk, evidence_id)` |
| `tax_lines` | `(year, depot_type, country, rubrik, amount_dkk, method, run_id, evidence_id)` |
| `acquisitions` | Foreign-depot purchases for the 1 July report |
| shared | `evidence`, `lineage`, `runs`, `approvals` |

Derived tables rebuild from the raw store; migrations `NNN_*.sql` + `schema_version`. **Lineage demo:** one SQL query from a rubrik line to the raw XML hash.

### 3.11 Rules registry (ADR-0005, extended)
```yaml
ruleset: dk-investment-tax
version: 2027.1
rules:
  - id: share_income_threshold
    value: "89600"
    unit: DKK
    valid_from: 2027-01-01
    valid_to: 2027-12-31
    status: draft            # draft | verified   (has it been checked on the primary source?)
    legal_status: enacted    # enacted | proposed (is it law?)
    source_url: https://svmn.dk/...
    source_quote: "89.600 kr. for enlige og 179.200 kr. for gifte tilsammen"
  - id: share_income_threshold
    value: "95000"
    legal_status: proposed   # 12 Nov 2026 tax agreement; bill expected Feb 2027
    scenario: tax_agreement_2026
    ...
```
Lookup by id + income year (+ scenario). Production runs refuse `draft` **and** `proposed`; `--allow-draft` watermarks output. `draft → verified` is a `rule_verified` approval with a reason. Every verified rule id appears in ≥ 1 test.

---

## 4. Rules that bind Rubrik

### 4.1 Engineering (subset of `docs/rules.md` Part A)
| # | Rule |
|---|---|
| A1.1 | Numbers come from tested Python; the LLM never computes or states one. |
| A1.4 | `Decimal` from `str` only; one `decimal.localcontext()` per calculation (prec ≥ 34; traps `InvalidOperation`, `FloatOperation`); quantise only at output. DuckDB round-trip test; > 10 decimals rejected, not rounded. |
| A1.6 | A figure is shown only if every lineage leaf is a source. |
| A1.7 | Unknown case → "needs manual review"; totals state exclusions. |
| A4.1–A4.7 | Append-only `broker_event` · pools by ISIN across brokers · ASK separate · FX per leg with source (**default Nationalbank**) · ABIS by ISIN + year sheet + edition · raw content-addressed · ibflex pinned (parser only), defusedxml, openpyxl. |
| A5.1–A5.5 | Versioned YAML with source + verbatim quote; never from memory; secondary sources stay `draft`; conflicts recorded; **`legal_status: proposed` never runs in production**. |
| A7.2 | Report pass@k and pass^k with trial counts (for the classifier: pass^k, consistency matters). |
| A7.5 | Only measured, logged numbers go on the CV. |

### 4.2 Verified domain values (detail and sources: research file §2)
| Rule | Value | Conf. |
|---|---|---|
| **Rubrik, foreign depot (IBKR), per country** | 454 listed shares · 375 ABIS funds · 422 non-ABIS funds · 452 gross dividends · 496 treaty-capped credit · **490 year-end market value** · 66 Danish shares | H |
| Rubrik, Danish depot (Saxo) | Pre-filled 30/38/66/345; dividends 63 (452/496 for no-treaty countries) → **reconcile only** | H |
| Conflict resolved | 66/38 = Danish-depot layout; 454/375/422 = foreign-depot form. Both right for their case | H |
| Share income | 27 % / 42 %; threshold 67,500 (2025) · 79,400 (2026) · 89,600 enacted / 95,000 proposed (2027) | M |
| Average method | Per company, total holding, all depots; partial sale proportional; brokerage in cost and off proceeds | H |
| Lager | Required for investment companies; in-year buy starts at purchase price; market price | H |
| ABIS | Per-year sheet decides 375 vs 422, accumulating or not; list re-issued in-year | H |
| 1 July | Losses on unreported foreign-depot purchases are not deductible; no dispensation | H |
| Dividends | Gross DKK; credit ≤ treaty rate (US 15 % with W-8BEN) | H / M |
| FX | Trade-date rate per leg; Nationalbank default | H / M |
| ASK | 17 % lager; ceiling 166,200 / 174,200 / 179,300 (enacted) / 257,300 (proposed 2027) | H / M |
| Unconfirmed (`draft`) | Whole-kroner rounding · same-day ordering · ASK pools separate · ASK withdrawal tax · issuer-country source | L |
| Law version | ABL now LBK 849/2026: re-check section numbers when quoting | M |

---

## 5. Plan (Rubrik slice; dates fixed, scope revised 6 Dec)

Owner **E** = Eneko (counts against 7 h/week) · **C** = Claude builds; Eneko's review counted.

| Week | Task | Owner | Done when |
|---|---|---|---|
| **1** · 7–13 Dec | `money.py`: failing tests first (same-currency rule, FX with source, `localcontext` + FloatOperation trap, rounding only at declared points) → green + 2 hypothesis properties | **E** Tue/Wed (2 h) | Hand-derived values pass |
| 1 | **De-risk (Sun, ~50 min, home machine):** download 2025 Flex XML manually (sections Trades, OpenPositions, CashTransactions, CorporateActions, FinancialInstrumentInformation, ConversionRates; not Symbol Summary/Asset Class/Orders) → `DATA_DIR\rubrik\raw` · `uv add ibflex`, parse it, note warning count only (R1) · TastSelv: check labels 454/375/422/452/496/490 (R2) · check whether 2025 foreign purchases were reported by 1 July 2026 (R3) · download current ABIS XLSX to `DATA_DIR` | **E** | Four yes/no answers + warning count written in the learning log |
| 1 | Accept/reject ADRs; draft D2 (model tiering: Haiku-tier classifier), D4 (eval tooling), D6 (Saxo = export + reconciliation) | **E** | One reason each |
| **2** · 14–20 Dec | Verify 2025 rules on primary pages (thresholds; 04.012 lines) → `rule_verified` | **E** (0.75 h) | Rules YAML `verified` |
| 2 | **Failing tests first:** golden 2025 per country (454/375/422/452/496/490 + 66 if any); unit: buy 10 @100 + fee, buy 10 @120, sell 5; lager start value for an in-year buy; 15 % credit when 30 % withheld; 42 % boundary at exactly 67,500; Danish share at IBKR → 66 | **E** (1.5 h) | Red tests, hand-derived |
| 2 | Rules registry (+ `legal_status`), raw store, DuckDB + migrations, ibflex ingest → `broker_event`, Nationalbank FX adapter (cached file), ABIS ingest by year + edition | C · E review (0.5 h) | Re-ingest idempotent; draft/proposed refused in production |
| 2 | **Pool fold** implementation to green; hypothesis conservation property | **E** (1.5 h) | Eneko's tests pass |
| 2 | Rubrik mapping per country + report with lineage + residual approval queue | C | Every figure grounded |
| 2 | **Golden test** vs Eneko's 2025 hand calculation (`eval/rubrik/`, gitignored) | **E** (1 h) | Match to the krone, or every difference explained |
| 2 | 2 skills (`ibkr-flex-parse`, `dk-investment-tax`) + 15-min Copilot smoke test | C · **E** (0.25 h) | Skill runs in Copilot |
| **4** · 28 Dec–3 Jan | Planner: failing tests for Δtax (E, 0.5 h) → implementation with `enacted`/`proposed` 2027 scenarios and timing labels → `funding_plan.v1` schema + contract tests | C · **E** (1 h total) | Contract tests green |
| **5** · 4–10 Jan | 2026 rules (79,400; ASK 174,200) + ABIS 2026 sheet verified; run 2026 | **E** (0.75 h) | 2026 report |
| 5 | Saxo XLSX ingest → **reconciliation** vs pre-filled values + ISIN intersection; **E writes the cross-broker test first** | **E** (0.5 h) · C | Diff report; shared ISIN pooled |
| 5 | 1 July acquisition-report CSV (2026 purchases, deadline 1 July 2027) | C · E review (0.25 h) | CSV with the five required fields |
| 5 | *Should:* Haiku-tier classifier suggestions for residuals, replay cache, ~30 labelled ISINs | C · E labels (0.5 h) | Precision at ≥ 0.9 measured |
| **6** · 11–17 Jan | Eval report (golden match, residual count, corrections, time to filing sheet vs baseline, cost/run) · lineage demo query in README · Rubrik case study | C · **E** (1 h) | Only logged numbers |

**Stretch (only after golden green):** Flex v3 client · PROV-JSON export · MCP server (spec 2026-07-28) · ty as a blocking check · hypothesis `RuleBasedStateMachine` with broker transfers.
**Cut order:** PROV → MCP → Flex client → LLM classifier (human queue only) → Saxo reconciliation (trust pre-filled) → proposed-scenario planner.
**Never cut:** golden test, rule verification, approvals, evals, the 1 July check (R3).
**Eneko hours:** ≈ 2 (money, shared) + 0.8 (de-risk) + 5.5 (week 2) + 1 (week 4) + 2 (week 5) + 1 (week 6) ≈ **12 h** across 6 weeks, inside the dk-agents budget.

---

## 6. Learning plan (in build order)

Every block ends with output; recall answers go in `docs/learning-log.md`; misses are re-spaced to next Sunday.

| # | Week | Topic | Resource | Self-test (answer cold) |
|---|---|---|---|---|
| 1 | 1 | Python `decimal` | Python docs: `decimal` (contexts, quantize, signals) | Why is `Decimal(0.1)` wrong? What does the `FloatOperation` trap catch? Where does Rubrik round? |
| 2 | 1 | Property-based testing | Hypothesis docs; "What is property-based testing" (hypothesis.works) | State one invariant of an average-cost pool. What does shrinking give you? |
| 3 | 1–2 | Danish share taxation | Form 04.012 PDF; skat.dk "Skat af investeringsbeviser…" and "Giv os besked … senest 1. juli" | Why does an Irish UCITS ETF go to 375 one year and 422 another? What goes in 490? Where does a Danish share held at IBKR go? |
| 4 | 2 | Average method and lager | DJV C.B.2.1.7.3, C.B.2.1.5.1, C.B.2.1.5.2; ABL § 23 | How do brokerage fees enter a gain? Start value of an ETF bought in March? Why does one ISIN at two brokers matter? |
| 5 | 2 | Event sourcing / folds | Martin Fowler, "Event Sourcing" | Why append-only? What makes the fold deterministic? How does the planner reuse it? |
| 6 | 2 | DuckDB as a local store | DuckDB docs: DECIMAL, Python API, constraints | Max DECIMAL precision? How do you enforce append-only? DuckDB vs SQLite here? |
| 7 | 2 | IBKR Flex | IBKR "Flex Web Service Version 3" guide; GetStatement reference | What happens if `v` is omitted? Which sections does tax need? Why parse-only with ibflex? |
| 8 | 2 | Rules as code | Own YAML schema; OpenFisca concepts (reading only) | Why store verbatim quotes? What blocks a production run? How is a proposed law modelled? |
| 9 | 2, 5 | Agent Skills + Copilot | agentskills.io spec; VS Code skills docs | What loads when a skill is *available* vs *used*? How does Copilot find it? |
| 10 | 5 | LLM classification + evals | Anthropic docs (pricing, structured outputs, caching, batch); *Demystifying evals* | Precision at ≥ 0.9 vs coverage: the trade-off? pass@k vs pass^k? How does replay keep CI offline? |
| 11 | 4 | Data contracts | JSON Schema docs; ADR-0013 | What does `content_sha256` + `approval_id` protect? Why a new file per version? |
| 12 | 6 | CI supply chain | GitHub Actions security hardening; uv `--locked`; gitleaks README | Why pin actions by SHA? What does `permissions: contents: read` prevent? |
| 13 | stretch | Stateful testing | Hypothesis "stateful testing" | When `RuleBasedStateMachine` over `@given`? Invariant under broker transfers? |
| 14 | stretch | MCP 2026-07-28 | modelcontextprotocol.io spec | What replaced the initialize handshake? How is a tool kept secret-safe? |
| 15 | stretch | Provenance | W3C PROV-DM primer | Entity/Activity/Agent for a rubrik line? Lineage in one query? |

**Reading (Reading track, not the deep budget):** *Building effective agents* · *Demystifying evals for AI agents* · *Agent Skills specification* · *Writing effective tools for agents* (week 2, for the explainer).
**Feynman checks (Sunday, 3 sentences aloud):** wk 1 *Why does the LLM never write a number?* · wk 2 *Why do 66/38 and 454/375/422 both exist?* · wk 4 *Why does splitting sales across years help shares but barely funds?* · wk 5 *What does the 1 July rule protect, and what happens if you miss it?*

---

## 7. Lessons learned (carry forward)

| # | Lesson | What happened | Rule it produced |
|---|---|---|---|
| L1 | **LLM arithmetic looks right and isn't** (story #1) | 12,345,678 / 2,450 computed as 5,038.64; the test showed 5,039.05 | Hand-derived expected values; numbers only from code |
| L2 | **Verify rules on primary sources** (story #2) | Handoff's tilstandsrapport scale was replaced in 2020 | draft/verified rules; never from memory |
| L3 | **Two "conflicting" sources can both be right** (new, story candidate) | 66/38 vs 454/375/422 turned out to be Danish vs foreign depot | Before picking a winner, ask which context each source describes; key output by that context |
| L4 | **Law in flux needs its own status** | 2027 threshold 89,600 enacted vs 95,000 proposed | `legal_status: enacted / proposed`; planner shows both |
| L5 | **A control only counts once you've watched it fail** (story #3) | Pre-commit dot, gitleaks PATH, copied venv — and on 6 Dec the dotless pre-commit file **again** | Every guard gets a negative test; now a meta-test checks the pre-commit file itself |
| L6 | Tracebacks can leak data | Typer printed locals | `pretty_exceptions_show_locals=False` + test |
| L7 | Strict typing + one error base | mypy strict caught 14 mismatches | `DkError`; `friendly_errors` catches only those |
| L8 | Reuse parsers, not their clients | ibflex's client pointed at an old host | ibflex for parsing only; own tiny v3 client if ever needed |
| L9 | Workflow before agent; LLM only for residuals | Most ETFs resolve by ISIN on the ABIS sheet | Human queue first; LLM classifier is Should |
| L10 | Descope by default | Research sized the written scope at 20–30 h | Stretch tier gated on the golden test |

---

## 8. Decisions (ADRs in `docs/decisions/`)

| ADR | Decision | Status |
|---|---|---|
| 0001 | Deterministic spine; LLM never produces numbers | Proposed |
| 0002 | Rubrik = plain workflow; Agent SDK only for Boligtjek | Proposed (revised) |
| 0003 | Single LLM gateway | Proposed (revised) |
| 0005 | Versioned YAML rules with verification status (**extend with `legal_status`**) | Proposed |
| 0007 | Content-hash approvals, hash chain, TTY-only | Proposed |
| 0008 | DuckDB per project, immutable raw store, run stamping | Proposed |
| 0009 | Ports and adapters + import contracts | Proposed |
| 0010 | Thin skills over the CLI | Proposed |
| 0011 | No scraping; read-only broker access | Proposed |
| 0012 | Money as Decimal; rounding only at declared points | Proposed |
| 0013 | Projects coupled only by versioned JSON contract | Proposed |

**Eneko drafts (Claude critiques):** D2 model tiering (ADR-0014) · D4 eval tooling (ADR-0015) · D5 repo visibility (ADR-0016) · D6 Saxo = export + reconciliation (ADR-0017) · D13 rule verification incl. `legal_status` · D14 joint vs solo (week 4).

---

## 9. Open questions (ask one at a time)

| # | Question | What it changes |
|---|---|---|
| Q1 | Were your 2025 foreign purchases reported by 1 July 2026? | Whether 2025 losses are deductible (R3) |
| Q2 | Same securities at both IBKR and Saxo? Accumulating ETFs, non-ABIS funds, options, crypto? | Saxo pool contamination; size of `unsupported` |
| Q3 | Any **Danish** shares held at IBKR? | Rubrik 66 path |
| Q4 | IBKR account **base currency** (DKK or EUR)? | FX cross-check design |
| Q5 | Aktiesparekonto? At which broker? | ASK regime in planner |
| Q6 | Filed foreign IBKR income before? Last year's figures as golden reference? Rough time taken? | Golden-test source; baseline metric |
| Q7 | Solo or joint purchase? (Partner data stays out unless you decide otherwise) | Planner; spouse threshold transfer |
| Q8 | Model aliases + prices for `config.toml` (Haiku-tier classifier, from the pricing page on the day) | Gateway can't run without them |

---

## 10. Coordination with the original chat (decided 6 Dec: "do what you recommend")

| Area | Owner | Rule |
|---|---|---|
| `src/dk_agents/rubrik/`, `eval/rubrik/`, Rubrik skills, `rubrik/rules/*.yaml` | **Rubrik chat** | Free to change |
| `shared/domain/money.py`, `shared/rules/`, `shared/store/` | **Rubrik chat** | Public API changes noted in the commit message; Boligtjek reads them after `git pull` |
| `shared/llm/`, `shared/redact/`, `shared/docs/`, `shared/approval/`, `shared/report/`, `shared/domain/evidence.py`, `numbers_dk.py` | **Original chat** | Rubrik chat may request changes; doesn't refactor them |
| `boligtjek/` | **Original chat** | Never touched here (C3) |
| `contracts/funding_plan.v1.schema.json` | Written by the Rubrik chat (week 4) | Any change = version bump + both sides' contract tests |
| `docs/plan.md`, `docs/rules.md`, ADRs | Both | Edit only your project's rows; one commit per change |

- **Always** `git pull` before a session and push at the end; small commits.
- **Hours:** report Rubrik hours and deliverables to the Technical learning project's Sunday session (one Life Planning handoff, one `Learning-Current-State.md`). dk-agents is the only deep-technical focus until 17 Jan; WindEtAl M2 resumes after.
- **Definition of done:** `uv run ruff check .` · `uv run ruff format --check .` · `uv run mypy` · `uv run lint-imports` · `uv run pytest -q` all green.

---

## 11. Evaluation, metrics and CV line

| Metric | Target | Measured how |
|---|---|---|
| Golden-year match (2025, per country and rubrik) | 100 %, or each difference explained | `eval/rubrik/` |
| Residual instruments needing review | Report count and % | Approval queue |
| Classifier precision at ≥ 0.9 (if built) | Report with trial count, pass^3 | ~30 labelled ISINs |
| Manual corrections per run | Report | Approval log |
| Time to filing sheet | Baseline (as-is map) vs tool | Process map + timing |
| Saxo reconciliation differences | Report count | Diff report |
| LLM cost per run | €/run | Ledger |

**Property tests:** quantity never negative · cost conservation (`Σ cost_out + remaining = Σ cost_in`) · buy then full sell empties the pool · FX round-trip · result invariant to how events are split across files · lager identity.

**CV line (fill brackets only with logged numbers):** *Rubrik (personal project, since Dec 2026): reconciles IBKR and Saxo data into Danish tax figures (form 04.012 per country) with a deterministic, test-covered tax engine, versioned and source-quoted rules (incl. proposed-vs-enacted law), human approval and row-level lineage; the LLM is confined to residual classification and explanation. [Golden-year match X %; filing prep from A to B min.]*

---

## 12. First session in the new chat (60–90 min)

1. Confirm the pre-commit fix is pushed and everything is green (§2, §0.3).
2. Ask Q1, then Q3, one at a time.
3. Eneko writes the `money.py` failing tests (if not done). Claude critiques the list against ADR-0012 and the A1.4 checklist without supplying expected values.
4. Plan Sunday's 50-minute de-risk (§5, week 1) and the week-2 test list.
5. End with recall: why the LLM never writes a number · why 66/38 and 454/375/422 both exist · what the 1 July rule protects.

---

## 13. File map

| Need | File |
|---|---|
| Rubrik research (sources, confidence) | `docs/research/2026-12-06-rubrik-research.md` |
| Full architecture | `docs/architecture.md` (§2–5, §7–9, §16) |
| Binding rules + domain catalogue | `docs/rules.md` |
| Full plan (both projects) | `docs/plan.md` |
| Decisions | `docs/decisions/` |
| How the existing code works | `docs/how-it-works.md` |
| Lessons | `docs/learning-log.md`, `docs/engineering-playbook.md` |
| Agent instructions | `CLAUDE.md` / `AGENTS.md` |

*Decision aid, not tax advice.*
