# E2-T10 research: Valkey in compose and CI, answer cache moved to it

Paths are relative to the worktree `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T10` unless they start with `context/`. Line numbers are today's (migration head `0005`). Detail and more quotes: `research/cache-code.md`, `research/migration.md`, `research/infra.md`, `research/library.md`. Where they differ from this file, this file wins.

`<IMG>` everywhere = `valkey/valkey:8.1.13-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1`

## Criteria

| # | Criterion | State today | What makes it pass |
|---|---|---|---|
| 1 | tenant key, TTL, cross-tenant miss, only `complete` stored | Postgres table under RLS (`backend/src/cache/answer_cache.py:99-142`) | `get`/`put` on the client, key `fa:ac:{tenant_id}:{key}`, `SET .. EX` |
| 2 | hidden or superseded chunk: refetch is `None` | done already (`answer_cache.py:145-158`) | no code change; both named tests stay as they are |
| 3 | closed port or bad JSON: `get` None, `put` silent, clean log | no client; DB errors raise | catch-all plus `valkey_error` with class name only |
| 4 | table gone at head; head, base, head works | table exists; 0003 and 0002 downgrades need it | migration `0006` with an exact downgrade |
| 5 | `VALKEY_URL` default; `http://x` fails boot, no password shown | no setting | `SecretStr` field plus its own validator |
| 6 | `check_compose.sh` passes with valkey | no valkey service | compose service, script edits |
| 7 | CI `backend-integration` passes, no skip; `test_every_job_is_present` | no valkey service in CI | service and env in `ci-backend.yml`, service gate in the tests |

## Code today

**Cache** `backend/src/cache/answer_cache.py`
- `get(session, key)` `:99`, `put(session, key, answer, citations, source_document_ids, status, *, ttl_s)` `:116-125`; SQL `_GET`, `_PUT` `:23-37`; `_CHUNKS` `:38-42`; `CachedAnswer(answer, citations, source_document_ids, chunk_ids)` `:45-50`; `cache_key` `:58-91` (tenant is one of the hashed fields); `_chunk_ids` `:94-96`; `refetch_cited_chunks` `:145-158`.
- `put` returns when `status != "complete"` (`:130`), then calls `_chunk_ids(citations)` (`:132`), which raises `KeyError` for a citation with no `chunk_id`.
- Callers: only tests (`integration/test_answer_cache.py`, `unit/test_answer_cache_key.py`). No production caller; E2-T11 is the first. `backend/src/retrieval/embeddings.py:87 cache_key` is unrelated.

**App** `backend/src/main.py`: `lifespan` `:44-86`. Clients are put on `app.state` one by one, `app.state.tracer = init_tracing(settings)` `:79`, `yield` `:82`, tracer shutdown `:84-85`, `log.info("app_shutdown")` `:86`. An exception that escapes a route is logged with `str(exc)` and a traceback (`:154-161`, `:178-186`), so a leaked client error would put a key or value in the log. `/readyz` (`backend/src/api/probes.py:105-120`) checks db and models: no change.

**Settings** `backend/src/config.py`: `_env(name, **kw)` `:51-53`; `hide_input_in_errors=True` `:64`; docstring `:57` "No secret has a default"; `answer_cache_ttl_s` `:174` (stays); `_url_safe` `:234-253` allows http(s) only and refuses credentials, so it must not be reused. `SecretStr` and `urlsplit` are already imported.

**Logs** `backend/src/observability/logging.py:12-24`: no allowlist of events or fields, so `valkey_error` needs no registration. Class-name convention: `error_type=type(exc).__name__` (`main.py:103`).

