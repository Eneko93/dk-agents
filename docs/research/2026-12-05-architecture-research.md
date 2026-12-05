# Research findings, 5 Dec 2026: what they mean for dk-agents

**Question:** is the dk-agents architecture, stack, data model and agent design still the right one at late-2026 best practice, given a solo 42-hour build that must also serve as job evidence?
**Answer:** yes, the spine holds. The research found **five gaps**, all at the edges where personal data or cost could escape, plus several ways to buy back the slack the plan lacked.
**Where it went:** binding rules → `docs/rules.md`; decisions → ADR-0002, 0003, 0004 (revised), ADR-0018 (new); schedule → `docs/plan.md` §4–5; lessons → `docs/engineering-playbook.md`.

---

## 1. The five gaps (fixed before week 2)

| # | Gap in the current design | Evidence | Fix in dk-agents |
|---|---|---|---|
| 1 | Sending a listing PDF natively would bypass redaction: Claude's PDF support reads **page images**. | Claude citations docs: Claude can't cite images, so scanned PDFs without a text layer can't be cited; images carry unredacted pixels. | **ADR-0018:** local text extraction (pymupdf; `ocrmypdf -l dan` for scans) → redact → **text-only** line blocks. Rule A2.1. |
| 2 | The **Claude Agent SDK runs Claude Code as a subprocess**, so its spend never passes through our `anthropic` import, and its `max_budget_usd` is checked *after* each response (it can overshoot by one response; the default is no limit). | Agent SDK docs (agent loop, cost tracking). | Gateway owns `claude_agent_sdk` too (import-linter C2); reserve `max_budget_usd` + one response; reconcile `total_cost_usd`. Rules A3.1–A3.2; ADR-0003 rev. |
| 3 | Citations and Structured Outputs still **can't be combined** (HTTP 400). Native citations from custom MCP tools inside the Agent SDK are reported **silently dropped** (claude-agent-sdk-python issue #574). | Claude citations docs; GitHub issue. | Default = structured JSON with `block_id` + verbatim quote validated in code; Citations API only for explainer prose; the spike shrinks to 60 min. ADR-0004 rev. |
| 4 | Three LLM subagents + an LLM reviewer is more agent than the problem needs: multi-agent uses **~15× chat tokens** and helps mainly for parallel, read-only work. | Anthropic, *How we built our multi-agent research system*. | Orchestrator + **2** subagents (building engineer; ejerforening analyst); **reviewer = code**. Depth 1, turn and budget caps, `setting_sources=[]`. ADR-0002 rev. |
| 5 | **Zero slack** in the 42-hour plan. | Plan §3. | Reuse instead of build: `ibflex` for IBKR XML (~3 h saved), one skills folder, one MCP server, 5–6 skills, no Azure deployment. **~6–8 h freed → buffer.** |

---

## 2. Verdicts by topic

| Topic | Verdict | What changes here |
|---|---|---|
| Deterministic spine | **Keep, strengthen** | Structured Outputs guarantee shape, not numeric correctness, so values are still validated in code. Add round-trip property tests for Danish number parsers; money as `DECIMAL(38,10)` + raw string. |
| Evidence graph | **Keep; add W3C PROV export** | OpenLineage is dataset/job-level and too coarse for "line 7 of page 12". W3C PROV maps cleanly (SourceRecord/DocSpan → Entity; Calc → Activity; HumanDecision → Agent). A 1 h `dk lineage export --format prov-json` in week 6 is standards-literate evidence for governance-minded employers. |
| Storage | **Keep DuckDB** | Append-only `broker_event`; pools by ISIN across brokers; ASK separate; recompute per run. No SQLite/Postgres/polars/ibis. |
| Rules engine | **Keep YAML + registered predicates** | OpenFisca/Catala are whole-legislation frameworks (too slow to learn here); json-logic/ZEN add a DSL without more auditability. New rules: 1 July foreign-purchase report; ABIS by year tab + edition; separate ASK pool. |
| LLM gateway | **Keep thin custom gateway** | Add Agent SDK coverage, OTel GenAI field names. Don't add LiteLLM/Langfuse/Braintrust. promptfoo (has an Agent SDK provider) only if week 6 has time. |
| Document AI | **Change** | Local pymupdf + Tesseract → redact → text. Docling locally only if regnskab/budget tables come out garbled (2 h time-box). Cloud OCR (Mistral, Azure DI) only on public documents. OCR benchmarks are English-heavy and indicative only. |
| Citations | **Change default** | See gap 3. |
| Agents | **Keep split, slim Boligtjek** | Rubrik: plain workflow. Boligtjek: see gap 4. Microsoft Agent Framework 1.0 (Apr 2026; merges Semantic Kernel + AutoGen): write a mapping, don't port. |
| MCP | **Change: one server** | Spec 2025-11-25: tools are arbitrary code; no token passthrough; OAuth is for HTTP; tool outputs are untrusted. One stdio, read-only, redacted server, built last. |
| Agent Skills | **Keep, consolidate** | `.claude/skills/` only (Copilot reads it); 5–6 skills; spec limits; `skills-ref validate`; with/without-skill evals. |
| Human approval | **Keep** | Add mandatory `reason`; add approval types `rule_verified` and `redaction_diff`. Present as "aligned with" EU AI Act Art. 14 / NIST AI RMF. |
| Evaluation | **Keep; adopt Anthropic's vocabulary** | 20–50 tasks; code graders first; capability vs regression; pass@k **and** pass^k with trial counts; read transcripts. Credible metrics: exact-to-øre golden year; field P/R; citation validity 100 %; seeded red-flag recall; pass^3; cost per listing; human interventions per run. |
| Security/GDPR | **Keep controls; fix the data-flow facts** | API retention up to 30 days by default; ZDR by agreement only; no EU residency on the first-party API. Redaction is the main control; third-party data redacted too. Danish NER: DaCy (local), plus regex, allowlist and a human-reviewed redaction diff. No local LLM for redaction. |
| Tooling | **Mostly keep** | **Add** ibflex (pinned), defusedxml, openpyxl, pymupdf, ocrmypdf + Danish Tesseract, DaCy. **Drop** pint. **Skip** pandera/dlt/ibis. **Skip** Saxo OpenAPI (live access needs an application; parse the XLSX export). |
| Microsoft angle | **Change: demo, don't deploy** | Same skills in Copilot agent mode (3-min video + differences table); MAF/Copilot Studio mapping page; optional Azure DI on public docs. Hosted Azure deployment: 6–10 h for little signal. |

