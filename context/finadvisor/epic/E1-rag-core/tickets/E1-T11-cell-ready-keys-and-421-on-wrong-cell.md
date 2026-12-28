---
key: "E1-T11"
title: "Add cell-ready id keys and 421 on wrong cell"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "done"
depends_on: ["E1-T4"]
arch_refs: ["deep-dive/05-data-model-and-storage.md#57-tenancy-overlay-d10-d27","deep-dive/05-data-model-and-storage.md#53-tables","decision-logs.md#adr-049"]
issue: {"repo":"Keshav0375/FinAdvisor","number":386,"id":7043466029,"node_id":"I_kwDOSfd6OM8AAAABo9LDLQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/386"}
branch: "feat/E1-T11-cell-ready-keys"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/468"
updated: "2026-12-24"
---
## Summary
New ids carry the `cell_id` prefix, and the principal middleware returns 421 with an empty DB query log when `tenants.home_cell` is not the running cell.

## Description
Quote 5.7: "One cell `use1-a`; keys carry `cell_id`; `tenants.home_cell`; principal middleware returns 421 on mismatch; the signed directory is a static signed JSON in the repo; no tenant-move runtime, no multi-login." 5.3: "Ids are UUIDv7 or ULID with the `cell_id` prefix where cell-ready (D27)."

Build:
- `backend/src/ids.py`: `new_id(cell_id=HOME_CELL) -> str` = `<cell_id>_<ULID>` (ULID chosen, time-sortable); `parse_id(s) -> (cell_id, ulid)`; `HOME_CELL=use1-a` config. Used for new chunk, message, turn and conversation ids; stored as text-castable per E1-T2 column types (if E1-T2 used `uuid` columns, use UUIDv7 with the cell encoded in the `cells.json` directory and say so; ASSUMPTION, reported as a question).
- Static directory `backend/src/cells/directory.json` (`{"use1-a": {...}}`) with a detached signature file and a loader that verifies the signature (Ed25519 public key in repo) at startup and refuses on a bad signature.
- In the principal dependency of E1-T4: after loading the tenant, if `tenants.home_cell != HOME_CELL`, raise HTTP 421 `WRONG_CELL` before any further query (the tenant lookup is the only query; no content query runs).

Out of scope: tenant move, directory service, second cell, multi-login.

## Acceptance criteria
- [ ] Given `new_id()`, then it starts with `use1-a_`, parses back, and 1000 ids generated in sequence sort in creation order: `backend/tests/unit/test_ids.py::test_prefix_and_sortable`.
- [ ] Given a valid token for a tenant whose `home_cell='use1-b'`, when calling a protected route, then 421 `WRONG_CELL` and the DB query log shows only the tenant lookup (0 queries on content tables): `backend/tests/integration/test_wrong_cell.py::test_421_with_empty_query_log`.
- [ ] Given a directory file with a tampered byte, when loaded, then startup raises `DirectoryInvalid`; the committed file loads: `backend/tests/unit/test_cell_directory.py::test_signature_checked`.
- [ ] Given a tenant on `use1-a`, then the request passes (200 on a stub route): `test_wrong_cell.py::test_home_cell_passes`.
