verdict: PASS

# E2-T15 plan check (attempt 1)

Code: worktree `context/.runtime/sde/worktrees/E2-T15` at `0024905`. `W/` = that worktree, `R/` = `E2-T15/research`.
No test, script or container was run by this check; test results quoted from research are not re-proven.

| check | result | evidence (file:line or command) |
|---|---|---|
| Every criterion has a named test | ok | ticket's 14 boxes against plan "Criteria" rows 1-14; D17 = `decision.md` D17, row D17 |
| No `after merge` used | ok | every row is unit or integration |
| Paths and symbols exist or are marked new | ok | `W/kong/{Dockerfile,entrypoint.sh,kong.yml.tmpl}`, `W/backend/src/llm_gateway/transport.py`, `W/tests/kong/*`, `support.py:177-260`, `test_tracing.py:397`, `config.py` `_http_url` (value, http_ok, allowed); new files marked new; `W/kong` has no `.dockerignore` that could drop `plugins/` |
| Callers listed | ok | grep: `_send` at `transport.py:130,159`; `stream` only `gateway.py:66`; `post_json` `retrieval/embeddings.py:273` and tests; no test matches request headers exactly (`test_cassettes.py` has none) |
| "Change together" table | ok | CI job: `test_ci_workflow.py:43` `JOBS`, gate `needs`, `test_workflow_rules.py`, `docs/ci.md`; no new `Settings` key, dependency, table or integration test |
| Existing tests and guards that go red | ok | `test_render.py:101` (A4; `diff` against `R/probe/config/test_render.py` is additions plus the four edited spots); `test_settings.py:123` (A3); `test_model_lifecycle.py:192` and `test_entrypoint.py:98` give no host and stay; `test_ci_workflow.py:224-233`, `test_workflow_rules.py:168` stay; `check_compose.sh:36-61` uses only the main compose file and renders a non-https host, so export is off |
| Arch match (06 6.5, 09 9.1, ADR-054) | ok | plugin path, `KONG_PLUGINS`, phases, fields, OTLP path, `llm.<route>`, sample flag, `X-FA-*` strip; differences (D11 plugin count, gzip on embeddings, 4 KiB tail) are in "Decisions" and `decision.md` |
| Stale providers | ok | `git grep -niE "anthropic\|voyage\|ollama" -- kong tests/kong` empty; the plan adds none |
| sde:finadvisor-map rules | ok | no DB or transaction change; only the three existing env names; log lines are fixed strings (B5 safety list) |
| Scope | ok | ticket "Out of scope" repeated in the plan; the three E2-T7 small items and `cost_unknown` are recorded in research Decision 13 and the plan |
| Prove-it commands | ok | `scripts/check_no_litellm.sh`, `backend/scripts/{fit_gate,check_gate_committed}.py`, Makefile `test-unit`, `test-integration`, `worktree.py:10` `--slot`; `check_langfuse_tracer.sh` added by A8; `git grep -nE "as_type=.generation" -- backend/src` exit 1 today |

## Criteria trace (does the assertion fail without the behaviour?)

| # | result | why |
|---|---|---|
| 1 | ok | exact span, ids, tokens, cost 0.018736 and 0.00014702, ttfc bound, metadata |
| 2 | ok | 150 filler headers and `X_FA_Under`; keys set and unset; client bytes against stub |
| 3 | ok | split markers in raw and parsed OTLP and in the Kong log; controls prove text and spans arrived |
| 4 | ok | under 1 s in ok, 401, hang, 500, closed port; a send inside the request would fail it. See N1 |
| 5 | ok | both refused hosts, no value in message, disabled `REPLACE_ME` boots |
| 6, 9, 12 | ok | `test_trace_headers.py` header values and absences; grep |
| 7 | ok | four hosts, one line, no value, `connections == 0` for E3/E4; the call sends its own `X-FA-Request-Id`, so the strip assert is not empty |
| 8 | ok | sentinel makes "no span" real |
| 10, 11 | ok | scripts print the case names after healthy and after the parse loop |
| 13 | ok | exact plugin config per route (probe test file) |
| 14 | ok | regex on the run line and on `needs` |
| D17 | ok | one subTest per refused name, image's own env passes |

## Hard rules

| rule | result | closed by |
|---|---|---|
| No text leaves: record | ok | only three numbers from `usage`; header values pass `^[%w._:-]+$` up to 128; reply text `\"usage\"` cannot match the `"usage"` pattern |
| queue and error string | ok | B5.7 (no `resty.http` `err`), fixed returns from the queue handler |
| log lines | ok | B5.5, B5.6, B5.8 fixed lines; transport logs the class name only |
| No delay or break: access | ok | strip and patterns only; fails closed on purpose; ids made in `log` |
| body_filter, log, queue | ok | `pcall`, no yield; bounded queue, 1 s / 5 s / 5 s timeouts; final 4xx |
| start and config | ok | `COPY --chmod=0755`; bad host or key only turns export off; gateway drops unsafe header values |

## Notes (not fails)

- N1: in `hang` mode the five timed calls finish before the first POST (1 s coalescing). They overlap a hanging POST only in the
  following `500` mode. Stronger: send one call, wait for its POST at the stub, then time the five.
- N2: `headers_stripped` compares stream `data:` payloads, not raw framing.

## Fix

none