---

## 3. Domain findings that change the build

| Area | Finding | Impact |
|---|---|---|
| IBKR | Flex Query sections: Trades, OpenPositions, CashTransactions, CorporateActions, FinancialInstrumentInformation, ConversionRates. ibflex warns against enabling "Symbol Summary", "Asset Class" or "Orders" options in Trades. | Flex Query setup instructions (Sunday task) |
| Saxo | Transaction history exports as PDF/Excel only; OpenAPI live access needs an application; the portal token works on SIM only. | Week 5: openpyxl parser for the XLSX export |
| SKAT | Average method pools across all depots; 1 July purchase-report deadline; **rubrik numbers conflict** between research (66/38) and handoff (454/375/422). | **Must resolve on the current 04.012 form before week 2's report** |
| ABIS | One XLSX tab per year, several editions per year; counts differ by edition. | Content-addressed reference data, edition recorded per classification |
| Tilstandsrapport | Colour scale since Oct 2020 (red/yellow/grey/black-?), K0 dropped; official example reports are public. | Schema + public golden set |
| Energimærke | EMOData API on request (emo-info@ens.dk). | Request in week 1; PDF fallback |
| Realkredit | Totalkredit price sheet from 1 Jul 2026 gives bidrag by LTV band and fees. | Cost-model tests in week 4 (your bank's sheet once you have a quote) |
| Boligskat | Ejendomsværdiskat 0.51 %/1.4 % on value − 20 %; the threshold value conflicts between sources by year; Copenhagen grundskyld 5.1 ‰ on 80 % of grundværdi (secondary); no skatterabat for new buyers. | Cost model, with values kept `draft` until verified |

All values: `docs/rules.md` Part B.

---

## 4. Caveats
- Several tax facts come from secondary Danish finance sites and stay `draft` until verified on skat.dk, the 04.012 form or the regulator.
- OCR/parser benchmarks are single-harness, English-heavy results; Danish forms will differ.
- Anthropic's retention documentation has been described as inconsistent; ZDR exclusions change often.
- Totalkredit is one lender; Nykredit and Realkredit Danmark weren't checked.

## 5. Key sources
- Anthropic engineering: *How we built our multi-agent research system*; *Demystifying evals for AI agents*; *Building effective agents*
- Claude docs: Citations; Search results; Agent SDK (agent loop, subagents, cost tracking)
- GitHub: `anthropics/claude-agent-sdk-python` issue #574
- Model Context Protocol specification 2025-11-25
- Agent Skills specification (agentskills.io); GitHub Docs and VS Code docs on skills locations
- skat.dk: *Gevinst og tab opgøres efter gennemsnitsmetoden*; share-income thresholds; foreign investments by 1 July
- Sikkerhedsstyrelsen: example tilstandsrapport and elinstallationsrapport (Oct 2020)
- Energistyrelsen: energimærkningsdata / EMOData
- Totalkredit: price sheet valid from 1 July 2026
- PyPI: ibflex; DaCy / DANSK paper (Enevoldsen, Jessen & Baglini)
- Microsoft devblog: Microsoft Agent Framework 1.0
- OWASP Top 10 for LLM Applications (2025)
