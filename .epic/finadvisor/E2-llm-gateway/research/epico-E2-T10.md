# E2-T10 Valkey and answer cache move
Source: origin/master of /Users/keshav/Projects/FinAdvisor (read with git show / git grep / git ls-tree only). Arch: /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md section 4.13.

## (1) redis or valkey on origin/master, and in backend/pyproject.toml?
answer: No Valkey anywhere on origin/master. The only "redis" hits are in LICENSE (false positives) and one negative check in the compose test. backend/pyproject.toml has no redis or valkey (grep count 0); backend/poetry.lock has none either.
evidence: `git grep -niE 'redis|valkey' origin/master` -> `origin/master:tests/compose/check_compose.sh:58: ... if echo "$images" | grep -Eqi 'redis|langfuse|litellm|kong'; then fail "removed image present: $images"; fi`; LICENSE:627, 637, 657 ("redistribute"). `git grep -nic valkey origin/master -- backend/pyproject.toml backend/poetry.lock` -> no output.

## (2) backend/src/cache/ and signatures in answer_cache.py
answer: The folder holds `__init__.py` and `answer_cache.py`. The cache is Postgres-based today: get, put and refetch take an AsyncSession, and cache_key takes keyword arguments. No Valkey client, no tenant_id argument on get or put, no ttl from a client.
evidence: `git ls-tree -r --name-only origin/master backend/src/cache/` -> `backend/src/cache/__init__.py`, `backend/src/cache/answer_cache.py`.
- `answer_cache.py:46` "class CachedAnswer:" fields `answer: str`, `citations: list[dict[str, Any]]`, `source_document_ids: list[uuid.UUID]`, `chunk_ids: list[uuid.UUID]` (lines 46-50)
- `answer_cache.py:58` "def cache_key(" with keyword-only `*, question: str, tenant: uuid.UUID, tier: int, ...` (the rest not read)
- `answer_cache.py:99` "async def get(session: AsyncSession, key: str) -> CachedAnswer | None:"
- `answer_cache.py:116` "async def put(" with params `session: AsyncSession, key: str, answer: str, citations: list[dict[str, Any]], source_document_ids: Sequence[uuid.UUID], status: str, *, ttl_s: int` and `-> None` (line 116-125)
- `answer_cache.py:145` "async def refetch_cited_chunks(" with `session: AsyncSession, chunk_ids: Sequence[uuid.UUID], *, as_of: date` and `-> dict[uuid.UUID, CitedChunk] | None:` (lines 145-147)
- The `put` docstring says "Store or replace the answer of a `complete` turn; any other status writes nothing." (line 126)
- Also `answer_cache.py:21` `_KEY_VERSION = 1`, lines 23-45 are SQL text constants `_GET`, `_PUT`, `_CHUNKS`.

## (3) Every file that names answer_cache
answer: Ten files name it on origin/master: two migrations, the cache module, config, the RLS map, the rls_support helper, five integration test files (plus test_v3_schema and test_rls_roles), and a unit test of the cache key.
evidence (`git grep -n answer_cache origin/master`):
- backend/migrations/versions/0002_v3_schema.py:190 `"""CREATE UNLOGGED TABLE answer_cache (`; :292 `"erasure_ledger, quarantine_items, outbox, ingest_jobs, answer_cache, turn_events, "`
- backend/migrations/versions/0003_roles_rls.py:61, :80, :82, :87 `"GRANT DELETE ON answer_cache TO fa_worker",`, :88, :216 `("answer_cache", _OWN, _OWN_NOT_PUBLIC),`, :226
- backend/src/cache/answer_cache.py:24 (`SELECT answer, citations, source_document_ids FROM answer_cache`), :28 (`INSERT INTO answer_cache`), :128
- backend/src/config.py:174 `answer_cache_ttl_s: int = _env("ANSWER_CACHE_TTL_S", default=86400, gt=0)`
- backend/src/db/rls.py:42 `"answer_cache": _SHARED,`
- backend/tests/integration/rls_support.py:99, :152, :163
- backend/tests/integration/test_answer_cache.py:19 (import of cache_key, get, put, refetch_cited_chunks), :103, :109, :118, :146, :153
- backend/tests/integration/test_leak_matrix.py:63, :138, :206, :226
- backend/tests/integration/test_rls_roles.py:63, :75, :79, :80, :152, :153, :156
- backend/tests/integration/test_v3_schema.py:139, :265, :561
- backend/tests/test_service_gate.py:46 `"integration/test_answer_cache.py": 14,`
- backend/tests/unit/test_answer_cache_key.py:12, :75
- Note: backend/tests/docker/check_image.sh and test_migrations.py do not match the string answer_cache.

