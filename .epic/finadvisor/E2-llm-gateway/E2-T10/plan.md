# E2-T10 plan

Paths are relative to the worktree `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T10` (HEAD 122d042, migration head `0005`). Line numbers are today's.
`<IMG>` = `valkey/valkey:8.1.13-alpine@sha256:082126f460d612af52b7266ca1b20e870a2f03487c680fabd1d6c053f6d2d6b1` (the same string in every place).

## Criteria

1. A `complete` answer of tenant A comes back with answer, citations and document ids; key `fa:ac:{A}:{sha256}`, TTL <= 86400; same hash for tenant B is `None`; `failed`, `refused`, `interrupted` write no key -> `backend/tests/integration/test_answer_cache.py::test_put_sets_tenant_key_and_ttl`, `::test_cross_tenant_miss`, `::test_incomplete_turns_not_cached` (integration, real Valkey)
2. A cited chunk hidden by RLS or superseded: `refetch_cited_chunks` is `None` -> same file `::test_refetch_misses_a_chunk_hidden_by_rls`, `::test_refetch_misses_a_superseded_chunk` (integration; existing, unchanged, no code change)
3. Closed port or invalid JSON: `get` is `None`, `put` raises nothing, log holds no key or answer -> `backend/tests/unit/test_answer_cache_valkey.py::test_down_is_a_miss` (unit)
4. `answer_cache` gone at head; upgrade head, downgrade base, upgrade head succeeds -> `backend/tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip` (integration)
5. `VALKEY_URL` default; `http://x` fails at boot, no password shown -> `backend/tests/test_settings.py::test_valkey_url` (unit)
6. `check_compose.sh` passes: `valkey` healthy, port on 127.0.0.1, two projects side by side -> `tests/compose/check_compose.sh` (integration, Docker). The port part is the static check of edit 25: it fails when any published port has no `host_ip` or another than `127.0.0.1`, and when `valkey` publishes no port. Health and the second project are its runtime checks.
7. CI `backend-integration` passes with `valkey`, no skip; every job present -> `tests/ci/test_ci_workflow.py::test_every_job_is_present` (unit, unedited) and `make test-integration` with `REQUIRE_SERVICES=1`. The green GitHub job itself is proven only by the PR's CI run.

Tests beyond the ticket (each covers a ticket line or arch rule that no criterion tests):
- `unit/test_answer_cache_valkey.py::test_silent_server_is_a_miss` (arch 04 4.13 client timeout; the library default is 5 s).
- same file `::test_build_valkey_options` (ticket "Client": timeouts, no retries; and the TLS hostname check, see Decisions).
- `backend/tests/test_lifespan.py::test_lifespan_puts_one_valkey_client_on_state_and_closes_it` (ticket "Lifespan"; E2-T11 and E2-T14 depend on it).
- `tests/ci/test_ci_workflow.py::test_valkey_image_is_digest_pinned_and_matches_compose` (ticket "the same image"; nothing else compares compose and CI).

## Edits (in order)

### A. Dependency (first, so that tests can import `valkey`)

1. `backend/pyproject.toml` `[tool.poetry.dependencies]`: add `valkey = "6.2.0"` with a one-line comment (answer cache client, exact pin). `backend/poetry.lock`: relock with **Poetry 2.1.2** (CI and Dockerfile version; local 2.5.1 rewrites the header). The diff must add only `valkey`. Root `poetry.lock`: leave it. (7)

### B. Tests (test-writer; red until C to F land)

