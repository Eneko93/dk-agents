# dk-agents

**Status: in progress (since Dec 2026).** Two personal decision aids built on Claude, with a deterministic, test-covered core:

| | What it does |
|---|---|
| **Rubrik** | IBKR + Saxo statements → audited Danish tax figures, rubrik by rubrik, with full lineage from source row to number; plans the tax cost of selling to fund a down payment |
| **Boligtjek** | Copenhagen listing documents (andel first) → cited red-flag report, consistency checks, true monthly cost |

**Design in one line:** a deterministic spine with the LLM at the edges. The model reads, classifies and explains; Python computes; a human approves. How it works: [`docs/how-it-works.md`](docs/how-it-works.md) · Why: [`docs/architecture.md`](docs/architecture.md) · Rules: [`docs/rules.md`](docs/rules.md).

> Decision aid, not tax, legal or mortgage advice.

## Setup (Windows, macOS, Linux)

```bash
# prerequisites: git, uv (https://docs.astral.sh/uv/), gitleaks (Windows: winget install Gitleaks.Gitleaks)
git init
uv sync                       # creates .venv and installs locked dependencies
uv run pre-commit install     # secret scan, lint, architecture contracts on every commit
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
uv run dk approve decide <id> --decision approve --reason "..."   # humans only (TTY)
uv run dk -v demo        # more logs;  --debug for tracebacks
```
Optional: `uv sync --extra ner` adds local Danish NER (DaCy; large download). Scanned pages need `ocrmypdf` with the Danish Tesseract pack installed; without it they're flagged, never guessed.

## Repository map
`src/dk_agents/` code · `tests/` tests · `docs/` architecture, plan, decisions, learning log · `.claude/skills/` Agent Skills (read by Claude Code and Copilot) · `data/` personal data, **never committed**