## (4) answer_cache in 0002 and 0003, later migrations, head
answer: 0002 creates the table as UNLOGGED with tenant_id, cache_key, answer, citations, source_document_ids, expires_at and PRIMARY KEY (tenant_id, cache_key). 0003 puts it in the RLS table list, grants app/eval/worker rights, and gives it an own-tenant policy. No later migration names answer_cache. Head revision is "0005". Migration files: 0001 to 0005, the next free number is 0006.
evidence:
- 0002_v3_schema.py:190-198 `"""CREATE UNLOGGED TABLE answer_cache (` / `tenant_id uuid NOT NULL REFERENCES tenants (id),` / `cache_key text NOT NULL,` / `answer text NOT NULL,` / `citations jsonb NOT NULL,` / `source_document_ids uuid[] NOT NULL,` / `expires_at timestamptz NOT NULL,` / `PRIMARY KEY (tenant_id, cache_key)`
- 0003_roles_rls.py:61 `"answer_cache",` (in the RLS table tuple, line ~50-70)
- 0003_roles_rls.py:80-82 `"answer_cache, outbox, langfuse_usage TO fa_app",` / `"GRANT SELECT ON conversations, messages, turn_events, feedback, answer_cache, outbox, "`
- 0003_roles_rls.py:87-88 `"GRANT DELETE ON answer_cache TO fa_worker",` / `"GRANT SELECT (tenant_id, cache_key, source_document_ids, expires_at) ON answer_cache "`
- 0003_roles_rls.py:216 `("answer_cache", _OWN, _OWN_NOT_PUBLIC),` (policies: `_policy(table, "app", "ALL", "fa_app", own, check)`, `_policy(table, "eval", "SELECT", "fa_eval", own)`)
- 0003_roles_rls.py:226 `"answer_cache",` (FORCE RLS list; lines 315-316 `ALTER TABLE {table} ENABLE ROW LEVEL SECURITY` / `FORCE ROW LEVEL SECURITY`)
- Head: backend/tests/test_migrations.py:36 `HEAD = "0005"`. Revisions: 0001_baseline.py:13 `revision: str = "0001"`; 0002 :18 `"0002"`, down "0001"; 0003 :20 `"0003"`, down "0002"; 0004 :14 `"0004"`, down "0003"; 0005_worker_reads_generations.py:14 `revision = "0005"`, :15 `down_revision = "0004"`.
- No later migration (0004, 0005) names answer_cache (grep result above).

## (5) Integration tests, test names, test_migrations.py and HEAD
answer: Six integration files exist (test_answer_cache, rls_support, test_leak_matrix, test_rls_roles, test_v3_schema, test_generations). test_migrations.py exists with HEAD "0005". test_answer_cache.py test names are below. Ticket test names that are missing are listed in "Not found".
evidence: `git ls-tree -r --name-only origin/master backend/tests/integration/` -> `rls_support.py`, `test_answer_cache.py`, `test_generations.py`, `test_leak_matrix.py`, `test_rls_roles.py`, `test_v3_schema.py`.
- test_answer_cache.py defs: :116 `test_ttl_expiry`, :138 `test_expiry_is_on_the_database_clock`, :158 `test_miss_after_new_version`, :174 `test_incomplete_turns_not_cached`, :187 `test_cross_tenant_miss`, :197 `test_put_replaces_the_entry`, :213 `test_put_refuses_citations_without_a_chunk_id`, :222 `test_database_errors_do_not_hold_bound_values`, :259 `test_refetch_returns_every_cited_chunk`, :278 `test_refetch_misses_a_chunk_hidden_by_rls`, :287 `test_refetch_misses_a_chunk_of_another_tenant`, :295 `test_refetch_misses_a_chunk_not_valid_at_as_of`, :304 `test_refetch_misses_a_superseded_chunk`
- backend/tests/test_migrations.py:36 `HEAD = "0005"`; defs at :182, :207, :222, :252, :269, :287 (no test named answer_cache_dropped_and_roundtrip)