2. `backend/tests/unit/test_answer_cache_valkey.py` (new, no `integration` mark). Client from `build_valkey(Settings(_env_file=None))` with `VALKEY_URL` set by `monkeypatch`. (3)
   - `test_down_is_a_miss`: URL `redis://:s3cret-pw@127.0.0.1:<closed port>/0` (`_closed_port` from `tests/test_service_gate.py:82`). `get(client, tenant, key)` is `None`; `put(..., "complete", ttl_s=60)` with a citation that has a `chunk_id` returns. Then a small fake client (async `get` returns the given bytes): `b"{not json"`, `b"[1]"`, `b"\xff"`, a JSON entry with `"chunk_id": 5`, one with no `chunk_id`: all `None`. Capture logs with `monkeypatch.setattr(answer_cache, "log", structlog.get_logger())` and `capture_logs()` (pattern `unit/test_cognito_jwt.py:482-486`). Assert every entry has exactly the keys `{event, log_level, operation, error_type}` with `event == "valkey_error"`, both `get` and `put` appear, and `repr(entries)` holds no key, answer or `s3cret-pw`.
   - `test_silent_server_is_a_miss`: `asyncio.start_server` whose handler does `await reader.read(); writer.close()` and never replies. `get` returns `None` inside `asyncio.timeout(1)`. Close the client before the server (3.12 `wait_closed` waits for handlers).
   - `test_build_valkey_options`: read `client.connection_pool.connection_kwargs`. For `redis://`: `socket_connect_timeout == 0.05`, `socket_timeout == 0.05`, `retry._retries == 0`, no `ssl_check_hostname`. For `rediss://u:p@h:6379/0` with `socket_timeout_s=15`: `socket_timeout == 15`, `ssl_check_hostname is True`.

3. `backend/tests/conftest.py`: beside `KAFKA_BOOTSTRAP` (`:50`) add `TEST_VALKEY_URL = os.environ.get("VALKEY_URL", "")`, read at import because `settings_env` deletes Settings keys. No `TEST_ENV` change. (1, 7)

4. `backend/tests/integration/conftest.py`: add fixture `valkey() -> AsyncIterator[Valkey]`. `require_service("Valkey", bool(TEST_VALKEY_URL), ...)`; build with `build_valkey(settings, socket_timeout_s=1.0)` from `Settings(_env_file=None).model_copy(update={"valkey_url": SecretStr(TEST_VALKEY_URL)})`; `ping`, and on `ValkeyError` call `require_service("Valkey", False, type(exc).__name__)`; yield; `aclose()`. One client per test. Without this gate a dead Valkey would pass the miss tests. (1, 7)

5. `backend/tests/integration/test_answer_cache.py` (14 cases to 13). Update the module docstring. `_store` takes `(client, tenant_id, key, ...)` and calls the new `put`. (1, 2)
   - Remove `_rows`, `_age`, `test_expiry_is_on_the_database_clock`.
   - `test_ttl_expiry` becomes `test_put_sets_tenant_key_and_ttl`: the key is 64 hex chars; `name = f"fa:ac:{world.a['tenant']}:{key}"`; `0 < await valkey.ttl(name) <= 86400` with `ttl_s=Settings().answer_cache_ttl_s`; `get` returns the same answer, citations, document ids and de-duplicated chunk ids.
   - `test_cross_tenant_miss`: assert the hit for A first, then `get(valkey, world.b["tenant"], key)` with the same key is `None`.
   - `test_incomplete_turns_not_cached`: `valkey.exists(name) == 0` for `failed`, `refused`, `interrupted`; `complete` then gives 1.
   - Port to the client: `test_miss_after_new_version`, `test_put_replaces_the_entry` (no `_age`), `test_put_refuses_citations_without_a_chunk_id` (still `KeyError`, `exists == 0`).
   - Keep `test_database_errors_do_not_hold_bound_values` (only test of `hide_parameters=True`), without `put`: `session.execute(text("SELECT current_setting('app.tenant_id'), CAST(:answer AS text)"), {"answer": answer})`. No cast to int (asyncpg would quote the value).
   - The five `test_refetch_*` functions stay as they are.

6. `backend/tests/test_migrations.py`: `HEAD = "0006"` (`:36`). New `test_answer_cache_dropped_and_roundtrip(new_database)`: `_alembic(db, "upgrade", "0005")`; save `_dump(db)` and the access lines (query below) and assert the lines hold `owner fa_owner`; `upgrade head`, `to_regclass('public.answer_cache')` is null; `downgrade 0005`, dump and access lines equal the saved ones; `downgrade base`; `upgrade head`, table gone and version `HEAD`. `_dump` hides owner and grants, hence the query. (4)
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

