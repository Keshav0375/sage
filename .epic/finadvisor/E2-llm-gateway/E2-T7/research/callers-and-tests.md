# E2-T7 (e) Callers, tests, pins and docs that the ledger change reaches, and the cassette mechanics

W = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T7`. Paths below are relative to W.

## Answer

### 1. Constructor `KongTransport(settings, http, ledger)`

No code in `backend/src` builds a `KongTransport`. `main.py` does not (E2-T11 will). Four test sites break.

| path:line | reason | today | new value |
|---|---|---|---|
| `backend/src/llm_gateway/transport.py:24` | the signature | `def __init__(self, settings: Settings, http: httpx.AsyncClient) -> None:` | add `ledger: Ledger` (required) |
| `backend/src/llm_gateway/transport.py:29,37` | optional kwargs `request_id`, `tenant_id`, `turn_id`, `month` | `stream(self, role, body)`, `post_json(self, role, body, timeout_s)` | add keyword-only args, all default None |
| `backend/src/llm_gateway/gateway.py:66` | passes ids from `GatewayRequest` | `self._transport.stream(request.role, body)` | add `request_id=`, `tenant_id=`, `turn_id=` |
| `backend/tests/llm_gateway/support.py:229` | constructor (`gateway_over`, used by test_parser, test_retry, test_payload) | `LLMGateway(KongTransport(settings, http), settings)` | pass a fake ledger (optional `ledger` arg on `gateway_over`) |
| `backend/tests/llm_gateway/test_retry.py:187` | constructor | `KongTransport(settings, http)` | pass a fake ledger |
| `backend/tests/llm_gateway/test_payload.py:170` | constructor | `KongTransport(build_settings(), http)` | pass a fake ledger |
| `backend/tests/integration/test_llm_gateway_stub_kong.py:41` | constructor | `KongTransport(settings, http)` | pass a fake ledger (test count stays 1) |

`KongPost` Protocol: defined at `backend/src/llm_gateway/types.py:146`; the only user is `backend/tests/llm_gateway/test_types.py:18,81` (`assert hasattr(KongPost, "post_json")`). No retrieval code uses it yet. Extra optional kwargs keep `KongTransport` compatible. No change.

### 2. Migration 0007 (head today is 0006)

| path:line | reason | today | new value |
|---|---|---|---|
| `backend/migrations/versions/0007_*.py` (new) | the migration | none | `revision = "0007"`, `down_revision = "0006"`; downgrade drops the 4 columns |
| `backend/tests/test_migrations.py:36` | head pin | `HEAD = "0006"` | `"0007"` (test_v3_schema and test_rls_roles import it) |
| `tests/compose/check_compose.sh:141` | head pin | `[ "$version" = "0006" ]` | `"0007"` |
| `tests/compose/check_compose.sh:144` | message | `ok: alembic 0006, ...` | `0007` |
| `backend/tests/docker/check_image.sh:139` | head pin | `[ "$version" = "0006" ] \|\| fail "... expected 0006"` | `0007` (both) |
| `backend/tests/docker/check_image.sh:140` | message | `at revision 0006` | `0007` |
| `backend/tests/integration/test_v3_schema.py:183-192` | `COLUMNS["llm_ledger"]` | 8 columns | add `"tenant_id": "uuid"`, `"turn_id": "uuid"`, `"month": "date"`, `"estimated": "boolean"` |
| `backend/tests/integration/test_v3_schema.py:297-317` | `NULLABLE` | has `"llm_ledger.request_id"` | add `"llm_ledger.tenant_id"`, `"llm_ledger.turn_id"` |
| `backend/tests/integration/test_v3_schema.py:319-336` | `DEFAULTS` | has `"llm_ledger.ts": "now()"` | add `"llm_ledger.estimated": "false"` (`month` has no default) |
| `backend/tests/integration/test_leak_matrix.py:133-136` | insert as `fa_app` would fail on `month NOT NULL` | `(id, provider, model, tokens_in, tokens_out, cost_usd) VALUES ($1, 'p', 'm', 1, 1, 0.5)` | add `month` and `'2026-12-01'` (D6) |

The leak-matrix insert is the only `INSERT INTO llm_ledger` in the tree.

No change: `GLOBAL_TABLES` (test_v3_schema.py:213 keeps `llm_ledger`, so `TENANT_FK` expects no FK), `UNIQUE_KEYS`, `CHECKS`, `len(COLUMNS) == 18`, `src/db/rls.py:49`, grants in `test_rls_roles.py:65-68`, `db/schema.sql` (baseline only). So the migration adds no FK, check, index, grant or policy.

The downgrade must work: `test_v3_schema.py::test_migration_roundtrip`, `test_migrations.py` (`downgrade 0001`, `base`, `0005`), `test_generations.py:408` and `test_rls_roles.py:253,395,439` all pass through 0007.

**Trap, the backfill.** `llm_ledger` has FORCE RLS and only `read` and `insert` policies (`0003_roles_rls.py:239-240`). A migrate run by a non-superuser (`fa_owner`, or the RDS-like admin) therefore updates 0 rows with a plain `UPDATE`, and `SET NOT NULL` then fails on a non-empty ledger. Tests would not see it: they migrate empty databases. Inside the migration use: add `month date` nullable; `ALTER TABLE llm_ledger NO FORCE ROW LEVEL SECURITY`; `UPDATE llm_ledger SET month = date_trunc('month', ts AT TIME ZONE 'UTC')::date`; `ALTER TABLE llm_ledger FORCE ROW LEVEL SECURITY`; `SET NOT NULL`. `assert_role_safe` (rls.py:88-90) and test_rls_roles check that FORCE is on again.

### 3. Integration count: `test_service_gate.py`

`_collect` (lines 271-274) runs `pytest --collect-only -m integration -q` and keeps every line with `::`. Lines 288-294 then assert `len(ids) == EXPECTED_INTEGRATION_COUNT` and, per file, the number of ids that start with `tests/{name}::`. So the number is **collected node ids**: one plain test = 1, N plain tests = N, one test parametrized with k cases = k.

`EXPECTED_INTEGRATION_COUNT` is computed (line 58), so there is no literal total to edit: today 9 + 116 = 125. Add to `ADDED_INTEGRATION` (lines 39-55):

```python
    # The llm_ledger append as fa_app (E2-T7).
    "integration/test_llm_ledger.py": 1,  # = number of collected ids in the file
