# Approvals anchor

The approval log (outside the repo) is hash-chained. A chain catches an edited or deleted entry,
but not a rewrite of the whole log or a shortened one. Each line below records the log's size and
the hash of its last entry; because these lines live in git history, a later rewrite can't match
them (ADR-0007). Hashes only: nothing personal.

Add one weekly with `uv run dk approve anchor`, then commit. `uv run dk approve verify` checks the
log against the latest line.

> Format: `<date> <entry count> <sha256 of that entry>`
2026-12-19 2 3d17bc7ec5f9ff03eebe356b9421c602d0d408c4191f1f002a72e67de10e2993
