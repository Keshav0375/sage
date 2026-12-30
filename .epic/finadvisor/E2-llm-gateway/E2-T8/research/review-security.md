verdict: PASS
sha: eab32b2a6bdab4dda9cdc6309edb748912d62055

Both holes of E2-T5-entrypoint-hardening.md are closed. No blocker, no fix. All findings are notes that need write access to Kong's own env (or are not a leak).

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | kong/entrypoint.sh:55 | The level check reads only `KONG_LOG_LEVEL`. The image's `/docker-entrypoint.sh` (`file_env`) also takes `KONG_LOG_LEVEL_FILE`. Already open before this diff. | Whoever sets kong's env mounts a file holding `debug`, sets `KONG_LOG_LEVEL_FILE`, and one chat request writes `Bearer demo-openai-api-key` to the container log (proved: 322 debug lines, 1 line with the marker). A log reader then gets the key. | `[ -z "${KONG_LOG_LEVEL_FILE:-}" ] \|\| fail "KONG_LOG_LEVEL_FILE is not allowed"`, plus a test. |
| note | kong/entrypoint.sh:55 | nginx error-log level env is not checked (`KONG_NGINX_PROXY_ERROR_LOG` and its siblings). Already open before this diff; the diff does not handle that variable. | `KONG_NGINX_PROXY_ERROR_LOG="/dev/stderr debug"` passes the script and logs the marker key (proved: 1 line). | Refuse any `KONG_NGINX_*ERROR_LOG*` value that contains `debug`. |
| note | kong/entrypoint.sh:49-51 | `OPENAI_UPSTREAM_URL` accepts any host over plain http. Already open (E2-T5, test-stub knob). | `OPENAI_UPSTREAM_URL=http://evil.example` renders (exit 0), and Kong then sends the OpenAI bearer key to that host. The writer of kong's env gets the key. | Allow only the stub host, or keep it as an accepted risk and record it. |
| note | kong/entrypoint.sh:55 and tests/kong/test_render.py:155 | An empty `KONG_LOG_LEVEL` passes the script (the test asserts it) but Kong refuses to start: `log_level has an invalid value: 'nil'`. Fails closed, no leak. Already so before. | Operator sets `KONG_LOG_LEVEL=` and the container exits. | `export KONG_LOG_LEVEL="${KONG_LOG_LEVEL:-notice}"` before the `exec`. |
| note | backend/src/retrieval/embeddings.py:226 with backend/src/llm_gateway/transport.py:159 | The new 350 ms query deadline can cancel `post_json` while the request is at Kong. The ledger write starts only after a reply, so that call has no row. Read from code, not billed-tested. | A slow upstream: the query embedding may be billed and is missing from spend. Tokens are tiny and the number of calls is bounded by attempts. | Record an estimated row when `_send` is cancelled, or put it in follow-ups for the budget ticket. |

## KONG_LOG_LEVEL, EMBED_MODEL, OPENAI_UPSTREAM_URL runs
`sh kong/entrypoint.sh render <file>` with marker keys, as test_render.py does. "Marker" means `demo-openai-api-key` in stdout or stderr.

| input | exit | marker in output | file written |
|---|---|---|---|
| LOG unset, `''`, info, notice, warn, error, crit, alert, emerg | 0 | no | yes |
| LOG `debug`, `debug ` + space, tab, newline, `DEBUG`, `notice,debug`, `notice\ndebug` | 1 | no | no |
| EMBED `__OPENAI_API_KEY__`, `__KONG_LLM_API_KEY__` | 1 | no | no |
| EMBED `_`, `x_`, `_x`, `_OPENAI_API_KEY_`, `a_b` | 0 | no | yes, key only in the 3 chat services |
| EMBED `a\nb`, `a\n`, `&`, `\`, `\|`, `/` | 1 | no | no |
| UP `http://` + `__OPENAI_API_KEY__` or `__KONG_LLM_API_KEY__` | 1 | no | no |
| UP `http://` + `_`, `x_`, `_x`, `_OPENAI_API_KEY_`, `a_b` | 0 | no | yes, key only in the 3 chat services |
| UP `http://` + `a\nb`, `a\n`, `&`, `\`, `\|`, `/` | 1 | no | no |
| UP `http://_` with EMBED `_` | 0 | no | yes, key only in the 3 chat services |