7. `backend/tests/test_settings.py`: add `test_valkey_url` (default `redis://localhost:6379/0`; `rediss://u:p@h:6379/0` accepted; `http://x`, `http://u:s3cret-pw@x`, `redis://u:s3cret-pw/x@h:6379/0` and `""` raise `ValidationError` naming `VALKEY_URL` without `s3cret-pw`; `repr(build())` hides a password). Add `"VALKEY_HOST_PORT"` to `ports` (`:310`). Do not add `VALKEY_URL` to `REQUIRED_KEYS` or `SECRET_KEYS`. (5)

8. `backend/tests/test_lifespan.py`: the extra test. `client = MagicMock(aclose=AsyncMock())`; `patch("src.main.build_valkey", return_value=client)` around `_enter_lifespan()`; assert `app.state.valkey is client`, built once, `client.mock_calls == [call.aclose()]` (so no connect or ping).

9. `backend/tests/test_service_gate.py` (counts are collected cases): `:33` `test_migrations.py` 6 to 7 (update the comment); `:46` `test_answer_cache.py` 14 to 13; `:50` `test_rls_roles.py` 23 to 22; `:324` expect `postgres kafka migrate valkey`, wrapped to stay within 100 columns. Leak matrix 29, v3 schema 6, generations 16 unchanged. (4, 7)

10. `backend/tests/integration/rls_support.py`: delete the `answer_cache` entry (`:99-106`) and the name at `:152` and `:163`; drop `T1` from the import (`:15`, its only use is `:105`). (4)

11. `backend/tests/integration/test_leak_matrix.py`: `:63` to `"chunks" in tables`; remove `"answer_cache"` at `:138`, `:206`, `:226`. (4)

12. `backend/tests/integration/test_rls_roles.py`: remove `answer_cache` from `subject` (`:63`) and the DELETE grant (`:75`); remove the four `answer_cache.<col>` names (`:79-80`), keep `tenants.*`; delete `test_worker_cannot_read_answer` (`:150-159`). (4)

13. `backend/tests/integration/test_v3_schema.py`: delete the `answer_cache` columns (`:139-146`) and PK (`:265`); `len(COLUMNS) == 18` (`:551`); unlogged tables `== []` (`:561`). (4)
    `test_generations.py`: **no change** although the ticket lists it: `test_downgrade_of_0005` goes head, 0004, head and passes through 0006 as is.

14. `tests/ci/test_ci_workflow.py`: add to `WorkflowPolicyTest` (7)
    ```python
    def test_valkey_image_is_digest_pinned_and_matches_compose(self) -> None:
        pattern = r"image: (valkey/valkey:[\w.-]+@sha256:[0-9a-f]{64})"
        compose = re.findall(pattern, (ROOT / "docker-compose.yml").read_text())
        self.assertEqual(len(compose), 1)
        self.assertEqual(re.findall(pattern, job_block("backend-integration")), compose)
    ```

### C. Migration and roles