```

The file needs `pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]`. Without the `integration` mark, `test_unit_selection_has_no_integration_tests` (line 285) fails.

### 4. Guards and gates for the new files

- **`test_no_hardcoded_models.py:7-10`** matches `claude-(sonnet|haiku|opus)-…`, `gpt-\d`, `text-embedding-`, `DEFAULT_MODEL = "claude`, `JUDGE_MODEL = ` on every line (comments and docstrings too) of `backend/src/**/*.py`. It skips `path.name == "config.py"` (line 17). Exempt `src/llm_gateway/prices.py` there, best by relative path. `meter.py` and `transport.py` may not write `gpt-6.2-sol`: the fallback rate must be a name exported by `prices.py`. (The `sde:research-code` table says only `claude-*` is matched; that is stale.)
- **Imports:** `tests/unit/test_import_rules.py:38-49` forbids `llm_gateway` only `src.api`, `src.chat_pipeline` and `src.retrieval` other than `interfaces`/`types`. **`llm_gateway` may import `src.db` and `sqlalchemy`.** It also runs in CI alone (`ci-backend.yml:89`).
- **`tests/test_import_boundary.py:17`:** only `config.py` and `transport.py` may contain the string `kong_llm_base_url`.
- **Coverage:** `pyproject.toml:42-50` (`source=["src"]`, `fail_under = 80`, combined unit + integration); `backend/scripts/coverage_gate.sh:9-15` fails if a changed `src/*.py` is missing from `coverage.xml`, then `diff-cover --fail-under=90`. Migrations and tests are outside it. Both CI test jobs pass `--cov --cov-fail-under=0` (`ci-backend.yml:119,245`); `backend-coverage` applies the limits.
- **mypy:** `poetry run mypy src/` only (`ci-backend.yml:66`), `strict = true`, `warn_return_any`, `disallow_untyped_defs`, Python 3.12 (`pyproject.toml:56-62`); mypy 2.1.0 locked. `prices.py`, `meter.py` and `transport.py` are under it; tests and migrations are not.
- **ruff:** `backend/ruff.toml`, line 100, `E,F,I,N,UP,B,A,SIM`, covers src, tests and migrations; `ruff format --check`.
- **Settings:** the ticket needs no new one, so `.env.example`, `config.py`, `test_settings.py` stay. If one is added: `config.py` + `.env.example`; `test_settings.py:311-318,385-` fail on an example key that `config.py` does not read.
- **`test_service_gate.py:222-229`:** no test file may contain `local`+`dev`.