**Table `answer_cache` at head** (0004 and 0005 do not touch it)
- `0002_v3_schema.py:190-198`: UNLOGGED, 6 NOT NULL columns, PK `(tenant_id, cache_key)`, FK `tenant_id -> tenants (id)` with no ON DELETE, no default, no CHECK, no other index.
- `0003_roles_rls.py`: owner `fa_owner` (`_reassign`, `:290-298`, run at `:313`); ENABLE and FORCE RLS (`:61`, `:314-316`); 4 policies (`:216-223`, `:225-234`, `:150-153`); grants (`:79-80`, `:82-83`, `:87`, `:88-89`).
- 0003 downgrade: `DROP POLICY answer_cache_<app|eval|eval_pin|worker> ON answer_cache` without IF EXISTS (`:324-325`), NO FORCE and DISABLE RLS (`:326-328`), REVOKE ALL (`:329`), `_reassign("CURRENT_USER")` (`:330`). 0002 downgrade: one `DROP TABLE` that names `answer_cache` (`:291-294`). So the table, all 4 policy names and the owner must be back.
- 0003 uses its own table lists. It imports only the ids, `ROLES` and `scram_verifier` from `src/db/rls.py` (`:18`), so editing the lists in `rls.py` changes no old migration.
- `backend/src/db/rls.py:42` `"answer_cache": _SHARED,` feeds `EXPECTED_POLICIES`; `assert_role_safe` (`:100-102`) stops the api when one is missing. If the line stays, the api does not start at 0006. An extra policy in the database is not an error.
- Migrations run as the compose or CI superuser, as `fa_owner` (`test_rls_roles.py:256`), or as a CREATEROLE database owner (`:384`). `ALTER TABLE .. OWNER TO fa_owner` is allowed for all three. There is no `SET ROLE` and no default privileges.
- No trigger, function, worker or script reads or deletes the table.

**Infra**: no valkey or redis service, port or env key exists. Services and `x-backend-env` in `docker-compose.yml:5-67, 69-159`; only `migrate` (`:126`) and `api` (`:143`) use the anchor. CI job `backend-integration` is `.github/workflows/ci-backend.yml:123-233` (`services` from `:130`, `KAFKA_BOOTSTRAP` `:181`, `REQUIRE_SERVICES: "1"` `:183`).

## Arch rules

- `context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md` 4.13: `:105` "`fa:ac:{tenant_id}:{sha256}` ... 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers"; `:109` "Keys hold only uuids, a hash and a minute. Never a question, name, email, IP or token."; `:110` "Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat). A Valkey error never fails a turn. `/readyz` does not check Valkey."; `:97` "every key has a TTL"; `:114` the later erasure worker deletes `fa:ac:{tenant}:*` by SCAN, so the key format is a contract.
- `12-ai-system.md` 12.6 `:139-140`: the hashed key fields; "turns that failed or were interrupted are not cached".
- `08-security-and-privacy.md` 8.5 `:127`: logs hold "no bodies, queries, prompts, exception text". 8.11 `:197`: `VALKEY_URL` is "one SSM SecureString, user and password", `rediss://` in prod.
- `05-data-model-and-storage.md:55`: "Table `answer_cache` `(tenant_id, cache_key)` is dropped by the E2-T10 migration". `:123`: "After E2-T10 no `answer_cache` table exists."
- `decision-logs.md` ADR-058 `:521`: Valkey is "never the only copy of data that must not be lost".
- `15-images-and-rollback.md:58,67` and `decision-logs.md:185,375`: migrations are expand-only. The ordered drop is an exception, see Decision 6.
- "Hash fields as in 12.6" means the fields that are hashed, not a Valkey hash type; `SET <json> EX` is right.

## Library facts

`valkey` (valkey-py) **6.2.0**, uploaded 2026-10-12, MIT, Python >=3.11, no dependency for this project's Python; ships `py.typed`. Source: https://github.com/valkey-io/valkey-py/blob/v6.2.0/ and https://pypi.org/pypi/valkey/6.2.0/json. The points marked (run) were run on Python 3.12 against this image; scripts and output are in `research/probe/`. `research/probe-log.md` is void.

