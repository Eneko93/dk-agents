# Rubrik research, 6 Dec 2026: verified rules, technology verdicts, plan changes

**Question:** are Rubrik's rules, technology and plan right at December 2026 state of the art, within about 9 hours of Eneko's time?
**Answer:** the deterministic spine holds. Three findings change the build:
1. The "66/38 vs 454/375/422" rubrik conflict is two **depot situations**, not a source error.
2. 2027 figures are **in flux** (enacted indexation vs a proposed tax agreement).
3. The budget covers a **narrowed core**: IBKR 2025 golden test, ABIS lookup, pools + lager, rubrik output, planner. Everything else is Should/stretch.

**Where it went:** binding rules → `docs/rules.md` (A4.4, A5.5, B1); schedule → `docs/plan.md` §4; handoff → `docs/rubrik-handoff.md`; lessons → `docs/learning-log.md`, `docs/engineering-playbook.md`.
**Method:** an extended web research pass (primary sources first: skat.dk, form 04.012, Den juridiske vejledning, retsinformation.dk, IBKR, PyPI, Anthropic docs, Astral). Confidence: **H** = primary source read · **M** = primary partly read or strong secondary consensus · **L** = secondary or inferred.

*Decision aid for building software, not tax advice. Verify every figure on skat.dk before filing.*

---

## 1. What changes

| # | Change | Why | Design impact |
|---|---|---|---|
| 1 | Rubrik output keyed by **(depot type, issuer country, income type)** | Form 04.012 is filled in **once per country**; foreign listed-share gains go under the issuer's country | `tax_lines` gets `depot_type` and `country`; ETFs use fund domicile (e.g. IE) |
| 2 | Add rubrik **490** (market value of shares in a foreign depot) | Mandatory on page 1 of 04.012 | Engine produces year-end market value per country |
| 3 | **Saxo = reconciliation, not reporting** | Saxo is a Danish bank and reports automatically; Danish-depot results are pre-filled into rubrik 30/38/66/345 | Week 5 becomes "diff vs pre-filled values + flag ISINs also held at IBKR" |
| 4 | **1 July acquisition-report export** | Losses on self-reported foreign-depot purchases are deductible only if the purchase was reported by 1 July of the following year; no dispensation | Small, high-value feature; also checks whether 2025 purchases were reported |
| 5 | Rules get **`legal_status: enacted / proposed`** besides `draft / verified` | 2027 threshold (89,600 enacted vs 95,000 proposed) and ASK ceiling (179,300 vs 257,300) depend on a bill | Production refuses `proposed`; the planner shows both scenarios |
| 6 | Planner: **year-splitting matters for realised shares, little for lager funds** | Lager funds are taxed on each year's value change whether sold or not | Planner labels which holdings respond to timing |
| 7 | IBKR fetch: manual XML now; own small **Flex v3** client later (stretch) | ibflex's bundled client pointed at an old host; IBKR documents `ndcdyn` + `v=3` | Use ibflex as a **parser only**, pinned |
| 8 | **Descope** to fit ~9 h | Scope as written is 20–30 h | LLM classifier → Should (human queue first); Flex client, MCP, PROV → stretch |

## 2. Verified domain rules

### 2.1 Rubrik lines (form 04.012, edition 2026.01, for income year 2025)
| Rubrik | Content | Depot | Conf. |
|---|---|---|---|
| **454** | Gain/loss on foreign **listed shares**; losses with minus; share income | Foreign (IBKR) | H |
| **375** | Gain/loss on foreign **ABIS-listed** investment companies (lager, share income) | Foreign | H |
| **422** | Gain/loss on foreign **non-ABIS** (bond-based by default) investment companies (lager, capital income) | Foreign | H |
| **452** | **Gross** dividends on foreign listed shares/ABIS companies not in rubrik 63 | Foreign (also Danish depot for no-treaty / no-fixed-rate countries) | H |
| **496** | Foreign dividend tax, **only up to the treaty rate** | Foreign | H |
| **490** | **Market value** of shares in a foreign depot | Foreign | H |
| 430 | Dividends that are capital income (bond-based foreign investment companies) | Foreign | H |
| 450 / 451 | Unlisted foreign shares: dividends / gains | Foreign | H |
| **66** | Danish listed shares; **Danish shares held at IBKR go here too** if not registered in Værdipapirsystemet | Either | H |
| 30 / 38 / 66 / 345 | Danish-depot results transferred from the Værdipapirsystem (pre-filled) | Danish (Saxo) | H |
| 63 | Foreign dividends in a **Danish** depot from treaty countries with a fixed rate | Danish | H |