### 5. Docs

| path:line | change |
|---|---|
| `docs/testing.md` (new section near lines 8-45) | list the 7 `openai_*` cassettes, "UNVERIFIED (hand-made, not recorded)" |
| `docs/testing.md:43` | optional: the check command needs `-r`, see Trap below |
| `docs/repo-layout.md:15` | add the price table, cost meter and ledger (E2-T7) to the `llm_gateway/` row |
| `docs/repo-layout.md:17` | optional: names only revisions `0001`, `0002` |

No change: `docs/ci.md` (lists jobs and limits, no tables, modules or cassettes); `README.md:147-153` ("Later revisions are in `backend/migrations/versions/`"); `docs/architecture.svg` already names `llm_ledger`. There is no `docs/tables` directory and no doc with a column list of `llm_ledger`.

### 6. New files

`backend/src/llm_gateway/prices.py`, `meter.py`; `backend/migrations/versions/0007_*.py`; `backend/tests/llm_gateway/test_prices.py`, `test_transport_ledger.py`, `test_cassettes.py`; `backend/tests/integration/test_llm_ledger.py`; 7 files `backend/tests/fixtures/cassettes/openai_{answer_cited,answer_insufficient,answer_truncated,answer_429_then_200,answer_500_twice,answer_interrupted,degrade_cited}.json`.

### 7. Cassettes

**Format** (`backend/tests/helpers/http_replay.py:145-180`): top keys `version` (must be 1) and `interactions`; each has `request.method`, `request.url`, `response.status`, `response.headers` (list of `[name, value]`, required, may be `[]`), `response.body` (string), `response.body_encoding` (`"base64"` or anything else = UTF-8). Extra top keys such as `note` are ignored (the voyage cassette has one). This example is valid (429 then 200, same URL):

```json
{
  "note": "UNVERIFIED (hand-made, not recorded).",
  "version": 1,
  "interactions": [
    {
      "request": {"method": "POST", "url": "http://localhost:8000/llm/answer"},
      "response": {
        "status": 429,
        "headers": [["content-type", "application/json"], ["retry-after", "0"]],
        "body": "{\"error\":{\"message\":\"rate limited\"}}",
        "body_encoding": "utf-8"
      }
    },
    {
      "request": {"method": "POST", "url": "http://localhost:8000/llm/answer"},
      "response": {
        "status": 200,
        "headers": [["content-type", "text/event-stream"]],
        "body": "data: {\"choices\":[{\"index\":0,\"delta\":{\"content\":\"{\\\"sufficient\\\":false,\\\"sentences\\\":[]}\"},\"finish_reason\":null}]}\n\ndata: {\"choices\":[{\"index\":0,\"delta\":{},\"finish_reason\":\"stop\"}]}\n\ndata: {\"choices\":[],\"usage\":{\"prompt_tokens\":100,\"completion_tokens\":20,\"prompt_tokens_details\":{\"cached_tokens\":64,\"cache_write_tokens\":32}}}\n\ndata: [DONE]\n\n",
        "body_encoding": "utf-8"
      }
    }
  ]
}
```

