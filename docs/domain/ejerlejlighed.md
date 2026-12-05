# Domain reference: buying an ejerlejlighed (Boligtjek ejer track)

**Status:** research notes, 5 Dec 2026. Every rule below starts as `draft` in the rules YAML. Claude checked each against the source listed; **Eneko confirms before it becomes `verified`** (ADR-0005). Not legal or mortgage advice.

---

## 1. Correction to the handoff (governance catch)

| Handoff said | Current rule | Source | Consequence |
|---|---|---|---|
| Tilstandsrapport grades **K0–K3 and UN** | Replaced on **1 Oct 2020** by a colour scale: **Grå** = mindre alvorlige skader, **Gul** = alvorlige skader, **Rød** = kritiske skader, plus **mulige skader** (needs further investigation; its colour label is VERIFY) | Sikkerhedsstyrelsen guidance *Skade og vurdering* (Oct 2020, rev. Feb 2024); TÜV SÜD; Bolius | Because a tilstandsrapport is only valid for 6 months, **every report you'll receive uses the colour scale**. Schemas and red flags use it; a K-grade in a document is itself a flag (stale report). |

This is the handoff's interview story #2 happening for real: a rule changed, and verifying before encoding caught it.

---

## 2. Documents in an ejerlejlighed sale

| Document | Who provides it | Validity / timing | Key fields to extract | Notes |
|---|---|---|---|---|
| **Salgsopstilling** | Estate agent (mandatory) | At listing | Kontantpris · udbetaling · ejerudgift per month (incl. fællesudgifter, ejendomsværdiskat, grundskyld, renovation) · areal (BBR) · rooms · energimærke · loans that can be taken over | Shows lejlighedens stand, udgifter, forsikringsforhold and financing info, including overtagelige lån (Bolius) |
| **Tilstandsrapport** (huseftersyn) | Seller, via a beskikket bygningssagkyndig | **6 months** | Each damage: building part · description · colour grade · location; report date; expiry; "utilgængelige områder"/reservations | Voluntary scheme, but needed for an ejerskifteforsikring offer. **Missing = red flag** |
| **Elinstallationsrapport** | Seller, via an authorised electrician | **< 1 year before the buyer receives it** | Findings and their categories (VERIFY the category labels from the official example) | BEK 626/2017 |
| **Energimærke** | **The ejerforening** (for the whole building, not the flat); it must make it available to the seller | **10 years** (unless significant changes) | Class (A2020, A2015, A2010, B, C, D, E, F, G) · proposed measures with investment and annual savings · date | For ejerlejligheder the whole building is labelled (Bolius; BEK on energimærkning) |
| **Ejerlejlighedsskema** | Ejerforening chair/administrator | At listing | Ejerforening economy, building condition, planned works, fællesudgifter, arrears, any special assessments | The ejer counterpart to the andel nøgleoplysningsskema (Bolius). Format varies: VERIFY whether a standard form is used (e.g. via Dansk Ejendomsmæglerforening) |
| **Vedtægter** | Ejerforening | Current | Who maintains windows, faldstammer, pipes; rental rules; grundfond rules | Maintenance split varies by association: read it (Bolius) |
| **Regnskab + budget** | Ejerforening | Latest year | Reserves/grundfond · arrears · fællesudgifter trend · loans in the association | |
| **GF-referater** | Ejerforening | Last 2–3 years | Decided or planned major works · special assessments · conflicts | Decisions bind the new owner (Bolius) |
| **Vedligeholdelsesplan** | Ejerforening (if any) | Current | Scheduled works · funded or not | |
| BBR-meddelelse | Public register | Current | Building year · area · heating | Manual entry is fine |

**Missing-document check (`required_docs.yaml`):** salgsopstilling, tilstandsrapport, elinstallationsrapport, energimærke, ejerlejlighedsskema, vedtægter, latest regnskab, budget, latest GF-referat. Each missing item → finding plus a question to the agent.

---

## 3. Money rules (for the cost model; all `draft`)

| Rule | Value | Valid | Source | Notes |
|---|---|---|---|---|
| Minimum own payment (udbetaling) | **5 %** of price | Since 2015 (god skik) | Bolius summary of Finanstilsynet's guidance | Banks may not lend the 5 % |
| Realkredit max LTV, ejerbolig | **80 %** of value | Current | Finanstilsynet / CRR references | Bank loan covers 80–95 % |
| Ejendomsværdiskat | **0.51 %** of (assessed value − 20 % forsigtighedsnedslag) up to **DKK 9.2m**; **1.4 %** above | **2024** values; VERIFY 2026/2027 | Bolius; Skatteministeriet type examples | |
| Grundskyld | Municipal promille on the land value (avg ~7.4 ‰ from 2024); Copenhagen's rate: VERIFY | 2024 onwards | Bolius | Collected by the state via forskudsopgørelse since 2024 |
| **Skatterabat doesn't transfer** | A buyer after 1 Jan 2024 gets **no** skatterabat | Since 2024 | Bolius; Skatteministeriet | **Important:** the salgsopstilling's ejerudgift may reflect the *seller's* rabat. Recompute from the vurdering; never copy the seller's figure |
| Purchase costs | Tinglysning fees, lawyer/købers rådgiver, half of ejerskifteforsikring (if offered) | VERIFY current fees | | Upfront-cash line in the cost model |

