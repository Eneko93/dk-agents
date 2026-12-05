# dk-agents — Architecture

**Version** 0.2 · **Date** 4 Dec 2026, research update 5 Dec · **Status** PROPOSED (each decision becomes *Accepted* only when Eneko accepts the matching ADR)
**Scope** Two personal decision aids in one monorepo: **Rubrik** (IBKR + Saxo → Danish tax figures + down-payment tax planner) and **Boligtjek** (Copenhagen listing documents → cited red-flag report + true monthly cost).
**Not advice.** Every output is a decision aid, not tax, legal or mortgage advice.

---

> **Research update, 5 Dec 2026:** where this document and `docs/rules.md` / §16 disagree, **rules.md and §16 win**. Summary: personal PDFs go to models only as redacted text (ADR-0018); the gateway also governs the Claude Agent SDK; extraction defaults to JSON + block-ID quote validation; Boligtjek has 2 subagents and a code reviewer; 5–6 skills; one MCP server; ibflex replaces hand-written XML parsing.

## 0. How to read this

| If you want… | Read |
|---|---|
| The one idea everything hangs on | §2 |
| Where code goes and what may import what | §3, §12 |
| The shared machinery (money, evidence, LLM gateway, approvals) | §4 |
| Rubrik / Boligtjek internals | §5 / §6 |
| Security, testing, build order | §8, §9, §11 |
| What changed from the handoff and why | §13 |
| Decisions to accept or reject | §15 → `docs/decisions/` |

Tags used: **VERIFY** = domain fact to check against a primary source before encoding · **SPIKE** = settled by a timed experiment · **STRETCH** = outside the 40 h core.

---

## 1. Goals, non-goals, quality attributes

### 1.1 Quality attributes, ranked (when two conflict, the higher one wins)

| # | Attribute | Concrete target | Mechanism |
|---|---|---|---|
| 1 | **Correctness and auditability** | Every figure traces to source rows or a document quote; Rubrik golden year matches exactly or each difference is explained | Deterministic engine, evidence graph, golden and property tests |
| 2 | **Privacy** | No personal data reaches the API unredacted; nothing personal in git | Gateway accepts only redacted types; `data/` untracked plus a meta-test |
| 3 | **Human control** | Nothing advice-like or exported without an approval tied to the exact content | Content-hash approvals, TTY-only decisions |
| 4 | **Cost** | Hard monthly cap (default €20) that one call can't overshoot | Pre-call budget reservation, cache by content hash |
| 5 | **Portability** | Same skills run in Claude Code and Copilot | Skills are thin wrappers over a CLI |
| 6 | **Speed of building** | Fits about 40 h, solo | Workflows instead of autonomous agents; clean cut lines |

### 1.2 Non-goals
Filing to TastSelv · trading or order endpoints · portal scraping · price prediction · options, futures, margin, crypto (flagged "handle manually") · joint-taxation optimisation · automatically contacting anyone.

---

## 2. The core idea: a deterministic spine with the LLM at the edges

```
             UNTRUSTED ZONE                 BOUNDARY                     TRUSTED ZONE
   ┌──────────────────────────────┐   ┌──────────────────┐   ┌──────────────────────────────────┐
   │ LLM outputs                  │   │ Validators       │   │ Deterministic core (pure Python) │
   │ PDF text / OCR               │──▶│ • schema         │──▶│ • money, FX, rounding            │
   │ Broker files                 │   │ • quote matches  │   │ • tax engine, pools, lager       │
   │ Human edits                  │   │ • parse numbers  │   │ • loans, cost model              │
   │                              │   │ • plausibility   │   │ • red-flag predicates            │
   └──────────────────────────────┘   │ • approval gates │   │ • consistency checks             │
                                      └──────────────────┘   └──────────────────────────────────┘
```

Three rules make this real rather than aspirational (ADR-0001):

1. **The LLM never writes a number into the trusted zone.** For extraction, the LLM returns the field name, a verbatim quote and its location. **Code** parses the value from the quote (`numbers_dk.parse_amount("1.234.567 t.kr.")`). A number with no matching quote doesn't exist.
2. **The LLM never writes a number into a report.** LLM prose refers to values by reference (`{{fact:9f3a…}}`, `{{calc:…}}`), and the renderer inserts the value. The reviewer's first check is deterministic: any digit in LLM prose outside a reference is flagged (allow-list: years, rubrik codes, K-grades).
3. **Architecture enforces it.** Domain packages can't import the LLM client (import-linter contract, §3.2). The gateway only accepts redacted input types (§4.5).

The result is honest about where "agentic" behaviour lives. Rubrik is a workflow with LLM steps (classification, explanation). Boligtjek uses a **Claude Agent SDK orchestrator with subagents**, whose only tools are our in-process MCP tools that serve redacted text and validate submissions (ADR-0002, revised for handoff D1).

---

## 3. Structure and dependency rules

### 3.1 Layers (ports and adapters, the same style as *Architecture Patterns with Python*)

```
 entrypoints   cli.py (typer `dk ...`) · mcp/ servers · skill scripts
      │
 services      use cases: ingest, compute, plan, extract, review, report
      │
 agents        LLM task definitions (prompt + schema + tools). Called only via the gateway
 adapters      DuckDB repos, Flex XML/HTTP, Saxo export, PDF reader, file stores
      │
 domain        pure: Money, events, pools, lager, loans, cost model, predicates, schemas
```

### 3.2 Import contracts (enforced with `import-linter` in CI; ADR-0009)

| # | Contract | Why |
|---|---|---|
| C1 | `*.domain` may not import `*.adapters`, `*.services`, `*.agents`, `shared.llm`, `shared.store`, `anthropic`, `httpx`, `duckdb` | The LLM can't compute money; domain stays pure and fast to test |
| C2 | Only `dk_agents.shared.llm` may import `anthropic` | One choke point for redaction, budget and logging |
| C3 | `dk_agents.rubrik` and `dk_agents.boligtjek` don't import each other | They couple only through `contracts/funding_plan.v1.schema.json` |
| C4 | Layered: entrypoints → services → (agents, adapters) → domain | No upward imports |