- **Order** (lines 258-271): same method + URL → served in file order, then the last repeats. "500 twice" = two 500 entries; the gateway makes exactly 2 calls, 0.3 s apart (`gateway.py:29,90-91`).
- **429 needs `retry-after` from 0 to 1.5**, else the gateway does not retry (`gateway.py:92-98`).
- **Interrupted:** a body with content deltas and then nothing: no `finish_reason`, no `usage`, no `[DONE]`. It is a clean end at HTTP level; the gateway gives `error UPSTREAM_INTERRUPTED` and no retry (`gateway.py:140-141`; same shape as `test_retry.py:70-71`). A socket drop cannot be stored in a cassette.
- **Answer text** must have `sufficient` first, then `sentences`; sentence keys `text`, `citations`; citation keys `source`, `quote` (`parser.py:31-33,85-92`). Passages come from `support.passage("S1"/"S2")`.
- **Headers:** the loader serves them as written. It refuses the whole file text (note and body included) on `authorization|api-key`, any case (lines 41, 172). A *recording* also drops every header whose name contains `authorization, api-key, apikey, token, secret, cookie, password` (lines 45, 93-99), so `x-ratelimit-*-tokens` would vanish on re-record: leave them out or assert nothing on them. Never put `content-encoding` or `content-length` in a hand-made file.
- **Fixture discovery:** `replay` reaches only `tests/helpers/` through its conftest (`helpers/conftest.py:9`). `tests/llm_gateway/` has no conftest: add `from tests.helpers.http_replay import replay  # noqa: F401` in the test module (precedent `tests/unit/test_rerank.py:23,147`, with `# noqa: F811` on the parameter).
- **One cassette per session** (lines 243-244): a second `replay()` in the same test raises `ReplayError`. So `test_all_replay_offline` must be parametrized over the 7 names, or loop with its own `ReplaySession` and `close()` each.
- **Force strict:** the default is already strict (line 77). `monkeypatch.setenv` in the test body is too late for the fixture, which reads `os.environ` at setup (line 329). Use `ReplaySession(ReplayConfig(strict=True, record=False, cassette_dir=CASSETTE_DIR))`; that also blocks an ambient `REPLAY_RECORD=1` from overwriting hand-made files.
- **respx and `build_http_client()`:** yes, intercepted. The client is a plain `httpx.AsyncClient(trust_env=False)` (`transport.py:18-20`), and respx 0.23.1's default mocker patches `httpcore._async.connection_pool.AsyncConnectionPool` (`respx/mocks.py:262-272,339`). A client with `httpx.MockTransport` is *not* intercepted, so one test can mix a replayed stream with a MockTransport `post_json` (there is no embeddings or aux cassette in the list).
- **URL match:** `settings_env` deletes every Settings alias and `TEST_ENV` sets no `KONG_LLM_BASE_URL` and no model (`conftest.py:21-40,163-174`); `build_settings()` uses `_env_file=None`. So the defaults apply: `http://localhost:8000/llm` (`config.py:121`), answer `gpt-6.1-terra`, degrade/aux `gpt-6-luna`, offline `gpt-6.2-sol` (`config.py:123-126`). URL = base + `/` + role (`transport.py:54`).
- **Acceptance grep is empty by construction:** `grep -il '...' backend/tests/fixtures/cassettes` without `-r` on a directory reads no file. Use `grep -ril`, or scan `CASSETTE_DIR.glob("*.json")` in the test.

### 8. support.py helpers

There is **no fake ledger and no capturing transport in `support.py`**.

- Use `gateway_over(settings, handler)` (line 227), `make_request` (221), `collect` (232), `build_settings` (186), `sse_reply`/`sse_lines`/`reply` (177, 145, 160), `RAW_USAGE` (118: 100 in, 64 cached, 32 write, 20 out).
- The capturing transport is the `Capture` class in `test_payload.py:30-41` (not exported). `capture.requests[0].content` gives the body bytes.
- Add a `FakeLedger` to `support.py`: async `append(...)` that stores its arguments (and an option to raise).

Body bytes for criterion 3: the `replay` handle does not expose requests (only `served`, lines 197-203). Either use a capturing MockTransport that returns a `reply(...)`, or compute `len(httpx.Request("POST", url, json=build_body(request, settings)).content)` and round up `/3`. `tokens_out` 1200 is the `GatewayRequest` default (`types.py:78`).

## Evidence

Each list and the search behind it (all under W):

