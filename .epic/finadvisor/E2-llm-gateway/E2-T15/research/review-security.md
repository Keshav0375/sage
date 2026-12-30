verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | kong/plugins/langfuse-tracer/handler.lua:38; backend/src/observability/logging.py:42 | Carried over from b4b1bbc: a client's `X-Request-Id` that fits `[A-Za-z0-9._:-]{1,128}` leaves to Langfuse. Once rerank is wired it also rides the `aux` call. | A signed-in client sends `X-Request-Id: what.is.my.fee` and sees it in Langfuse metadata. Only its own chosen text. | Already a follow-up for E2-T16: keep a client id only if it is a UUID. |

No blocker or fix. The check script commit and the merge of E2-T9 bring no leak, lost guard or new exposure.

## Checked and fine

**Earlier live evidence still applies.** `git diff b4b1bbc f6c317d -- kong backend/src/llm_gateway backend/src/observability` is empty. The plugin, image, entrypoint, transport and tracing code are byte-equal to what was probed live.

**Secrets (gitleaks 8.30.1, `.gitleaks.toml`, `--redact`)**
- `gitleaks git --log-opts=origin/master..HEAD`: `3 commits scanned.` `no leaks found`.
- `gitleaks dir` over the two files of c0f6460 as of that commit: `no leaks found`. `git --log-opts='-1 c0f6460'`: `no leaks found`.
- The merge commit f6c317d has no hand-resolved hunk (`git show f6c317d --cc` prints no diff).

**Rerank path**

| Step | Evidence |
|---|---|
| Caller | `rerank.py:140` `post_json("aux", body, timeout_s)`. Question and passages are only in `messages[1].content` of the body. Nothing in `backend/src` calls `rerank_passages` or builds `LunaRerankClient` yet (grep), so this walk is of the code as a later ticket will wire it. |
| Headers | `transport.py` `_trace_headers`: request id, tenant hash, sample flag, traceparent. No prompt version for `aux`. None comes from the body. |
| Kong | `kong.yml.tmpl` `llm-aux`: key-auth, rate-limiting, request-transformer (headers only), langfuse-tracer. `access` reads headers only; no plugin line reads the request body. |
| Reply in the plugin | `Accept-Encoding:identity`, so `body_filter` keeps the last 4 KB. `usage_of` (handler.lua:77-85) decodes a `usage` object, and only values that pass `num()` (:87) are used. A non-JSON reply or one with no usage gives no token attribute. A 4xx or 5xx gives the fixed `"HTTP " .. status` (:172). |
| OTLP body, Kong log | Config names, numbers, times, status and pattern-checked ids. No Lua line holds a value of the call (unchanged code, live evidence at b4b1bbc: 0 marker hits). |
| api errors | `rerank.py:141-152`: status code, class name or a fixed phrase. The raise is outside the `except`, so no `__context__` carries `JSONDecodeError.doc` or the `HTTPStatusError` text. |
| api logs | `rerank.py:168` logs that string only. `transport.py` logs class names, ids, model and counts. |

Run proof (`worktree.py run E2-T15`, probe in the scratchpad: real `KongTransport` and `LunaRerankClient` over `httpx.MockTransport`). Markers in question, both passages and reply; 400, 429, 500, 200 non-JSON, bad UTF-8, non-object, bad content, bad schema, bad usage, connect error, timeout; a ledger that works and one whose error holds the markers; a query with a lone surrogate. All logs at INFO plus the full traceback of each raised error:
```
('400', 'RerankUnavailable: rerank failed: HTTP 400')
('200 non-JSON', 'RerankUnavailable: rerank failed: JSONDecodeError')
('connect error', 'RerankUnavailable: rerank failed: ConnectError')
log bytes 23869 hits {'zqQUESTION': 0, 'zqPASSAGE': 0, 'zqREPLY': 0, 'unit-kong-llm-key': 0}
```

**Merged guards**

| Guard | Evidence |
|---|---|
| `LANGFUSE_HOST` checked when enabled | config.py:280 `_langfuse_host_safe`, unchanged by the merge |
| `_url_safe` on the JWKS URL | config.py:273, now on `cognito_jwks_url` only; `voyage_base_url` left with its field |
| header-safe Kong key | config.py:264 on `kong_llm_api_key` |
| `RERANK_MODEL` = `AUX_MODEL` | config.py:332, fixed message with no value; `.env.example` and both defaults are `gpt-6-luna`; compose gives Kong `AUX_MODEL` with the same default |
| no echo of values | `hide_input_in_errors=True` still set |
| ports | docker-compose.yml:79, 96, 127, 138, 182 all `127.0.0.1` |
| `.env.example` | every password and key is `REPLACE_ME` or empty; the Voyage key and URL are gone. `git grep -i voyage -- backend/src docker-compose.yml .env.example .env.integration .github`: no hit |
| `OPENAI_API_KEY` | still only in the `kong` service, not in `x-backend-env` |
| tests | `tests/test_settings.py`: `68 passed in 0.60s`. `test_rerank.py`, `test_trace_headers.py`, `test_transport_ledger.py`: `125 passed in 2.57s` |

**c0f6460 output**
- Streamed and timed calls (`langfuse_cases.py` `timed_calls`): the failure messages hold the mode, route, status or seconds. No body, header, key or marker. It no longer goes through `call()`, which prints `reply[:200]`.
- Log poll: `kong_log b` runs `no_keys` on every round, and its `exit 1` ends the script even inside the `until` condition. The failure text is fixed.
- Run proof with the script's own `fail`, `no_keys`, `kong_log` and poll lines and a fake `compose`:
```
FAIL: a demo key is in the kong log (b)                                           key rc=1
PASSED                                                                            clean rc=0
FAIL: check_langfuse_tracer.sh::langfuse_failure: no export was tried ...         never rc=1
```
- The 401 grep is now stricter (`reason=status_401`).
- The worktree is unchanged (`git status --short` empty).

## Not checked
- Docker stacks, so the changed check script was not run end to end: the infra reviewer owns them.
- The plugin on a live `aux` call with a rerank body: no Docker and no local Lua. It rests on the empty diff and the b4b1bbc live probes.
- Lines emitted after the poll's last log snapshot are not key-checked (the earlier single snapshot had the same limit).
- Real OpenAI and real Langfuse: stubs only.
- Backend `ruff`, `mypy`, the full unit suite and integration tests.
- pip-audit and trivy: not run; the branch changes no lock file, and its Dockerfile change is the one seen at b4b1bbc.