15. `backend/migrations/versions/0006_drop_answer_cache.py` (new): `revision = "0006"`, `down_revision = "0005"`, docstring says why. First check that the head on `origin/master` is still `0005`; else take the next number and move every `0005`/`0006` here. `upgrade`: `op.execute("DROP TABLE answer_cache")`. `downgrade`: literal SQL, one statement per `op.execute`, in this order. Wrap every long line with adjacent string literals (ruff E501; `ruff format` does not fix it). Add no other policy or grant. (4)
    ```sql
    CREATE UNLOGGED TABLE answer_cache (
        tenant_id            uuid NOT NULL REFERENCES tenants (id),
        cache_key            text NOT NULL,
        answer               text NOT NULL,
        citations            jsonb NOT NULL,
        source_document_ids  uuid[] NOT NULL,
        expires_at           timestamptz NOT NULL,
        PRIMARY KEY (tenant_id, cache_key)
    );
    ALTER TABLE answer_cache OWNER TO fa_owner;
    ALTER TABLE answer_cache ENABLE ROW LEVEL SECURITY;
    ALTER TABLE answer_cache FORCE ROW LEVEL SECURITY;
    CREATE POLICY answer_cache_app ON answer_cache AS PERMISSIVE FOR ALL TO fa_app
        USING (tenant_id = current_setting('app.tenant_id')::uuid)
        WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid
            AND tenant_id <> '00000000-0000-7000-8000-000000000001'::uuid);
    CREATE POLICY answer_cache_eval ON answer_cache AS PERMISSIVE FOR SELECT TO fa_eval
        USING (tenant_id = current_setting('app.tenant_id')::uuid);
    CREATE POLICY answer_cache_eval_pin ON answer_cache AS RESTRICTIVE FOR SELECT TO fa_eval
        USING (tenant_id IN ('00000000-0000-7000-8000-000000000002'::uuid,
            '00000000-0000-7000-8000-000000000001'::uuid));
    CREATE POLICY answer_cache_worker ON answer_cache AS PERMISSIVE FOR ALL TO fa_worker
        USING (tenant_id = current_setting('app.tenant_id')::uuid)
        WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid);
    GRANT SELECT, INSERT, UPDATE ON answer_cache TO fa_app;
    GRANT SELECT ON answer_cache TO fa_eval;
    GRANT DELETE ON answer_cache TO fa_worker;
    GRANT SELECT (tenant_id, cache_key, source_document_ids, expires_at) ON answer_cache TO fa_worker;
    ```

16. `backend/src/db/rls.py`: delete `"answer_cache": _SHARED,` (`:42`; `_SHARED` stays for `outbox`), or the api refuses to start at 0006. Add "0006 drops answer_cache" to the module docstring. (4)

### D. Config

17. `backend/src/config.py`: docstring `:57` "No secret has a default" becomes "No credential has a default"; field beside `answer_cache_ttl_s` (`:174`, which stays); validator after `_url_safe`. Do not reuse or change `_url_safe`. (5)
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

### E. Logic

18. `backend/src/cache/valkey.py` (new). No ping, no log. Absolute imports keep the file name from shadowing the package. (1, 3)
    ```python
    from valkey.asyncio import Valkey
    from valkey.asyncio.retry import Retry   # not valkey.retry
    from valkey.backoff import NoBackoff

    def build_valkey(settings: Settings, *, socket_timeout_s: float = 0.05) -> Valkey:
        url = settings.valkey_url.get_secret_value()
        # valkey-py skips the hostname check of rediss:// unless asked; redis:// refuses the argument.
        tls: dict[str, bool] = (
            {"ssl_check_hostname": True} if url.lower().startswith("rediss://") else {}
        )
        client: Valkey = Valkey.from_url(
            url,
            socket_connect_timeout=0.05,
            socket_timeout=socket_timeout_s,
            retry=Retry(NoBackoff(), 0),
            **tls,
        )
        return client
    ```
    Keep `decode_responses` off.

19. `backend/src/cache/answer_cache.py`: remove `_GET`, `_PUT`; rewrite the module docstring (Valkey; the tenant border is the key name; only operation and error class are logged). Keep `_KEY_VERSION`, `_CHUNKS`, `CachedAnswer`, `CitedChunk`, `cache_key`, `_chunk_ids`, `refetch_cited_chunks`. Add `log = structlog.get_logger()`, `_Entry(BaseModel)` with `answer: str`, `citations: list[dict[str, Any]]`, `source_document_ids: list[uuid.UUID]`, and `_name(tenant_id, key) -> str` returning `f"fa:ac:{tenant_id}:{key}"`. (1, 3)
    - `async def get(client: Valkey, tenant_id: uuid.UUID, key: str) -> CachedAnswer | None`: inside one `try`: `raw: bytes | None = await client.get(_name(...))`; `None` if absent; `_Entry.model_validate_json(raw)`; return `CachedAnswer(..., _chunk_ids(entry.citations))`. `except Exception as exc`: `log.warning("valkey_error", operation="get", error_type=type(exc).__name__)`, return `None`.
    - `async def put(client: Valkey, tenant_id: uuid.UUID, key: str, answer: str, citations: list[dict[str, Any]], source_document_ids: Sequence[uuid.UUID], status: str, *, ttl_s: int) -> None`: return unless `status == "complete"`; `_chunk_ids(citations)` outside the `try` (still raises); `value = json.dumps({"answer", "citations", "source_document_ids": [str(i) ...]})`; `try: await client.set(_name(...), value, ex=ttl_s)`; same `except` with `operation="put"`.
    - Never `exc_info`, `log.exception` or `str(exc)`; no `except BaseException`, so cancel still propagates.
    - Docstrings keep the old notes (a hit is not yet releasable; the answer is already redacted) and say `tenant_id` is `Principal.tenant_id`, never from the request body.