| list | pattern | path |
|---|---|---|
| constructor, KongPost | `KongTransport\|KongPost\|build_http_client\|LLMGateway\|llm_gateway` | `.` |
| inserts, table users | `llm_ledger` | `.` |
| head pins | `['"]000[0-9]['"]\|\b000[0-9]_\|HEAD_REVISION\|alembic (current\|heads)\|version_num\|revision *==\|downgrade.*000` (glob `!**/*.lock`) | `.` |
| RLS and column introspection | `attname *= *'tenant_id'\|'tenant_id'\|GLOBAL_TABLES\|TENANT_TABLES\|pg_attribute\|information_schema` (`*.py`) | `backend` |
| replay use | `http_replay\|replay\(\|pytest_plugins\|REPLAY_` | `.` |
| CI, coverage | `migrations\|0006\|llm_gateway\|cassette\|llm_ledger\|prices\|poetry run (pytest\|mypy\|ruff)\|--cov\|diff-cover\|fail.under\|compare-branch` | `{.github,tests,scripts,backend/scripts,Makefile,backend/Dockerfile,docker-compose.yml}` |
| docs | `llm_ledger\|cassette\|llm_gateway\|0006\|migration\|coverage` (`*.md`) | `docs`, `README.md` |
| contextvars | `bind_contextvars\|get_contextvars\|clear_contextvars\|request_id` | `backend/src` |
| capturing / fake helpers | `class Capture\|Capture\b\|FakeLedger\|class .*Ledger` | `backend/tests` |

Versions from `backend/poetry.lock`: respx 0.23.1, httpx 0.28.1, httpcore 1.0.9, structlog 25.5.0, pytest 9.0.3, mypy 2.1.0, diff-cover 12.1.1. respx and structlog sources read in `~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12`.

- PostgreSQL 17, https://www.postgresql.org/docs/17/ddl-rowsecurity.html: "Table owners normally bypass row security as well, though a table owner can choose to be subject to row security with ALTER TABLE ... FORCE ROW LEVEL SECURITY."
- https://www.postgresql.org/docs/17/sql-createpolicy.html: "If row-level security is enabled for a table, but no applicable policies exist, a \"default deny\" policy is assumed, so that no rows will be visible or updatable."
- httpx 0.28.1 `_models.py:552-554,989-992`: `Response(content=bytes)` is read at construction and `aiter_bytes` serves `_content`.
- structlog 25.5.0 `testing.py:86-93`: `capture_logs` replaces the whole processor list, `merge_contextvars` included.

## For the plan

Files: the tables in 1, 2, 3, 5 and 6, plus `backend/tests/test_no_hardcoded_models.py:17`.

Traps beyond those above:
1. **Tee the stream where `aiter_bytes` reads.** A `MockTransport` reply built with `content=bytes` is pre-read, so a wrapper around `response.stream` sees nothing there (it does work through respx and with `support.reply`). Raw bytes may also be compressed.
2. `close()` can raise (`test_retry.py:90-97`): the append must not be skipped when `response.aclose()` fails, and still happens on early consumer close (`test_retry.py:155-164`).
3. `test_payload.py::test_post_json`: 500, the local 413 and `{"data":[1]}` (no usage) must append nothing.
4. In the ledger-failure log, pass `request_id`, model and tokens explicitly (`capture_logs` drops contextvars), and log only the exception class.
5. `month=None`: compute in SQL from `now()` (same transaction time as the `ts` default), not from the Python clock.
6. Bind test contextvars with `structlog.contextvars.bound_contextvars(...)` so they do not leak.
7. The integration test can use the `database` fixture of `test_v3_schema.py:348` and a SQLAlchemy sessionmaker on `_admin_url().set(username="fa_app", password=password("fa_app"), database=database)` (`rls_support.password`).

## Decisions

- Migration number is 0007 (D6: next free after 0006 on the worktree's base). If another ticket merges a migration first, all pins move with it.
- Backfill with NO FORCE / UPDATE / FORCE inside the migration (ASSUMPTION), rather than adding an UPDATE policy, which the ticket forbids.
- No new setting.

## Unverified

- Nothing was run (no shell). Counts, the backfill behaviour as a non-superuser and the cassette example come from reading code and docs.
- respx interception of `build_http_client()` is from the respx source, not from a run.
- `llm_ledger` read policy is `true` for `fa_app`, so with `tenant_id` it can read all tenants' spend rows. The ticket says to keep the policy (arch 05 5.4); noted for review only.
