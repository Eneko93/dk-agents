# Engineering Playbook — reusable lessons for AI-assisted projects

**Owner** Eneko · **Started** 5 Dec 2026 (dk-agents) · **Lives in** the dk-agents repo (`docs/engineering-playbook.md`), mirrored in the Technical learning project knowledge
**How to use:** read the checklists at the start of any new project; add a row whenever something is learned the hard way or an idea is worth reusing. Project-specific concepts go in that project's `learning-log.md`; patterns that transfer go here.

---

## 1. Principles

| # | Principle | Why | Origin |
|---|---|---|---|
| P1 | **Deterministic spine, LLM at the edges.** The model reads, classifies and explains; code computes; a human approves. | LLM arithmetic looks right and isn't (see §8, story 1) | dk-agents ADR-0001 |
| P2 | **The LLM never writes a number into a result.** Values come from code; LLM prose carries references (`{{ev:id}}`) and a renderer inserts values. | Makes "no LLM numbers" checkable with a regex | dk-agents |
| P3 | **Every fact traces to a source.** Evidence graph: a figure is shown only if all lineage paths end in a source row, a document quote or a human decision. | Auditability; misinformation risk | dk-agents |
| P4 | **Fail closed.** Unknown case → explicit "needs manual review", never a guess; totals say what they exclude. | Silent skips are the worst bugs in money code | dk-agents |
| P5 | **Rules are versioned data, not constants.** Value + source URL + verbatim quote + valid-from/to + `status: draft/verified`; draft rules block production runs. | Thresholds change yearly; turns "verify before encoding" into a guard | dk-agents ADR-0005 |
| P6 | **Workflow before agent.** Use an agent only where the path can't be known in advance or delegation is real; say why the rest isn't one. | Cheaper, testable, and the honest answer is the senior signal | Anthropic, *Building effective agents* |
| P7 | **A control only counts once you've watched it fail.** Every guard gets a negative test. | Three guards in dk-agents silently didn't run at first (§6) | dk-agents |
| P8 | **Personal data never leaves the machine unredacted, and never enters the repo or a chat.** | Privacy by construction, not by memory | dk-agents |
| P9 | **Before calling two sources a conflict, ask which context each describes.** Key the data by that context. | Both can be right (Danish vs foreign depot rubrik numbers) | dk-agents Rubrik, 6 Dec |
| P10 | **Separate "is it correct?" from "is it law?"** Rules carry `status` (verified) and `legal_status` (enacted/proposed); proposed values run only as named scenarios. | Tax law changes mid-project | dk-agents Rubrik, 6 Dec |
| P11 | **Descope by default; gate stretch work on the test of record.** | Research sized Rubrik's written scope at 20–30 h vs ~9 h available | dk-agents Rubrik, 6 Dec |

---

## 2. Architecture patterns (copy these)

| Pattern | What | Enforced by |
|---|---|---|
| **Ports and adapters + fitness functions** | `domain/` (pure) · `adapters/` (I/O) · `agents/` (LLM tasks) · `services/` · `cli` | `import-linter` contracts in CI and pre-commit, plus a pytest wrapper |
| **Single LLM gateway** | One module may import the SDK **and any agent SDK**. Pipeline: redacted input → cache → **budget reservation at worst case** → call → cost ledger (Decimal as string) → cache | Import contract with `allow_indirect_imports = true` (others may reach the API *through* it) |
| **Type-enforced redaction** | `RedactedText` can only be built by `redact()` (private construction token); the gateway rejects anything else | Runtime TypeError + test |
| **LLM modes** | `off` (default/CI) · `replay` (cache only; miss = error) · `record` · `live` | Tests run offline with a fake client |
| **Content-hash approvals** | Approval valid only for the exact bytes approved; log is append-only and hash-chained; decisions need an interactive TTY | Agents in Claude Code/Copilot can't approve their own work |
| **Content-addressed storage** | Raw inputs stored as `<sha256>.<ext>`, immutable; derived tables rebuildable; every output stamped with run id + code/rule/prompt versions | Reproducibility claim you can demo |
| **Projects couple by contract** | Versioned JSON Schema file both sides validate against; includes approval id, content hash, validity window | Contract tests both sides |
| **Thin skills over a CLI** | `SKILL.md` = when + which command + guardrails; logic lives in the tested package | Same skill runs in Claude Code and Copilot (both read `.claude/skills/`) |
| **Restricted subagents** | Agent SDK subagents get only custom in-process MCP tools (redacted text in, validated submissions out); no file/shell/web tools | Main prompt-injection defence for document agents |
| **Lineage you can export** | Keep an internal content-addressed graph; export W3C PROV-JSON for standards-literate evidence (OpenLineage is too coarse for line-level provenance) | `dk lineage export` |
| **Ledger in OTel GenAI names** | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, … so cost data can go to any OTel backend later | Ledger schema |
| **Reuse parsers, not their clients; keep raw** | Use maintained parsers (e.g. `ibflex`) pinned, as parsers only (its bundled client pointed at an outdated IBKR host); keep the raw input content-addressed so you can re-parse | Raw store |
| **Central-bank FX by default** | Store each rate with its source and the source file's hash; broker rates are a cross-check | `fx_rates` table |
| **Data outside the repo** | `DATA_DIR` points outside the repo folder; `data/` gitignored only as a fallback | Neither git nor any tool with repo access can reach it |

