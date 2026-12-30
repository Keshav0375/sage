# E2-T10 What exists for the answer cache, settings and lifespan, and what must change for Valkey

Scope: code, settings, lifespan, logging, their tests. Migrations/SQL tests, compose/CI and valkey-py behaviour belong to other parts.
All paths are under `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T10/` unless they start with `context/`.

## Answer

- The cache is Postgres only (`backend/src/cache/answer_cache.py`). `get`/`put` take an `AsyncSession`, RLS is the only tenant guard, nothing logs. No production code calls it (only tests). No Valkey client, dependency or `VALKEY_URL` exists. The lifespan has no `try/finally` and closes only the tracer.
- Change: rewrite `get`/`put` in place (client + `tenant_id`), new `backend/src/cache/valkey.py`, one `SecretStr` setting with its own validator, two lifespan lines, tests.
- Tenant risk: once RLS stops guarding `get`/`put`, the only guards are the key prefix, `tenant` inside the sha256 (`answer_cache.py:79`) and the RLS re-read of cited chunks. The re-read does not catch a wrong entry that cites only public chunks. So `tenant_id` must be `Principal.tenant_id` (`backend/src/auth/principal.py:43`, `uuid.UUID`).
- Failure risk: an exception that escapes is logged with its message and traceback (`main.py:154-161`, `:184`). `get`/`put` must catch `Exception` and log only the operation and class name. The URL validator must also read `.port`, because Python's port error quotes part of a badly encoded password.

Traps that break the build if missed:
1. `test_settings.py:310` has a fixed port set. `VALKEY_HOST_PORT` in `.env.example` fails `test_cognito_keys_loaded` unless added.
2. The autouse fixture deletes every Settings env key (`conftest.py:165-168`). Integration tests must capture `VALKEY_URL` at import time.
3. `.env.integration` is not in the ticket but needs `VALKEY_HOST_PORT` (its header says ports differ from dev defaults).
4. `test_service_gate.py:46` pins 14 tests in `test_answer_cache.py`.

## Evidence

### 1. Cache code today (`backend/src/cache/answer_cache.py`)

Module docstring `:1-5` (must be rewritten): "Every call runs in the caller's transaction, where the principal settings ... are set: row-level security is what keeps tenants apart. Nothing here logs."

```python
_KEY_VERSION = 1                                    # :21

@dataclass(frozen=True)                             # :45
class CachedAnswer:
    answer: str
    citations: list[dict[str, Any]]
    source_document_ids: list[uuid.UUID]
    chunk_ids: list[uuid.UUID]

class CitedChunk(NamedTuple):                       # :53
    content: str
    parent_id: uuid.UUID | None

def cache_key(*, question: str, tenant: uuid.UUID, tier: int, jurisdictions: Iterable[str],
    acl_version: int, user_corpus_epoch: int, public_corpus_epoch: int, as_of: date,
    embed_gen: int, prompt_version: str, model: str) -> str:            # :58-71
    """sha256 hex of everything that can change an answer. `question` is already redacted."""

def _chunk_ids(citations: list[dict[str, Any]]) -> list[uuid.UUID]:     # :94-96
    return list(dict.fromkeys(uuid.UUID(citation["chunk_id"]) for citation in citations))

async def get(session: AsyncSession, key: str) -> CachedAnswer | None:  # :99

async def put(session: AsyncSession, key: str, answer: str, citations: list[dict[str, Any]],
    source_document_ids: Sequence[uuid.UUID], status: str, *, ttl_s: int) -> None:   # :116-125
    if status != "complete":                                            # :130
        return
    _chunk_ids(citations)  # fails here, not on a later hit, when a citation has no chunk id

async def refetch_cited_chunks(
    session: AsyncSession, chunk_ids: Sequence[uuid.UUID], *, as_of: date
) -> dict[uuid.UUID, CitedChunk] | None:                                # :145-147
```