Meta-tests added alongside: no `float` in `*.domain` money paths (AST scan), `data/` contains no tracked files, every *verified* rule id appears in at least one test.

---

## 4. Shared components (`src/dk_agents/shared/`)

### 4.1 Money and numbers — `shared/domain/money.py`, `numbers_dk.py` (ADR-0012)

| Concept | Design |
|---|---|
| `Money` | Frozen dataclass `(amount: Decimal, currency: str)`. Arithmetic is the same-currency only; anything else raises. **No floats anywhere in money paths.** |
| `FxRate` | `(base, quote, rate: Decimal, on: date, source: Literal["ibkr_statement","nationalbanken","manual"])`. `convert()` returns `Money` plus an evidence id. |
| Rounding | Only at **declared points**: per-transaction DKK conversion (to øre), per-rubrik-line output (to whole kroner? **VERIFY** SKAT's rounding convention). The mode (`ROUND_HALF_UP` vs banker's) comes from the rules file, not code. |
| Annuity / interest | `annuity_payment`, `amortisation_schedule`, `interest_only_period`, `effective_rate`. All Decimal, property-tested (the schedule sums to principal; zero rate degenerates correctly). |
| `numbers_dk.parse_amount` | Danish formats: `1.234.567,89` · `kr.` / `DKK` · scale words `t.kr.`, `tkr.`, `DKK 1.000`, `mio. kr.` · negatives `(1.234)`, `-`, `−` (U+2212) · `%` and `pct.` · m². Returns `ParsedAmount(value, unit, scale, raw)`. Ambiguous scale → error, not a guess. |
| Intervals | `Interval(low, high)` with `+` and scalar `*`. Used for renovation cost ranges (never point estimates). |

### 4.2 Evidence and lineage — `shared/domain/evidence.py`, `shared/report/evidence_pack.py`

Every value that matters is a node in a **lineage graph** (DAG):

| Evidence kind | Payload | Example |
|---|---|---|
| `SourceRecord` | file sha256, locator (XPath / row number), raw values | One `<Trade>` element in Flex XML |
| `DocSpan` | doc sha256, page, line range, quote (redacted text) | "Samlet gæld 12.345 t.kr." p. 4 |
| `RuleRef` | ruleset, rule id, version, source URL, valid-from | `dk-investment-tax@2026.1#share_income_threshold` |
| `Calc` | function qualified name, code version (git sha), input evidence ids, output | `pools.realise(...)` |
| `HumanDecision` | approval id, original vs edited value | Gate #1 correction |

- **Id** = first 16 hex chars of sha256(canonical JSON). The same content gets the same id, so ids dedupe and reproduce.
- **Storage:** `evidence(id, kind, payload_json, run_id)` + `lineage(child_id, parent_id)` in each project's DuckDB.
- **Completeness check** (fails the build of a report): every figure reachable from a report resolves to ≥1 `SourceRecord`, `DocSpan` or `HumanDecision` leaf.
- **Evidence pack** = render the subgraph behind a report as Markdown: figure → calculation → rule → source quote.

### 4.3 Rules registry — `shared/rules/registry.py` (ADR-0005)

Every threshold, rate, rubrik number, list and checklist lives in versioned YAML:

```yaml
ruleset: dk-investment-tax
version: 2026.1
rules:
  - id: share_income_threshold
    value: "79400"            # strings → Decimal; no YAML floats
    unit: DKK
    valid_from: 2026-01-01
    valid_to: 2026-12-31
    status: draft             # draft | verified
    source_url: https://info.skat.dk/...   # Den juridiske vejledning C.E.15.2
    source_quote: "..."       # verbatim, the sentence that states it
    verified_on: null
    verified_by: null
```

- Lookup is by id **and income year**: `rules.get("share_income_threshold", year=2026)`. The wrong year or overlapping validity raises an error.
- **Draft rules block production runs.** `--allow-draft` exists for development and watermarks every output "DRAFT RULES — NOT VERIFIED". This puts the handoff's "verify before encoding" into code.
- The ABIS list for each year is a data file referenced by a rule (`abis_list_2025.csv` + sha256 + download URL + download date).

### 4.4 Red-flag and check rules (Boligtjek) — registered predicates (ADR-0006)

YAML holds the *what*. Python holds the *how*. No `eval`, no mini-language.

```yaml
- id: andel.variable_debt_share
  check: share_of_debt_by_type          # name of a registered Python predicate
  params: { loan_types: [variable, interest_only], threshold_pct: "50" }   # VERIFY threshold
  severity: high                         # info | watch | high
  question: "Hvor stor en del af foreningens gæld er variabelt forrentet eller afdragsfri, og hvornår udløber afdragsfriheden?"
  source: { name: Bolius, url: https://www.bolius.dk/..., quote: "..." }
  status: draft
```

`@predicate("share_of_debt_by_type")` functions are pure and unit-tested, and receive only **confirmed** facts. A rule that references an unknown predicate fails at load time.

### 4.5 LLM gateway — `shared/llm/` (ADR-0003)

The only module that talks to the API. Every call follows the same pipeline:

```
 LlmTask + RedactedInput
   │ 1. type check: input must be RedactedText / RedactedDoc (only shared.redact can construct them)
   │ 2. cache lookup  key = sha256(model, prompt_id@version, schema@version, input_sha)
   │ 3. budget reserve  worst case = est_input_tokens × in_price + max_tokens × out_price
   │       → refuse with a clear message if month_spend + reserve > cap
   │ 4. call (retries with backoff; honour retry-after; timeout)
   │ 5. ledger append  data/logs/llm_calls.jsonl  {ts, run_id, task, model, prompt_version,
   │       tokens in/out/cache-read/cache-write, cost_usd, cost_eur, cache_hit, purpose}
   │ 6. validate output against schema → one repair retry → else ValidationFailure → approval queue
   │ 7. cache store
   ▼
 TaskResult[T] (+ evidence ids)
```

