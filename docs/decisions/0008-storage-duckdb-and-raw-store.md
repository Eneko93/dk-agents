# ADR-0008 — Storage: immutable raw store, one DuckDB per project, stamped runs

**Status** Proposed · **Date** 2026-12-04 · **Accepted by Eneko on** ____

## Context
Inputs are files (Flex XML, Saxo exports, PDFs). Outputs must be reproducible and traceable to those exact bytes. The two projects must be demoable independently.

## Decision
- **Raw store:** `data/<project>/raw/<sha256>.<ext>` + `manifest.jsonl`. Immutable; re-ingest is idempotent.
- **DuckDB per project** (`rubrik.duckdb`, `boligtjek.duckdb`). Derived tables are **rebuildable** from raw (`dk <project> rebuild`). Numbered SQL migrations + `schema_version`.
- **Runs table** stamps every output with code version (git sha + dirty flag), rule versions, prompt versions and input hashes.
- Shared evidence/lineage/approval table definitions come from `shared/store/migrations`, instantiated in each DB.

## Alternatives
- *One DuckDB with schemas*: simpler joins, but couples the projects and complicates sanitised demos.
- *SQLite*: fine, but DuckDB is better for analytical queries over pandas/Arrow and reads CSV/Parquet directly.

## Consequences
- ✅ "Rebuild from raw" is a strong reproducibility claim and a cheap test.
- ⚠️ Cross-project comparison needs file-level contracts only (ADR-0013), which is intended.