- `cache_key` raises `TypeError("as_of must be a date, not a datetime")` (`:74-75`). Hashed fields: `v`, `question` (whitespace-collapsed, casefolded), `tenant`, `tier`, `jurisdictions` (sorted set), `acl_version`, both epochs, `as_of`, `embed_gen`, `prompt_version`, `model` (`:76-91`).
- `get` returns `None` when no unexpired row, else `CachedAnswer(answer, citations, list(source_document_ids), chunk_ids=_chunk_ids(citations))` (`:105-113`).
- `put` returns `None`. A citation without `chunk_id` raises `KeyError` (test `:217-218`).
- `refetch_cited_chunks` returns `None` when any id is hidden by RLS, not valid at `as_of` or superseded, and when there is no id (`:153-158`). SQL `_CHUNKS` `:38-42` has `valid_range @> CAST(:as_of AS date) AND upper_inf(system_range)`.
- "status" is only compared with `"complete"`; `failed`, `refused`, `interrupted` write nothing.

Callers. Grep `answer_cache|cache_key|CachedAnswer|refetch_cited_chunks|from src\.cache|src\.cache` over the whole worktree:

| Symbol | backend/src | backend/tests | scripts/ and backend/scripts | docs/ |
|---|---|---|---|---|
| `cache_key` | none | `integration/test_answer_cache.py:19,75`; `unit/test_answer_cache_key.py:12,44` | none | none |
| `CachedAnswer` | none (only its module) | none by name | none | none |
| `get`, `put` | none | `integration/test_answer_cache.py:19,99,123,...,239` | none | none |
| `refetch_cited_chunks` | none | `integration/test_answer_cache.py:19,256` | none | none |

`backend/src/retrieval/embeddings.py:87 cache_key(text, model)` is an unrelated function. The future caller is E2-T11 (ticket line 91): "this ticket calls `get(app.state.valkey, tenant_id, key)`, `put(app.state.valkey, tenant_id, key, ...)` and `refetch_cited_chunks`): `answer` = a JSON array of the released sentence strings ... `citations` = the list of `citation` payloads, each with its `sentence` and `chunk_id`".

### 2. Settings (`backend/src/config.py`)

- `model_config` `:60-65`: `env_file=".env"`, `extra="ignore"`, `hide_input_in_errors=True`. Comment `:59`: "keeps env values (secrets included) out of ValidationError text."
- Docstring `:57`: "The one typed config. No secret has a default; a missing required key fails boot."
- `_env` `:51-53`: `Field(validation_alias=name, **kwargs)`.
- `answer_cache_ttl_s: int = _env("ANSWER_CACHE_TTL_S", default=86400, gt=0)` `:174` (stays).
- There is no secret URL setting. The database URL is built from parts (`:293-297`, `database_dsn_for`, with `quote(self.db_password.get_secret_value(), safe="")`). Secret string pattern: `db_password: SecretStr = _env("DB_PASSWORD")` `:74`, `_secret_not_blank` `:197-215`.
- The only scheme check is `_url_safe` `:234-253`. It must NOT be reused: it allows only http(s) and rejects credentials.

```python
    @field_validator("anthropic_base_url", "voyage_base_url", "cognito_jwks_url", mode="after")
    ...
        try:
            parts = urlsplit(value)
            host = parts.hostname
        except ValueError:
            raise ValueError("is not a valid URL") from None
        if parts.scheme not in ("http", "https") or not host:
            raise ValueError("must be an absolute http(s) URL")
```

Can a validation error print the input?
- `str(ValidationError)`: no, because of `hide_input_in_errors` (`:64`). Existing proof: `test_settings.py:140-147`, `:180-187`.
- `exc.errors()` keeps inputs unless asked not to. `entrypoint.py:65` uses `errors(include_input=False, include_url=False, include_context=False)` and logs field and type only. `model_lifecycle.py:87-88` calls `errors()` and reads only `loc` and `msg`. So a validator message must never contain the value.
- A new leak path: CPython 3.12.15 `urllib/parse.py:182`: `raise ValueError(f"Port could not be cast to integer value as {port!r}")`, inside the lazy `port` property (`:176-185`; `_hostinfo` `:205-217`). `urlsplit` itself does not check it. With `redis://user:pa/ss@host`, netloc ends at `/`, so the "port" is `pa`, part of the password. Read `.port` inside the `try` and raise `from None`, so neither our validator nor a later client parse prints it.

