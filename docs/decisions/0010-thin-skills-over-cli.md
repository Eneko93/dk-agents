# ADR-0010 — Agent Skills are thin wrappers over the `dk` CLI

**Status** Accepted, with a revisit trigger · **Date** 2026-12-04 · **Accepted by Eneko on** 2026-12-07

**Eneko's reason:** A thin wrapper over the `dk` CLI lets the same skill run unchanged in Claude Code and Copilot, as the target role asks, while all logic stays tested in one place.

## Context
Skills must run in Claude Code and GitHub Copilot (portability demo). GitHub and VS Code docs confirm Copilot reads project skills from `.github/skills/`, `.claude/skills/` and `.agents/skills/`. If skills carry their own logic in `scripts/`, the logic gets duplicated and untested.

## Decision
- One location: `.claude/skills/<name>/`.
- `SKILL.md` = when to use + exact `dk` commands + how to read outputs + guardrails. Frontmatter limited to portable `name` and `description`.
- `scripts/` contain only one-line wrappers (`uv run dk …`). All logic lives in `src/dk_agents/`, tested there.
- `references/` hold rule summaries with sources; `tests/` hold example input → expected CLI output (run by pytest).
- Root `CLAUDE.md` and `AGENTS.md` carry the engineering rules for both hosts.

## Research update (5 Dec)
5–6 skills, not 8: `dk-ingest-ibkr`, `dk-tax-report`, `dk-explain-figure`, `dk-boligtjek-run`, `dk-monthly-cost`, `dk-approve-status` (status only). Spec limits: `name` kebab-case 1–64 chars matching the directory; `description` ≤1024 chars; body ≤500 lines; references one level deep; avoid Claude-only fields. Validate with `skills-ref validate` in CI; run 2–3 prompts with and without each skill.

## Revisit trigger (added 2026-12-07)
GitHub confirms Copilot picks up skills from `.claude/skills/`, but some Copilot guidance lists it as a legacy location (Copilot's own default is `.github/skills/`). **If Copilot drops `.claude/skills/`, move the skills to `.agents/skills/`** and re-run the portability smoke test. `.claude/` is a protected path for remote tools, so skill files are placed by Eneko.

## Consequences
- ✅ "Reused unchanged across hosts" is literally true. The metric "shared skills reused unchanged" is countable.
- ✅ Skill behaviour is covered by package tests.
- ⚠️ Hosts must be able to run `uv`. Document it in the README.