20. `backend/src/main.py`: import `build_valkey`; `app.state.valkey = build_valkey(settings)` before `init_tracing` (`:79`); after `yield`, `await app.state.valkey.aclose()` after the tracer shutdown, before `app_shutdown`. Do not log the URL. `/readyz` unchanged.

### F. Wiring

21. `docker-compose.yml` (6)
    - `x-backend-env`, "Fixed inside the compose network": `VALKEY_URL: redis://valkey:6379/0` (a literal, so the `localhost` URL exported by Make never reaches a container).
    - Service `valkey` after `kafka`, no volume: `image: <IMG>`; `command: ["valkey-server", "--maxmemory", "128mb", "--maxmemory-policy", "volatile-lru", "--save", "", "--appendonly", "no"]`; `ports: ["127.0.0.1:${VALKEY_HOST_PORT:-6379}:6379"]`; `healthcheck` `test: ["CMD", "valkey-cli", "ping"]`, interval 5s, timeout 5s, retries 10. No `--bind`.
    - `api.depends_on`: add `valkey: {condition: service_started}`. `migrate` gets none. Header comment names valkey.

22. `.env.example` (5, 6): `VALKEY_HOST_PORT=6379` after `API_HOST_PORT` (`:45`); **uncommented** `VALKEY_URL=redis://localhost:6379/0` with a comment above (same port as `VALKEY_HOST_PORT`, percent-encode a password, no query string); add Valkey to the tests comment (`:127-129`).

23. `.env.integration` (beyond the ticket: its header asks for non-default ports, else `test-integration` collides with a dev stack): `VALKEY_HOST_PORT=16379` with the other ports. No `VALKEY_URL`. (7)

24. `Makefile` (7): append `valkey` after `migrate` in `DEPS_UP` (`:26`; `test_service_gate.py:345` matches `postgres kafka migrate`); after the `KAFKA_BOOTSTRAP` export: `test-integration: export VALKEY_URL = redis://localhost:$(or $(call dotenv,VALKEY_HOST_PORT),6379)/0`. Comments `:1` and `:13` name valkey.

25. `tests/compose/check_compose.sh` (6). Line numbers are today's, so make the `:61-65` replacement last or match by content.
    - `-e 's/^VALKEY_HOST_PORT=.*/VALKEY_HOST_PORT=36379/'` in the first `sed` and `46379` in the second; after `:57` `echo "$images" | grep -qF '<IMG>' || fail "valkey pin missing"`; `"valkey"` in the tuple (`:78`); `6379` in the stray-port loop (`:92`) and its message (`:102`); valkey in the message `:108`; `0005` to `0006` at `:114` and `:117`. `:58` needs no change.
    - Header comment `:3-4`: the static checks now need the docker CLI and python3 (they still need no daemon); the runtime checks need a daemon and network.
    - Replace `:61-65` (the `host_ip:` grep and its `echo`) with exactly this. The grep passes a port without a host IP, because such a port emits no `host_ip` line.
    ```bash
    # Host ports bind to 127.0.0.1 only. A port without a host IP has no host_ip key at all.
    compose config --format json | python3 -c '
    import json, sys
    services = json.load(sys.stdin)["services"]
    bad = ["%s:%s has no 127.0.0.1 host IP" % (name, p.get("published"))
           for name, s in services.items() for p in s.get("ports", [])
           if p.get("host_ip") != "127.0.0.1"]
    if not services.get("valkey", {}).get("ports"):
        bad.append("valkey publishes no port")
    if bad:
        sys.exit("; ".join(bad))
    ' || fail "host ports not bound to 127.0.0.1"
    echo "ok: host ports bound to 127.0.0.1"
    ```