### 3. Lifespan and /readyz (`backend/src/main.py`)

- `lifespan` `:44-86`. Order: `configure_logging` `:46`, `Settings()` `:48`, cell check `:51-53`, `app.state.db` `:55`, `_check_db_role` `:64`, `app.state.auth` `:66`, `redactor` `:70`, `llm_client` `:73-76`, `tracer` `:79`, `yield` `:82`, then:

```python
    yield                                   # :82

    if app.state.tracer is not None:        # :84
        app.state.tracer.shutdown()
    log.info("app_shutdown")                # :86
```

- Failures: no `try/finally`. A startup error (`DirectoryInvalid` `:53`, `UnsafeRoleError` `:101`) propagates and nothing is closed. The DB engine and `llm_client` are never closed. A DB that cannot be asked only warns: `log.warning("startup_db_role_unchecked", error_type=type(exc).__name__)` `:103`. A raise during close would propagate out of the lifespan.
- `:77` logs `base_url=settings.anthropic_base_url`. Do not copy that for Valkey.
- `/readyz`: `backend/src/api/probes.py:105-120`, checks are `{"db": ..., "models": ...}` (`:110-113`). No change.
- Tests that run the real lifespan (they patch only `build_engine`, `create_redactor`, sometimes `init_tracing`), so `build_valkey` runs for real in them with no server: `tests/test_lifespan.py:13-22` (`:25`, `:39`), `tests/test_probes.py:283-298`, `tests/test_tracing.py:406`, `:421`, `tests/unit/test_cell_directory.py:33-39`, `tests/integration/test_rls_roles.py:179,183`. They stay green only if building and closing an unused client never connects (valkey-py part must confirm).
- `create_app()` without lifespan (test_probes, test_principal, test_cognito_jwt) has no `app.state.valkey`; nothing reads it yet.
- Module guards: `tests/unit/test_import_rules.py:38-49` restricts only `src.api`, `llm_gateway`, `retrieval`, so `src/cache/valkey.py` is fine. `test_retrieval_static.py:10` scans only `src/retrieval`. `test_tracing.py:666-673` bans langfuse imports outside tracing. No test lists the modules of `src/cache`.

### 4. Log setup (`backend/src/observability/logging.py`)

Processors `:12-24`: `merge_contextvars`, `add_log_level`, `TimeStamper(fmt="iso")`, `StackInfoRenderer()`, `format_exc_info`, `UnicodeDecoder()`, `JSONRenderer()`. `cache_logger_on_first_use=True` `:31`.
- There is NO allowlist or filter of field names or event names. Nothing needs to gain `valkey_error`.
- Tracebacks: the only `exc_info=True` calls in `src` are `main.py:160` (with `detail=str(exc)` `:158`) and `main.py:184`. A client exception reaches them only if `get`/`put` lets it escape. A warning with no `exc_info` and no `str(exc)` carries no traceback and no URL.
- Convention for a class name: `error_type=type(exc).__name__` (`main.py:103`, `probes.py:78`, `entrypoint.py:54`). Module logger: `log = structlog.get_logger()` (`main.py:31`).
- Capturing logs in a test: `monkeypatch.setattr(main, "log", structlog.get_logger())  # an uncached logger to capture` then `capture_logs()` (`tests/unit/test_cognito_jwt.py:482-486`; same at `tests/integration/test_retrieval_sql.py:308-310`). Without it a cached logger ignores `capture_logs` (`tests/test_tracing.py:56`).

### 5. Current tests

`backend/tests/integration/test_answer_cache.py` (marks `:27`: `integration`, `usefixtures("postgres_available")`). Local fixture `app` `:34-63` (fa_app transaction, needs `database`); `world` from `integration/conftest.py:73-75`; `conn`, `database` from `test_v3_schema.py:358,366`. Helpers `_key` `:66` (reads epochs from DB), `_store` `:90`, `_rows` `:102`, `_age` `:106`, `_chunk` `:245`, `_refetch` `:252`.