"Felt nr." printed beside a rubrik (e.g. 452 → 503, 454 → 504, 490 → 671) is an internal field ID, not the cause of the conflict.

### 2.2 Rates, thresholds, methods
| Rule | Value | Years | Primary source | Conf. |
|---|---|---|---|---|
| Share income rates | 27 % up to threshold, 42 % above | 2025–27 | skat.dk (via secondary summaries) | M |
| Threshold | 67,500 (2025) · 79,400 (2026; married 158,800) · **89,600 enacted** (2027; married 179,200) | 2025–27 | Skatte- og Vækstministeriet "Beløbsgrænser … PSL § 20, 2026-2027" (cited) | M |
| Threshold, proposed | **95,000** (2027), 113,300 (2028, 2027-level), from the 12 Nov 2026 government–DF tax agreement; bill expected Feb 2027 (Dansk Erhverv) — Saxo says already introduced (unresolved) | 2027–28 | secondary | M |
| Married | Unused threshold transfers to spouse; unused listed-share losses go to spouse, then carry forward | ongoing | DJV C.B.2 (tax.dk mirror) | M |
| Average method | Per company over the **total holding**, all depots incl. foreign | ongoing | DJV C.B.2.1.7.3; ABL § 24 stk. 1, § 26 | H |
| Partial sale | Cost split proportionally between sold and kept shares | ongoing | DJV C.B.2 | M |
| Fees | Brokerage **added to cost**; sale costs **deducted from proceeds**; custody fees not | ongoing | DJV 2026-2 C.B.2.1.5.1 | H |
| Same-day order | **No rule found** → execution timestamp, then broker trade id; documented assumption | — | — | L |
| Lager required | Investment-company shares (ABL §§ 19 A–C) use lager | ongoing | ABL § 23 stk. 8 | H |
| Lager start | In-year purchase starts at **purchase price**; in-year sale ends at sale price; value = market price | ongoing | ABL § 23 stk. 2 and 8 | H |
| ABIS list | XLSX "Liste over aktiebaserede investeringsselskaber", per-year sheets, re-issued (latest seen 3 Nov 2026) | 2021–26 | skat.dk IFPA page | H |
| ABIS effect | On the list for year X → share income (375); not on it → capital income (422), accumulating or not | ongoing | skat.dk; 04.012 | H |
| Listed losses | Offset only against listed share income (incl. ABIS gains) → spouse → indefinite carry-forward | ongoing | DJV C.B.2; bank guides | M |
| Non-ABIS loss | Negative capital income | ongoing | Sparinvest guide (secondary) | M |
| **1 July rule** | Loss deductible only if ISIN, number, date, cost incl. fees and price were reported by 1 July of the following year (self-reported purchases); no dispensation | ongoing | ABL § 14 stk. 1, § 19 D stk. 1; skat.dk "Betingelser for fradrag for tab" | H |
| Dividends | Gross in DKK; credit capped at treaty rate (US: 15 % with W-8BEN); excess reclaimed abroad | ongoing | 04.012; DJV C.F.8.2.2.10.3.2 (cited) | H / M |
| FX | Purchase at acquisition-date rate, sale at disposal-date rate; FX movement is part of the gain | ongoing | DJV C.B.2.1.5.2 | H |
| FX source | No statutory source for individuals; Nationalbank reference rates are the defensible default | ongoing | DJV A.C.2.1.2.3.2 (business analogy) | M |
| Rounding | Whole kroner for taxpayer entries **unconfirmed** (reporting bodies must use whole kroner) | — | Skattestyrelsen reporter guide | L |
| ASK rate | 17 %, lager; bank computes and pays | 2025–27 | skat.dk "Aktiesparekonto" | H |
| ASK ceiling | 166,200 (2025) · 174,200 (2026) · 179,300 (2027 enacted); proposed 257,300 (2027) → 514,600 from 2029 | 2025–29 | skat.dk (2026/27); secondary (others) | H / M |
| ASK pools | Separate from free-depot pools (inferred) | — | confirm in DJV | L |
| Saxo | Reports trades, dividends and ASK tax automatically | ongoing | Saxo help centre; secondary | M |
| Law version | ABL consolidated as **LBK 849 af 21/09/2026** (section numbers above from LBK 1098/2025; re-check) | 2026 | retsinformation.dk | M |

