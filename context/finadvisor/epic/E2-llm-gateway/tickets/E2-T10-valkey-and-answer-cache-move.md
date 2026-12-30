---
key: "E2-T10"
title: "Add Valkey to compose and CI, and move the answer cache to it"
type: "story"
epic: "E2"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E2-T3"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048", "deep-dive/05-data-model-and-storage.md#53-tables", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: {"repo":"Keshav0375/FinAdvisor","number":481,"id":7315799503,"node_id":"I_kwDOSfd6OM8AAAABtA49zw","url":"https://github.com/Keshav0375/FinAdvisor/issues/481"}
branch: "feat/E2-T10-valkey-and-answer-cache-move"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/536"
updated: "2026-12-27"
---
## Summary
Valkey 8 runs in compose and CI, the api has one shared client, the answer cache lives in Valkey, and a migration drops `answer_cache`.

## Description
Arch 04 4.13: "`fa:ac:{tenant_id}:{sha256}`, hash fields as in 12.6 | 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers | miss: full price, correct answer". "Client timeout 50 ms, except the blocking XREAD (15 s ...). A Valkey error never fails a turn. `/readyz` does not check Valkey." "Keys hold only uuids, a hash and a minute." Arch 05 5.3: "Table `answer_cache` ... is dropped by the E2-T10 migration". Paths are relative to the FinAdvisor repo.

**Compose** (`docker-compose.yml`)
- New service `valkey`: a Valkey 8 image pinned by patch tag and digest (multi-arch, with arm64; E7-T11 uses the same digest), command `valkey-server --maxmemory 128mb --maxmemory-policy volatile-lru --save "" --appendonly no`, no volume, port `127.0.0.1:${VALKEY_HOST_PORT:-6379}:6379`, healthcheck `valkey-cli ping`.
- `x-backend-env`: `VALKEY_URL: redis://valkey:6379/0`. `api` depends on `valkey` with `service_started`.
- `.env.example`: `VALKEY_HOST_PORT=6379` and `VALKEY_URL=redis://localhost:6379/0`.
- `tests/compose/check_compose.sh`: check the image pin, give both projects their own `VALKEY_HOST_PORT` (like the other ports), expect `valkey` healthy, and the new alembic head.

**CI and Make**
- `.github/workflows/ci-backend.yml` (split from `ci.yml` by E2-T3) job `backend-integration`: a `valkey` service with the same image, a `valkey-cli ping` health check, and `VALKEY_URL=redis://localhost:6379/0`. Keep `tests/ci/test_ci_workflow.py` passing.
- `Makefile`: `DEPS_UP` also starts `valkey`; `test-integration` exports `VALKEY_URL` built from `VALKEY_HOST_PORT`.

**Setting** (`backend/src/config.py`)
- `VALKEY_URL`, secret string, default `redis://localhost:6379/0` (ASSUMPTION: arch gives no default). Boot fails on a scheme other than `redis://` or `rediss://`. The value is never logged (in prod it holds user and password).
- `ANSWER_CACHE_TTL_S=86400` stays.

**Client** (new `backend/src/cache/valkey.py`)
- `build_valkey(settings, *, socket_timeout_s=0.05)` returns an async client with connect timeout 50 ms, the given socket timeout and no client retries. Library: `valkey` (valkey-py), pinned in `backend/pyproject.toml` and `poetry.lock` (ASSUMPTION: arch 11 says "pinned at implementation").
- Lifespan puts one client on `app.state.valkey` and closes it at shutdown. It does not connect or ping at boot. E2-T11 and E2-T14 use this client (the timeout argument is for the blocking XREAD of E2-T11).

**Cache** (`backend/src/cache/answer_cache.py`, rewritten in place)
- `get(client, tenant_id, key) -> CachedAnswer | None`.
- `put(client, tenant_id, key, answer, citations, source_document_ids, status, *, ttl_s)`: `SET fa:ac:{tenant_id}:{key} <json> EX ttl_s`, only when `status == "complete"`. The JSON holds `answer`, `citations`, `source_document_ids`. A citation without `chunk_id` still raises.
- `cache_key` (same fields), `CachedAnswer` and `refetch_cited_chunks(session, chunk_ids, *, as_of)` keep their behaviour. The re-read stays a Postgres query under RLS.
- `tenant_id` comes from the verified principal, never from the request body.
- Any client error or timeout: `get` returns `None`, `put` returns. A value that does not parse is a miss. Log `valkey_error` with the operation and error class only: no key, question or answer.

**Migration** (the next free migration number in `backend/migrations/versions/`)
- `upgrade`: `DROP TABLE answer_cache`. No data is copied (it is a cache).
- `downgrade`: recreate the table with the columns, RLS, policies and grants of `0002_v3_schema.py` and `0003_roles_rls.py`, so that older downgrades still work.

**Update what names the table or the old head:** `backend/src/db/rls.py`; `backend/tests/integration/{test_answer_cache,rls_support,test_leak_matrix,test_rls_roles,test_v3_schema,test_generations}.py`; `backend/tests/test_migrations.py` (`HEAD`); `backend/tests/test_service_gate.py` (test counts); `backend/tests/docker/check_image.sh`. The cache tests run against a real Valkey; the tenant cases stay.

Out of scope: request limits (E2-T14), the turn stream (E2-T11), the whole-turn test with Valkey stopped (E2-T11; there is no chat route yet), erasure purge (E4-T7, E7-T24), ElastiCache (E8-T12), the ECS container (E7). Live run of the full stack: E9-T1.

## Tests
- Unit: `backend/tests/unit/test_answer_cache_valkey.py`, `backend/tests/test_settings.py`
- Integration: `backend/tests/integration/test_answer_cache.py`, `backend/tests/test_migrations.py`, `tests/compose/check_compose.sh`
- Plan / workflow: `tests/ci/test_ci_workflow.py`

## Acceptance criteria
- [ ] Given a `complete` answer stored for tenant A, then `get` returns the same answer, citations and document ids, the key is `fa:ac:{A}:{sha256}` with a TTL of 86400 s or less, and the same hash read for tenant B is `None`; `failed`, `refused` and `interrupted` write no key (`backend/tests/integration/test_answer_cache.py::test_put_sets_tenant_key_and_ttl`, `::test_cross_tenant_miss`, `::test_incomplete_turns_not_cached`).
- [ ] Given a cited chunk that row-level security hides or that is superseded, then `refetch_cited_chunks` returns `None` (same file, `::test_refetch_misses_a_chunk_hidden_by_rls`, `::test_refetch_misses_a_superseded_chunk`).
- [ ] Given a client that points at a closed port, or a stored value that is not valid JSON, then `get` returns `None`, `put` raises nothing and the log holds no key or answer text (`backend/tests/unit/test_answer_cache_valkey.py::test_down_is_a_miss`).
- [ ] On the migrated database `answer_cache` does not exist; `upgrade head`, `downgrade base`, `upgrade head` succeeds (`backend/tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip`).
- [ ] `VALKEY_URL` defaults to `redis://localhost:6379/0`; `http://x` fails at boot and the error does not show a password (`backend/tests/test_settings.py::test_valkey_url`).
- [ ] `tests/compose/check_compose.sh` passes: `valkey` is healthy, its port is bound to 127.0.0.1 and two projects run side by side.
- [ ] The CI job `backend-integration` of `ci-backend.yml` passes with the `valkey` service and no skipped test; `tests/ci/test_ci_workflow.py::test_every_job_is_present` passes.
