verdict: FAIL plan-missing-criterion

Plan: `E2-T16/plan.md`. Code: worktree `context/.runtime/sde/worktrees/E2-T16` at `dff6d7f` (= `origin/master`). No container used. `W/` = that worktree, `B/` = `W/backend/`.

| check | result | evidence (file:line or command) |
|---|---|---|
| all 9 criteria have a test or a holding reason | ok | plan.md "Criteria" 1-9 against the ticket's 9 boxes; only `backend-gate` in 7 is left to the PR checks, which only GitHub can run |
| criterion 2 is proven by its test (chunked over the limit) | fail | plan.md edit 1 `test_body_limit`: "an async generator", number of parts not said. Run of the probe edge and a per-chunk-limit mutation of it through `httpx.ASGITransport`: 1 part 413/413, 4 parts 413/**200**. A one-part test passes while the limit is broken |
| research files table covered | ok | edits 7-17 cover all 11 rows |
| research red tests covered | ok | edits 2, 4, 5, 6 cover the 8 red cases; `test_cognito_jwt.py:492` stays green by edit 7 |
| `test_fuse` can pass while broken? | ok, no | 6015 % 60 = 15 so `Retry-After` 45; no `//API_WORKERS` gives a 4th 200, no floor gives 429 on the first resume, counting `/healthz` refuses in the 5 calls or `/v1/nothing`, a mixed-up group refuses a first call; token check first would give 503 (`B/src/auth/principal.py` `get_principal`); events GET gives 404, not a hang (`B/src/chat_pipeline/pipeline.py` `resume`) |
| `test_forged_headers` can pass while broken? | fail (small) | only one `X-FA-*` name (`X-FA-Tenant-Hash`): an exact-name strip passes while ticket job 1 says every `X-FA-*`. The `/llm` half cannot go red through the edge (`transport.py:62` builds headers from ids), it is a regression guard. Mixed case is lower-cased by `ASGITransport`, and ASGI guarantees lower case, so no gap |
| `test_request_id` can pass while broken? | ok, no | accepting braces, `urn:`, `\x01` or the long value puts marker or uuid in the header and output; binding is pinned by `test_cell_directory.py:110`, `test_cognito_jwt.py:429` |
| other new tests can pass while broken? | ok, no | `test_ping_arrives`: research saw it fail with a buffering middleware (not re-run); `test_api_keep_alive_and_workers` uses 3, not the default; `test_edge_settings` checks defaults, example and `0`; the disconnect and late-failure tests go red if their branch is removed |
| helpers exist with the names and arguments | ok | `test_chat_route.py:35-45`, `chat_pipeline/support.py` (`build_deps`, `FakeGateway(pause_at=)`, `PRINCIPAL`, `finish`, `spin`), `llm_gateway/support.py:189` `build_settings`, `gateway_over`, `sse_reply`, `tests/helpers/fake_clock.py`, `R/probe/whole_ping_test.py.txt` |
| `MAX_MESSAGE_BYTES` has no other reader | ok | grep of `W`: only `pipeline.py:75,291` |
| callers listed | ok | grep of `W` for `RequestContextMiddleware`, `request_logging_middleware`, `BaseHTTPMiddleware`, "one uvicorn": `main.py`, `logging.py`, `entrypoint.py:35`, `README.md:142`, `test_logging.py`, all planned |
| `/v1` tests without `app.state.settings` | ok | integration `test_chat.py`/`test_rate_limit.py` run the lifespan; `test_principal.py` calls `/seen` only |
| change-together table | ok | `config.py`, `.env.example`, compose, `docs/repo-layout.md`; keys have defaults; no dependency, table, job or integration test added |
| arch match | ok | 08 8.3 rows 2-7 and network table (305 s), 8.11 keys, ADR-070, 06 6.1 codes, 16.2 row `:28` |
| stale providers, sde rules, scope | ok | no provider added; log lines carry ids only; `WriteLoggerFactory` is needed by the ticket's own `API_WORKERS`; out-of-scope list respected |
| execution.md order | ok | `execution.md:17-19,34,38`: after T14, not with T12 or T13 |
| commands exist | ok | `Makefile` `test-unit`/`test-integration`, `scripts/check_no_litellm.sh`, `tests/ci`, `tests/compose/check_compose.sh`, `B/scripts/{fit_gate,check_gate_committed}.py`, `diff-cover` in `B/pyproject.toml:38`, `.env.integration`, base `master` |
| commands run | not checked | existence only; no code to prove yet |

## Fix
- `test_body_limit`: the chunked generator must yield the body in several parts (at least 3), each far below 16,384 bytes, for both 16,385 (413) and 16,384 (200, which also proves the replay joins the parts), so that only a summed count passes.
- `test_forged_headers`: add a second `x-fa-*` name (for example `X-FA-Request-Id` on the `/echo` call), so that a strip of one exact name goes red.