26. `.github/workflows/ci-backend.yml`, job `backend-integration` (7): service after `kafka`: `valkey:` with `image: <IMG>`, `ports: - 6379:6379`, `options: >-` `--health-cmd "valkey-cli ping" --health-interval 10s --health-timeout 5s --health-retries 5`; job env `VALKEY_URL: redis://localhost:6379/0` beside `KAFKA_BOOTSTRAP`. Name Valkey in the comment (`:126-129`) and step name (`:225`). No new job.

27. `backend/tests/docker/check_image.sh`: `0005` to `0006` at `:139` (twice) and `:140`. (4)

### G. Docs

28. `README.md` (`:14`, a Valkey row near `:23`, `:34`, `:40-41` port and default 6379, `:86`), `docs/ci.md:20` (service `<IMG>` tag), `docs/repo-layout.md:19`: add valkey.

## Also touched (must change together)

- **Head 0005 to 0006**: `backend/tests/test_migrations.py:36`, `backend/tests/docker/check_image.sh:139-140`, `tests/compose/check_compose.sh:114,117`, `backend/src/db/rls.py` docstring. `test_rls_roles.py` and `test_v3_schema.py` import `HEAD`.
- **Test counts**: `backend/tests/test_service_gate.py:33,46,50` (7, 13, 22) and the `DEPS_UP` string `:324`.
- **Table lists**: `rls.py`, `rls_support.py`, `test_leak_matrix.py`, `test_rls_roles.py`, `test_v3_schema.py`.
- **Service lists**: `docker-compose.yml`, `Makefile`, `check_compose.sh`, `ci-backend.yml`, `README.md`, `docs/ci.md`, `docs/repo-layout.md`.
- **Settings and port lists**: `config.py`, `.env.example`, `.env.integration` (port only), compose `x-backend-env`, `test_settings.py` `ports`. Not `TEST_ENV`, `REQUIRED_KEYS`, `SECRET_KEYS`. The `VALKEY_HOST_PORT` line in `.env.example` and the `ports` entry must land together. `factory/sde/scripts/worktree.py` picks the new `*_HOST_PORT` up by itself.
- **Image string**: compose, `ci-backend.yml`, `check_compose.sh` (E7-T11 reuses it).
- **Dependency**: `pyproject.toml` with `poetry.lock`.
- **Same-file risk**: E2-T7, T8, T13, T17 also add a migration. After a rebase check the head again; renumber file, `down_revision`, the head pins and the `"0005"` of the new test.

### Notes of research-check.md

| note | handled in |
|---|---|
| E501 on four SQL lines of 0006, the `tls` line, `test_service_gate.py:324` | edits 15, 18, 9; `ruff check .` below |
| the lifespan test is `backend/tests/test_lifespan.py` | edit 8 |
| `VALKEY_URL` uncommented in `.env.example` | edit 22 |
| relock with Poetry 2.1.2 | edit 1, commands below |
| root `poetry.lock` already stale | no change (out of scope) |

## Commands to prove it

From `/Users/keshav/Projects/sage`. Docker running; ports 5432, 6379, 8000, 9092, 35432, 36379, 38000, 39092, 45432, 46379, 48000, 49092 free; `psql` and `pg_dump` 17 on PATH.

