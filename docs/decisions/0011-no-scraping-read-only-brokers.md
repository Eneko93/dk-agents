# ADR-0011 — No portal scraping; read-only broker access

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Listing portals (Boligsiden, Boliga) have terms of use; broker APIs can place orders. The projects are personal decision aids and portfolio pieces. Either kind of misstep would undermine both.

## Decision
- Boligtjek takes documents **only** from Eneko's folders (`data/boligtjek/listings/<id>/`). No HTTP to listing portals anywhere in the code.
- Broker access is read-only: IBKR Flex Web Service (statements only); Saxo exports, or OpenAPI read endpoints if granted.
- No order, trade or transfer endpoint exists in the codebase. A test greps for known order paths and fails if found.

## Consequences
- ✅ Clean story for the public repo and interviews.
- ⚠️ Listing data entry is manual (dropping PDFs in a folder). That's acceptable at this volume.