## (6) Makefile: DEPS_UP and test-integration
answer: DEPS_UP starts postgres, kafka and migrate only, with no valkey. test-integration exports no VALKEY_URL.
evidence: Makefile:26 `DEPS_UP = $(COMPOSE) up -d --wait --wait-timeout $(COMPOSE_WAIT_TIMEOUT_S) postgres kafka migrate`
Makefile:58-61 `test-integration:` / `@test -f $(ENV_FILE) || { echo "$(ENV_FILE) not found" >&2; exit 1; }` / `trap '$(DEPS_DOWN)' EXIT INT TERM; \` / `$(DEPS_UP) && (cd backend && REQUIRE_SERVICES=1 $(PYTEST) -m integration -q)`
Makefile:47-57 export lines for DB_HOST, DB_PORT, KAFKA_BOOTSTRAP (`localhost:$(or $(call dotenv,KAFKA_HOST_PORT),9092)`), no VALKEY lines. `git grep -nE 'valkey|VALKEY' origin/master -- Makefile` -> none.

## (7) docker-compose.yml: api dependencies and host port style
answer: The api service depends only on migrate (service_completed_successfully). It has no valkey dependency. Host ports are written as `"127.0.0.1:${NAME_HOST_PORT:-default}:container"`.
evidence: docker-compose.yml:138-149 `  api:` / `    build: ./backend` / `    ports:` / `      - "127.0.0.1:${API_HOST_PORT:-8000}:8000"` ... `    depends_on:` / `      migrate:` / `        condition: service_completed_successfully`
- Postgres port: docker-compose.yml:77 `      - "127.0.0.1:${POSTGRES_HOST_PORT:-5432}:5432"`
- Kafka port: :94 `      - "127.0.0.1:${KAFKA_HOST_PORT:-9092}:${KAFKA_HOST_PORT:-9092}"`
- Shared env anchor: docker-compose.yml:5 `x-backend-env: &backend-env`
- Services on master: postgres :70, kafka :90, migrate :121, api :138. No valkey service.
- Also .env.example:43-45 `POSTGRES_HOST_PORT=5432` / `KAFKA_HOST_PORT=9092` / `API_HOST_PORT=8000`. No VALKEY entries.

## (8) Arch 4.13 values against the ticket
answer: Arch 4.13 gives the same values as the ticket for maxmemory (128mb), policy (volatile-lru), TTL (24 h) and the client timeout (50 ms, with the blocking XREAD at 15 s). Arch does not give a tag or digest for the image (only "Valkey 8 container"), so the digest pin in the ticket is ticket-only. The key table gives `fa:ac:{tenant_id}:{sha256}` for the answer cache and `fa:turn:{tenant_id}:{turn_id}` for the SSE resume stream (E2-T11, not this ticket).
evidence: `context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md`
- line 88 `### 4.13 Valkey (container `valkey` in demo, ElastiCache in prod; D41, ADR-058)`
- line 94 `| Engine | Valkey 8 container, in compose and in the demo task with `api` and `worker` | ElastiCache for Valkey, node-based, cluster mode off |`
- line 97 `| Eviction | `volatile-lru` | `volatile-lru` (default); every key has a TTL |`
- line 98 `| Size | `maxmemory 128mb` | t4g micro / small / medium at L1 / L2 / L3; ...`
- line 105 `| Answer cache | `fa:ac:{tenant_id}:{sha256}`, hash fields as in [12.6]... | 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers | miss | miss: full price, correct answer |`
- line 110 `- Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat). A Valkey error never fails a turn. `/readyz` does not check Valkey.`
- line 109 `- Keys hold only uuids, a hash and a minute. Never a question, name, email, IP or token.`
- Valkey is a "Redis" alias in the arch (line 90). Kong does not use it (4.13 line 90; 04 line 29 "Kong does not use Valkey.").
- Ticket values: 128mb, volatile-lru, 50 ms, 24 h. Same. No difference found.