---

## 3. Agent and LLM design notes

| Note | Detail |
|---|---|
| Citations vs Structured Outputs | Claude's Citations API (verbatim quotes, guaranteed valid pointers) **can't be combined** with Structured Outputs in one request. Either parse citations from text, or use JSON + your own string-match validation. Decide by a timed spike. |
| Extract quotes, not values | Ask the model for field + verbatim quote + location; parse the value in code. A value without a matching quote doesn't exist. |
| LLM confidence isn't calibrated | Treat it as a routing signal; measure how often "≥0.9" is actually right. |
| Danish text tokenises worse | Budget estimates use ~3 chars/token. |
| Look for official synthetic examples first | Regulators often publish filled-in example documents (e.g. Sikkerhedsstyrelsen's example tilstandsrapport). They make a public, privacy-safe golden set without scraping. |
| Multi-agent is expensive | Anthropic reports agents use ~4× chat tokens and multi-agent ~15×; it pays off for parallel, read-only work. Use the fewest agents that make delegation real; make reviewers code where possible. |
| Agent SDKs can bypass your gateway | The Claude Agent SDK runs Claude Code as a subprocess, so an "only module X imports the API client" rule doesn't cover it. Put the SDK behind the gateway too; reserve its budget cap plus one response; reconcile reported cost. |
| Native PDF = unredacted pixels | Model PDF/vision input sends page images, which bypass text redaction. For personal documents: local text/OCR → redact → text only. |
| Cite by block IDs you control | Send text as custom-content blocks labelled `p{page}:l{line}`; ask for `{field, block_id, quote}`; validate in code. Works with structured output (unlike native citations) and with any model. |
| **Walk test** (from ICM, RinDig/icm-architect) | An agent with **no memory** must orient, act and report status from the repo files alone. Use it as a docs-quality check before calling a project "documented". |
| Evaluating external frameworks | Check fit against your principles before adopting (ICM: good for markdown-state workflows, wrong for tested numeric engines). "I evaluated X and chose Y because Z" is an interview asset. |

---

## 4. Testing and evaluation

| Practice | Detail |
|---|---|
| Tests first with **hand-derived** expected values | Never derive the expected value from the same source as the code, especially not from an LLM (§8, story 1). |
| Property tests (`hypothesis`) | Invariants: schedule sums to principal, FX round-trip, buy-then-sell empties the pool. |
| Negative tests for every guard | Break the rule on purpose (bad import, tracked data file, tampered log, non-TTY approval) and watch it fail. |
| Test in the real environment | A copied virtualenv with an editable install still points at the old source tree: checks pass falsely. |
| Eval vocabulary | 20–50 tasks with reference solutions; code graders first; capability vs regression suites; report pass@k **and** pass^k with trial counts (75 % per trial → pass^3 ≈ 42 %); read transcripts. |
| Evals ≠ tests | Tests run every commit, offline, free. Evals cost money and run deliberately with a budget. pass@k = at least one success in k; pass^k = all k succeed (what you need when you act on the output). |
| Seeded errors | Edit copies of documents so figures disagree; measure the detection rate. |

---

## 5. Security and privacy checklist (start of every project)

- [ ] `.env` for secrets, `SecretStr` in config, `.env.example` committed, nothing secret in logs (scrub URL tokens)
- [ ] Personal data in a `DATA_DIR` **outside** the repo; `data/` also gitignored; meta-test that fails if data is tracked
- [ ] Redaction before any API call, enforced by type
- [ ] **Never paste personal documents, CPR numbers, account numbers or e-mails into a chat** (claude.ai, Claude Code, Copilot). Prompts are data leaving the machine.
- [ ] Claude Code deny rules for data and `.env` in `.claude/settings.json`: defence in depth, not a guarantee (other tools can still read files)
- [ ] Only connect the folders an assistant needs; data folders stay unconnected
- [ ] Test fixtures synthetic only; e-mails on the reserved `.invalid` domain
- [ ] Pre-commit secret scan (gitleaks) **verified to run**; CI scans full history
- [ ] Read-only scopes for any external API; no write or order endpoints in the codebase
- [ ] Approval gate for anything advice-like or irreversible; agents can't approve

---

## 6. Tooling gotchas (Windows + Python)

| Symptom | Cause | Fix |
|---|---|---|
| `No .pre-commit-config.yaml file was found`, commit blocked | File saved without its leading dot (browsers drop it) | `git mv pre-commit-config.yaml .pre-commit-config.yaml` |
| `gitleaks` not found right after `winget install`, **even in a "new" window** | winget adds its folder to the user PATH, but a new tab in an already-running Windows Terminal or VS Code inherits the old environment (confirmed 5 Dec: the binary was in `%LOCALAPPDATA%\Microsoft\WinGet\Packages\…`) | Reload in place: `$env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")`, or fully quit the terminal app. Diagnose with `winget list --id <pkg>` + `Get-ChildItem … -Filter <exe>` |
| "LF will be replaced by CRLF" warnings | `core.autocrlf=true` on Windows | `.gitattributes` with `* text=auto eol=lf`, then `git add --renormalize .` |
| `git push`: "No configured push destination" | `git init` doesn't know about the GitHub repo | `git remote add origin <url>`, `git branch -M main`, `git push -u origin main` |
| A failed hook = nothing committed | Pre-commit aborts the commit | Check `git log` before assuming a commit exists |
| Remote/agent tools refuse `.pre-commit-config.yaml`, `.github/workflows/*`, `.claude/*` | Files that make tools run code are protected | Place them by hand: a good safeguard, not a bug |
| Hook versions drift from the project's | Pinned `rev:` per hook repo | Run ruff/import-linter as `language: system` hooks via `uv run` so `uv.lock` is the single source of truth |
| Started PowerShell in `C:\WINDOWS\system32` | Admin shell | Use a normal shell for dev work |
| Dotless `pre-commit-config.yaml` committed **again** (6 Dec); hooks ran from the old file, so the new mypy hook silently never ran | Browser download drops the dot; a new file name doesn't replace the old one | `Move-Item -Force pre-commit-config.yaml .pre-commit-config.yaml`; guard: meta-test asserting the dotted file exists, contains every expected hook, and no dotless copy exists |

---

## 7. Planning and scope

| Practice | Detail |
|---|---|
| Front-load **visible** evidence when applications are on rolling review | What exists on application day is what they see |
| MoSCoW with hour estimates and the total shown | Make "zero slack" visible before week 1, not in week 5 |
| A cut order agreed in advance | Plus a "never cut" list (tests of record, reviewer, approvals, evals) |
| One ADR per decision, with "Revisit if…" | Eneko drafts; Claude critiques. Accept/reject with one written reason |
| Walking skeleton first | One thin path through every shared component before any domain depth |
| Research before locking the plan | A focused research pass on 5 Dec found 5 gaps and freed ~6–8 h by reusing parts (parser library, one skills folder, one MCP server, demo instead of deploy). |
| "Demo, don't deploy" for breadth | Show a second platform (e.g. Copilot) with the same artefacts plus a written mapping, rather than a costly deployment. |
| Build what you'll use first | Andel vs ejer: build the track matching the real purchase; the other is additive later |

---

## 8. Interview stories (cross-project index)

| # | Story | Where | Proves |
|---|---|---|---|
| 1 | Claude computed 12,345,678 / 2,450 as 5,038.64; the Python test showed 5,039.05 → why numbers come from code | dk-agents, 5 Dec, `tests/unit/test_demo.py` | Matching AI to the right step; testing discipline |
| 3 | The handoff's tilstandsrapport scale (K0–K3/UN) had been replaced in Oct 2020; checking the primary source (Sikkerhedsstyrelsen) before encoding caught it | dk-agents, 5 Dec, `docs/domain/ejerlejlighed.md` | Governance: rules verified against primary sources, not memory |
| 2 | Three guards silently didn't run (pre-commit filename, gitleaks PATH, copied venv) until each was made to fail on purpose | dk-agents, 5 Dec | Governance that executes, not governance on paper |
| 4 | Rubrik numbers 66/38 vs 454/375/422 looked like a conflict; both were right for different depot types | dk-agents Rubrik, 6 Dec | Data readiness: context before conclusions |

---

## 9. Ideas backlog (not yet used)

| Idea | Source | Possible use |
|---|---|---|
| Walk test as a CI/doc check | ICM | dk-agents week 6; every future repo |
| Draw workspace/lineage as an interactive graph | ICM scripts | Evidence-graph visualisation for demos |
| Quote-against-source checker as a reusable script | ICM, dk-agents | Shared skill for any document project |
| promptfoo with the Agent SDK provider | Research 5 Dec | Scheduled live agent evals with a budget cap |
| Azure Document Intelligence on public docs | Research 5 Dec | Cheap, privacy-safe Azure hands-on |
