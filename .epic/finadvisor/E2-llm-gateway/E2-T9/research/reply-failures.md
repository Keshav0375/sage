# E2-T9 How LunaRerankClient must call post_json and treat the reply

W = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T9`. H = `~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-lCjtSTVp-py3.12/lib/python3.12/site-packages/httpx` (0.28.1 = `W/backend/poetry.lock:1263-1264`; httpcore 1.0.9 `:1188-1189`, h11 0.16.0 `:1176-1177`). T = `W/backend/src/llm_gateway/transport.py`. Code was read only; nothing was run.

## Answer

Call shape (same as `W/backend/src/retrieval/embeddings.py:272-283`, one attempt):

```python
timeout_s = settings.rerank_timeout_ms / 1000
try:
    async with asyncio.timeout(timeout_s):
        reply = await transport.post_json("aux", body, timeout_s)
except TimeoutError:
    failure = "deadline exceeded"
except httpx.HTTPStatusError as exc:
    failure = f"HTTP {exc.response.status_code}"
except (httpx.HTTPError, httpx.InvalidURL, ValueError, RecursionError) as exc:
    failure = type(exc).__name__
else:
    return _scores(reply, len(docs))
raise RerankUnavailable(f"rerank failed: {failure}")
```

- **The ticket's "catch `httpx.HTTPError` and `TimeoutError`" (ticket:25) is not enough.** `httpx.InvalidURL`, a non-JSON or non-UTF-8 2xx body, a huge int literal and deep nesting all escape it.
- **`post_json` returns whatever `response.json()` gave** (T:163-166), also a list, string or number, despite the `dict` annotation. `_scores` must check `isinstance` at every level and raise `RerankUnavailable` itself. No `except KeyError/TypeError` is then needed.
- Do not catch `Exception` or `BaseException`: a cancel and a programming error must propagate (`W/backend/tests/unit/test_rerank.py:261-268`).

`_scores(reply, n)`, in this order; every "no" is `RerankUnavailable`:
1. `reply` is a dict; `choices` is a non-empty list; `choices[0]` is a dict; `finish_reason == "stop"`; `message` is a dict; `message.get("refusal") is None`; `content` is a str.
2. `json.loads(content, object_pairs_hook=<reject repeated key>)` inside `except (ValueError, RecursionError)`.
3. Top: a dict with keys exactly `{"scores"}`, value a list. Every item: a dict with keys exactly `{"id","score"}`, `type(id) is int`, `type(score) is int`.
4. Skip the item if not `0 <= id < n`. Then: id already seen is bad; `not 0 <= score <= 100` is bad.
5. `len(seen) == n`, else bad. Return `[(i, score / 100)]`.

A helper for a non-streamed chat body does **not** exist: `read_chunk` reads stream `delta` only (`W/backend/src/llm_gateway/openai_adapter.py:74-100`) and `_unique_keys` is private in `parser.py:75-79`. Both are outside what `retrieval` may import. The spike's check `choice["finish_reason"] != "stop" or choice["message"].get("refusal")` (`W/backend/scripts/spikes/s_e1.py:87`) is not product code.

## Evidence

### Table 1: failures

"Row" = `llm_ledger` row written by the transport. Exception bases from `H/_exceptions.py`: HTTPError(Exception):74, RequestError(HTTPError):107, TransportError(RequestError):123, TimeoutException(TransportError):132, ReadError:175, ConnectError:187, RemoteProtocolError:232, DecodingError(RequestError):243, HTTPStatusError(HTTPError):258, **InvalidURL(Exception):271**.

| Input | Raised by | Class (base) | Row | Caught by |
|---|---|---|---|---|
| 500 | T:160 `raise_for_status` | HTTPStatusError (HTTPError) | no | `HTTPStatusError` |
| 429 (no retry) | T:160 | same | no | same |
| 401 | T:160 | same | no | same |
| 3xx | T:160; redirects are not followed, `is_success` false (`H/_models.py:805-829`) | same | no | same |
| 3xx with an unparsable Location | httpx `send` (`H/_client.py:523-528`, `:1701-1711`) | RemoteProtocolError (TransportError) | no | tuple (`HTTPError`) |
| request over 1 MiB | T:257-258 builds a local 413, nothing sent; T:160 raises | HTTPStatusError | no | `HTTPStatusError` |
| connect error | T:259 `send` | ConnectError (NetworkError < TransportError) | no | tuple |
| read error, incl. mid-body | T:259; the non-stream body is read inside `send` (`H/_client.py:1635-1643`) | ReadError / RemoteProtocolError (TransportError) | **no** | tuple |
| httpx read/connect timeout | T:259 | ReadTimeout etc. (TimeoutException < TransportError; **not** builtin TimeoutError) | no | tuple |
| invalid URL (`http://kong:abc/llm` passes Settings) | T:249 `build_request` | httpx.InvalidURL (**Exception**) | no | tuple, only because `InvalidURL` is listed |
| bad gzip (any status) | T:259 `send`, during `aread` | DecodingError (RequestError) | **no, although a 2xx was paid for** | tuple |
| non-JSON 2xx body | T:163 `response.json()` | json.JSONDecodeError (ValueError) | yes, `estimated` (T:167-169) | tuple (`ValueError`) |
| non-UTF-8 2xx body | T:163 (`H/_models.py:831-832`, `json.loads(self.content)`) | UnicodeDecodeError (ValueError) | yes, estimated | tuple |
| deeply nested body | T:163 | RecursionError (RuntimeError) | yes, estimated | tuple, only because listed |
| huge int literal in body | T:163 | ValueError (int digit limit) | yes, estimated | tuple |
| our `asyncio.timeout` fires before the reply | cancel inside `send` | CancelledError, turned into TimeoutError at the `async with` exit | no (`settle` adds it, ticket:26) | `TimeoutError` |
| timeout fires during the ledger wait (T:169) | cancel in `post_json`'s `finally` | TimeoutError | yes (own task, T:180) | `TimeoutError` |
| caller cancel | any await | CancelledError (BaseException) | no before the reply; yes after it | **none, propagates** |
| top level is a list or string | none; `post_json` returns it (T:163-166) | - | yes, estimated | `_scores` isinstance |
| `choices` missing / empty / not a list | - | - | yes (usage if present) | `_scores` (naive indexing: KeyError, IndexError, TypeError) |
| `message` null or not a dict | - | - | yes | `_scores` (naive `.get`: AttributeError) |
| `content` null / not a str | - | - | yes | `_scores` |
| `refusal` set | - | - | yes | `_scores` (ticket:36) |
| `finish_reason` `length` | - | - | yes | `_scores` (ticket:36) |
| `finish_reason` `content_filter`, null, `tool_calls` | - | - | yes | `_scores`, "anything but stop" (ASSUMPTION) |
| `stop` with a refusal | - | - | yes | `_scores` (ticket:36) |
| content non-JSON | `json.loads(content)` in rerank.py | JSONDecodeError (ValueError) | yes | inner `except (ValueError, RecursionError)` |
| content deeply nested / huge int literal | same | RecursionError / ValueError | yes | same inner clause |
| content is a JSON list | - | - | yes | `_scores` |
| extra keys (top or item) | - | - | yes | `_scores` exact key sets (ticket:32, :36) |
| `scores` not a list / item not an object | - | - | yes | `_scores` |
| oversized reply | **nothing limits it** | - | yes | see below |