| Test (line) | Fixtures | Verdict | Ticket name |
|---|---|---|---|
| `test_ttl_expiry` :116 | world, conn, app | remove (ages rows by SQL); its hit assertions move to the new test | replaced by `test_put_sets_tenant_key_and_ttl` (new, crit. 1) |
| `test_expiry_is_on_the_database_clock` :138 | world, conn, app | remove | |
| `test_miss_after_new_version` :158 | world, conn, app | change (client) | |
| `test_incomplete_turns_not_cached` :174 | world, conn, app | change: assert the key does not exist | crit. 1 |
| `test_cross_tenant_miss` :187 | world, conn, app | change: same hash, `tenant_id=world.b["tenant"]` | crit. 1 |
| `test_put_replaces_the_entry` :197 | world, conn, app | change (no `_age`, no row count) | |
| `test_put_refuses_citations_without_a_chunk_id` :213 | world, conn, app | change: still `KeyError`, no key written | |
| `test_database_errors_do_not_hold_bound_values` :222 | database | remove (no insert any more); the unit leak test replaces it | |
| `test_refetch_returns_every_cited_chunk` :259 | world, conn, app | keep | |
| `test_refetch_misses_a_chunk_hidden_by_rls` :278 (2 params) | world, conn, app | keep | crit. 2 |
| `test_refetch_misses_a_chunk_of_another_tenant` :287 | world, conn, app | keep | |
| `test_refetch_misses_a_chunk_not_valid_at_as_of` :295 | world, conn, app | keep | |
| `test_refetch_misses_a_superseded_chunk` :304 | world, conn, app | keep | crit. 2 |

Today 14 collected. With the verdicts above (3 removed, 1 added) it is 12: set `test_service_gate.py:46` to the final number.

`backend/tests/unit/test_answer_cache_key.py`, all keep: `test_each_field_changes_key` :47, `test_field_borders_cannot_collide` :55, `test_jurisdictions_are_a_set` :63, `test_as_of_is_a_date_not_an_instant` :67, `test_ttl_setting_defaults_to_a_day_and_must_be_positive` :72 (monkeypatch; the others use only the autouse `settings_env`).

### 6. Every place that lists settings or env keys

| Place | What `VALKEY_URL` needs |
|---|---|
| `backend/src/config.py:57`, near `:174`, validators `:197-253` | field, own validator, fix the docstring |
| `.env.example:43-45` (host ports), `:121-122` | `VALKEY_HOST_PORT=6379`; `VALKEY_URL=redis://localhost:6379/0` |
| `.env.integration:24-27` | `VALKEY_HOST_PORT=<non-default, e.g. 16379>` |
| `backend/tests/conftest.py:21-40` `TEST_ENV` | nothing (default applies). Add `TEST_VALKEY_URL = os.environ.get("VALKEY_URL", "")` next to `KAFKA_BOOTSTRAP` `:50` |
| `backend/tests/test_settings.py:15-25` `REQUIRED_KEYS`, `SECRET_KEYS` | do NOT add (`:54-75` demand a placeholder value and message) |
| `test_settings.py:310` `ports = {...}` | add `"VALKEY_HOST_PORT"` |
| `test_settings.py:252-267`, `:305-321` | pass once `config.py` reads `VALKEY_URL` and the set above is updated |
| `docker-compose.yml:5-9` (`x-backend-env`, fixed block); `ANSWER_CACHE_TTL_S` already `:55` | `VALKEY_URL: redis://valkey:6379/0` (compose part) |
| `.github/workflows/ci-backend.yml:167-183` | `VALKEY_URL` (CI part); static job env `:29-38` needs nothing |
| `Makefile:26`, `:44-57` | `DEPS_UP`, export (compose/CI part) |
| `docs/repo-layout.md:19`, `docs/ci.md:20` | name the valkey service (compose/CI part). No docs file lists setting keys (grep `answer_cache\|Valkey\|answer cache\|cache/` in docs/: none) |

### 7. Arch rules, word for word