Once, after edit 1 (`<S>` = your scratchpad):
```
python3 -m venv <S>/poetry212 && <S>/poetry212/bin/pip install poetry==2.1.2
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- sh -c 'cd backend && <S>/poetry212/bin/poetry lock && <S>/poetry212/bin/poetry check --lock && poetry install --with dev'
```
Then:
```
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- sh -c 'cd backend && poetry run pytest -q tests/unit/test_answer_cache_valkey.py tests/unit/test_answer_cache_key.py tests/test_settings.py tests/test_lifespan.py tests/test_service_gate.py'
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- make test-unit
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot integration -- make test-integration
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- python3 -m unittest discover -s tests/ci -p 'test_*.py'
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- sh -c 'set -a; . ./.env.integration; set +a; cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- bash scripts/check_no_litellm.sh
python3 -I factory/sde/scripts/worktree.py run E2-T10 --slot compose -- env COMPOSE_FILE=docker-compose.yml tests/compose/check_compose.sh
python3 -I factory/sde/scripts/worktree.py run E2-T10 -- bash backend/tests/docker/check_image.sh
```

Edit 25 check, run by the planner (attempt 2) with `RUNTIME=0` and Docker Compose v5.1.2, on scratch copies of the worktree compose file and `check_compose.sh` with the snippet spliced in and a `valkey` service added (`docker compose config --format json`, no daemon work):

| `valkey` `ports` | result |
|---|---|
| `127.0.0.1:${VALKEY_HOST_PORT:-6379}:6379` | passes, exit 0, `ok: host ports bound to 127.0.0.1` |
| `36379:6379` (no host IP) | fails, exit 1, `valkey:36379 has no 127.0.0.1 host IP` |
| `${VALKEY_HOST_PORT:-6379}:6379` | fails, exit 1, `valkey:6379 has no 127.0.0.1 host IP` |
| `0.0.0.0:36379:6379` | fails, exit 1, same message |
| no `ports` key | fails, exit 1, `valkey publishes no port` |
| no `valkey` service | fails, exit 1, `valkey publishes no port` |

The old `:62` pipeline on the `36379:6379` file does not fire (it lets the port through).

## Out of scope

- Request limits (E2-T14), turn stream and the whole-turn test with Valkey stopped (E2-T11), erasure purge (E4-T7, E7-T24), ElastiCache (E8-T12), ECS container (E7), live full-stack run (E9-T1).
- A prod check for `rediss://`, refusing query strings in the URL, an outer per-call time limit, an error metric (E8-T3).
- `CLAUDE.md`, root `poetry.lock`, `api/probes.py`, `test_generations.py`, `unit/test_answer_cache_key.py`.

## Decisions

1. **Tenant border.** No RLS behind `get`/`put` any more. The border is `tenant_id` in the key name, the tenant inside the hash and the RLS re-read of cited chunks. The re-read does not catch an entry that cites only public chunks, so `tenant_id` is a required `uuid.UUID` argument taken from the principal. E2-T11 is the first caller and must do so.
2. **`except Exception`** in `get` and `put`, not `ValkeyError`: decode, pydantic, `uuid` and `RuntimeError` errors are not `ValkeyError`. Class name only, since server and pipeline messages can hold keys and values.
3. **Beyond the ticket:** `ssl_check_hostname=True` for `rediss://` (without it any host's certificate is accepted and the URL carries a password); the validator also refuses a URL with no host or a bad port (the port error would quote part of a password).
4. **`VALKEY_URL` has a default** although the repo rule gives secrets none (ticket ASSUMPTION; arch gives none). The 50 ms stays in code, as the ticket and arch 04 4.13 fix it. It is per socket operation, so a cold connection can take a few times that.
5. **The drop breaks expand-only on purpose** (arch 05:55). An api image from before E2-T10 does not start on a 0006 database until `alembic downgrade 0005`. Already in the epic `decision.md`; say it in the PR body.
6. **`OWNER TO fa_owner` in the downgrade**: without it a later `fa_owner` downgrade of 0003 fails; only the new migration test sees it.
7. Pins `valkey` 6.2.0 and `<IMG>` (arch 11 "pinned at implementation"). No image vulnerability scan was proven by research.
8. **Port check reads JSON** (edit 25) and covers every service, not only `valkey`. This replaces the research note that `:62` already covers the new port: it does not. `RUNTIME=0` now needs python3, which the runtime checks and the CI runner already have.