Size: `post_json` sets no limit. httpx joins the whole body (`H/_models.py:978-980`). httpcore's 100 KiB `MAX_INCOMPLETE_EVENT_SIZE` (`httpcore/_async/http11.py:45,62`) is h11's buffer for an incomplete event, not a total body cap (h11 semantics: Unverified). `MAX_ANSWER_CHARS` and `MAX_SSE_LINE_BYTES` (`parser.py:25-26`) apply to the answer stream only. A huge body costs memory and a synchronous `json.loads` that `asyncio.timeout` cannot interrupt. The content rules above still reject a wrong shape, so no wrong score results. A cap in `rerank.py` would act after the parse, so it adds little; the ticket asks for none.

### Table 2: ids and scores (n = number of candidates sent; assume the item's shape is otherwise right)

| Value | Outcome | Rule |
|---|---|---|
| score bool | Unavailable | "not an integer in 0..100" (ticket:36); `type(x) is int` rejects bool |
| score 1.0 | Unavailable | same; schema says integer (ticket:32) |
| score "5" / null | Unavailable | ticket:36, :72 |
| score NaN / Infinity | Unavailable | parses to float, so not an int |
| score -1 / 101 | Unavailable | ticket:36, :72 |
| score 10**400 | Unavailable | int, fails the range test. Compare as int; do not convert or divide first |
| id bool, 1.0, "5", null | Unavailable | content is not the schema (ticket:32, :36). Check the type **before** any set or dict use: `True == 1 == 1.0` |
| id -1 | ignored | outside `0..n-1` (ticket:35). Trap: a list indexed by -1 would write the last passage's score |
| id 10**400 | ignored | same |
| duplicate id inside the set | Unavailable | ticket:36 (ASSUMPTION there), also when both scores are equal |
| duplicate id outside the set | ignored | ASSUMPTION: ticket:35 "ignored" wins over ticket:36 "an id repeats" |
| unknown id 99, integer score in range | ignored | ticket:35, :71 |
| unknown id 99, integer score out of range (500) | ignored | ASSUMPTION: range is checked for candidate ids only |
| unknown id 99, score "x" / 1.5 / null | Unavailable | ASSUMPTION: the schema check (types, keys) covers every item (ticket:36) |
| a candidate id missing | Unavailable | "a candidate has no score" (ticket:36) |
| item without an `id` or `score` key | Unavailable | not the schema (ticket:32, :36) |
| duplicate JSON keys in one object (content) | Unavailable | ASSUMPTION: ticket silent. `json.loads` keeps the last one, so `{"id":0,"score":1,"score":99}` would pass; reject with `object_pairs_hook` as `parser.py:75-82` does |

