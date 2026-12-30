# E2-T15 Backend changes: X-FA-* headers, traceparent, LANGFUSE_HOST check

All paths are in `context/.runtime/sde/worktrees/E2-T15/` unless noted. No test or code was run; library facts are read from the installed source.

## Answer

1. `backend/src/llm_gateway/transport.py`: add one `_trace_headers` helper, a `prompt_version` keyword on `stream` and `post_json`, and a `headers` argument on `_send`.
2. `backend/src/llm_gateway/gateway.py`: add one line, `prompt_version=request.prompt_version`.
3. `backend/src/config.py`: add one `field_validator("langfuse_host")` that runs only when enabled.
4. `KongPost`, `types.py`, `_ids`, `_url_safe` and every fake are unchanged.

## Evidence

### Callers, Protocols, fakes (grep over backend/ and tests/)

| Symbol | Where | Change |
|---|---|---|
| `_ids` | def `transport.py:36`; calls `:129`, `:158` | none |
| `KongTransport.stream` | def `transport.py:117`; only caller `gateway.py:66` (tests reach it through `LLMGateway`) | def gains `prompt_version`; caller passes it |
| `post_json` | def `transport.py:146`; Protocol `types.py:149` (`KongPost` `:146`); caller `retrieval/embeddings.py:273` (import `:24`); tests `test_payload.py:173,176`, `test_transport_ledger.py:150,152,205,207,227,258,345,456,507`; `test_types.py:81` (`hasattr`) | def gains an optional keyword; callers, Protocol and tests none. E2-T9's `post_json("aux", body, t)` also none |
| `_send` | def `transport.py:241`; calls `:130`, `:159` | new `headers` argument |
| `_url_safe` | def `config.py:272-277` (`voyage_base_url`, `cognito_jwks_url`); no other reference | none |
| `KongTransport(...)` construction | `tests/llm_gateway/support.py:257`, `test_cassettes.py:93`, `test_payload.py:171`, `test_retry.py:189`, `test_transport_ledger.py:136..455`, `unit/test_embed.py:80,133`, `integration/test_embedding_cache_s3.py:48`, `test_generations.py:382`, `test_llm_gateway_stub_kong.py:42` | none (constructor unchanged) |

No fake `post_json` or `stream` class exists. The doubles are `httpx.MockTransport`, `FakeLedger` and socket stubs. `integration/test_llm_gateway_stub_kong.py:35` reads only `apikey`, and `test_payload.py:102` asserts only `apikey`, so extra headers break neither.

### Import rule

`backend/tests/unit/test_import_rules.py:1-5`: "Nothing imports `src.api` except `src/main.py` (and `api` itself). `llm_gateway` and `retrieval` import neither `chat_pipeline` nor each other's internals (only `interfaces` or `types`)."
`_breaks` (`:38-49`) checks only those, so `llm_gateway` may import `src.observability.tracing.user_hash` (`tracing.py:213-215`, `sha256(...).hexdigest()[:16]`). `tracing.py` imports only `config` and `pii.fallback` from `src` (`:24-25`), so there is no cycle. `tests/test_import_boundary.py:10-17` (only `config.py` and `transport.py` name `kong_llm_base_url`) stays true.

### httpx 0.28.1 / h11 0.16.0 (`backend/poetry.lock:1263-1264`, `:1176-1177`)

Source read in the venv `finadvisor-backend-if0SgaXh-py3.12`:
- `httpx/_models.py:74-82`: `return value.encode(encoding or "ascii")`. A non-ASCII `str` raises `UnicodeEncodeError` in `build_request`. It is not an `httpx.RequestError`, so `gateway.py:80` does not catch it and the call crashes.
- `httpcore/_async/http11.py:144-148` builds `h11.Request` under `map_exceptions({h11.LocalProtocolError: LocalProtocolError})`. `h11/_headers.py:166` validates each value; `h11/_abnf.py:55-61` has `[^\x00\s]` words joined by space or tab. So CR/LF, NUL and leading or trailing whitespace raise `LocalProtocolError` at send. It is a `RequestError`, so the gateway retries and returns `UNAVAILABLE`. The h11 message holds the value (`"Illegal header value {!r}"`).
- h11 has no length limit in this path. A very long value would reach Kong. Kong's header-buffer limit was not checked.
- `MockTransport` skips h11, so tests must assert that the header is absent, not that a call raises.

This is a live risk: `request_id` is the client's `X-Request-Id`, unchecked (`observability/logging.py:42`).

### Header contract