| Point | Fact |
|---|---|
| Import | `from valkey.asyncio import Valkey`; `from valkey.asyncio.retry import Retry` (not `valkey.retry`); `from valkey.backoff import NoBackoff` |
| Schemes | `from_url` accepts `redis`, `rediss`, `valkey`, `valkeys`, `unix`; else `ValueError` |
| Build | opens no connection (run) |
| `socket_timeout` | default **5 s** (`valkey/asyncio/connection.py#L145`), so it must be passed |
| `socket_connect_timeout` | covers DNS, TCP and TLS only (`#L789`). AUTH and CLIENT SETINFO fall under `socket_timeout`, per read or write |
| 50 ms | is per socket operation, not per call: a server answering each step in 40 ms gave a good result after 169 ms (run) |
| Retries | the default is already `Retry(NoBackoff(), 0)`; pass it anyway so that an upgrade cannot change it |
| Decode | `decode_responses=False`: `get` returns `bytes`; keep it off |
| Close | `await client.aclose()`; `close()` is deprecated. A closed client reconnects if used again, it does not raise |
| Sharing | one client serves concurrent tasks; each command takes its own pooled connection |
| Exceptions | base `valkey.exceptions.ValkeyError`; `ConnectionError` (refused, DNS, `-LOADING`, bad password), `TimeoutError` (connect and read), `ResponseError` (OOM, no permission). They are not the builtins |
| Not a `ValkeyError` | `UnicodeEncodeError`, `RuntimeError` (client reused on another event loop), `TypeError` (bad kwarg, at the first command), `CancelledError` |
| Message text | connection errors hold host and port, never the password. Server errors and pipeline errors can hold keys and values. Never log `str(exc)` |
| Timeout or cancel | the connection is dropped, so no late reply reaches the next command (`#L599-L612`; run: 0 wrong values in about 12,000 calls with timeouts, cancels and kills) |
| XREAD | no per-call timeout: use a second client with a larger `socket_timeout_s`. `block` must be shorter than it; equal values raise `TimeoutError` (run) |
| Typing | `from_url` returns `Any`: annotate the variable. `raw: bytes \| None = await client.get(k)` passes strict mypy. `Valkey` is not generic; no override or cast |
| TLS | for `rediss://` the hostname check is **off** by default (`#L828`); pass `ssl_check_hostname=True`, and only for `rediss://` (else `TypeError` at the first command) |
| URL query string | overrides the keyword arguments, timeouts and TLS checks included: never put one in `VALKEY_URL` |

Image: `<IMG>`. `docker buildx imagetools inspect valkey/valkey:8.1.13-alpine` shows an OCI index with that digest and linux/amd64, linux/arm64, linux/arm/v7, linux/ppc64le (read 2026-12-30). `valkey-cli` is in it (run). 8.1 is the newest 8.x line and ElastiCache offers it; 8.1.13 is a security release of 2026-12-09.

## Files to change

### Application

1. `backend/pyproject.toml` `[tool.poetry.dependencies]`: `valkey = "6.2.0"` (exact pin, like `pyjwt`); then `poetry lock` updates `backend/poetry.lock`.

2. `backend/src/config.py`: field near `:174`, validator near `_url_safe`, and docstring `:57` to say that no credential has a default.
```python
    # Valkey (arch 04 4.13). In prod the URL holds a user and password.
    valkey_url: SecretStr = _env("VALKEY_URL", default=SecretStr("redis://localhost:6379/0"))

    @field_validator("valkey_url", mode="after")
    @classmethod
    def _valkey_url_safe(cls, value: SecretStr) -> SecretStr:
        try:
            parts = urlsplit(value.get_secret_value())
            _ = parts.port  # its error quotes part of a password with an unencoded "/", "?" or "#"
            host = parts.hostname
        except ValueError:
            raise ValueError("is not a valid URL") from None
        if parts.scheme not in ("redis", "rediss") or not host:
            raise ValueError("must be a redis:// or rediss:// URL")
        return value
```

