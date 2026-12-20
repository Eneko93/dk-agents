# ADR-0007 — Approvals bind to content, are tamper-evident, and need a human terminal

**Status** Accepted, with its limits written down · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** I accept the friction in exchange for approvals that can't be silently changed and a log where every decision is recorded.

## Context
Advice-like or irreversible outputs (rubrik sheet, funding plan, final listing report) must stop at a gate. Two failure modes matter: (1) an output changes after approval but still counts as approved; (2) an agent running in Claude Code or Copilot "approves" its own output through the shell.

## Decision
- `ApprovalRequest` carries `content_sha256` of the exact artifact. Exporters use `@requires_approval(item_type)` and succeed only if an `approve` decision exists **for that hash**.
- The log (`data/approvals/log.jsonl`) is append-only and **hash-chained**. `dk approve verify` validates the chain.
- `dk approve decide` requires an **interactive TTY** and a typed confirmation. Non-interactive shells (agent tool calls) can `list` / `show` but not decide.
- Decision types: approve, edit (with value and reason → `HumanDecision` evidence), reject.

## Limits and mitigations (added 2026-12-07)
The log is **tamper-evident, not tamper-proof**: it detects changes; it can't prevent them.
1. **Whole-log rewrite.** A hash chain detects edits to individual entries, but someone able to rewrite the whole file can recompute every hash. **Mitigation:** once a week, commit the chain head hash and entry count to the repo (`docs/approvals-anchor.md`); GitHub's history is then an external anchor a rewrite can't match. Hashes reveal nothing personal.
2. **Faked terminal.** A process can deliberately allocate a pseudo-terminal, so the TTY check stops accidental or casual self-approval by agent tool calls, not a determined attacker. **Mitigation:** `dk approve decide` is also denied in `.claude/settings.json` (Eneko places this protected file by hand).
3. **Truncation.** Every prefix of a valid chain is valid, so a shortened log passes `verify` on its own; the weekly anchor (hash **and** count) catches it.

**Built (19 Dec):** `dk approve anchor` appends `<date> <count> <head hash>` to `docs/approvals-anchor.md` (commit it weekly); `dk approve verify` checks the chain and the latest anchor. Tests cover truncation and full rewrite. Exporters export the approved bytes, never a rebuilt copy (the demo previously rebuilt the report, so an export in a different LLM mode failed: found on the first live run).

## Alternatives
- *Boolean `approved` flag in a table*: no binding to content; easy to flip.
- *Signing with a key*: stronger, but key management is overkill here.

## Consequences
- ✅ Demonstrable governance: edit one number → export blocked → re-approval required.
- ✅ Agents structurally can't approve their own work.
- ⚠️ Approvals happen in a separate terminal window: slight friction, on purpose.
