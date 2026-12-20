# dk-agents

**Status: in progress (Dec 2026 – Jan 2027).** Two personal decision aids built on Claude, sharing one tested foundation:

| | What it does | Status |
|---|---|---|
| **Boligtjek** | Sales documents for a Copenhagen ejerlejlighed (condition report, electrical report, energy label, owners'-association bylaws, accounts, budget, minutes) → cited red flags, true monthly cost, questions for the broker | 🔨 Extraction 28 Dec–3 Jan, cost model + red flags 4–10 Jan |
| **Rubrik** | IBKR + Saxo statements → the Danish tax figures for form 04.012, every figure traceable to its source row; tax cost of selling to fund a down payment | 🔨 2025 tax year 21–27 Dec |

**Design in one line:** a deterministic spine with the LLM at the edges. The model reads, classifies and explains; Python computes every number; a human approves before anything is exported.

> Decision aid, not tax, legal or mortgage advice.

## For reviewers (5 minutes)
| Look at | What it shows |
|---|---|
| [`docs/how-it-works.md`](docs/how-it-works.md) | The foundation in one page: diagram, each part, how to debug it |
| [`docs/decisions/`](docs/decisions/) | 14 accepted decision records, each with the reason, the honest counter-argument and a revisit trigger. Start with 0001 (the LLM never produces numbers), 0007 (tamper-evident approvals) and 0018 (personal documents reach a model only as redacted text) |
| [`docs/roadmap.md`](docs/roadmap.md) | What's done ✅ and what's planned 🔨, week by week |
| [`docs/process-maps/`](docs/process-maps/) | How these tasks are done today without a tool, minutes per step |
| [`docs/rules.md`](docs/rules.md) | Binding engineering rules and the domain rules, each with a source |
| [`pyproject.toml`](pyproject.toml) | Quality gates: strict typing, architecture import rules (e.g. money code may not import the LLM SDK), tests, secret scanning |

**Works today ✅:** `uv run dk demo` runs the whole foundation on a synthetic document: personal data redacted locally → only redacted text through one LLM gateway (budget cap, cost ledger, cache, offline replay) → report whose numbers come from code → export blocked until a human approves the exact content.

## Setup (Windows, macOS, Linux)
```bash
# prerequisites: git, uv (https://docs.astral.sh/uv/), gitleaks (Windows: winget install Gitleaks.Gitleaks)
uv sync                       # creates .venv and installs locked dependencies
uv run pre-commit install     # secret scan, lint, types, architecture rules on every commit
copy .env.example .env        # Windows (macOS/Linux: cp); then fill in secrets
uv run pytest -q
uv run mypy
uv run dk --help
```

## Everyday commands
```bash
uv run dk demo                                   # walking skeleton (synthetic data)
uv run dk redact diff <pdf> --request-approval   # what will be redacted, before any API call
uv run dk approve list                           # pending approvals
uv run dk approve decide <id> --decision approve --reason "..."   # humans only (interactive terminal)
uv run dk -v demo        # more logs;  --debug for tracebacks
```
Optional: `uv sync --extra ner` adds local Danish NER (DaCy; large download). Scanned pages need `ocrmypdf` with the Danish Tesseract pack; without it they're flagged, never guessed.

## Repository map
`src/dk_agents/` code · `tests/` tests · `docs/` architecture, decisions, roadmap, learning log · `.claude/skills/` Agent Skills (🔨 11–17 Jan; read by Claude Code and GitHub Copilot) · personal data lives outside the repo and is **never committed**
