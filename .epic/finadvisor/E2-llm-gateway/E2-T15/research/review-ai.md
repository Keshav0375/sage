verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

`git rev-parse HEAD` = f6c317df0ac66a408715e28b76e52e28067548d7. `git status --porcelain` = empty, after all probes.
`pytest tests/llm_gateway`: `200 passed in 8.66s`.

No blocker or fix.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (new) | tests/kong/test_render.py:208; kong/kong.yml.tmpl:19,28,37,47,63 | The Kong prices are checked against literals in the test, not against `PRICES` of backend/src/llm_gateway/prices.py | Input: kong.yml.tmpl and prices.py as committed; a comparison script printed equal for all five routes. From reading (not run): test_render takes its prices from its own `TRACED` table, so a later change to `PRICES` alone would not fail it, and Langfuse would show the old cost; the ledger stays right | Optional: one test that compares the two |

## Checked and fine

Probe: `/private/tmp/claude-501/s/498598513722/scratchpad/ai3/probe.py`, run at HEAD and on a `git archive origin/master backend` copy. Real `LLMGateway` and `KongTransport`, `httpx.MockTransport`, fake ledger, 55 cases.

| area | result | deciding evidence |
|---|---|---|
| Calls, retries, degrade, ledger rows act the same | fine | `diff` of all 55 result lines (call count, hash of request bodies, events, ledger rows) between master and HEAD: empty. Cases per answer and degrade: ok, 500, 429, ConnectError, ReadTimeout, cut before the first token, 500 twice, cut after a token |
| Headers on each retry and on degrade | fine | both attempts of every retry case sent `trace-sample: 0`, `request-id: req-1`, `tenant-hash: 9b12a6c1bcd456dd` (= sha256 of the tenant UUID, 16 hex), `prompt-version: static_policy_v1`, the bound traceparent. Decided by gateway.py:66-73, transport.py:158-159 |
| Request values beat the context | fine | context with another tenant, request id and `prompt_version`: gateway calls still sent the request's own |
| No crossing between calls | fine | 20 concurrent gateway calls, one transport, distinct tenants and sample flags: `CONC 20 True` |
| Roles without a prompt version | fine | aux and embeddings `post_json` sent no `x-fa-prompt-version` with `prompt_version` bound (transport.py:64) |
| trace_sample as text | fine | `"false"` sends `1`, call unchanged (transport.py:58, `is False`; ticket: 0 only for `False`) |
| Bad context values: non-UUID, newline, non-ASCII or unprintable tenant_id; traceparent with CRLF or bytes; request_id non-ASCII, int, 5000 chars | fine | one call (two on the retry case), same result and body as master, no `X-Evil` header; unsafe values are left out (transport.py:68-72). A tenant_id whose `__str__` raises loses the request-id and traceparent headers too (one `try`, transport.py:56-74), call unchanged; the app binds `str(UUID)` only (principal.py:129) |
| Ledger with a non-UUID tenant_id | same as before | the row is lost on master and HEAD alike (`[]` on both); the header carries a hash of that string. Not caused by this diff |
| `max_completion_tokens or default` (transport.py:238) | fine | only changes a body that holds None or 0; covered by `test_null_max_completion_tokens_is_estimated` |
| Prices and model ids | fine | script: for answer, degrade, aux, offline, embeddings the model default is equal in config.py, entrypoint.sh and docker-compose.yml, and in/cached/out are equal in kong.yml.tmpl and prices.py |
| api emits no generation span | fine | `git grep -nE "as_type=.generation" -- backend/src` rc=1; no `open_span`, `.traced`, `.child`, `start_as_current` or `langfuse.openai` use outside observability/tracing.py; only `init_tracing` at main.py:75 |
| One way out, model ids added | fine | added lines of backend/src searched for model ids, `api.openai.com`, `anthropic`, `voyage`: none |
| Verifier, refusal paths, cache key, gate thresholds, prompt file | not touched | the diff in backend/src is config.py (URL check), gateway.py (one keyword), transport.py (headers, one default) |

Reused (history/attempt-3/review.md and the report it replaced, same sha): rerank call through real Kong with the tracer, cost equal to the ledger; `tests/kong/test_render.py` 16 OK; `make test-unit` 912 passed. Known notes N3, N4 and attempt-2 notes 1 to 10 stand and are not repeated.

## Not checked

- Docker runs (not repeated, as ordered): the Lua plugin on a live route. handler.lua was read, not run.
- Real OpenAI and real Langfuse: UNVERIFIED (E9-T3).
- The app does not yet build `LLMGateway` or call rerank (E2-T11), so the context at a real call was set by the probe.