Duplicate keys in the outer envelope cannot be checked: the transport has already parsed it (T:163).

Nothing downstream re-checks a score: `Passage.rerank_score: float | None` has no bounds (`W/backend/src/retrieval/interfaces.py:27`), `passage.v1.json:27-38` is number or null, `retrieval_degraded` is a plain boolean (`:51-55`). `gate` treats all-None as answer=True, `DEGRADED`, and partly-None as refuse (`W/backend/src/retrieval/gate.py:74-80`). The client is the only guard, and the fallback must set `rerank_score=None` on every kept passage (`rerank.py:35-36` does this today).

### Module border and callers

- Guard: `W/backend/tests/unit/test_import_rules.py:38-49`, an `ast` test (no import-linter found). `retrieval` may import only `src.llm_gateway.types` or `.interfaces`. Its bad-case fixture is literally `src/retrieval/rerank.py` importing `KongTransport` (`:74`, expected at `:91`).
- So: `from src.llm_gateway.types import KongPost` (`types.py:146-151`), type the `transport` argument as `KongPost`. Do not import `transport`, `parser` or `openai_adapter`. Follow-up note line 8 says the same.
- `W/backend/tests/test_import_boundary.py:10-17`: the string `kong_llm_base_url` may appear only in `config.py` and `transport.py`, also not in a comment in `rerank.py`.
- Product code today: `RerankUnavailable` is defined at `embeddings.py:42` and raised only by `VoyageClient` (`:184, :185`); `rerank.py:12,32` imports and catches it. Grep of `W/backend/src` for `rerank|VoyageClient` shows **no caller of `rerank_passages` or `VoyageClient`** outside those two files. After the change `LunaRerankClient` is the only raiser, `rerank_passages` the only catcher.

### Test patterns

