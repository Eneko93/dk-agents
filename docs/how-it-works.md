# How dk-agents works (week 1)

A plain-language tour of the code that exists today: what each part does, how data flows through it, which command runs it, and how to debug it. For the *why*, see `architecture.md` and `decisions/`; for the rules, `rules.md`.

---

## 1. The big picture

```
 your PDF / statement        (DATA_DIR, outside the repo)
        │
        ▼
 ① read locally ──▶ ② redact ──▶ ③ you sign off the diff ──▶ ④ gateway / agent runner ──▶ Claude
   (reader.py)       (redact/)     (dk redact diff +            (budget check, ledger,
                                    dk approve decide)           cache, least privilege)
        │
        ▼
 ⑤ code computes numbers ──▶ ⑥ evidence graph ──▶ ⑦ report renderer ──▶ ⑧ approval ──▶ export
   (Python, Decimal)          (every figure        (inserts values;       (bound to the
                               traces to a source)  LLM never writes       exact content)
                                                    numbers)
```

Three ideas hold it together:
1. **The model never sees raw personal data.** Everything sent goes through redaction first, and the code won't accept anything else.
2. **The model never produces a number.** Code computes; the model only writes text that *refers* to values.
3. **Nothing leaves without a human.** Approvals are tied to the exact bytes you approved, and only a human in a terminal can give them.

---

## 2. The parts, one by one