## (9) config.py: ANSWER_CACHE_TTL_S and secret URL validation
answer: ANSWER_CACHE_TTL_S is present with default 86400 and gt=0. VALKEY_URL is not in config.py. Today the only URL validator is `_url_safe`, which requires https (http only for local servers) and no embedded credentials, and it covers anthropic_base_url, voyage_base_url and cognito_jwks_url. No validator checks a Valkey or redis scheme, and there is no secret-URL field.
evidence:
- backend/src/config.py:174 `    answer_cache_ttl_s: int = _env("ANSWER_CACHE_TTL_S", default=86400, gt=0)`
- backend/src/config.py:8 `from pydantic import Field, SecretStr, field_validator, model_validator`
- backend/src/config.py:234 `    @field_validator("anthropic_base_url", "voyage_base_url", "cognito_jwks_url", mode="after")`
- backend/src/config.py:236-238 `# API keys are sent to some URLs and the token signing keys come from another, so all` / `# must be https (http only for local servers) and must not carry credentials. Messages` / `# never echo the value.`
- backend/src/config.py:207 `def _secret_not_blank(cls, value: SecretStr | None) -> SecretStr | None:` (secrets are SecretStr, e.g. :74 `db_password: SecretStr = _env("DB_PASSWORD")`)
- `git grep -niE 'valkey' origin/master -- backend/src/config.py` -> no output.

## Not found
- `backend/src/cache/valkey.py`: not on origin/master (ls-tree of backend/src/cache/ lists only __init__.py and answer_cache.py). New file per ticket.
- `backend/tests/unit/test_answer_cache_valkey.py`: missing (ls-tree of backend/tests/unit/ shows only test_answer_cache_key.py for cache).
- `backend/tests/integration/test_answer_cache.py::test_put_sets_tenant_key_and_ttl`: no such def (names listed in (5)). Ticket names test_cross_tenant_miss, test_incomplete_turns_not_cached, test_refetch_misses_a_chunk_hidden_by_rls, test_refetch_misses_a_superseded_chunk do exist.
- `backend/tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip`: no such def.
- `backend/tests/test_settings.py::test_valkey_url`: no such def (test_settings.py exists; no valkey match).
- `.github/workflows/ci-backend.yml`: missing (only ci.yml, epic-flow.yml, pr-ticket.yml on master). E2-T3 splits it; not on master.
- `VALKEY_URL`, `VALKEY_HOST_PORT`, `valkey` service: nowhere on master (grep above).
- Ticket mentions `tests/ci/test_ci_workflow.py::test_every_job_is_present`: file exists (tests/ci/test_ci_workflow.py in ls-tree), the test name was not checked.

## Files changed
Paths from E2-T10 and whether they exist on origin/master:
- docker-compose.yml: exists (no valkey service yet)
- .env.example: exists (no VALKEY lines yet)
- .github/workflows/ci-backend.yml: missing (E2-T3 creates it; not on master)
- tests/ci/test_ci_workflow.py: exists
- Makefile: exists (DEPS_UP lacks valkey)
- backend/src/config.py: exists (ANSWER_CACHE_TTL_S present; VALKEY_URL missing)
- backend/src/cache/valkey.py: missing (new)
- backend/src/cache/answer_cache.py: exists (rewrite in place; current code is Postgres-based)
- backend/pyproject.toml: exists (no valkey)
- backend/poetry.lock: exists (no valkey match)
- backend/migrations/versions/ (new revision 0006 after head 0005): new file, missing
- backend/src/db/rls.py: exists (line 42 answer_cache)
- backend/tests/integration/{test_answer_cache,rls_support,test_leak_matrix,test_rls_roles,test_v3_schema,test_generations}.py: all six exist
- backend/tests/test_migrations.py: exists (HEAD "0005" at :36)
- backend/tests/test_service_gate.py: exists (:46 pins test_answer_cache.py at 14)
- backend/tests/docker/check_image.sh: exists
- tests/compose/check_compose.sh: exists (:58 greps for removed images, including redis)
- backend/tests/unit/test_answer_cache_valkey.py: missing (new)
- backend/tests/test_settings.py: exists