`context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058`
- :105 "| Answer cache | `fa:ac:{tenant_id}:{sha256}`, hash fields as in [12.6](12-ai-system.md#126-caching-d4-d8-adr-048) | 24 h | Tenant from the verified token. Every hit re-reads the cited passages under RLS and re-runs the verifiers | miss | miss: full price, correct answer |"
- :109 "Keys hold only uuids, a hash and a minute. Never a question, name, email, IP or token. The stream gets an event only after the verifiers released it."
- :110 "Client timeout 50 ms, except the blocking XREAD (15 s, longer than the heartbeat). A Valkey error never fails a turn. `/readyz` does not check Valkey."
- :96 Security, demo "localhost only", prod "TLS required, encryption at rest, RBAC user; private subnets; only the api, worker and job security groups". :97 "`volatile-lru`; every key has a TTL".
- :114 "The worker deletes `fa:ac:{tenant}:*` and `fa:turn:{tenant}:*` by SCAN (all tenants for a public document)." (E4-T7; the key format must be exact.)

`context/finadvisor/arch/deep-dive/12-ai-system.md#126-caching-d4-d8-adr-048`
- :139 key "`sha256(normalized redacted question, tenant, tier set, jurisdictions, acl_version, corpus_epoch of the user's tenant and of the public tenant, as_of, embed_gen, prompt_version, model)`"; "24 h (`ANSWER_CACHE_TTL_S=86400`)"; "hit re-fetches cited chunks under RLS and re-runs verifiers; turns that failed or were interrupted are not cached; no conversation history in the key, so the cache is only for a turn without history; exact-only because semantic caches show ~30% judge mismatch (arXiv 2411.13820)".

`12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9` :36 "hit: re-verify, stream stored answer, skip 6-12"; cache budget "10 / 30" ms.

`08-security-and-privacy.md#85-leak-path-controls`
- :123 "Valkey key `fa:ac:{tenant_id}:{sha256}`, tenant from the verified token, hash fields as in [12.6](12-ai-system.md#126-caching-d4-d8-adr-048); every hit re-reads the cited passages under RLS and re-runs the verifiers; 24 h TTL; purge on erase (8.9)"
- :127 "JSON logs with `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`; no bodies, queries, prompts, exception text"

`08-security-and-privacy.md#84-secrets-and-keys-d23` :104 "The Settings class has no secret defaults and refuses to boot on a missing value (E0-T3, done)."
`08-security-and-privacy.md#811-config-keys-failure-modes-and-done-checks` :189 "Config keys (typed `Settings`, no secret defaults; values set in the owning ticket, none invented here):"; :197 "`VALKEY_URL` (one SSM SecureString, user and password) | `rediss://` in prod, `redis://localhost` in demo (8.3)".

`06-interfaces-and-contracts.md#66-configuration-keys` :144 "`VALKEY_URL` is one SSM SecureString with user and password: `rediss://` in prod, `redis://localhost` in demo."

`11-tech-stack.md#112-data` :52 "client library pinned at implementation. `VALKEY_URL`: `rediss://` in prod, `redis://localhost` in demo | Valkey 8"

`05-data-model-and-storage.md#53-tables` :55 "Table `answer_cache` `(tenant_id, cache_key)` is dropped by the E2-T10 migration (the cache moves to Valkey, 4.13). It exists until then."

`09-observability.md#92-metrics-and-logs` :36 "`valkey_errors_total` | Valkey errors; a Valkey error never fails a turn" (metric is E8-T3).

`context/finadvisor/arch/decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume` :521 "Valkey holds the answer cache, the request limits and the SSE resume stream, and nothing else. ... It is never the only copy of data that must not be lost." :529 "Supersedes ADR-048 (Postgres store, \"No Valkey\"). Its key fields stay."

`decision-logs.md#adr-048-answer-cache-in-postgres` :755 "Superseded by ADR-058 (2026-12-26); the key fields stay." :761 "a hit re-fetches the cited chunks under RLS and re-runs the verifiers."

### 8. Differences between ticket and arch