3. `backend/src/cache/valkey.py` (new)
```python
def build_valkey(settings: Settings, *, socket_timeout_s: float = 0.05) -> Valkey:
    url = settings.valkey_url.get_secret_value()
    # valkey-py skips the hostname check of rediss:// unless asked; redis:// refuses the argument.
    tls: dict[str, bool] = {"ssl_check_hostname": True} if url.lower().startswith("rediss://") else {}
    client: Valkey = Valkey.from_url(
        url,
        socket_connect_timeout=0.05,
        socket_timeout=socket_timeout_s,
        retry=Retry(NoBackoff(), 0),
        **tls,
    )
    return client
```
No ping, no log. Absolute imports keep the file name `valkey.py` from shadowing the package. Watch the 100-column limit on the `tls` line.

4. `backend/src/main.py`: `app.state.valkey = build_valkey(settings)` before `init_tracing` (`:79`); after `yield`, `await app.state.valkey.aclose()` after the tracer shutdown and before `app_shutdown`. Do not log the URL.

5. `backend/src/cache/answer_cache.py`: remove `_GET` and `_PUT`; rewrite the module docstring (it says Postgres, RLS and "Nothing here logs"); keep the rest.
```python
class _Entry(BaseModel):
    answer: str
    citations: list[dict[str, Any]]
    source_document_ids: list[uuid.UUID]

def _name(tenant_id: uuid.UUID, key: str) -> str:
    return f"fa:ac:{tenant_id}:{key}"

async def get(client: Valkey, tenant_id: uuid.UUID, key: str) -> CachedAnswer | None:
    try:
        raw: bytes | None = await client.get(_name(tenant_id, key))
        if raw is None:
            return None
        entry = _Entry.model_validate_json(raw)
        return CachedAnswer(entry.answer, entry.citations, entry.source_document_ids,
                            _chunk_ids(entry.citations))
    except Exception as exc:  # a broken cache is a miss; the message can hold a key or an answer
        log.warning("valkey_error", operation="get", error_type=type(exc).__name__)
        return None

async def put(client: Valkey, tenant_id: uuid.UUID, key: str, answer: str,
              citations: list[dict[str, Any]], source_document_ids: Sequence[uuid.UUID],
              status: str, *, ttl_s: int) -> None:
    if status != "complete":
        return
    _chunk_ids(citations)  # outside the try: a citation without a chunk id still raises
    value = json.dumps({"answer": answer, "citations": citations,
                        "source_document_ids": [str(i) for i in source_document_ids]})
    try:
        await client.set(_name(tenant_id, key), value, ex=ttl_s)
    except Exception as exc:
        log.warning("valkey_error", operation="put", error_type=type(exc).__name__)
```
`log = structlog.get_logger()` at module level. Never `exc_info`, `log.exception` or `str(exc)`. Cancellation still propagates, because `CancelledError` is a `BaseException`. Keep the docstring notes of `get` (a hit is not yet releasable) and `put` (the answer is already redacted), and say in both that `tenant_id` is `Principal.tenant_id` (`backend/src/auth/principal.py:43`, a `uuid.UUID`).

### Migration