## 3. Technology verdicts

| Area | Verdict | Choice |
|---|---|---|
| Architecture | Keep | Deterministic spine; LLM only for residual classification and explanation |
| IBKR parsing | Keep, pin | `ibflex` ≥ 1.1 (PyPI, May 2026; lenient on unknown attributes). Version conflict with an archived fork claiming 1.2: pin whatever `uv add ibflex` resolves. **Never install `ibflex2` alongside** (same module name) |
| IBKR fetch | Change → stretch | Own ~40-line client: `ndcdyn.interactivebrokers.com/.../FlexWebService/SendRequest` then `GetStatement`, `v=3`; manual XML is enough for 2025/26. Rate limits only in third-party code (unverified) |
| Saxo | Keep, narrowed | openpyxl on the transaction export; reconcile against pre-filled values. OpenAPI personal access unverified: don't depend on it |
| FX | Keep, default changed | **Danmarks Nationalbank** daily reference rates (Statbank DNVALD; XML/RSS feed), cached as a file; IBKR rates as cross-check; ECB SDMX fallback |
| Store | Keep | DuckDB, `DECIMAL(38,10)` + raw string, append-only `broker_event` |
| Money | Keep | stdlib `decimal`, explicit `localcontext` (prec ≥ 34, traps `InvalidOperation` + `FloatOperation`); quantise only at output |
| Rules | Keep, extend | YAML + pydantic schema; add `legal_status` |
| LLM | Change model, defer | **Claude Haiku 5.5** tier for the classifier (pricing page: built for classification/extraction/routing). Validate output with pydantic regardless. MVP uses a human queue for residuals |
| Provenance | Stretch | Lineage demo = one SQL query from rubrik line to raw XML hash; PROV-JSON later |
| MCP | Stretch | If built, target spec **2026-07-28** (stateless; no initialize handshake); pre-2026 tutorials are stale |
| Type checking | Keep + add | mypy strict stays the gate; **ty 1.x** (stable 1 Dec 2026) non-blocking alongside |
| Testing | Keep + add | hypothesis `RuleBasedStateMachine` for pools; inline-snapshot or syrupy for golden output |
| CI | Harden | Actions pinned by SHA, `permissions: contents: read`, `uv sync --locked`, pip-audit weekly |
| Python | Keep 3.13 | 3.14 optional in CI matrix |
| Data quality | Keep tiny | pydantic + DuckDB `CHECK` + JSON Schema for `funding_plan.v1`; skip Great Expectations/Soda |

## 4. Risks and the cheapest de-risk

| # | Assumption | L / I | De-risk | When |
|---|---|---|---|---|
| R1 | ibflex parses a current Flex XML | M / H | Parse one real export locally; count warnings | Sun 13 Dec, 30 min |
| R2 | Rubrik numbers fit the holdings | L / H | TastSelv → Udenlandsk indkomst: check labels 454/375/422/452/496/490 | Sun 13 Dec, 10 min |
| R3 | 2025 foreign purchases were reported by 1 July 2026 | ? / H | Check TastSelv's record; if missing, those losses may not be deductible | Sun 13 Dec |
| R4 | Same ISIN at Saxo and IBKR | M / M | ISIN intersection query; if non-empty, Saxo's pre-filled averages are wrong | Week 5 |
| R5 | 2027 rules change | H / M | `legal_status`; planner shows both | Week 4 |
| R6 | Rounding / FX source disputes | L / L | Full precision + source; round at output; document | Ongoing |
| R7 | ABIS edition changes in-year | M / M | Content-addressed XLSX + publication date per classification | Week 2 |
| R8 | Scope creep | H / H | Stretch only after the golden test is green | Weekly |
| R9 | Corporate actions in 2025 | M / M | List `CorporateAction` rows; handle via the approval queue | Week 2 |

