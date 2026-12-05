# Week 1 review: gateway, redaction, evidence, approvals, demo

Claude built these modules on Sat 5 Dec. Your Thu and Fri blocks are **active review**: read the code and answer the questions **in writing, before running anything**, then check yourself by running or breaking it. Reading without answering doesn't count as a block.

Exit criterion for each block: every question answered in `learning-log.md` (one row per concept), and at least one change you'd make, written as a GitHub issue or a code comment.

---

## Thursday (1 h): the LLM gateway + redaction
Files: `src/dk_agents/shared/llm/gateway.py`, `ledger.py`, `shared/redact/__init__.py`, `tests/unit/test_gateway.py`, `test_redact.py`

**Live-call task (20 min):** fill in `model_explain` and its `[pricing]` entry in `config.toml` from Anthropic's models and pricing pages (record the date). Put your key in `.env`, then run:
```powershell
$env:LLM_MODE="live"; uv run dk demo
```
Open `data/logs/llm_calls.jsonl`. **Done when:** one ledger line shows a real € cost. Run it again: the second call should be a free cache hit.

**Questions (answer first, then verify):**
1. Why does the gateway reserve the budget at *worst case* (estimated input + `max_tokens`) instead of checking spend after the call? Construct a case where checking afterwards overshoots the cap.
2. `RedactedText` raises if you construct it directly. What does that protect against that a code-review rule ("always call redact first") doesn't?
3. Why are costs stored as strings in the ledger, not floats?
4. In `replay` mode a cache miss is an error, not a live call. Why does that matter for CI?
5. Find one thing redaction v0 would miss in a real GF referat. (Hint: names.) Which week fixes it?

**Break it (10 min):** temporarily add `import anthropic` to `src/dk_agents/rubrik/domain/__init__.py` and run `uv run lint-imports`. Which contract breaks, and why does C1 *not* forbid `anthropic` itself?

---

## Friday (1 h): evidence, rendering, approvals, the demo
Files: `shared/domain/evidence.py`, `shared/report/render.py`, `evidence_pack.py`, `shared/approval/`, `src/dk_agents/demo.py`

**Run the full gate (15 min):**
```powershell
uv run dk demo                                   # prints the approval id
uv run dk demo --export                          # must be BLOCKED
uv run dk approve decide <id> --decision approve # you, in your own terminal
uv run dk demo --export                          # now it exports
```
Then change one character of the sample text in `demo.py`, re-run `dk demo --export`, and explain what happens. Revert afterwards.

**Questions:**
1. Why are a calculation's parents part of its evidence id?
2. Why is a `rule_ref` leaf "not grounded"? When will that rule need refining (hint: a tax line = source rows + a threshold rule)?
3. `unreferenced_digits` allows 4-digit years. Name one false negative this creates and one false positive the current regex still has.
4. Why must `decide` need a TTY, given that agents run in Claude Code and Copilot?
5. Open `data/approvals/log.jsonl`, flip `"reject"` to `"approve"` by hand, and run `uv run dk approve verify`. What does the hash chain prove, and what doesn't it prove? (Hint: could someone rewrite the whole file?)

**Feynman (Sunday, 3 sentences aloud):** *Why does the LLM never write a number in a report, and how does the code make that true?* Use the 5,038.64 → 5,039.05 story in the learning log.