In a written file the key is in the config by design (D11, mode 0600).

Sed order: CHAT_BASE, EMBED_MODEL, RATE, EMBED_UPSTREAM_URL, drop the NEXT line, OPENAI key, KONG key, NEXT key. An earlier value is visible to later expressions, so the `__` refusal is what protects EMBED_MODEL and the URL. A placeholder cannot be split across values: every template slot for them is bounded by `"` or `/`, and two slots never touch.

## Other rendered variables
| variable | can it be expanded a second time? | already open before this diff |
|---|---|---|
| KONG_LLM_RATE_LIMIT_PER_MINUTE | no, digits only (`7__` and a placeholder exit 1) | no |
| OPENAI_API_KEY | yes, `_` is allowed: a value that is a KONG placeholder is expanded (run: the OpenAI key is then absent from the config). It never exposes the OpenAI key; it would send the Kong key as the bearer. Needs a nonsense key value | yes |
| KONG_LLM_API_KEY | `__KONG_LLM_API_KEY_NEXT__` is expanded to NEXT; `__OPENAI_API_KEY__` is not (that expression has already run; run: still 3 copies of the key, chat only) | yes, harmless |
| KONG_LLM_API_KEY_NEXT | no, it is the last expression | no |
| KONG_OFFLINE_ROUTE_ENABLED | not substituted, only compared | no |

## Checked and fine
- Secret scan: `gitleaks git --log-opts=f7d5395..eab32b2 --config .gitleaks.toml --redact` -> 2 commits, no leaks found.
- Cassette openai_embeddings.json: hand-made, localhost URL, no `sk-`, `demo-openai`, `apikey` or `authorization` text.
- Compose probe (tests/compose/check_compose.sh:94-102): the config goes into a pipe; only the two EMBED_MODEL values are printed. By reading, not run.
- EmbedClient leaks: run of `embed` and `embed_documents` through the real KongTransport with a mock upstream (400, 429, 500, connect error, bad gzip, non-JSON, list, wrong keys, bad index, wrong dim, timeout), with a ledger that raises with markers. No Kong key or text marker in `str`, `repr`, formatted traceback, `__cause__`/`__context__` chain or captured log events. The chain holds at most TypeError, KeyError or TimeoutError.
- Retriever leaks: run against a throwaway Postgres (embedding down, missing tables, success, 20000 words -> StatementTooComplexError). No marker in the exception chain, traceback or log events. `hide_parameters=True` is set in src/db/session.py:13.
- SQL: the only things formatted in are `int(gen)`, one of the two constants `_ALL_WORDS` / `_ANY_WORD`, and the constant leg names in the UNION. `query`, `as_of`, `embedding`, `leg_limit`, `candidates`, `rrf_k`, `tenant_id` are bind parameters.
- OR-word cast: 40000 fuzzed queries (quotes, operators, URLs, tags, unicode, long words) on PG17: no cast error, and the only difference from `plainto_tsquery` is ` & ` -> ` | `. No tsquery operator injection seen.
- Bounded use, query: `async with asyncio.timeout(timeout_s):` (embeddings.py:226, whole call with retries); `for attempt in range(self._settings.embed_max_attempts):` (:268), `ge=1, le=10` in config.py; `embed_batch_size ... ge=1, le=1000`; `if len(request.content) > KONG_MAX_BODY_BYTES: return httpx.Response(413, ...)` (transport.py, `_send`).
- Bounded use, documents: `for batch in self._batches(misses):` / `async with asyncio.timeout(timeout_s):` (embeddings.py:246-248), one limit per batch. The number of batches grows with the input, which only ingest supplies.
- The diff passes no OpenAI key to api: compose gives api and kong only the model name from EMBED_MODEL.

## Not checked
- A live OpenAI call: not allowed. Stubs and mocks only (UNVERIFIED against OpenAI).
- check_compose.sh and check_kong.sh: not run; the Kong image was built and probed by hand instead (containers and the image tag removed afterwards).
- ai-proxy's own debug output for the embeddings route: the debug runs showed the marker once, from request-transformer on the chat route; I did not separate the embeddings route further.
- Migration 0008 row-level security: left to the database review.
- Oversized query text: Retriever has no route yet; the word limit is deferred to E2-T16 (retriever.py comment).
