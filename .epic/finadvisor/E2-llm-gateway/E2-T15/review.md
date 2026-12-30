verdict: FAIL closed-port-case-vacuous
sha: b4b1bbce8b1e9bac929b1fa77c2a109656a46cd7

The product code holds both hard rules in every probe. One defect stands, in the check script. The fix needs no change to the plugin, the image or the backend.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | tests/kong/check_langfuse_tracer.sh:130-135; tests/kong/langfuse_cases.py:403-405 | The "unreachable" mode of criterion 4 (`langfuse_failure`) never proves that an export was tried | Infra reviewer set `LANGFUSE_HOST` of stack B to `REPLACE_ME` (export off) in a copy: all 7 cases still printed `ok`, exit 0. I confirmed it in the code: `closed` returns right after `timed_calls`, and `b.log` is only searched for demo keys. So nothing at this sha shows that a call is unaffected while the port is closed | infra (fix), code (note) |

**Smallest fix.** After `run langfuse_failure closed`, poll `compose logs --no-color kong` (up to 15 s) for `export failed: no response`, and fail with the case name when it does not appear. That is the text of `handler.lua:105`; `queue.lua:337` prints it at `warn`, and this stack logs at `info`. A poll is needed: the first POST leaves about 1 s after the first call.
**Proof of the fix.** The script passes as it is, and fails at `langfuse_failure` when stack B has `LANGFUSE_HOST=REPLACE_ME` in a copy.

## Result per lens

| Lens | Verdict | Report | Main evidence |
|---|---|---|---|
| code | PASS, 7 notes | research/review-code.md | all 14 criteria and D17 mapped to code and test; `make test-unit` 889 passed; 14 breaks tried, 13 red |
| security | PASS, 1 note | research/review-security.md | live probes with markers and keys: 0 hits; gitleaks: no leaks |
| infra | FAIL, 1 fix, 6 notes | research/review-infra.md | `check_kong.sh`, `check_langfuse_tracer.sh`, `check_compose.sh`, actionlint passed; load runs with a hanging Langfuse and a full queue |
| ai | PASS, 4 notes | research/review-ai.md | parser run in the pinned Kong image; cost of all five routes equals the hand calculation; `tests/llm_gateway` 200 passed |

## Ways text could leave (none found)

| Way | Evidence |
|---|---|
| queue record, OTLP body | `handler.lua:144-187`: config names, numbers through `num()`, times, status, and header values that match `^[%w._:-]+$` up to 128 characters. The buffer is read only by `usage_of`. The escaped text `\"usage\": {...}` in a reply is not matched (run) |
| Kong error lines, with the nginx request line | lines of the log phase end `while logging request, client: <ip>`: no request line, no query. A forced `body_filter` error and a 502, both with `?q=<marker>` and a Referer: 0 hits |
| Kong access lines | `KONG_PROXY_ACCESS_LOG=off` (Dockerfile:18) |
| Lua errors | `pcall` with fixed lines (`:71-73`, `:195-196`); the `resty.http` error is never read (`:98-105`); queue.lua prints only the three fixed strings |
| entrypoint output | names of variables only (`entrypoint.sh:84,86,107`) |
| client header values | `X-FA-*` and `traceparent` are pattern-checked on both sides. A client's own `X-Request-Id` that fits the pattern does reach Langfuse (note 1) |
| keys | 0 hits in Kong logs, entrypoint and suite output; the rendered config holds vault references for Langfuse |

## Ways to delay, break or change a call (none caused by Langfuse)

| Way | Evidence |
|---|---|
| error in `access` | 500, on purpose (fail closed); no network or random bytes there; no input found that raises |
| error in `body_filter`, `log`, enqueue (each injected) | status 200, bytes equal, one fixed line |
| hanging Langfuse, 1000 calls at 100 parallel, streams included | all 200; p99 140-150 ms, without the plugin 143-173 ms |
| full queue, 16000 calls while hanging | all 200; p99 112.1 ms, without the plugin 111.8 ms |
| large gzip reply | 250 KB: 60 ms against 61. 7.9 MB: 840 ms against 764. The app's default batch is about 600 KB raw. Over 8 MiB the tokens are left out and the bytes stay equal |
| Kong stop with a hanging Langfuse | the open stream completes; the stop takes the full grace time (note 2) |

## Entrypoint refusals
Every form of `KONG_LOG_LEVEL_FILE` and `KONG_*ERROR_LOG[_FILE]` was refused, in any letter case, with a newline value, and with odd spacing of the one exception. `kong_log_level=debug` passes, but Kong ignores it (measured). No key or value was in any output.

## Notes (do not fail the ticket)
1. `handler.lua:38`, `backend/src/observability/logging.py:42`: a client that sends `X-Request-Id: what.is.my.fee` puts that string into Langfuse metadata. It is an id the client chose, not question text taken by our code, and the ticket orders the field.
2. With queued records and a hanging Langfuse, `docker stop -t 30` runs the full 30 s and the records are lost.
3. `check_langfuse_tracer.sh:127` accepts any `langfuse_drop` line; `reason=status_401` is stricter. The one-POST-per-id check already catches a retried 401.
4. `langfuse_cases.py:201-208` passes if the first-chunk time equals the request start. The code is right (`handler.lua:53-55`).
5. `timed_calls` times no streamed call. The infra load runs did, with no delay.
6. No repo test covers an absent cached or completion count, the two `pcall`s, or the `queue_full` line. All were run by the reviewers in copies or a mock and behave.
7. `handler.lua:58` joins the gzip buffer again on each chunk: 3 ms CPU at 0.6 MiB, 0.5 s in total at 8 MiB. It also runs when the export is off.
8. `test_render.py` has no `https://u@host` value; the entrypoint refuses it today.
9. `entrypoint.sh:53-56`: a chat model name with `:` (`ft:...`) now stops Kong. No pinned model has one.
10. Known by design: prices are fixed per route, there is no cache-write cost, and a cut 200 stream has no tokens and no ERROR level. The ledger is the spend truth.

Notes 3 and 5 are one-line changes in the files that the fix opens; taking them in the same round is optional.

## Dropped findings
None dropped. Infra's fix was a note in the code report. I keep it as `fix`: it is reproduced, it is one of the three failure modes that criterion 4 names, and no other run at this sha shows an export tried against a closed port.

## Follow-ups (real, but outside this ticket)
- E2-T16 (owner of `X-Request-Id` in the api): keep a client id only when it parses as a UUID, else make a new one (note 1).
- E7: choose Kong's stop timeout with a hanging Langfuse in mind (note 2).
- Already filed: `E2-T15-export-stop.md`, `E2-T15-kong-env-debug-injection.md`.

## Not checked
Real Langfuse and real OpenAI (E9-T3), amd64, more than one worker, `make test-integration`, ruff and mypy.