| Part | File(s) | What it does | How it works | Debug it with |
|---|---|---|---|---|
| **Settings** | `shared/config.py` | One place for every setting and file path | Reads `config.toml`, then `.env`, then environment variables (the later one wins). Secrets are hidden in `repr()`. Paths like `ledger_path` and `approvals_path` all derive from `DATA_DIR`. | `uv run python -c "from dk_agents.shared.config import Settings; print(Settings())"` (secrets show as `**********`) |
| **PDF reader** | `shared/docs/reader.py` | PDF → lines with IDs like `p3:l12` | PyMuPDF reads each page's text and line positions. A page with almost no text is treated as a scan: OCR'd with `ocrmypdf -l dan` if installed, otherwise marked `needs_ocr` with the reason. | `dk redact diff file.pdf --no-ner` shows line counts and pages needing OCR |
| **Redaction** | `shared/redact/__init__.py` | Replaces personal data with placeholders like `[PERSON_1]` | Regex for CPR, IBAN, account numbers, phone numbers, e-mails and addresses (with context, so amounts aren't touched). Names come from role words ("Sælger:", "Dirigent:"), your names list, and optional local NER. The same value always gets the same placeholder within a document. `RedactedText` can only be created here. | `dk redact diff file.pdf` in your terminal shows original → redacted per line |
| **NER (optional)** | `shared/redact/ner.py` | Finds person names locally | Tries DaCy, then spaCy's Danish model, then reports "no NER". Never crashes. | The diff's "Names:" line says which detector ran |
| **Redaction sign-off** | `shared/redact/cli.py`, `signoff.py` | The human check before anything is sent | `dk redact diff --request-approval` creates a request bound to the hash of the redacted content. Originals are shown only to a real terminal, never to an agent or a pipe. `assert_signed_off()` blocks sending without approval. | `dk approve list` |
| **Budget** | `shared/llm/budget.py` | Keeps spend under the monthly cap | Before a call: refuse prompts over `max_prompt_tokens` (100k), estimate the **worst case** (input estimate + maximum output, or the agent's cap + one response), convert to EUR, add this month's spend from the ledger, refuse if over the cap. | The refusal message shows spent, worst case and cap |
| **Cost ledger** | `shared/llm/ledger.py` | One JSON line per call or agent run | Appends to `DATA_DIR/logs/llm_calls.jsonl`, with field names from the OpenTelemetry GenAI conventions (`gen_ai.request.model`, `gen_ai.usage.input_tokens`) plus `dk.cost_eur` and friends. Costs are strings (exact decimals). `dk.cost_source` says how trustworthy a cost is: `api_usage` (from the API's token counts), `sdk_estimate` (Agent SDK, computed on your machine: compare with the console monthly) or `reserved_worst_case` (a run that returned nothing). | Open the file; each line is one call |
| **Gateway** | `shared/llm/gateway.py` | The only way to make a plain Claude call | Checks the input is redacted → checks the mode (`off` / `replay` / `record` / `live`) → returns a cached answer if one exists (free; a corrupt cache file counts as a miss) → reserves the budget → calls the API → logs cost → caches the answer. | `dk -v demo` shows an `llm.call` log line with model, cache hit and cost |
| **Agent runner** | `shared/llm/agent_runner.py` | The only way to run a Claude Agent SDK agent | The SDK runs Claude Code as a separate process, so the runner reserves budget first and records cost afterwards from the SDK's own report. Least privilege: no built-in file/shell/web tools, only our tools (others are refused), no settings loaded from disk. Every tool call and subagent transcript is recorded. If no result comes back, the reserved worst case is logged as cost. | `dk -v ...` shows `agent.start` / `agent.end` with cost, tool calls and denied tools |
| **Evidence graph** | `shared/domain/evidence.py` | Remembers where every figure came from | Each piece of evidence (a document quote, a calculation, a rule, a human decision) gets an ID from a hash of its content. A figure is "grounded" only if every path back ends at a source. | `data/demo/evidence_pack.md` shows the tree for each figure |
| **Renderer** | `shared/report/render.py` | Puts numbers into text | Text contains `{{ev:<id>}}`; the renderer swaps in the formatted value, refusing unknown or ungrounded references. `unreferenced_digits()` flags any number written directly in model prose. | A `RenderError` names the bad reference |
| **Evidence pack** | `shared/report/evidence_pack.py` | Reviewer-ready lineage | Walks the graph for each figure and writes Markdown: figure → calculation → source quote. | Read the pack next to the report |
| **Approvals** | `shared/approval/__init__.py`, `cli.py` | Human sign-off that can't be faked | Each request stores the sha256 of the exact content. Each log line includes the previous line's hash, so editing the file breaks the chain. Exporters call `assert_approved()`, which only passes for the same content, and export the approved bytes themselves (never a rebuilt copy). Every decision needs a reason. Weekly, `dk approve anchor` writes the log's size and last hash to `docs/approvals-anchor.md`; once committed, git history catches a rewritten or shortened log. | `dk approve verify` checks the chain and the latest anchor; `dk approve list` shows pending items |
| **CLI support** | `shared/cli_support.py`, `shared/log.py` | Safe, debuggable commands | Every command app hides local variables in tracebacks (they could contain document text). Expected errors become one-line messages; real bugs keep their traceback. Logs go to stderr with secrets masked. | `-v` / `-vv` for more logs; `--debug` for tracebacks; `--log-json` for JSON logs |
| **Demo** | `demo.py` | The walking skeleton | Runs one synthetic page through every step above: redact → quote check → evidence → (optional) model sentence → render → evidence pack → approval → export. | `dk demo`, then `dk demo --export` |

---

## 3. Commands you'll use

| Command | What happens |
|---|---|
| `uv run dk demo` | Builds the synthetic report and evidence pack in `DATA_DIR/demo/` and requests approval |
| `uv run dk demo --export` | Copies the report file to `exported/`, only if those exact bytes were approved; otherwise a one-line error. Edit one word of the report and it's blocked |
| `uv run dk redact diff <pdf>` | Shows what will be redacted. Add `--request-approval` to create a sign-off request, `--no-ner` to skip name detection, `--names-file` for your own list |
| `uv run dk approve list` | Pending approvals |
| `uv run dk approve decide <id> --decision approve --reason "..."` | Records your decision (terminal only; you type a confirmation code) |
| `uv run dk approve verify` | Checks the approval log hasn't been edited, and matches the latest committed anchor |
| `uv run dk approve anchor` | Weekly: appends the log's size and last hash to `docs/approvals-anchor.md`; then commit it |
| `uv run dk -v <command>` · `--debug` · `--log-json` | More logs · full tracebacks · machine-readable logs |

---

## 4. The checks (what runs before every commit and in CI)

| Check | Command | What it catches |
|---|---|---|
| Lint | `uv run ruff check .` | Bugs, unsafe patterns (bandit rules), unclear code, `print()` instead of logging, commented-out code |
| Format | `uv run ruff format --check .` | Inconsistent style |
| Types | `uv run mypy` | Wrong types in `src/` (strict mode: every function typed) |
| Architecture | `uv run lint-imports` | Domain code importing I/O or the LLM; Rubrik ↔ Boligtjek imports; any import of `anthropic` / `claude_agent_sdk` outside the gateway |
| Tests | `uv run pytest -q` | Behaviour (190+ tests), including meta-tests: no files under `data/` tracked, no `.env` tracked, no CPR-like numbers or real e-mails in the repo |
| Secrets | gitleaks (pre-commit + CI) | API keys or tokens in staged files and full history |

All of these must pass before a commit is accepted (pre-commit) and on GitHub (CI).

---

## 5. When something goes wrong

| Symptom | Likely cause | What to do |
|---|---|---|
| `Error: llm_mode is 'off'` | Default setting; no API calls allowed | `$env:LLM_MODE="live"` for this shell |
| `Error: model_explain is not set` / `No price for ...` | `config.toml` missing a model or price | Fill both from Anthropic's models and pricing pages |
| `Error: Refused: spent €… worst case €… cap €…` | Monthly cap would be exceeded | Check the ledger; raise `monthly_budget_eur` deliberately or wait |
| `Error: No approval for this exact …` | Not approved, or the content changed since approval | `dk approve list`; re-run the step to create a request for the new content |
| `Error: Approval log … line N` | The log was edited or corrupted | `dk approve verify`; restore the file from backup |
| `Pages needing OCR` in the diff | Scanned pages and no `ocrmypdf` | Install ocrmypdf with Danish Tesseract, or accept that those pages are skipped |
| "No NER installed" | Optional DaCy not installed | `uv sync --extra ner` (large) or rely on role words, your names list and the diff |
| Any other traceback | A real bug | Re-run with `--debug`, read the last frame, and add a failing test before fixing |