- Real localhost server: `W/backend/tests/llm_gateway/support.py:267-283` `stub_server`, `:286-290` `read_head`; used by `W/backend/tests/integration/test_llm_gateway_stub_kong.py:26-46` (`pytestmark = pytest.mark.integration`, `monkeypatch.setenv("KONG_LLM_BASE_URL", base_url)`, `build_http_client()`, `FakeLedger()`). `send_stream` (`:293`) is SSE only; write a plain `Content-Length` JSON reply. Keep the slow handler's sleep short and bounded so the server can close.
- Count pin: add `"integration/test_rerank_stub_kong.py": 1` to `ADDED_INTEGRATION` (`W/backend/tests/test_service_gate.py:39-57`).
- URL rule: `KONG_HTTP_HOSTS = {"localhost", "kong"}` (`W/backend/src/config.py:20`), applied at `:279-286`, plus an internal ALB host. So `http://localhost:<port>/llm` boots and `http://127.0.0.1:<port>/llm` is refused; the server still binds 127.0.0.1 (`support.py:277-280`).
- Ledger unit tests: `FakeLedger` and `drain` (`support.py:227-248`); `W/backend/tests/llm_gateway/test_transport_ledger.py:441-473` (2xx without usage, also `reply_not_json` and `reply_is_a_list`, is estimated) and `:480-510` (no row for error status, local 413, read timeout).
- Stub and failure table: `W/backend/tests/unit/test_embed.py:35-54` (Stub), `:77-81` (client over a real `KongTransport` on `MockTransport`), `:84-109` (`hang`, `body_reply`, `raising`, `broken_gzip`), `:195-243` (FAILURES table with `bad-url`, `over-cap`, `deep-json`, key not in the text, no `__cause__`). Use `json.dumps` content, not `json=`, to send NaN (`:94`).
- Cassette: `replay` fixture (`W/backend/tests/helpers/http_replay.py:325-333`), used with `build_http_client()` and `KongTransport` at `test_embed.py:128-139`. Format and hand-made note: `W/backend/tests/fixtures/cassettes/openai_embeddings.json:1-21`; URL `http://localhost:8000/llm/aux`. A cassette that mentions `authorization` or `api-key` is refused (`http_replay.py:41,172`). See `W/docs/testing.md:31-49`.

## For the plan

- Files: `retrieval/rerank.py` (client, `_scores`, `RerankUnavailable`), `retrieval/embeddings.py` (delete the old class and Voyage code), `tests/unit/test_rerank.py`.
- `rerank_passages` must change its sort: today `sorted(range(len(passages)), key=scores.__getitem__)` (`rerank.py:39`) raises KeyError when 30 passages go in and 15 are scored. Sort over `passages[:RERANK_CANDIDATES]`. The fallback stays `passages[:top_n]`. With `RERANK_TOP_N > RERANK_CANDIDATES` a good reply returns only the candidates.
- Error text holds a status or a class name only (httpx's text holds the URL, `embeddings.py:261`); raise outside the `except` or `from None`. `rerank.py:34` logs `str(exc)`.
- Extra test cases beyond the ticket: invalid URL, bad gzip, `b"[" * 100_000`, a huge int in body and in content, `message: null`, `choices: []`, duplicate key, id `-1`, caller cancel.
- The estimate for a rerank call without usage uses `ANSWER_MAX_COMPLETION_TOKENS` (1200) as output, because the body has no `max_completion_tokens` (T:203-206). Ticket does not ask for one.

## Decisions

All marked ASSUMPTION above: only `finish_reason == "stop"` passes; outside-set ids take no part in the range or duplicate check but their item must match the schema; duplicate JSON keys fail; no size cap.

## Unverified

- Not run. Exceptions from a real socket (connect, read, gzip) rest on the source read and the existing `test_embed.py` table.
- RecursionError, int-digit-limit ValueError and UnicodeDecodeError from `json.loads` are CPython 3.12 behaviour; only deep nesting has a repo test (`test_embed.py:213`). Each needs its own test.
- h11's treatment of a large body.
- The real OpenAI reply shape (refusal, finish_reason): no key, stubs only.
- Lost ledger row for a paid 2xx with a broken body encoding or a mid-body read error: a transport limit (E2-T7), outside this ticket.

## Not found

- A non-streamed chat-body reader in `W/backend/src/llm_gateway` (read `openai_adapter.py`, `parser.py`, `types.py`, `transport.py`).
- An import-linter config (grep `importlinter|import-linter` in `W/backend` without `.venv`).
- A response size limit (read `transport.py`; grep `max_` in `H/_models.py`).