1. Default for `VALKEY_URL`: the ticket gives `redis://localhost:6379/0` (marked ASSUMPTION). 08 8.4/8.11 and `config.py:57` say no secret defaults. The default holds no credential; keep the ticket, fix the docstring.
2. "hash fields as in 12.6" (04, 08) means the fields that are hashed, not a Valkey hash type. The ticket's `SET ... <json> EX` does not conflict.
3. "tier set" (arch) vs `tier: int` (code). Ticket says same fields; no change.
4. `refused` not cached: ticket and code say so; arch names only failed and interrupted.
5. "Only a turn without history": arch rule, the caller's job (E2-T11), not `put`'s.
6. Re-run of verifiers on a hit: E2-T11 / E6, not this ticket.
7. Prod TLS: the ticket accepts `redis://` in any profile; arch says `rediss://` in prod and ElastiCache refuses non-TLS (08 8.11 done-checks). No extra check asked.
8. Log fields: ticket "operation and error class"; 08 8.5 lists `error_code`; code uses `error_type`. No allowlist enforces either.
9. The 50 ms timeout is a code constant in the ticket; the repo rule says every tunable is in `Settings`. Arch fixes the value and names no key.

## For the plan

### `backend/src/config.py`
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
`urlsplit` and `SecretStr` are already imported (`:6`, `:8`). `_ =` because ruff selects `B` (`backend/ruff.toml:5`). Docstring `:57` becomes "No credential has a default".

### `backend/src/cache/valkey.py` (new)
`def build_valkey(settings: Settings, *, socket_timeout_s: float = 0.05) -> <async client>` with connect timeout 0.05 s, no retries, `settings.valkey_url.get_secret_value()`. No log, no ping. Constructor arguments come from the valkey-py part. The file name `valkey.py` is fine with absolute imports.

### `backend/src/main.py`
- `app.state.valkey = build_valkey(settings)` with the other clients (before `:79`); import `from src.cache.valkey import build_valkey`.
- After `yield`: close it after the tracer shutdown (so a close error cannot skip the trace flush), before `app_shutdown`. Method name: valkey-py part. E2-T11 later waits for turn tasks before this close.
- No `/readyz` change, no log of the URL.

### `backend/src/cache/answer_cache.py`
Remove `_GET`, `_PUT` (`:23-37`); keep `_CHUNKS`, `cache_key`, `CachedAnswer`, `CitedChunk`, `_chunk_ids`, `refetch_cited_chunks`, `text` and `AsyncSession` imports. Rewrite the docstring.
```python
log = structlog.get_logger()

class _Entry(BaseModel):
    answer: str
    citations: list[dict[str, Any]]
    source_document_ids: list[uuid.UUID]

def _name(tenant_id: uuid.UUID, key: str) -> str:
    return f"fa:ac:{tenant_id}:{key}"

async def get(client, tenant_id: uuid.UUID, key: str) -> CachedAnswer | None:
    try:
        raw = await client.get(_name(tenant_id, key))
        if raw is None:
            return None
        entry = _Entry.model_validate_json(raw)
        return CachedAnswer(entry.answer, entry.citations, entry.source_document_ids,
                            _chunk_ids(entry.citations))
    except Exception as exc:  # a cache problem is a miss; the message can hold the value or URL
        log.warning("valkey_error", operation="get", error_type=type(exc).__name__)
        return None

async def put(client, tenant_id: uuid.UUID, key: str, answer: str,
              citations: list[dict[str, Any]], source_document_ids: Sequence[uuid.UUID],
              status: str, *, ttl_s: int) -> None:
    if status != "complete":
        return
    _chunk_ids(citations)  # before the try: a citation without chunk_id still raises
    value = json.dumps({"answer": answer, "citations": citations,
                        "source_document_ids": [str(i) for i in source_document_ids]})
    try:
        await client.set(_name(tenant_id, key), value, ex=ttl_s)
    except Exception as exc:
        log.warning("valkey_error", operation="put", error_type=type(exc).__name__)
```
`model_validate_json` takes `str | bytes | bytearray` (pydantic 2.13.4 `main.py:743-745`, `poetry.lock:2238`). `client.get` / `client.set(..., ex=)` must be confirmed by the valkey-py part.

Traps: never `log.exception`, `exc_info` or `str(exc)` (a pydantic error can hold the answer). `except Exception` leaves task cancellation alone only if cancellation is not an `Exception` subclass (Python core: `CancelledError` is a `BaseException`). The `_chunk_ids` call on a stored value can raise more than `ValueError` (`chunk_id` may be a number or null), which is why the whole read is in one `try`.