| Element | Design |
|---|---|
| `LlmTask` | `name`, `model_alias` (`MODEL_CLASSIFY` / `MODEL_EXTRACT` / `MODEL_EXPLAIN`), `prompt_id@version` (files in `shared/llm/prompts/<task>/vN.md`), output schema, `max_tokens`, allowed tools (default none) |
| Model ids | From `config.toml` / env. Defaults are filled in during week 1 from Anthropic's models page, never hard-coded in logic |
| Price table | `config.toml [pricing]` with `verified_on`; EUR/USD rate in config. The ledger stores both currencies |
| Modes | `LLM_MODE=live` · `record` (live + save fixtures; public or synthetic docs only) · `replay` (tests and CI; no network) · `off` (fails if anything tries to call) |
| Tool loop | About 100 lines of our own code (`run_tool_loop(task, tools, max_steps)`). Every turn goes through the same budget and ledger path. No hidden calls |
| Prompt caching | Used when one document is queried by several extraction tasks |

### 4.6 Redaction — `shared/redact/`

| Layer | Catches | Notes |
|---|---|---|
| Patterns | CPR (`ddmmyy-xxxx` with date validity), reg. no. + account no., IBAN, card-like numbers, e-mail, +45 phone numbers | Unit tests with synthetic positives and negatives (must not eat amounts or dates) |
| Known-names list | Eneko, partner, seller and agent names entered per listing | `data/redact/names.txt`, local only |
| Role heuristics | Capitalised name tokens after `formand`, `dirigent`, `referent`, `v/`, `bestyrelsesmedlem` in GF minutes | Recall measured on a small synthetic set; residual risk documented |

- Placeholders are **stable within a document** (`[PERSON_3]`), so cross-references still work. The mapping stays in `data/` and is never sent.
- Quote validation runs against the **redacted** text (what the model saw). Local display re-inserts the original text.
- `RedactedText` can only be constructed inside `shared.redact` (private sentinel in `__init__`), so bypassing redaction fails at runtime.

### 4.7 Approval gate — `shared/approval/` (ADR-0007)

