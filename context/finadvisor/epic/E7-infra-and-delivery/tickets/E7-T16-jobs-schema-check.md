---
key: "E7-T16"
title: "Add jobs schema-check with a committed schema fingerprint"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T7", "E7-T9", "E7-T13"]
arch_refs: ["deep-dive/16-everything-as-code.md#162-what-is-code", "deep-dive/16-everything-as-code.md#163-who-owns-the-image-digest", "deep-dive/14-delivery-workflows.md#145a-per-workflow-contract", "deep-dive/14-delivery-workflows.md#1482-recovery-and-restore-drill-d48", "deep-dive/05-data-model-and-storage.md#54-roles-d13", "decision-logs.md#adr-077-everything-as-code"]
issue: {"repo":"Keshav0375/FinAdvisor","number":491,"id":7315807182,"node_id":"I_kwDOSfd6OM8AAAABtA5bzg","url":"https://github.com/Keshav0375/FinAdvisor/issues/491"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Add `jobs schema-check` to the `fa-api` image: it compares the live database with a committed schema fingerprint, CI keeps the fingerprint current, and `env-up` runs it after `migrate`.

## Description
Why (16.2): the drift check of the database schema and of the roles is "`jobs schema-check` (policies, role flags, grants)", run "after migrate and daily in prod". Terraform plan does not see inside the database.

1. `backend/src/db/schema_check.py` (path ASSUMPTION): builds a fingerprint as sorted, stable JSON of
   - columns (table, name, type, nullable, default) and indexes (`pg_get_indexdef`), without the per-generation HNSW indexes of `chunks` (`owner_sql` makes them),
   - RLS: `pg_policies`, and the enable and force flags of each table,
   - role flags (superuser, create db, create role, bypass RLS, login) of `fa_owner`, `fa_app`, `fa_worker`, `fa_eval`,
   - table and column grants to those roles and to `PUBLIC`,
   - `alembic_version`.
   Read only from the `pg_catalog` views, so `fa_app` sees all of it (ASSUMPTION). No OIDs, passwords or server versions, so RDS and the CI database give the same text.
2. Commit `backend/src/db/schema_fingerprint.json`. It ships in the image.
3. `python -m src.entrypoint jobs schema-check` (in `backend/src/entrypoint.py`): exit 0 on a match; exit 1 and print each different entry, one line each, on a difference.
4. CI: a test in the `backend-integration` job of `ci-backend.yml` runs the migrations on an empty PG17, builds the fingerprint and compares it with the committed file. The same code has a `--write` option to renew the file.
5. `.github/workflows/_migrate-seed.yml` (E7-T13): after `migrate` passes, `aws ecs run-task` of the `schema-check` definition (E7-T9). Exit code not 0 fails the job before `seed`.

It runs on the schema image, the image of the last migration (16.3).

Out of scope: the daily EventBridge schedule and its SNS alert in prod (E8), the `/readyz` checks (E8-T7), writing the schema image file (E7-T21).

live run: E9-T2.

## Tests
- Unit: none. The fingerprint reads `pg_catalog`, so each test needs Postgres.
- Integration: `backend/tests/integration/test_schema_check.py`
- Plan / workflow: `tests/infra/test_workflows.py`

## Acceptance criteria
- [ ] Given an empty PG17 after `alembic upgrade head`, then the built fingerprint equals the committed file (`backend/tests/integration/test_schema_check.py::test_fingerprint_is_current`).
- [ ] Given that database, then `jobs schema-check` as `fa_app` exits 0 (`test_schema_check.py::test_match_as_fa_app`).
- [ ] Given a dropped index, a dropped policy, `NO FORCE ROW LEVEL SECURITY`, an extra `GRANT` to `fa_app`, `BYPASSRLS` on `fa_app` or a changed `alembic_version`, then each case exits 1 and names the entry (`test_schema_check.py::test_drift_is_found`, one case each).
- [ ] Given the output of a failed check, then it has no password and no row data (`test_schema_check.py::test_output_has_no_secrets`).
- [ ] Given a stubbed `aws` CLI, then step 1d calls `schema-check` after `migrate` and before `seed`, and exit code 1 stops the job (`tests/infra/test_workflows.py::test_schema_check_after_migrate`).
- [ ] Given an empty cluster migrated the RDS way (a non-superuser admin, `jobs migrate`, another database name; the setup of the migrate login test of E7-T9), then `jobs schema-check` exits 0, so the fingerprint does not depend on the superuser or the database name (`backend/tests/integration/test_schema_check.py::test_match_after_non_superuser_migrate`).