6. `backend/migrations/versions/0006_drop_answer_cache.py` (new), `down_revision = "0005"`. First check that the head on `origin/master` is still `0005`; else take the next number and move every pin below. `upgrade`: `op.execute("DROP TABLE answer_cache")`. `downgrade`: literal SQL, one statement per `op.execute`, in this order:
```sql
CREATE UNLOGGED TABLE answer_cache (
    tenant_id            uuid NOT NULL REFERENCES tenants (id),
    cache_key            text NOT NULL,
    answer               text NOT NULL,
    citations            jsonb NOT NULL,
    source_document_ids  uuid[] NOT NULL,
    expires_at           timestamptz NOT NULL,
    PRIMARY KEY (tenant_id, cache_key)
)
ALTER TABLE answer_cache OWNER TO fa_owner
ALTER TABLE answer_cache ENABLE ROW LEVEL SECURITY
ALTER TABLE answer_cache FORCE ROW LEVEL SECURITY
CREATE POLICY answer_cache_app ON answer_cache AS PERMISSIVE FOR ALL TO fa_app
    USING (tenant_id = current_setting('app.tenant_id')::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid
        AND tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid)
CREATE POLICY answer_cache_eval ON answer_cache AS PERMISSIVE FOR SELECT TO fa_eval
    USING (tenant_id = current_setting('app.tenant_id')::uuid)
CREATE POLICY answer_cache_eval_pin ON answer_cache AS RESTRICTIVE FOR SELECT TO fa_eval
    USING (tenant_id IN ('00000000-0000-7000-8000-000000000002'::uuid,
        '00000000-0000-7000-8000-000000000001'::uuid))
CREATE POLICY answer_cache_worker ON answer_cache AS PERMISSIVE FOR ALL TO fa_worker
    USING (tenant_id = current_setting('app.tenant_id')::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)
GRANT SELECT, INSERT, UPDATE ON answer_cache TO fa_app
GRANT SELECT ON answer_cache TO fa_eval
GRANT DELETE ON answer_cache TO fa_worker
GRANT SELECT (tenant_id, cache_key, source_document_ids, expires_at) ON answer_cache TO fa_worker
```
No extra policy or grant: `test_rls_roles.py:453-454` expects no ACL and 1 policy after a downgrade to 0002.

7. `backend/src/db/rls.py`: delete `:42`; `_SHARED` stays (outbox). Add 0006 to the module docstring `:3-5`.

8. Head pins `0005` to `0006`: `backend/tests/test_migrations.py:36` (`HEAD`), `backend/tests/docker/check_image.sh:139` (twice on the line) and `:140`, `tests/compose/check_compose.sh:114` and `:117`. `test_rls_roles.py` and `test_v3_schema.py` import `HEAD`: no edit.

### Compose, Make, CI, env

9. `docker-compose.yml`
   - Service after `kafka`; no volume, no entry under `volumes:`:
```yaml
  valkey:
    image: <IMG>
    command: ["valkey-server", "--maxmemory", "128mb", "--maxmemory-policy", "volatile-lru", "--save", "", "--appendonly", "no"]
    ports:
      - "127.0.0.1:${VALKEY_HOST_PORT:-6379}:6379"
    healthcheck:
      test: ["CMD", "valkey-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 10
```
   - `VALKEY_URL: redis://valkey:6379/0` in the "Fixed inside the compose network" block (`:6-9`). A literal, not a pass-through key, or the `localhost` URL that Make exports would reach the containers.
   - `api.depends_on` (`:147-149`): `valkey: {condition: service_started}`. `migrate` gets no dependency. Header `:1`: name valkey.
   - Do not copy `--bind 127.0.0.1` from E7-T11: here the api connects over the network.

10. `tests/compose/check_compose.sh`: `VALKEY_HOST_PORT=36379` in the `sed` after `:43` and `46379` after `:122`; after `:57` `echo "$images" | grep -qF '<IMG>' || fail "valkey pin missing"`; `"valkey"` in the tuple `:78`; `6379` in the stray ports `:92` and message `:102`; valkey in the message `:108`; the head pins of item 8. `:58` does not match `valkey` and `:62` already covers the new port: no change.

11. `.github/workflows/ci-backend.yml`, job `backend-integration`: after the `kafka` service (`:166`)
```yaml
      valkey:
        image: <IMG>
        ports:
          - 6379:6379
        options: >-
          --health-cmd "valkey-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
```
   and `VALKEY_URL: redis://localhost:6379/0` beside `KAFKA_BOOTSTRAP` (`:181`). Text only: comment `:126-129`, step name `:225`. No job is added, so no required check changes. The other workflows need no change.

12. `Makefile`: append `valkey` **after** `migrate` in `DEPS_UP` (`:26`), because `test_service_gate.py:324,345` match the substring `postgres kafka migrate`. After `:57`: `test-integration: export VALKEY_URL = redis://localhost:$(or $(call dotenv,VALKEY_HOST_PORT),6379)/0`. Comments `:1` and `:13`.

