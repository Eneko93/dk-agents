# As-is process maps (without a tool)

**Status (Dec 2026):** steps and risks mapped from the rules and documents involved. The owner has not done either process by hand yet, so **times are not estimated, they will be measured**: the tax map during the first manual 2025 calculation (which is also Rubrik's golden test), the listing map on the first real listing. Only measured numbers are used as results.
**Legend for the last column:** 🤖 the tool automates it · 👤 stays human (by design)

## Map 1: Filing foreign investment income (IBKR) — once a year
| # | Step | Where | Min. (measured) | Pain / error risk | Tool |
|---|---|---|---|---|---|
| 1 | Download the year's statements (trades, dividends, positions) | IBKR portal | | | 🤖 (manual download, then automatic) |
| 2 | Note what Saxo already reported (pre-filled values) | TastSelv | | | 🤖 reconciliation |
| 3 | Classify each holding: ABIS list (by ISIN, for that year), share, or other | skat.dk XLSX | | | 🤖 |
| 4 | Convert every trade and fee to DKK at that day's rate | Nationalbank rates + spreadsheet | | | 🤖 |
| 5 | Average cost per security across both brokers; gain/loss on each sale | Spreadsheet | | | 🤖 |
| 6 | Yearly value change for funds taxed on unrealised gains | Spreadsheet | | | 🤖 |
| 7 | Dividends: gross in DKK, withholding credit capped at the treaty rate | Spreadsheet | | | 🤖 |
| 8 | Year-end market value per country | Spreadsheet | | | 🤖 |
| 9 | Type the figures into form 04.012, one per country | TastSelv | | | 👤 (the tool never files) |
| 10 | Save the workings in case SKAT asks | Folder | | | 🤖 evidence pack |
| | **Total** | | *to measure* | **Biggest risks (from the rules):** wrong FX date or rate; averaging per broker instead of across both; using the wrong year's ABIS list; dividend credit above the treaty rate; losing loss deductions by missing the 1 July purchase report | |

## Map 2: Checking an ejerlejlighed listing — per serious listing
| # | Step | Where | Min. (measured) | Pain / error risk | Tool |
|---|---|---|---|---|---|
| 1 | Get the sales documents | Broker's site / e-mail | | | 👤 (no scraping, by design) |
| 2 | Read the condition report; list the serious findings | PDF | | | 🤖 with cited quotes |
| 3 | Check the dates: is each report still valid? | PDF | | | 🤖 red-flag rule |
| 4 | Owners'-association accounts and budget: fees, reserves, loans, planned works | PDF | | | 🤖 |
| 5 | Read the minutes for disputes, special charges, renovations | PDF | | | 🤖 |
| 6 | True monthly cost: loan, lender margin, fees, property tax, utilities | Bank calculator + spreadsheet | | | 🤖 cost model |
| 7 | Write questions for the broker or bank | Notes | | | 🤖 drafted, 👤 reviewed |
| 8 | Decide: bid, ask more, or walk away | — | | | 👤 always |
| | **Total** | | *to measure* | **Biggest risks:** missing a serious finding or an expired report; underestimating the monthly cost (association loans, planned works, property tax); not noticing figures that disagree between documents | |