| Header | Source | Absent when |
|---|---|---|
| `X-FA-Request-Id` | `ids["request_id"]` (keyword, else context) | none or unsafe |
| `X-FA-Tenant-Hash` | `user_hash(str(ids["tenant_id"]))` (keyword, else context) | `tenant_id` is None (offline or ingest) |
| `X-FA-Prompt-Version` | keyword `prompt_version`, only for role `answer` or `degrade` | other roles, none or unsafe |
| `X-FA-Trace-Sample` | `"0"` only if context `trace_sample is False`, else `"1"` | never. `0`, `"false"`, `None` and missing all give `"1"` |
| `traceparent` | context `traceparent` | not bound or unsafe (W3C form is not checked here; that is the plugin's part) |

- `prompt_version` comes from `GatewayRequest.prompt_version` (`types.py:81`), not from the `PROMPT_VERSION` constant (`gateway.py:27`).
- `tenant_id` is already passed at `gateway.py:70`, and `GatewayRequest.tenant_id` is a required `UUID` (`types.py:69`). Only `prompt_version` is new there.
- The context `tenant_id` is `str(principal.tenant_id)` (`auth/principal.py:129,132`), so it hashes the same as the UUID.
- There is no second id path: headers use the same `ids` dict as the ledger row (E2-T7), read at call or stream open. The ledger estimate uses `request.content` only (`transport.py:202`), so headers do not change cost.

### LANGFUSE_HOST

- `_http_url` (`config.py:57-72`): needs scheme `http`/`https` and a hostname ("must be an absolute http(s) URL"), no userinfo ("must not contain credentials (userinfo)"), and http only where `http_ok(host)` ("must use https (http is allowed only for localhost)"). A parse error gives "is not a valid URL". No message echoes the value.
- `_url_safe` (`:272-277`) applies it with `LOCAL_HTTP_HOSTS` = `localhost`, `127.0.0.1`, `::1` (`:18`) to `voyage_base_url` and `cognito_jwks_url`. `hide_input_in_errors=True` (`:83`).
- Use a **field validator**, not `_check_cross_field_rules`. A model-level error has an empty `loc`, so `entrypoint.py:61-66` would log only `{"field": "settings"}` and the container boot would not name `LANGFUSE_HOST`. A field error gives `loc=LANGFUSE_HOST` on all paths (`entrypoint.py:64`, `model_lifecycle.py:88`).
- `langfuse_enabled` (`:185`) is declared before `langfuse_host` (`:186`), so `info.data` has it.
- The missing-host error stays in the model validator (`:303-314`), so `test_model_lifecycle.py:192-197` and `test_entrypoint.py:95-102` do not change.

Langfuse hosts in tests and env files (grep of the whole worktree):
- `backend/tests/test_settings.py:123` `http://langfuse.test.invalid` with enabled: **change to https**.
- `test_tracing.py:360,372,381,389` `http://127.0.0.1:9`, and `:114,469` `sink.url` (`helpers/otlp_sink.py:11,58`, 127.0.0.1): allowed, no change. `tests/stubs/langfuse_stub.py:149` is 127.0.0.1 too.
- `test_entrypoint.py:98` and `test_model_lifecycle.py:192`: enabled with no host, no change.
- `.env.example:132-133` (false, `REPLACE_ME`), `.env.integration:34` (false), `docker-compose.yml:46-49` (pass-through): no change.
- `.github/`: no Langfuse hit. `tests/compose/check_compose.sh:62` is an image-name check only.

### Generation spans

`as_type=.generation` over `backend/src`: **no match** (ripgrep; `git grep` not run). The only hits are `backend/tests/test_tracing.py:402,481,598`. `tracing.py:174,240,285` pass `as_type=as_type`, which does not match.

## For the plan

### transport.py

```python
from src.observability.tracing import user_hash

# Printable ASCII without spaces: httpx and h11 send all of it. 128 is an ASSUMPTION.
_HEADER_VALUE = re.compile(r"[!-~]{1,128}")

def _trace_headers(role: Role, ids: dict[str, Any], prompt_version: str | None) -> dict[str, str]:
    """The `X-FA-*` headers and `traceparent`. Never raises; an unsafe value is left out."""
    headers = {"X-FA-Trace-Sample": "1"}
    try:
        bound = structlog.contextvars.get_contextvars()
        if bound.get("trace_sample") is False:
            headers["X-FA-Trace-Sample"] = "0"
        tenant_id = ids["tenant_id"]
        values = {
            "X-FA-Request-Id": ids["request_id"],
            "X-FA-Tenant-Hash": None if tenant_id is None else user_hash(str(tenant_id)),
            "X-FA-Prompt-Version": prompt_version if role in ("answer", "degrade") else None,
            "traceparent": bound.get("traceparent"),
        }
        headers.update(
            (name, value) for name, value in values.items()
            if isinstance(value, str) and _HEADER_VALUE.fullmatch(value)
        )
    except Exception as exc:
        log.warning("trace_headers_failed", error=type(exc).__name__)
    return headers
```

- `stream` and `post_json`: add `prompt_version: str | None = None`; pass `headers=_trace_headers(role, ids, prompt_version)` to `_send`.
- `_send`: `headers={**headers, "apikey": ...}` (`:253`).
- `gateway.py`: after line 72 add `prompt_version=request.prompt_version,`.

### config.py (merge with E2-T9)

Insert between `_url_safe` (ends `:277`) and `_kong_url_safe` (`:279`), and import `ValidationInfo` from pydantic (line 10):

```python
@field_validator("langfuse_host", mode="after")
@classmethod
def _langfuse_host_safe(cls, value: str | None, info: ValidationInfo) -> str | None:
    # A disabled install may hold the placeholder of .env.example.
    if value is None or not info.data.get("langfuse_enabled"):
        return value
    return _http_url(value, LOCAL_HTTP_HOSTS.__contains__, "localhost")
```

Do not add `langfuse_host` to the `_url_safe` decorator: E2-T9 edits that line (`:272`, drops `voyage_base_url`). E2-T9's other edits, per its ticket, are `:133-140` (rerank), `:163-166` (Voyage), `:255`, `:263` (validators) and the cross-field validator. Its worktree `config.py` does not show those edits yet.

### .env.example

Optional one-line comment change at `:131`: "... when LANGFUSE_ENABLED=true; the host is then https, or http on localhost)". E2-T9 edits `:79-85` and `:109-112` (and adds `RERANK_CANDIDATES`). No new keys, so `KONG_ONLY_KEYS` (`test_settings.py:28-34`) needs no change: Settings already reads the three Langfuse keys.

### test_settings.py

- `:123`: change to `https://langfuse.test.invalid`.
- Add module-level `test_langfuse_host_checked_when_enabled` **between `TestLangfuse` (ends `:134`) and `class TestModels` (`:137`)**. The ticket's node id has no class. E2-T9 deletes `:148-185` and `:312-353` and adds rerank tests; this anchor touches neither.
- Cases: enabled with `http://langfuse.example.com` and with `https://u:s3cret-pw@host` fail, the message holds `LANGFUSE_HOST` and not the URL or password; enabled with `http://localhost:3000` boots; disabled with `REPLACE_ME` boots.

### New file backend/tests/llm_gateway/test_trace_headers.py

- `test_headers_sent`: stream and `post_json`; no prompt version on `embeddings`/`aux`; `post_json` with no context sends only `X-FA-Trace-Sample`; `traceparent` when bound.
- `test_sample_flag`: `False` gives `0`; `True`, `0`, `"false"`, unbound give `1`; both methods.
- `test_tenant_hash`: equals `user_hash(str(TENANT))` for the gateway keyword and the context string.
- `test_unsafe_header_values_dropped`: request id with `\n`, `é`, 129 characters, trailing space: header absent, the call still returns.
- Reuse from `tests/llm_gateway/support.py`: `sse_reply` `:177`, `build_settings` `:186`, `make_request` `:221`, `FakeLedger` `:227`, `drain` `:246`, `gateway_over` `:251`, `collect` `:260`. The capturing transport is `httpx.MockTransport` with a handler that appends the request (pattern: `test_transport_ledger.py:119-120,447-455`). Call `structlog.contextvars.clear_contextvars()` around each test (fixture pattern `:69-77`).

### Guards

- `test_service_gate.py:39-60` counts integration tests only; the new tests are unit tests. No change.
- Coverage `fail_under = 80` (`pyproject.toml:48`): no risk seen.
- `test_tracing.py:397` `test_turn_completes_without_a_tracer`: untouched by these edits.

### E2-T7 "Next edit of transport.py" (follow-ups/E2-T7-notes-for-later-tickets.md:13)

| Item | Where | Change | Verdict |
|---|---|---|---|
| `max_completion_tokens: null` gives no ledger row | `transport.py:206`, `int(None)` raises inside the `try` | `int(body.get("max_completion_tokens") or default_out)`, plus one test with an explicit null | take: one line, fixes lost spend |
| pin ids read at stream open | `transport.py:128-129` | test only: rebind the context inside `async with`, assert the row keeps the first ids | take: the headers rely on the same `ids` |
| `usage` on a chunk with choices is estimated | `transport.py:86-91` | test only, one stream reply | take: test only |
| `AT TIME ZONE 'UTC'` in the backfill | `migrations/versions/0007_llm_ledger_columns.py:24`, already in the SQL | needs a DB migration test | leave: not transport, and it may move integration counts |

### Traps for other parts

- Compose gives the api the same `LANGFUSE_*` values (`docker-compose.yml:46-49`). With `LANGFUSE_ENABLED=true` and `http://<stub-host>` the api now fails to boot, although the ticket lets Kong use http with `OPENAI_UPSTREAM_URL`. A Kong check script must keep the api disabled or not start it.
- `entrypoint` still logs `settings` for the old missing-key error. That is existing behaviour, not part of this ticket.

## Decisions

- A field validator for `LANGFUSE_HOST`, so every boot path names it.
- The role filter for `X-FA-Prompt-Version` sits in the transport, in one place.
- An unsafe header value is dropped, not escaped or cut. Safe means `[!-~]{1,128}`.
- `KongPost` is unchanged: no caller through it has a prompt version.

## Unverified

- httpx/h11 behaviour is from source, not run.
- Kong's maximum header size was not checked; the 128 cap is an assumption.
- `git grep` was replaced by ripgrep. E2-T9's uncommitted diff was not read with git; its line numbers come from its ticket and from grep of its worktree.
