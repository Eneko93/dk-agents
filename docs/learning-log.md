# Learning log — dk-agents

One row per concept, written at the end of the block where it was used. Recall 2–3 rows cold each Sunday; re-space any you miss.

| Date | Concept | What it is (≤3 lines) | Why it matters for the job | Common mistake | Applied in | Recall question | Recalled on (✔/✘) |
|---|---|---|---|---|---|---|---|
| 2026-12-04 | Workflow vs agent | A workflow follows a code-defined path with LLM steps; an agent decides its own steps and tool calls. | AIP asks for multi-agent work *and* for matching AI to the right process step. Knowing when not to use agents is the senior signal. | Calling every LLM call an "agent"; adding agents where a lookup table would do. | ADR-0002 | Which parts of Rubrik and Boligtjek are workflows, which are agents, and why? | |
| 2026-12-05 | **Interview story #1 (LLM computed a number wrong)** | While writing the demo test, Claude worked out 12,345,678 / 2,450 in its head as 5,038.64. The real value is 5,039.05. The test, running the actual Python calculation, failed and caught it. | The handoff's "failure moment": proof that an LLM's arithmetic is plausible-looking but wrong, and why numbers come from code and tests (ADR-0001). | Trusting a number because it "looks right"; writing expected test values from the same source that produced the code. | `tests/unit/test_demo.py` | Tell the story in 3 sentences: what was wrong, what caught it, what rule it justifies. | |
| 2026-12-05 | Tracebacks can leak data | Typer's default rich tracebacks print local variables. In `dk redact diff` those locals include original document lines (names); if an agent runs the command, they'd enter its context. Fix: `pretty_exceptions_show_locals=False` on every app, plus a test. | Privacy has to hold on the error path too, not just the happy path. Found in a pre-push review. | Assuming error output is "just for the developer". | `shared/cli_support.py` | Name two places personal data could leak besides the API call itself. | |
| 2026-12-05 | Strict typing + one error base | `mypy --strict` on `src/` caught 14 real mismatches (untyped SDK hooks, an untyped client, untyped returns). All expected failures inherit `DkError`, so the CLI shows one clean line while real bugs keep their traceback. | Readable, debuggable code that a reviewer can trust: typed boundaries and predictable error output. | Silencing type errors with `# type: ignore` instead of fixing the boundary. | `pyproject.toml`, `errors.py` | Why does `friendly_errors` catch `DkError` but not `Exception`? | |
| 2026-12-05 | Agent SDKs can bypass your gateway | The Claude Agent SDK runs the Claude Code binary as a subprocess; its spend never touches our `anthropic` import, and `max_budget_usd` defaults to no limit and is checked after each response. The runner reserves cap + one response, runs with no built-in tools, only our MCP tools, no settings from disk, and a deny-by-default permission callback, then reconciles `total_cost_usd`. | "Multi-agent setups" with governance an interviewer can probe: least privilege and bounded cost are designed in, not hoped for. | Assuming an import contract on one SDK covers every path to the API; trusting a framework's budget default. | `shared/llm/agent_runner.py` | Why does the runner reserve *more* than `max_budget_usd`, and what does it log if no result arrives? | |
| 2026-12-05 | Redaction diff, TTY-only originals | `dk redact diff` shows original → redacted per line, but prints originals only to a human terminal; agents and pipes see redacted text only. The approval binds to the hash of the exact redacted content, and `assert_signed_off` blocks sending without it. | Human oversight placed where the privacy risk is: before the first API call per document. | Printing originals in a command an agent can run (its output becomes model input). | `shared/redact/cli.py`, `signoff.py` | Why must the command behave differently in a terminal vs a pipe? | |
| 2026-12-05 | **Interview story #2 (a rule changed)** | The handoff said tilstandsrapporter use K0–K3/UN. Checking Sikkerhedsstyrelsen's guidance showed that scale was replaced on 1 Oct 2020 by colours (grå/gul/rød + mulige skader). With 6-month validity, no current report uses K-grades. | The handoff's "governance catch": rules live in versioned files with sources, and a draft rule can't run in production until verified. | Encoding a domain fact from memory or from a secondary summary (even a careful handoff). | `docs/domain/ejerlejlighed.md` | Which scale replaced K0–K3/UN, when, and how did the project catch it? | |
| 2026-12-05 | Budget reservation at worst case | Before each call: estimated input + `max_tokens` output, priced, must fit under the monthly cap. Actual cost is logged after. | "Keeps delivering after launch": cost control that can't overshoot; cost per run as a metric. | Checking spend only after a call; letting unpriced models through. | `shared/llm/gateway.py` | Why can't a single call push spend over the cap? | |
| 2026-12-05 | Type-enforced redaction | `RedactedText` can only be built by `redact()`; the gateway rejects anything else. | Data protection by construction, not by convention (OWASP LLM02). | Relying on "remember to redact"; redacting so aggressively that amounts are eaten (a CPR regex without date checks). | `shared/redact/` | What does the private construction token prevent? | |
| 2026-12-05 | Content-hash approvals + hash chain | An approval is valid only for the exact bytes approved; each log line includes the previous line's hash. | Human oversight that survives edits: change one number and the approval no longer applies. | Approving "the report" (a name) instead of a specific version; believing a hash chain stops someone rewriting the whole file (it doesn't, it only detects partial edits). | `shared/approval/` | What does the chain prove and not prove? | |
| 2026-12-05 | Pre-commit config must be named exactly | `.pre-commit-config.yaml` with the leading dot. Without it, hooks never run, and the first commit went in without a secret scan. | Governance only counts if it actually executes; verify a control by watching it fail once. | Assuming "everything passed" means the hooks ran. | repo root | How would you prove the secret scan is active? | |
| 2026-12-05 | Architecture fitness functions (import-linter) | Import rules checked automatically ("domain may not import adapters"; "rubrik ↮ boligtjek"). A violation fails the commit and CI, like a failing test. | Turns "the LLM never computes money" into a guarantee in the code structure, which is exactly the kind of governance claim AIP will probe. | Writing the rule only in a README; or testing it in a copied venv that still points at the old source tree (it silently passes; this happened on 5 Dec). | `pyproject.toml` `[tool.importlinter]`, `tests/meta/` | Which contract breaks if `rubrik/domain/pools.py` imports `shared.llm`, and why is that the important one? | |
| 2026-12-04 | Citations vs structured outputs | Citations return verbatim cited text with its location in a document; structured outputs force JSON matching a schema. They can't be combined in one request. | Every extracted fact must carry a verifiable quote (governance, misinformation risk). | Asking the model to "include a quote" and never checking the quote exists. | ADR-0004 | What does each feature guarantee, and how would you get both properties anyway? | |

---

## Reading recall answers

<!-- After each reading: the 3 questions from plan.md §7, answered from memory the next morning. -->

### Building effective agents — answered on ____
1.
2.
3.

---

## Interview stories (fill in week 6: one per handoff §2A requirement)

| Requirement | Situation | Decision | Evidence (file / metric) |
|---|---|---|---|
| Hands-on end-to-end AI in Claude | | | |
| Hands-on with Copilot | | | |
| Multi-agent setups | | | |
| Shared professional skills | | | |
| Matching AI to processes | | | |
| Data readiness and governance | | | |
| Security, data protection, human oversight | | | |
| Solutions in active use, measured value | | | |
| Keeps delivering after launch | | | |
| Data pipelines / data products | | | |
| Explaining to non-technical people | | | |