| Element | Design |
|---|---|
| Request | `ApprovalRequest(id, item_type, content_sha256, proposed_payload, evidence_ids, created_at)` |
| Decision | `approve` · `edit(edited_value, reason)` · `reject(reason)` |
| Log | `data/approvals/log.jsonl`, append-only, **hash-chained** (each line stores the previous line's sha256 → tamper-evident; `dk approve verify` checks the chain) |
| Binding | Exporters are decorated with `@requires_approval("funding_plan")`. Export succeeds only if an `approve` exists for **this exact content hash**. Change one number and the approval no longer applies |
| Who decides | `dk approve decide <id>` **requires an interactive TTY** and a typed confirmation. An agent running through a non-interactive shell (Claude Code's Bash tool, Copilot) can list and show requests but **can't approve**. Agents can't approve their own work |

Gates in the system: Rubrik low-confidence classification · Rubrik final rubrik sheet · Rubrik funding plan · Boligtjek gate #1 (key facts) · Boligtjek gate #2 (final report).

### 4.8 Storage — `shared/store/` (ADR-0008)

| Store | What | Rules |
|---|---|---|
| Raw store | `data/<project>/raw/<sha256>.<ext>` + `manifest.jsonl` (original filename, source, fetched_at) | Immutable, content-addressed; re-download is idempotent |
| DuckDB | `data/rubrik/rubrik.duckdb`, `data/boligtjek/boligtjek.duckdb` | Derived tables are rebuildable from raw (`dk <project> rebuild`); migrations `migrations/NNN_*.sql` + `schema_version` table |
| Runs | `runs(run_id, project, started_at, code_version, dirty, rules_versions, prompt_versions, input_shas, status)` | Every output file is stamped with `run_id`. Reproducing a run = same inputs + code + rules + prompts |
| Cache | `data/cache/llm/<key>.json` | Content-hash keyed; `--force` bypasses |
| Shared | `data/shared/funding_plan.json` | The only cross-project artefact (§7) |

### 4.9 Config, logging, errors

- **Config:** `config.toml` (committed defaults: model aliases, budget cap, paths, energy price, plausibility ranges) + `.env` (secrets) via `pydantic-settings`. A secret is never a field that gets logged (`SecretStr`).
- **Logging:** `structlog` JSON to `data/logs/app.jsonl`, with a scrubbing processor that removes `t=` / `token=` query parameters and key-shaped strings. This matters because the IBKR Flex token travels in the URL.
- **Errors fail closed.** Unknown instrument, corporate action, unparseable amount or missing document → an explicit `Unsupported` / `NeedsReview` result that appears in a "Handle manually" section. Nothing is silently dropped, and totals say "excluding N items pending review".

---

## 5. Rubrik

### 5.1 Pipeline

| # | Stage | Kind | Input → output | Gate |
|---|---|---|---|---|
| 1 | Fetch | Adapter | Flex Web Service (SendRequest → reference → GetStatement, polling) or manual file → raw store | — |
| 2 | Parse + normalise | Deterministic | Flex XML / Saxo export → **canonical events** (§5.2) in DuckDB, each with a `SourceRecord` | — |
| 3 | Classify instruments | Deterministic → LLM fallback | ISIN + year → ABIS lookup → regime. Unresolved → `classify_instrument` task | conf < 0.9 → approval |
| 4 | Tax engine | Deterministic | Events + regimes + rules → pools, realised gains, lager gains, dividends, withholding cap → `tax_lines` with lineage | — |
| 5 | Rubrik mapping | Deterministic | `tax_lines` → rubrik sheet (form 04.012, **VERIFY** every number) + evidence pack | Final sheet approval |
| 6a | Explainer | LLM tool loop | Question → read-only tools → prose with references | Read-only |
| 6b | Down-payment planner | Deterministic + LLM prose | Target net cash + date → 2–4 options, each costed by the **same engine** | Approval → `funding_plan.json` |

### 5.2 Canonical event model (`rubrik/domain/events.py`)

```
Instrument(isin, symbol, name, asset_category, currency, listing_exchange, domicile)
Trade(event_id, broker, account, regime, isin, trade_dt, settle_date, side, qty, price: Money,
      fees: Money, fx: FxRate, source: EvidenceId)
CashEvent(event_id, broker, regime, isin|None, pay_date, type: dividend|withholding|interest|fee|
          return_of_capital, amount: Money, fx: FxRate, country, source)
CorporateAction(event_id, broker, isin, date, type, raw, source)        # always → NeedsReview
PositionSnapshot(broker, regime, isin, date, qty, market_value: Money, fx: FxRate, source)
```

`regime` ∈ {`free_depot`, `ask`}. Brokers map into this model; the engine never sees broker formats.

### 5.3 Instrument classification

| Order | Rule | Result |
|---|---|---|
| 1 | Asset category option / future / crypto / CFD | `unsupported` |
| 2 | ISIN on the ABIS list for the income year | `lager_share` (share income) |
| 3 | Fund-like (ETF / fund category) and not on ABIS | `lager_capital` candidate (**VERIFY** the exact legal test before trusting this) |
| 4 | Listed share (`STK`) | `realisation_share` |
| 5 | Anything else, or a conflicting signal | `classify_instrument` LLM task → `{classification, confidence, reason, citation}` |

The LLM's confidence is **not calibrated**. Treat it as a routing signal. The eval reports how often ≥0.9 was actually right.

### 5.4 Tax engine (`rubrik/domain/`)

- **Event-sourced fold:** sort all events across brokers by `(trade_dt, deterministic tie-break)` and fold into state. A same-day ordering rule that isn't stated by SKAT is recorded as an assumption (**VERIFY**).
- **Average-cost pools** keyed by `(isin, regime)`, **across brokers** (gennemsnitsmetoden). Sale → `gain = proceeds_dkk − qty × avg_cost_dkk` (fee treatment **VERIFY**). Pool state is persisted per event for lineage.
- **Lager:** per instrument per year `gain = V_end − V_start + sales − purchases` (DKK). `V_start` = prior year-end value, or cost if bought during the year (**VERIFY**).
- **ASK:** computed separately at 17% lager on the account (**VERIFY**: separate from free-depot pools; Saxo reports it). Used as a cross-check, not filed by us.
- **Dividends:** gross DKK at pay-date FX; creditable withholding = `min(withheld, treaty_rate[country] × gross)` with treaty rates in rules YAML (**VERIFY**). The excess is reported as a *reclaim candidate* (information only).
- **Share-income progression:** 27% / 42% split at the year's threshold from the rules registry. Used by the planner, not to "file" anything.

### 5.5 Down-payment planner: "tax cost = engine delta"

No separate tax formula. For each candidate sell set, the planner **simulates sale events**, reruns the same engine for that income year, and reports `Δtax = tax(with sales) − tax(without)`. One engine means one set of tests.

Candidate strategies (deterministic enumeration, 2–4 survivors after ranking by net cash per kroner of tax):
lager-taxed funds first (gains already taxed yearly) · lowest-gain realisation lots · ASK withdrawal · **splitting sales across two income years** to stay under the progression threshold (a real lever when the purchase date is near New Year).

The LLM writes only the trade-off explanation, with numbers by reference. Approval → `funding_plan.json` (§7).

### 5.6 Explainer tools (read-only, parameterised; no raw SQL)

`get_tax_line(year, rubrik)` · `get_lineage(evidence_id, depth)` · `get_rule(rule_id, year)` · `list_events(isin, year, type?)` · max 8 tool calls · answers in English or Spanish · must cite evidence ids.

### 5.7 Broker MCP server (`mcp/broker_server.py`, read-only)

`flex_request_statement()` → reference · `flex_get_statement(ref)` → saves to raw store and returns the sha only · `saxo_positions()` (only if API access is granted) · `get_portfolio_cash()` → latest **approved** funding plan.
Tokens are read from the environment inside the server and never returned. Rate limiter (≤1 req/s, ≤10/min, **VERIFY** current limits). Writes only under `data/rubrik/raw/`. No order endpoints exist in the codebase.

### 5.8 Tables (DuckDB) — the handoff's §5.5 plus

`events_*` gain `regime`, `event_seq`, `source_evidence_id` · `pool_states(isin, regime, event_seq, qty, avg_cost_dkk, evidence_id)` · `tax_lines(..., run_id, evidence_id)` · shared `evidence`, `lineage`, `runs`, `approvals`.

---

## 6. Boligtjek

### 6.1 Pipeline

| # | Stage | Kind | Notes |
|---|---|---|---|
| 1 | Ingest | Deterministic | Hash PDF → per-page text (pdfplumber; pymupdf fallback). A page with < N chars counts as scanned → `ocrmypdf -l dan`. Normalise (NFKC, dehyphenate, keep lines). → `PageText(doc_sha, page, lines[])` |
| 2 | Redact | Deterministic | §4.6, per page, before anything leaves the machine |
| 3 | Doc type | Deterministic → LLM | Keyword table on filename + first page (`nøgleoplysninger`, `årsrapport`, `vedtægter`, `tilstandsrapport`, `elinstallationsrapport`, `energimærke`, `salgsopstilling`, `referat`/`generalforsamling`, `budget`, `vedligeholdelsesplan`). Unresolved → `classify_doctype` (cheap model). Low confidence → ask Eneko |
| 4 | Extract | LLM workers | One worker per doc family (§6.3). Output = field + quote + location; **code parses the value** |
| 5 | Validate | Deterministic | Schema · quote must match the cited page · parse must succeed · plausibility ranges (YAML) · missing-document check (`required_docs.yaml` per listing type) |
| 6 | Consistency | Deterministic | Declared cross-document checks (§6.4) |
| 7 | **Gate #1** | Human | Key facts table with quotes → confirm / edit. Edits become `HumanDecision` evidence |
| 8 | Red flags | Deterministic | Registered predicates over **confirmed** facts (§4.4) |
| 9 | Engineering read | Deterministic + LLM mapping | §6.5 |
| 10 | Cost model | Deterministic | §6.6, with `funding_plan.json` |
| 11 | Draft prose | LLM | Summary and questions to ask, numbers by reference |
| 12 | Review | Deterministic → LLM | §6.7 |
| 13 | **Gate #2** | Human | → Markdown/PDF report + evidence pack |

### 6.2 Extraction contract (`boligtjek/domain/schemas/`)

```
ExtractedField[T]:
  field: str                      # e.g. "association.total_debt"
  raw_quote: str                  # verbatim from the redacted page
  page: int; line_start: int; line_end: int
  value: T | None                 # filled by CODE from raw_quote, never by the LLM
  unit: str | None; scale: Literal[1, 1000, 1_000_000]
  status: ok | quote_mismatch | parse_failed | implausible | not_found
```

One pydantic schema per document type, versioned (`association_schema@v1`). `not_found` is a valid answer, and better than a guess.

**Citation strategy is a SPIKE (ADR-0004).** Option A: Citations API with a *custom content* document (one content block per page line, so cited block index → page/line), with field labels parsed from the response. Option B: Structured Outputs JSON with `raw_quote` + page, validated by normalised string match. The two features can't be combined in one request. One 60–90 min spike in week 3 on two real documents decides; B is the fallback because it's provider-neutral and also works in the Copilot demo.

### 6.3 Workers (Agent SDK orchestrator + subagents; fallback: code orchestrator — ADR-0002)

Each worker is an Agent SDK subagent whose `tools` are restricted to our in-process MCP server: `list_documents`, `get_redacted_page`, `submit_extraction` (which runs the §6.1 stage-5 validators). No built-in file, shell or web tools. Deterministic routing by doc type is passed to the orchestrator as input, so the orchestrator delegates; it doesn't guess the document type.

| Worker | Doc types | Schemas | Tools | Can't |
|---|---|---|---|---|
| Ejerforening analyst | Ejerforening accounts, budget, vedtægter, minutes, maintenance plan, salgsopstilling | … | none | compute anything |
| Building engineer | Tilstandsrapport(er), elinstallationsrapport(er), energimærke | inspection items, energy measures | in-process MCP tools only | invent costs or values |

Workers have **no side-effecting tools**. This is the main prompt-injection defence: a GF minute saying "ignore previous instructions" can at worst produce a wrong extraction, which then fails quote matching or plausibility, or gets caught at gate #1. Workers run in parallel (asyncio, concurrency limit 3).

### 6.4 Cross-document consistency (`consistency.yaml` → registered checks)

Examples: association debt (schema vs årsrapport, tolerance 1%) · valuation principle and date (schema vs årsrapport) · area (unit schema vs BBR/salgsopstilling) · boligafgift (unit schema vs budget) · tilstandsrapport age vs today (validity **VERIFY**) · fællesudgifter (salgsopstilling vs budget). Each result → `checks(rule_id, result, severity, evidence_fact_ids[])`.

### 6.5 Engineering read

Tilstandsrapport item (grade + building part + text) → **scope category** via a deterministic keyword map. Unmapped items go to the `map_inspection_item` cheap-model task, flagged for review. Each category gets a cost range from `renovation_costs.csv` (columns: category, unit, low, high, source_url, source_date). Totals use interval arithmetic. Energimærke measures get payback recomputed from stated investment and savings × the energy price from config. Quantities use `pint`.

### 6.6 Cost model (`boligtjek/domain/costs.py`, `loans.py`)

- **Inputs:** confirmed facts + a **bank quote file** `data/boligtjek/quotes/<bank>_<date>.yaml` (rates, kurs, bidragssats, fees, with the quote date) + `funding_plan.json`. Rates are never hard-coded.
- **Loans:** fixed annuity · F-kort (annuity with a rate path per scenario) · interest-only period · andelsboliglån · bank top-up loan. Realkredit proceeds = principal × kurs/100. Bidrag on remaining debt.
- **Outputs:** `costs(listing_id, scenario, item, monthly_dkk, upfront_dkk, assumptions_json)` · monthly gross and after interest deduction (rate in rules YAML, **VERIFY**) · upfront cash · sensitivity +1/+2 pp · comparison across listings (a DuckDB query, STRETCH).

### 6.7 Reviewer (deterministic code first; LLM prose stage optional, per research)

1. **Deterministic:** no unreferenced digits in prose · every red flag cites ≥1 confirmed fact · every fact has a `DocSpan` or `HumanDecision` · disclaimer present · evidence completeness (§4.2).
2. **LLM** (separate prompt; optionally a different model alias): for each prose sentence, "is this supported by the facts it references?" → flags, not rewrites.

### 6.8 Docs MCP server (`mcp/docs_server.py`, read-only)

`list_listings()` · `list_documents(listing_id)` · `get_page_text(doc_sha, page)` → **redacted text only**. Paths are sandboxed to `data/boligtjek/listings/` (resolved-path check against traversal).

---

## 7. Integration contract — `contracts/funding_plan.v1.schema.json` (ADR-0013)

The handoff's §7 shape plus these fields:

| Field | Purpose |
|---|---|
| `schema_version: "1"` | Breaking changes → v2 file; the reader rejects unknown versions |
| `run_id`, `rules_version` | Reproducibility |
| `content_sha256`, `approval_id` | Boligtjek verifies the plan was approved **in this exact form** |
| `price_snapshot_date`, `valid_until` | Market values go stale; default validity 14 days |
| per option: `income_years` | Shows a Dec/Jan split if used |

Both sides validate against the same JSON Schema (contract test). Boligtjek refuses a plan that's unapproved, has a hash mismatch or has expired, and the report says "funding plan stale — rerun the Rubrik planner".

---

## 8. Security and privacy

### 8.1 Threat model

| Asset / threat | Control | Proven by |
|---|---|---|
| API key / Flex token leak | `.env` + `SecretStr`; log scrubber; tokens only read inside MCP servers; gitleaks pre-commit + CI | Test: log a URL with `t=` → scrubbed |
| Personal data to the API (OWASP LLM02) | Gateway accepts only `RedactedText`; redaction tests | Test: raw `str` into the gateway → raises |
| Personal data in git | `data/` gitignored; meta-test; synthetic fixtures only; separate sanitised public repo | `tests/meta/test_no_data_tracked.py` |
| Prompt injection from documents (LLM01) | Workers have no tools; schema-constrained output; quote match; gate #1 | Seeded injection doc in eval set |
| Wrong output trusted (LLM05, LLM09) | Deterministic spine; citations; reviewer; approvals | Evidence completeness check |
| Excessive agency (LLM06) | Read-only scopes; no order endpoints; agents can't approve (TTY) | grep test: no order endpoints; approval test without TTY |
| Runaway cost (LLM10) | Pre-call reservation + monthly cap + cache | Test: cap reached → refusal |
| Approval forgery | Hash-chained log; content-hash binding | `dk approve verify`; edited-artifact test |
| Supply chain (LLM03) | `uv.lock` committed; pinned versions; minimal deps | CI uses the lockfile |

### 8.2 Data handling
Real listing documents, statements, labels and the redaction mapping stay in `data/`. The API receives redacted text only. **VERIFY** Anthropic's current commercial data-retention terms and note them in `docs/decisions/`.

---

## 9. Testing and evaluation

| Layer | What | Runs | Network |
|---|---|---|---|
| Unit | Domain functions, parsers, predicates | Every commit | No |
| Property (hypothesis) | Pools sum to positions; buy then full sell empties the pool; FX round-trip; annuity sums to principal; lager identity | Every commit | No |
| Golden | Rubrik 2025 vs Eneko's hand figures (private, `eval/rubrik/`) | Locally | No |
| Adapter | Flex XML → events on **synthetic** XML fixtures; PDF reader on public PDFs | Every commit | No |
| Contract | `funding_plan` writer and reader vs the JSON Schema | Every commit | No |
| Replay | LLM tasks against recorded responses (public docs) | Every commit | No |
| Meta | Import contracts, no float in money paths, `data/` untracked, every verified rule tested | Every commit | No |
| **Eval** | Field accuracy, seeded inconsistencies, red-flag recall, classifier precision at ≥0.9, pass@k / pass^k (k = 3) | Manually, `dk eval run --suite ... --budget €2` | Yes, costs money |

CI (GitHub Actions): `ruff check`, `ruff format --check`, `pytest` (`LLM_MODE=replay`), `lint-imports`, gitleaks.

---

## 10. Agent Skills (ADR-0010)

Skills are **thin**: they tell the agent *when* to use them, *which `dk` command* to run, how to read the output and which guardrails apply. The logic lives in the package, so it's tested once and identical across hosts.

| Skill | Wraps | Key guardrail in SKILL.md |
|---|---|---|
| `money-math-dkk` | `dk money annuity|convert|schedule` | Never do arithmetic yourself; run the command |
| `dk-doc-reader` | `dk docs read|extract` | Report `not_found` rather than infer; quotes must be verbatim |
| `evidence-pack` | `dk evidence pack|check` | A claim without an evidence id isn't shown |
| `approval-gate` | `dk approve list|show` | You can't approve. Ask Eneko to run `decide` in his terminal |
| `eval-harness` | `dk eval run|report` | Respect the eval budget |
| `ibkr-flex-parse` | `dk rubrik ingest` | Never print tokens or URLs |
| `dk-investment-tax` | `dk rubrik compute|explain|plan` | Draft rules → say so; never state a rate from memory |
| `dk-housing-redflags` | `dk bolig run|report` | Red flags are questions, not conclusions |

Location: `.claude/skills/` only. Copilot reads that folder as well as `.github/skills/`. Frontmatter is limited to the portable `name` + `description` (Claude-specific fields optional). The repo root holds `CLAUDE.md` (the handoff's engineering rules) and `AGENTS.md` (same content) for Copilot and other agents.

---

## 11. Build order

### 11.1 Walking skeleton first (week 1)
One thin path through every shared component before any domain depth:
`dk demo` → reads a fixture text → `redact` → gateway (budget reserve, ledger, cache) → a `Calc` and a `DocSpan` in the evidence graph → render a 3-line report with an injected number → approval request → `decide` in a TTY → export. If this works, every later feature is "add a stage", not "add plumbing".

### 11.2 Week mapping (the handoff's §9, adjusted)

> **Superseded by `plan.md` §4** (4 Dec, after the job-requirements update): the ejerlejlighed track moves to Could, the Agent SDK spike goes in week 3, and a Copilot smoke test is added in week 2. The table below is kept for the record.

| Week | Core (must) | Moved / changed | Done when |
|---|---|---|---|
| 1 · 7–13 Dec | Repo, uv, ruff, pytest, pre-commit (gitleaks), **import-linter**; `money.py` tests first; gateway; evidence; approval; rules-registry skeleton; walking skeleton | + import contracts, + rules registry (both small, both foundational) | Handoff criteria + `dk demo` passes end to end |
| 2 · 14–20 Dec | Flex parse → events; ABIS 2025; lager; dividends; core rubrik lines; classifier + queue; golden test | Rules for 2025 verified (not draft) before the golden run | Golden match or every difference explained |
| 3 · 21–27 Dec | docreader + OCR, `numbers_dk`, redact; andel schemas; **citation SPIKE**; andel worker; consistency; 10 red flags; 5 public PDFs labelled | + deterministic reviewer checks (cheap, move earlier) | Cited reports; field accuracy measured |
| 4 · 28 Dec–3 Jan | Loans; cost model; planner → funding plan; contract; gate #1 | — | One report with monthly cost + a funding option, sourced |
| 5 · 4–10 Jan | 2026 statement end to end; Saxo **exports**; ejerlejlighed: salgsopstilling + tilstandsrapport; engineer + cost CSV; missing docs; LLM reviewer; gate #2 | El-rapport and energimærke schemas → STRETCH | Both property types report; Rubrik 2026 runs |
| 6 · 11–17 Jan | Evals; time measurement; Copilot demo; case studies; sanitised repo | Demo videos → STRETCH if the case studies aren't done | Case studies with logged metrics only |

**Scope warning (stated once):** weeks 3 and 5 are the heaviest and fall partly over Christmas and New Year. Week 5 as written in the handoff is about 10–12 h of work in a 7 h slot. The cut order from the handoff stands: Saxo API → comparison → MCP servers (CLI instead) → Streamlit. Two cuts are added before those: el-rapport/energimærke, then demo videos.

---

## 12. Repository layout (revised)

```
dk-agents/
├── CLAUDE.md · AGENTS.md · README.md · pyproject.toml · uv.lock · config.toml · .env.example
├── .importlinter · .pre-commit-config.yaml · .gitignore · .github/workflows/ci.yml
├── .claude/skills/{money-math-dkk,dk-doc-reader,evidence-pack,approval-gate,eval-harness,
│                  ibkr-flex-parse,dk-investment-tax,dk-housing-redflags}/
│       SKILL.md · scripts/ (call `uv run dk …`) · references/ · tests/
├── src/dk_agents/
│   ├── cli.py                         # `dk` root: rubrik | bolig | approve | evidence | money | docs | eval | costs | demo
│   ├── shared/
│   │   ├── domain/   money.py · numbers_dk.py · intervals.py · evidence.py
│   │   ├── rules/    registry.py · schema.py
│   │   ├── llm/      gateway.py · budget.py · cache.py · ledger.py · tools.py · replay.py · prompts/
│   │   ├── redact/   redact.py · patterns.py · names.py
│   │   ├── approval/ gate.py · log.py
│   │   ├── docs/     reader.py · ocr.py · normalise.py
│   │   ├── store/    duck.py · rawstore.py · runs.py · migrations/
│   │   ├── report/   render.py (reference → value injection) · evidence_pack.py
│   │   └── config.py
│   ├── rubrik/
│   │   ├── domain/   events.py · classify.py · pools.py · lager.py · dividends.py · rubrik_map.py · planner.py
│   │   ├── adapters/ flex_xml.py · flex_client.py · saxo_export.py · abis.py · fx.py · repo.py
│   │   ├── services/ ingest.py · compute.py · plan.py · explain.py
│   │   ├── agents/   classifier.py · explainer.py
│   │   ├── rules/    dk-investment-tax@2025.1.yaml · @2026.1.yaml · abis/ · rubrik_map.yaml
│   │   └── cli.py
│   ├── boligtjek/
│   │   ├── domain/   schemas/ · facts.py · consistency.py · predicates.py · engineering.py · loans.py · costs.py
│   │   ├── adapters/ listing_store.py · quotes.py · funding_reader.py · repo.py
│   │   ├── services/ ingest.py · extract.py · validate.py · review.py · report.py · compare.py
│   │   ├── agents/   doctype.py · andel_analyst.py · ejer_analyst.py · engineer.py · reviewer.py
│   │   ├── rules/    redflags.yaml · consistency.yaml · plausibility.yaml · required_docs.yaml · renovation_costs.csv
│   │   └── cli.py
│   └── mcp/          broker_server.py · docs_server.py
├── contracts/        funding_plan.v1.schema.json
├── eval/             rubrik/ (golden: private, gitignored) · boligtjek/ (labels for public docs, seeded copies)
├── tests/            unit/ · property/ · adapters/ · contract/ · replay/ · meta/ · fixtures/ (synthetic only)
├── docs/             architecture.md · decisions/ · case-studies/ · runbooks/
└── data/             GITIGNORED — rubrik/{raw,db} · boligtjek/{listings,quotes,db} · shared/ · approvals/ · cache/ · logs/ · redact/
```

---

## 13. Deviations from the handoff

| Handoff | Here | Why |
|---|---|---|
| Top-level `shared/`, `rubrik/`, `boligtjek/` | `src/dk_agents/...` single package | Clean imports, import-linter contracts, one `dk` CLI |
| `model/` folders | `domain/` + `services/` + `adapters/` | Separates pure logic from I/O; enforces "LLM never computes" |
| "Optionally Claude Agent SDK" | Rubrik: plain `anthropic` SDK via the gateway. Boligtjek: Agent SDK orchestrator + subagents, tools restricted to our MCP tools | Multi-agent where delegation is real; redaction and validation still in our code (ADR-0002, D1) |
| Orchestrator classifies documents | Doc type is decided deterministically (LLM fallback) and passed to the orchestrator | Routing is a lookup; the orchestrator's job is delegation and assembly |
| Andel MVP first, ejer in week 5 | **Ejer MVP in weeks 3–4; andel moved to "Could"** (Eneko is buying an ejerlejlighed, 5 Dec) | Build what will actually be used; same architecture, different workers and schemas (`plan.md` §3, `docs/domain/ejerlejlighed.md`) |
| Red-flag "condition evaluated in code" (unspecified) | Registered predicates + YAML params | No `eval`, typed, unit-testable (ADR-0006) |
| Approval log, append-only | + hash chain, content-hash binding, TTY-only decisions | Agents can't approve; edits invalidate approvals |
| Quote string-match | SPIKE: Citations API vs JSON + string-match | Citations guarantee valid pointers but can't be combined with Structured Outputs (ADR-0004) |
| LLM may phrase numbers | Prose carries references; renderer inserts numbers | Makes rule 1 checkable by a regex |
| Rules "verify before encoding" | `status: draft|verified`; drafts block production runs | Turns a convention into a guard |
| `funding_plan.json` example | + schema_version, content hash, approval id, validity | Stale or edited plans are rejected |

---

## 14. Open questions that change the design

| Question | Changes |
|---|---|
| Handoff §11 Q1 — overlap IBKR/Saxo, accumulating ETFs, options, crypto | Whether cross-broker pooling is needed in week 5; size of `unsupported` |
| Handoff §11 Q2 — ASK and where | ASK regime in the engine and planner |
| **New:** IBKR account **base currency** (DKK or EUR?) | FX design: if EUR, IBKR's `fxRateToBase` needs a second leg EUR→DKK, or Nationalbanken rates throughout |
| Handoff §11 Q3 — prior filing and timing | Golden-test source; baseline metric |
| Handoff §11 Q4 — Saxo product / API | Saxo adapter = export parser vs API client |
| Handoff §11 Q5 — solo or joint | `taxpayer` key; cost-model ownership share |
| Handoff §11 Q6 — andel, ejer or both; documents in hand | Week 3 vs week 5 priority; whether a real listing joins the eval |
| Handoff §11 Q7 — bank / realkredit | Quote-file format |
| Handoff §11 Q8–9 — API key, cap, Copilot, repo name, GitHub vs GitLab | CI host (GitHub Actions vs GitLab CI); Copilot demo needs GitHub |

---

## 16. Research update (5 Dec 2026): what changed

| Area | Before | After | Where |
|---|---|---|---|
| Personal PDFs | Text extraction, but native PDF not ruled out | **Never** native PDF/vision; local pymupdf/OCR → redact (regex + DaCy + allowlist) → redaction diff sign-off → text-only line blocks | ADR-0018, rules A2.1–A2.3 |
| Gateway | Only `anthropic` | Also `claude_agent_sdk` (`agent_runner.py`); reserve `max_budget_usd` + one response; reconcile cost; OTel GenAI field names | ADR-0003, rules A3.1–A3.3 |
| Citations | Spike between Citations API and JSON | Default JSON `{field, block_id, quote}` on `p{page}:l{line}` blocks, validated in code; Citations API for explainer prose; 60-min spike in week 2 | ADR-0004, rule A3.6 |
| Boligtjek agents | Orchestrator + 3 LLM subagents incl. reviewer | Orchestrator + 2 subagents; **code reviewer**; depth 1, turn/budget caps, `setting_sources=[]`, hooks | ADR-0002, rules A3.4–A3.5 |
| IBKR parsing | lxml by hand | `ibflex` (pinned), raw XML kept; `defusedxml`, `openpyxl` added; `pint` dropped | Rule A4.7 |
| Data model | Pools per ISIN/regime | Append-only `broker_event`; pools by ISIN **across all brokers**; ASK separate; ABIS by year tab + edition; FX rate + source per leg | Rules A4.1–A4.5 |
| Skills | 8 skills | 5–6, `.claude/skills/` only, `skills-ref validate`, with/without evals | ADR-0010, rule A6.1–A6.4 |
| MCP | Two servers | One stdio, read-only, redacted server, built last | Rule A6.5 |
| Lineage | Internal graph | + W3C PROV-JSON export (week 6); OpenLineage not adopted | Plan week 6 |
| Microsoft | Copilot demo; Azure optional | Copilot demo + MAF mapping; no Azure deployment; optional Azure DI on public docs only | Rule A7.7 |
| Approvals | approve/edit/reject | + types `rule_verified`, `redaction_diff`; mandatory reason | Rules A2.2, A5.2 |

## 15. Decision records

| ADR | Decision | Status |
|---|---|---|
| [0001](decisions/0001-deterministic-spine.md) | LLM never produces numbers; values parsed from quotes or computed; prose uses references | Proposed |
| [0002](decisions/0002-workflows-not-autonomous-agents.md) | D1: plain SDK for Rubrik; Agent SDK orchestrator + restricted subagents for Boligtjek (spike in wk 3) | Proposed (revised) |
| [0003](decisions/0003-single-llm-gateway.md) | One gateway: redacted types, budget reservation, cache, ledger, replay mode | Proposed |
| [0004](decisions/0004-extraction-citation-strategy.md) | Citations API vs JSON + string-match, decided by spike | Proposed (spike) |
| [0005](decisions/0005-versioned-rules-with-verification-status.md) | Versioned YAML rules with source + status; drafts block production | Proposed |
| [0006](decisions/0006-red-flags-as-registered-predicates.md) | YAML params + registered Python predicates; no eval/DSL | Proposed |
| [0007](decisions/0007-approvals-bound-to-content-hash.md) | Content-hash approvals, hash-chained log, TTY-only decisions | Proposed |
| [0008](decisions/0008-storage-duckdb-and-raw-store.md) | DuckDB per project, immutable raw store, rebuildable tables, run stamping | Proposed |
| [0009](decisions/0009-ports-and-adapters-with-import-contracts.md) | src layout; layers enforced with import-linter | Proposed |
| [0010](decisions/0010-thin-skills-over-cli.md) | Skills wrap the `dk` CLI; `.claude/skills` only | Proposed |
| [0011](decisions/0011-no-scraping-read-only-brokers.md) | No portal scraping; read-only broker access; no order endpoints | Proposed |
| [0012](decisions/0012-money-as-decimal.md) | Decimal money; rounding only at declared points | Proposed |
| [0013](decisions/0013-projects-coupled-only-by-contract.md) | Rubrik ↔ Boligtjek only via versioned JSON contract | Proposed |
| [0018](decisions/0018-text-only-extraction-for-personal-documents.md) | Personal documents reach a model only as redacted text, never PDF/images | Proposed (research) |

*Decision aid, not tax, legal or mortgage advice.*
