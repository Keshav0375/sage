# E1-T3 result, for the E1-T4 builder

## Roles (migration 0003; login, no super/bypass/createdb/createrole)
- `fa_owner`: owns every table; runs later `jobs migrate`. No policies except on alembic_version.
- `fa_app`: the api. `fa_worker`: ingest, relay, erasure. `fa_eval`: read-only, sees eval + public only.
- Grants: arch 05 5.4, plus fa_worker column SELECT on tenants and answer_cache. No UPDATE on users.
- The api refuses to start (/readyz too) as an owner, superuser, BYPASSRLS, REPLICATION,
  CREATEROLE or CREATEDB role, or as a member of any role.
- TEMPORARY is revoked from PUBLIC: fa_* cannot create temp tables.
- 0003 also runs as a non-superuser CREATEROLE database owner, which stays a member of fa_owner.
  A CREATEROLE admin that does not own the database is refused (TEMP revoke would be a no-op).

## Settings, transaction-local (`SELECT set_config($1, $2, true)`), all needed
- `app.tenant_id`: uuid text
- `app.user_id`: uuid text = users.id (not idp_sub)
- `app.role`: text; only `admin` is special
- `app.tier`: integer text
- `app.jurisdictions`: comma list, no spaces (`US,UK`); empty means no rows
- Unset raises UndefinedObject; on a pooled connection it reads '' and uuid/int casts raise.
- The principal lookup in `users` needs tenant_id, user_id and role set already: an advisor sees only
  the row with `id = app.user_id`, so finding a user by `idp_sub` needs `app.role` = 'admin' or a
  new policy. E1-T4 must decide this.

## Special tenants (literals in the policies; seed must use these ids)
- PUBLIC_TENANT_ID `00000000-0000-7000-8000-000000000001`
- EVAL_TENANT_ID `00000000-0000-7000-8000-000000000002`

## backend/src/db/rls.py
`ROLES`, `PUBLIC_TENANT_ID`, `EVAL_TENANT_ID`, `EXPECTED_POLICIES`, `UnsafeRoleError`,
`await assert_role_safe(conn_or_session)`, `scram_verifier(password)`.
A new table or policy needs ENABLE + FORCE and an entry in `_POLICY_SUFFIXES`.

## Tests (backend/tests/integration)
- Fixtures in conftest.py: `database` (migrated, name), `conn` (admin), `world` (tenants A, B,
  public, eval with identical row ids).
- rls_support.py: `session(database, role)` (real login), `principal(conn, tenant, user, role, tier,
  jurisdictions)`, `denied()` (grant), `violates_rls()` (policy), `insert_sql`, `row_for`.
- New integration tests: bump the counts in tests/test_service_gate.py ADDED_INTEGRATION.

## Password variables
`FA_OWNER_PASSWORD`, `FA_APP_PASSWORD`, `FA_WORKER_PASSWORD`, `FA_EVAL_PASSWORD` (printable ASCII).
Read by `jobs migrate` only, when 0003 runs. Compose api logs in as fa_app with FA_APP_PASSWORD.