### Criteria 1, 2, 3, 5

| # | Code today | Change | Test |
|---|---|---|---|
| 1 | Postgres row, RLS per tenant, `expires_at` from `ttl_s`; `put` writes only `complete` | key `fa:ac:{tenant}:{sha}`, `SET EX`, as above | `test_put_sets_tenant_key_and_ttl`: put under A; raw TTL of `fa:ac:{A}:{key}` in (0, 86400]; `get` equals answer, citations, ids, chunk_ids; `get(B, same key)` is None. `test_cross_tenant_miss`: assert the A hit first, else a dead Valkey makes "B is None" pass. `test_incomplete_turns_not_cached`: for the 3 statuses the raw key does not exist, then `complete` creates it |
| 2 | `refetch_cited_chunks` `:145-158` already does it | none | keep the two named tests unchanged |
| 3 | no client; DB errors raise | catch-all + `valkey_error` | new `tests/unit/test_answer_cache_valkey.py::test_down_is_a_miss`: `build_valkey` with `redis://:s3cret-pw@127.0.0.1:<closed port>/0` (closed-port helper pattern `test_service_gate.py:82-85`); `get` is None, `put` returns; `monkeypatch.setattr(answer_cache, "log", structlog.get_logger())` + `capture_logs()`; events are `valkey_error`; `repr(logs)` has no answer, key or password. Bad values with a tiny fake client whose `get` returns `b"{not json"`, `b"[1]"`, `b"\xff"`, a citation with `"chunk_id": 5`, and one with none |
| 5 | no setting | field + validator | `tests/test_settings.py::test_valkey_url`: default equals `redis://localhost:6379/0`; `rediss://u:p@h:6379/0` accepted; `http://x`, `http://u:s3cret-pw@x`, `redis://u:s3cret-pw/x@h:6379/0`, `""` raise; message has `VALKEY_URL`, not `s3cret-pw`; `repr(build())` hides the password |

Integration fixture (criteria 1, 3 tests): a `valkey` fixture that calls `require_service("Valkey", ...)` (pattern `test_kafka_reachable.py:43-45`, `conftest.py:80-87`) when `TEST_VALKEY_URL` is empty or unreachable, builds with `Settings(...).model_copy(update={"valkey_url": SecretStr(TEST_VALKEY_URL)})` (pattern `test_answer_cache.py:224-232`), uses a larger `socket_timeout_s` (e.g. 1.0) so a slow runner does not turn a swallowed timeout into a flaky miss, and closes the client. Keys persist across tests in one run; `world` tenants have random uuids, so they do not collide.

Add one small check to `tests/test_lifespan.py`: `app.state.valkey` exists after start and is closed after exit (no server needed, if the valkey-py part confirms).

Hand to other parts: `rls.py:42` and the SQL tests that name `answer_cache`; compose, CI, Makefile, `tests/ci`, `check_compose.sh`.

## Decisions

- One `except Exception` in `get`/`put`, not library error classes: covers timeouts, connection, decode and shape errors with no dependence on valkey-py's hierarchy.
- A stored value that does not parse also logs `valkey_error` (operation `get`, class only).
- Log field `error_type`, the codebase convention.
- Stored value parsed by a private Pydantic model (repo rule: Pydantic at boundaries).
- `json.dumps` and `_chunk_ids` stay outside the `try` in `put`: they are programming errors, not Valkey errors, and raise as today.
- Require a host in the URL, as `_url_safe` does.

## Unverified

- valkey-py (other part): no connect on construction or on closing an unused client; close method name; `get`/`set(ex=)` shape and bytes return; whether URL query parameters override the 50 ms timeouts; whether `from_url` raises at boot with URL text for a value our validator accepts (for example `redis://u:12/pw@h`, which parses as port 12); whether the library logs anything itself; mypy typing of the package.
- Pydantic lax-mode handling of wrong types inside `_Entry` is not checked; the bad-value test covers it.
- No tests or code were run (read-only, no shell). `git log` was not run. The worktree already has `ci-backend.yml`, so the earlier note `research/epico-E2-T10.md` (file "missing") is stale on that.