---

## 4. Ejer red-flag rules (start list → `redflags.yaml`, all `draft`)

| id | Condition | Severity | Question to ask |
|---|---|---|---|
| `ejer.missing_tilstandsrapport` | No tilstandsrapport | high | Why is there no huseftersyn? Can the seller order one? |
| `ejer.missing_elrapport` | No elinstallationsrapport | high | Same |
| `ejer.report_expired` | Tilstandsrapport > 6 months, el-rapport > 1 year at time of offer | watch | Will the seller renew the reports? |
| `ejer.old_k_scale` | Report uses K0–K3/UN (pre-Oct 2020 format) | watch | Report is stale: request a current one |
| `ejer.red_damage` | ≥1 Rød (kritisk) item | high | Cost and timing to repair; will the seller fix or discount? |
| `ejer.yellow_damage` | ≥1 Gul (alvorlig) item | watch | Same, lower urgency |
| `ejer.possible_damage` | ≥1 "mulige skader" item | watch | Commission the further investigation before signing |
| `ejer.energy_label_low` | Energimærke E, F or G | watch | Heating cost; planned energy works in the association? |
| `ejer.skatterabat_in_ejerudgift` | Salgsopstilling tax figure lower than recomputed buyer tax | watch | Budget with the recomputed tax, not the listed one |
| `ejer.special_assessment` | Ekstraordinær indbetaling in GF-referat or budget | high | Amount per flat and due date; who pays: seller or buyer? |
| `ejer.low_reserves_or_arrears` | Low grundfond relative to planned works; arrears in regnskab | watch | What do the reserves cover; who is in arrears? |
| `ejer.unfunded_works` | Vedligeholdelsesplan or GF lists big works without funding | high | How will it be financed: assessment, loan, higher fællesudgifter? |
| `ejer.faellesudgifter_rising` | Budget increase above inflation | info | Why, and is more planned? |
| `ejer.maintenance_split_unfavourable` | Vedtægter put windows or faldstammer on the owner | info | Condition and age of windows and faldstammer in this flat |
| `both.building_age` | Building year before ~1980 | info (question) | Faldstammer, roof, windows, asbestos/PCB: what's been renewed? |

---

## 5. Public test documents (golden set candidates)

| Document | Source | Why it's usable |
|---|---|---|
| Example tilstandsrapport, Oct 2020 format | Sikkerhedsstyrelsen: `tilstandsrapport_eksempel_oktober_2020.pdf` (sik.dk) | Official, synthetic, current colour scale |
| Example elinstallationsrapport, Oct 2020 | Sikkerhedsstyrelsen: `elinstallationsrapport_eksempel_oktober_2020.pdf` (sik.dk) | Official, synthetic ("Virksomhed El 1") |
| Guidance *Skade og vurdering* | Sikkerhedsstyrelsen (rev. Feb 2024) | Definitions for the grade schema |
| Energimærkning reports | Public lookup on Energistyrelsen's platform (by address) | Real but not personal (building-level). Download a few manually; **no scraping** |
| Ejerforening vedtægter/regnskaber | Associations that publish them on their own sites | Download individually and manually |
| Your real listings | Agents' document packs, saved to `DATA_DIR` | Private. Redacted before any API call; **never** pasted into a chat; never committed |

---

## 6. Recall questions (Sunday retrieval; answer without notes)

1. What replaced K0–K3/UN, when, and why can you ignore the old scale in practice?
2. How long are a tilstandsrapport and an elinstallationsrapport valid, and who orders them?
3. Who provides the energimærke for an ejerlejlighed, and what does it cover?
4. Why can the ejerudgift in a salgsopstilling understate what *you* will pay in property tax?
5. What does the ejerlejlighedsskema correspond to in the andel world?
6. Where do you find out whether windows and faldstammer are your responsibility or the association's?

## Sources
- Sikkerhedsstyrelsen: *Vejledning til huseftersyn: Skade og vurdering* (Oct 2020, rev. 7 Feb 2024); *Håndbog for beskikkede bygningssagkyndige* (Oct 2020); example reports (sik.dk)
- Retsinformation: BEK nr 626 af 02/06/2017 (elinstallationsrapporter); bekendtgørelser om energimærkning
- Bolius: articles on tilstandsrapport, energimærkning, køb af ejerlejlighed, ejerforening, ejendomsværdiskat, grundskyld, 5 % udbetaling
- Skatteministeriet: type examples for future property taxation (ejerlejligheder); skatterabat fact sheet
- Finanstilsynet / Folketinget documents on the 80 % realkredit limit