13. `.env.example`: `VALKEY_HOST_PORT=6379` after `:45`; a commented block with `VALKEY_URL=redis://localhost:6379/0` (same port as `VALKEY_HOST_PORT`; percent-encode a password; no query string); add Valkey to `:127-129`.

14. `.env.integration`: `VALKEY_HOST_PORT=16379` after `:27` (the ticket does not name this file; its header `:5` asks for non-default ports). No `VALKEY_URL`: Make builds it.

15. Docs: `README.md:14,23,34,40-41,86`, `docs/ci.md:20`, `docs/repo-layout.md:19` list the services: add valkey.

### Tests and guards

16. `backend/tests/test_settings.py:310`: add `"VALKEY_HOST_PORT"` to `ports`. Must be in the same commit as items 2 and 13. Do not add `VALKEY_URL` to `REQUIRED_KEYS` or `SECRET_KEYS` (`:15-25`).
17. `backend/tests/conftest.py`: beside `:50`, `TEST_VALKEY_URL = os.environ.get("VALKEY_URL", "")`, read at import because `settings_env` (`:160-171`) deletes every Settings key for each test.
18. `backend/tests/integration/conftest.py` (holds `world`): fixture `valkey`. Call `require_service("Valkey", ...)` (`tests/conftest.py:80-87`) when the URL is empty or a `ping` fails; build with `build_valkey(settings, socket_timeout_s=1.0)`; yield; `aclose()`. One client per test, because event loops are per function. E2-T11 and E2-T14 can reuse it.
19. `backend/tests/test_service_gate.py` counts **collected cases**: `:33` `test_migrations.py` 6 to 7 (update the comment); `:46` `test_answer_cache.py` 14 to 13; `:50` `test_rls_roles.py` 23 to 22. Leak matrix 29, v3 schema 6 and generations 16 stay. Also tighten `:324` to `postgres kafka migrate valkey`.
20. `backend/tests/integration/rls_support.py`: delete the `row_for` entry `:99-106` and the names at `:152` and `:163`; drop `T1` from the import `:15` (its only use is `:105`).
21. `test_leak_matrix.py`: `:63` becomes `"chunks" in tables`; remove the name at `:138`, `:206`, `:226`.
22. `test_rls_roles.py`: remove the name at `:63` and `:75`, the four `answer_cache.<col>` names at `:79-80` (keep `tenants.*`), and `test_worker_cannot_read_answer` `:150-159`.
23. `test_v3_schema.py`: delete `:139-146` and `:265`; `:551` 19 to 18; `:559-561` unlogged tables `== []`.
24. `test_generations.py`: **no change**, although the ticket lists it. `test_downgrade_of_0005` (`:399-411`) goes head, 0004, head and passes through 0006.
25. `tests/ci/test_ci_workflow.py`: stays green unedited. Add one drift test, because nothing else compares the valkey image across files:
```python
    def test_valkey_image_is_digest_pinned_and_matches_compose(self) -> None:
        pattern = r"image: (valkey/valkey:[\w.-]+@sha256:[0-9a-f]{64})"
        compose = re.findall(pattern, (ROOT / "docker-compose.yml").read_text())
        self.assertEqual(len(compose), 1)
        self.assertEqual(re.findall(pattern, job_block("backend-integration")), compose)
```

No change needed: `docker-compose.override.yml`, `ci-compose.yml`, `ci-security.yml`, `pr-ticket.yml`, `epic-flow.yml`, `scripts/check_no_skips.sh`, `scripts/check_pg_major.sh`, `backend/db/schema.sql`, `backend/tests/unit/test_answer_cache_key.py`, `TEST_ENV`. No Dependabot, hadolint or image scan looks at a compose image.

## Tests