## 5. Unconfirmed items (stay `draft`)
Whole-kroner rounding · same-day ordering · ASK pools separate · ASK withdrawal tax effect (model as zero, flag) · IBKR rate limits/token validity · Saxo OpenAPI access · current DuckDB version · Copilot Agent Skills support · `prov` package status · API-side structured-output limits · issuer-country field in Flex FinancialInstrumentInformation (fallback: ISIN prefix, flagged).

## 6. Key sources
- Skattestyrelsen, form 04.012 (January 2026): https://skat.dk/media/ojrmffd0/04012_januar2026-t.pdf
- skat.dk, 1 July foreign investments: https://skat.dk/borger/udlandsforhold/du-bor-i-danmark-og-har-indkomst-fra-udlandet/giv-os-besked-om-dine-udenlandske-investeringer-senest-1-juli
- skat.dk, conditions for loss deduction: https://skat.dk/borger/aktier-og-andre-vaerdipapirer/skat-af-aktier/betingelser-for-fradrag-for-tab-paa-aktier-og-investeringsbeviser
- skat.dk, Værdipapirsystemet: https://skat.dk/borger/aktier-og-andre-vaerdipapirer/registrer-dine-aktier-og-investeringsbeviser
- skat.dk, Danish shares → rubrik 66: https://skat.dk/borger/aktier-og-andre-vaerdipapirer/skat-af-aktieloen-og-medarbejderaktier
- skat.dk, ABIS list (IFPA): https://skat.dk/erhverv/ekapital/vaerdipapirer/beviser-og-aktier-i-investeringsforeninger-og-selskaber-ifpa
- skat.dk, investment-company taxation: https://skat.dk/borger/aktier-og-andre-vaerdipapirer/skat-af-investeringsbeviser-udstedt-af-investeringsforeninger-og-investeringsselskaber
- Den juridiske vejledning: fees C.B.2.1.5.1 https://info.skat.dk/data.aspx?oid=1946294 · FX C.B.2.1.5.2 https://www.tax.dk/jv/cb/C_B_2_1_5_2.htm · average method C.B.2.1.7.3 https://tax.dk/jv/cb/C_B_2_1_7_3.htm
- Aktieavancebeskatningsloven: LBK 1098/2025 https://www.retsinformation.dk/eli/lta/2025/1098/pdf · LBK 849/2026 https://www.retsinformation.dk/eli/lta/2026/849
- Skatteministeriet satser: https://svmn.dk/tal-og-metode/satser/satser-og-beloebsgraenser-i-lovgivningen/aktieavance-beskatningsloven
- IBKR Flex Web Service v3: https://www.ibkrguides.com/clientportal/flex3.htm · GetStatement: https://www.interactivebrokers.com/docs/web-api/api-reference/get-statement
- ibflex: https://pypi.org/project/ibflex/ · client host issue: https://github.com/csingley/ibflex/issues/112
- Danmarks Nationalbank rates: https://www.nationalbanken.dk/api/currencyrates?format=rss&lang=da&isocodes=eur%2Cusd%2Cchf
- Anthropic pricing: https://platform.claude.com/docs/en/about-claude/pricing
- Astral ty 1.0: https://astral.sh/blog/ty-1.0
- MCP spec timeline: https://hidekazu-konishi.com/entry/mcp_specification_version_timeline.html
- Secondary (2027 proposal, ASK): https://myntr.dk/artikler/aktieskat-2027-graense · https://tradedesk.dk/skat-af-aktier · https://www.help.saxo/hc/da/articles/360041126671
