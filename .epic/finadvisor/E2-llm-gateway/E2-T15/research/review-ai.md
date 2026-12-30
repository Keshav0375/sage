verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/retrieval/rerank.py:139 | A rerank call cut by RERANK_TIMEOUT_MS writes no ledger row | Script case `deadline`: `rows=[]`. Kong would still log the call, so Langfuse shows an ERROR generation (likely 499, UNVERIFIED) with no tokens or cost. OpenAI may bill it | Already filed for E2-T13 (follow-ups/E2-T9-notes-for-later-tickets.md) |
| note | kong/kong.yml.tmpl:37 | The aux price is fixed at luna while the model comes from AUX_MODEL | RERANK_MODEL = AUX_MODEL = another model: Langfuse shows luna prices, the ledger prices by model and stays right | None; the ticket fixes prices per route and the ledger wins |

No defect found in the combination of the E2-T9 rerank call with the E2-T15 transport and tracer.

## Checked and fine

Script: `/private/tmp/claude-501/s/498598513722/scratchpad/combo.py`, run by `worktree.py run E2-T15`. Real `LunaRerankClient` and `KongTransport`, capturing `httpx.MockTransport`, fake ledger. Usage sent: prompt 1000, cached 200, completion 100.

- URL: `url POST http://localhost:8000/llm/aux`.
- Headers, bound context, `trace_sample=False`: `{'x-fa-trace-sample': '0', 'x-fa-request-id': 'req-1', 'x-fa-tenant-hash': '9b12a6c1bcd456dd', 'traceparent': '00-aaaa...-bbbb...-01'}`; `tenant hash ok: True`.
- `trace_sample` absent: `'x-fa-trace-sample': '1'`, no traceparent. Nothing bound: only the sample header, ledger row with request_id and tenant None.
- No X-FA-Prompt-Version, also with `prompt_version` bound in the context. `bodies equal: True` across the four contexts.
- One call in every case (`calls=1`). One ledger row: `('gpt-6-luna', 1000, 100, '0.000132000', False, "'req-1'", 'cccccccc')`.
- Tracer cost for the same usage, computed from the handler.lua formula in Python: `0.000132`. Equal to the ledger. Rerank writes no prompt cache (`prompt_cache_options: explicit`), so the tracer's missing cache-write term does not apply.
- Failures:

| case | result | ledger |
|---|---|---|
| 429 / 500 | `RerankUnavailable(HTTP 429 / 500)` | none |
| httpx timeout / deadline | `RerankUnavailable(ReadTimeout / deadline exceeded)` | none |
| non-JSON 200 / JSON list 200 | `RerankUnavailable(JSONDecodeError / unexpected response)` | one, `estimated=True`, 289 / 1000, 0.000536125 |
| request_id int, CRLF, trailing newline, lone surrogate | good result, header left out | one row |
| traceparent with NUL or bytes, `trace_sample="false"` | good result, header left out, sample `1` | one row |
| tenant_id object or CRLF; turn_id 7 with month `nope` | good result | row lost, `ledger_append_failed` |
| tenant_id lone surrogate, app logging (`surr.py`) | good result | row lost, same log |

  - The lost rows need values the app never binds (`principal.py:130` binds `str(UUID)`). This is E2-T7 behaviour.
  - With structlog not configured, the lone-surrogate tenant_id ended as `RerankUnavailable(UnicodeEncodeError)` with 0 calls: the `trace_headers_failed` log itself raised on stdout. With `configure_logging()` (JSON renderer) it does not.
- Price lines. `kong/kong.yml.tmpl:37`: `"route": "aux", "model": "__AUX_MODEL__", "price_in": 0.10, "price_cached_in": 0.01, "price_out": 0.50`. `backend/src/llm_gateway/prices.py:26`: `"gpt-6-luna": _price("0.10", "0.01", "0.125", "0.50")`. Equal.
- Model: the body sends `settings.rerank_model` = `gpt-6-luna` (printed `body model gpt-6-luna`). Boot fails unless it equals `aux_model` (config.py:333). `entrypoint.sh:50` and `docker-compose.yml` give Kong the same `gpt-6-luna` default for AUX_MODEL.
- Tracer reading the rerank reply: `kong/` has no diff between b4b1bbc and f6c317d, so the earlier `resty` run of plain JSON on aux, including escaped `"usage"` text inside reply content, still holds. Rerank scores are inside an escaped string.
- Stub: T15's `stub_openai.py` changes keep the `rerank_scores` branch (scores and sized usage override `X-Stub-Reply` and `X-Stub-Cached`).
- `pytest -q tests/llm_gateway tests/unit/test_rerank.py tests/test_tracing.py`: `312 passed, 2 warnings in 12.84s`.
- `pytest -q tests/test_settings.py tests/test_no_hardcoded_models.py tests/test_import_boundary.py`: `70 passed in 0.53s`.
- `python3 -m unittest tests/kong/test_render.py`: `Ran 16 tests`, `OK`.
- `git grep -nE "as_type=.generation" -- backend/src`: no output, rc=1.
- Added lines of `git diff origin/master...HEAD -- backend/src` searched for model ids, `api.openai.com`, `anthropic`, `voyage`, `OPENAI_API_KEY`: no output, rc=1.

## Not checked

- Any Docker run (infra reviewer owns the stacks): the real plugin on `/llm/aux` with a rerank call, header removal, and the status Kong logs when the api cancels at the deadline. UNVERIFIED.
- `tests/integration/test_rerank_stub_kong.py`: needs the stack.
- Real OpenAI reply shape, latency against 1,500 ms, real Langfuse: no live call. UNVERIFIED (E9).
- The app does not call `rerank_passages` yet (E2-T11), so the context at a real rerank call was set by the script.