| # | Test | What it must prove |
|---|---|---|
| 1 | `integration/test_answer_cache.py::test_put_sets_tenant_key_and_ttl` (replaces `test_ttl_expiry` `:116`) | the raw key `fa:ac:{A}:{key}` exists with 0 < TTL <= 86400; `get` returns the same answer, citations, document ids and chunk ids |
| 1 | `::test_cross_tenant_miss` | assert the hit for A first, then the same hash for B is `None`; without the first assert a dead Valkey passes |
| 1 | `::test_incomplete_turns_not_cached` | no key for `failed`, `refused`, `interrupted`; `complete` then creates it |
| 2 | `::test_refetch_misses_a_chunk_hidden_by_rls`, `::test_refetch_misses_a_superseded_chunk` | unchanged |
| 3 | `unit/test_answer_cache_valkey.py::test_down_is_a_miss` | `VALKEY_URL=redis://:s3cret-pw@127.0.0.1:<closed port>/0` (`_closed_port`, `test_service_gate.py:82`): `get` is None, `put` returns. With a small fake client, stored `b"{not json"`, `b"[1]"`, `b"\xff"`, a citation with `"chunk_id": 5` and one with none are misses. `repr` of the captured logs has no key, answer or password. Capture with `monkeypatch.setattr(answer_cache, "log", structlog.get_logger())` and `capture_logs()` (pattern `unit/test_cognito_jwt.py:482-486`) |
| 3 | same file, `test_silent_server_is_a_miss` (extra) | `asyncio.start_server` that never answers: `get` is None in well under 1 s. Catches a lost `socket_timeout` (library default 5 s) |
| 4 | `test_migrations.py::test_answer_cache_dropped_and_roundtrip` | upgrade 0005, save `_dump` and access; upgrade head, table gone; downgrade 0005, both equal; downgrade base; upgrade head |
| 5 | `test_settings.py::test_valkey_url` | default value; `rediss://u:p@h:6379/0` accepted; `http://x`, `http://u:s3cret-pw@x`, `redis://u:s3cret-pw/x@h:6379/0` and `""` raise with `VALKEY_URL` and without `s3cret-pw`; `repr(build())` hides the password |
| 6 | `tests/compose/check_compose.sh` | see item 10 |
| 7 | `tests/ci/test_ci_workflow.py::test_every_job_is_present`, the drift test, the PR run | see items 11 and 25 |
| app | one check in `tests/test_lifespan.py` (extra) | `app.state.valkey` is set after start; `aclose` was called after exit |

`_dump` (`test_migrations.py:150`) hides owner and grants, so test 4 must also compare (untested sketch, sorted lines through `_scalars_sync`):
```sql
SELECT line FROM (
  SELECT 'owner ' || relowner::regrole::text AS line FROM pg_class WHERE oid = 'answer_cache'::regclass
  UNION ALL
  SELECT 'table ' || a.grantee::regrole::text || ' ' || a.privilege_type
    FROM pg_class c, aclexplode(c.relacl) a WHERE c.oid = 'answer_cache'::regclass
  UNION ALL
  SELECT 'column ' || t.attname || ' ' || a.grantee::regrole::text || ' ' || a.privilege_type
    FROM pg_attribute t, aclexplode(t.attacl) a WHERE t.attrelid = 'answer_cache'::regclass
) s ORDER BY line
```

Other cases in `integration/test_answer_cache.py` (14 today, 13 after):
- Remove `test_expiry_is_on_the_database_clock` `:138` and the helpers `_rows` and `_age` (`:102-113`).
- Port to the client: `test_miss_after_new_version`, `test_put_replaces_the_entry`, `test_put_refuses_citations_without_a_chunk_id` (still `KeyError`, no key written).
- Keep `test_database_errors_do_not_hold_bound_values` `:222`, without `put`: it is the only test of `hide_parameters=True` (`backend/src/db/session.py:13`). Run `SELECT current_setting('app.tenant_id'), CAST(:answer AS text)` with the answer bound. It fails on the server with `app.tenant_id`, as the insert did. Do not use a cast to int: asyncpg would quote the value itself.
- The five `test_refetch_*` functions (6 cases) stay.

