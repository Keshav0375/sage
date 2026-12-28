---
key: "E8-T8"
title: "Replay erasures from S3 after a database restore"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E7-T24", "E8-T7"]
arch_refs: ["deep-dive/05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047", "deep-dive/07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery", "deep-dive/09-observability.md#96-health", "decision-logs.md#adr-065-recovery-backups-and-erasure-replay"]
issue: {"repo":"Keshav0375/FinAdvisor","number":493,"id":7315808641,"node_id":"I_kwDOSfd6OM8AAAABtA5hgQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/493"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
After a database restore, an operator run-task replays the newer erasure tombstones, and `/readyz` stays red until it is done.

## Description
For: prod profile. The demo works without it: the demo has no backups and is rebuilt, not restored.

Why: "a tombstone (hashes and ids only) is written **before** erasing, to `erasure/tombstones/` in the persist bucket of the same account (versioned; it stays when an environment is destroyed). After a restore the operator starts the replay run-task for the newer tombstones; `/readyz` stays red until done" (07 7.0). A restore brings back erased rows and loses their `erasure_ledger` rows.

Files:
- New `backend/src/erasure/replay.py` (`python -m src.erasure replay --since <restore point, ISO 8601 UTC>`), next to `erase.py` of E7-T24.
- Change `backend/src/api/probes.py` (give `replay_running()` of E8-T7 its real body), `backend/src/config.py`, `.env.example`.
- New tests `backend/tests/integration/test_erasure_replay.py`.

Replay, as `fa_worker`, one tenant at a time with `app.tenant_id` set:
1. List the tombstones with `requested_at` >= `--since` (the tombstone format is E7-T24's).
2. For each one: insert the `erasure_ledger` row if missing; find the document by its id, or by the salted hash of `doc_key`; run the E7-T24 erase steps (rows, `cache.purge` row, S3 objects) and probe, which writes the `erasure_proof` row. A document that is already gone still gets its ledger row and S3 check.
3. Only when every tombstone passed, write the marker `erasure/replay-done/<restore point>` in the persist bucket and exit 0. Else exit 1, no marker. A rerun is safe.

The worker must be running: it does the Valkey purge that the probe waits for.

`/readyz` (ASSUMPTION: the arch does not say how the api knows): setting `ERASURE_REPLAY_SINCE`, default empty (no check). E8-T7 has the `erasure_replay` check and calls `replay_running()`. It returns true when the setting is set and the marker for that value does not exist, so `/readyz` is 503. The operator sets the value on the restored environment before traffic is switched. An S3 read error also gives 503. The api task role needs read on `erasure/replay-done/` (role: E8-T13; setting in the prod service: E8-T15).

Grants: `fa_worker` needs SELECT on `erasure_ledger` ("SELECT on `erasure_ledger` (E8-T8)", 05 5.4). E7-T24 adds it for its write guard; add it here only if it is missing.

Out of scope: the restore itself and the drill (E8-T22), Terraform (the `erasure-replay` task definition and roles are E8-T13), backup settings (E8-T12).

Live run: E9-T9.

## Tests
- Unit: none. Replay needs Postgres, Valkey and S3, so the integration tests cover it.
- Integration: `backend/tests/integration/test_erasure_replay.py` (compose Postgres and Valkey, moto S3)

## Acceptance criteria
- [ ] Given a database copy taken before an erasure, then restored, when replay runs with `--since` the copy time, then the subject has 0 rows in every table and one `erasure_proof` row exists (`backend/tests/integration/test_erasure_replay.py::test_replay_after_restore`, moto S3, compose Postgres and Valkey).
- [ ] Given tombstones older and newer than `--since`, then only the newer ones are replayed (`test_erasure_replay.py::test_only_newer_tombstones`).
- [ ] Given a replay that stops half way, then no marker exists; a rerun finishes, writes the marker and one proof row per tombstone (`test_erasure_replay.py::test_rerun_is_safe`).
- [ ] Given `ERASURE_REPLAY_SINCE` set and no marker, then `/readyz` is 503 and names `erasure_replay`; with the marker it is 200; with the setting empty no S3 call is made (`test_erasure_replay.py::test_readyz_red_until_done`).
- [ ] Given `ERASURE_REPLAY_SINCE` set and an S3 stub that fails the marker read, then `/readyz` is 503 (`test_erasure_replay.py::test_readyz_red_on_s3_error`).
