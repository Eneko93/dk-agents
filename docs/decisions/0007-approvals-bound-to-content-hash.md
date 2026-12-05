# ADR-0007 — Approvals bind to content, are tamper-evident, and need a human terminal

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Advice-like or irreversible outputs (rubrik sheet, funding plan, final listing report) must stop at a gate. Two failure modes matter: (1) an output changes after approval but still counts as approved; (2) an agent running in Claude Code or Copilot "approves" its own output through the shell.

## Decision
- `ApprovalRequest` carries `content_sha256` of the exact artifact. Exporters use `@requires_approval(item_type)` and succeed only if an `approve` decision exists **for that hash**.
- The log (`data/approvals/log.jsonl`) is append-only and **hash-chained**. `dk approve verify` validates the chain.
- `dk approve decide` requires an **interactive TTY** and a typed confirmation. Non-interactive shells (agent tool calls) can `list` / `show` but not decide.
- Decision types: approve, edit (with value and reason → `HumanDecision` evidence), reject.

## Alternatives
- *Boolean `approved` flag in a table*: no binding to content; easy to flip.
- *Signing with a key*: stronger, but key management is overkill here.

## Consequences
- ✅ Demonstrable governance: edit one number → export blocked → re-approval required.
- ✅ Agents structurally can't approve their own work.
- ⚠️ Approvals happen in a separate terminal window: slight friction, on purpose.