Commands, from `/Users/keshav/Projects/sage` (Docker needed; `make test-integration` also needs `psql` and `pg_dump` 17):
```
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- make test-unit
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot integration -- make test-integration
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot compose -- env COMPOSE_FILE=docker-compose.yml tests/compose/check_compose.sh
```
The compose check needs these ports free: 5432, 6379, 8000, 9092, 35432, 36379, 38000, 39092, 45432, 46379, 48000, 49092.

## Same-file risk

- Must not run beside E2-T4, T5, T6, T7, T8, T9 (epico.md): compose, `ci-backend.yml`, `pyproject.toml` and `poetry.lock`, the migration number.
- T7, T8, T13 and T17 also add a migration. After any rebase check the head again; a second `0006` makes two heads. Then renumber the file, `down_revision`, the pins of item 8 and the `"0005"` in the new test.
- `<IMG>` must be the same string in compose, `ci-backend.yml` and `check_compose.sh`; E7-T11 reuses it.
- E2-T11 and E2-T14 depend on `build_valkey(settings, *, socket_timeout_s)`, `app.state.valkey` and the signatures of `get` and `put`. For T11: `socket_timeout_s=15` needs an XREAD `block` below 15 s. For T14: the error text of a pipeline holds the key, so log the class only.

## Decisions

1. **Tenant border.** `get`/`put` no longer have RLS behind them. The border is the `tenant_id` in the key name, the tenant inside the hash (`answer_cache.py:79`) and the RLS re-read of the cited chunks. The re-read does not catch an entry that cites only public chunks, so `tenant_id` must come from the principal. It stays a required, typed `uuid.UUID` argument.
2. **`except Exception` in both calls**, not `ValkeyError`: some errors are not `ValkeyError`, and a bad stored value raises pydantic or `uuid` errors. The repo does the same at `main.py:102`. A value that does not parse also logs `valkey_error`.
3. **No outer time limit per cache call.** Ticket and arch ask for a client timeout of 50 ms. A cold connection to a slow server can take a few times that, but it ends and never fails the turn. E2-T11 owns the turn budget.
4. **`ssl_check_hostname=True` for `rediss://`.** Not in the ticket. Without it a certificate for any host is accepted, and the URL carries a password.
5. **The 50 ms stays in code**, as the ticket writes it, although the repo rule puts tunables in `Settings`. The arch fixes the value and names no key.
6. **The drop breaks the expand-only rule on purpose.** Arch 05:55 and the ticket order it. Effect: an api image from before E2-T10 refuses to start on a 0006 database (missing policies), so rolling that image back needs `alembic downgrade 0005` first. No production exists yet. Record it in the epic `decision.md` and in the PR.
7. **`OWNER TO fa_owner` in the downgrade.** Without it every existing test still passes, but a later `fa_owner` downgrade of 0003 fails. The new test compares the owner.
8. **13 cache tests, not 12.** The parts disagreed. `test_database_errors_do_not_hold_bound_values` stays, because it alone covers `hide_parameters`.
9. **Valkey joins the `REQUIRE_SERVICES` gate.** The cache swallows errors, so with Valkey down the miss tests would pass for the wrong reason.
10. **Not built:** a check that prod uses `rediss://` (ElastiCache refuses plain connections, arch 08 8.11), a refusal of query strings in the URL, an error metric (E8-T3).

## Unverified

- No project test, migration, compose run or `poetry lock` was run in this stage. The code blocks, the migration SQL and the catalog query are read against the source, not executed.
- `tag@sha256` in a GitHub service `image:`: only the PR run proves it.
- TLS to a real ElastiCache, and whether 50 ms is enough for a TLS connect in the VPC: not measurable here. Demo value: `redis://localhost:6379/0`.
- Whether valkey-py writes its own log lines through stdlib `logging`: not read.
- No vulnerability scan of the image was run.
