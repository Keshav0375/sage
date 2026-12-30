verdict: PASS
sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/config.py:142 | `RERANK_CANDIDATES` accepts 1..5, which bypasses the guard stated at :139-140 ("with fewer passages it refuses reranked questions"). The ticket asks only `> 0`; research Decision 10. | `RERANK_CANDIDATES=1` boots; scores [99] give 1 passage, gap 0.0, `gate` = `LOW_CONFIDENCE`, so every question is refused (run). With 2..5 the gap is measured to the last candidate, not the sixth. | `ge=6` (then `test_sends_first_15_once` uses 6 instead of 3), or a cross-check `rerank_candidates >= rerank_top_n`. |
| note | backend/tests/test_settings.py:188 (where the test belongs); guard is backend/src/config.py:271-276 | Deleting `TestVoyageBaseUrl` dropped the only accept cases of `_url_safe`, which still guards `COGNITO_JWKS_URL`. Research Decision 11 accepts this. The reject cases stay (tests/unit/test_cognito_jwt.py:368-369). | Mutation `LOCAL_HTTP_HOSTS.__contains__` -> `lambda h: False`: the whole non-integration suite stays green (894 passed). A regression would stop boot with a local http JWKS URL (fails closed). | One parametrised test: `COGNITO_JWKS_URL` = `http://localhost:1/j`, `http://127.0.0.1:1/j`, `http://[::1]:1/j`, `https://example.com/j` boots (with the three Cognito keys set). |

## Question 1: wrong score, escaping exception, second call
None found.
- Escape: the only awaited call is inside the `try` (rerank.py:138-146). `KongTransport.post_json` raises `HTTPStatusError`, `httpx.HTTPError`, `InvalidURL` or `ValueError`/`RecursionError`; `_append` never raises (transport.py:204-259). `_scores` (rerank.py:82-99) covers every wrong shape. Bad base URLs probed (`:99999`, `:abc`, `:0`, `:-1`, `a..b`, `xn--zz`, 300-char host): all `RerankUnavailable`. `CancelledError` and `RuntimeError` propagate on purpose.
- Wrong score: strict int with `extra="forbid"`, repeated key, repeated id, missing candidate, range and `finish_reason`/refusal checks; ids outside 0..n-1 never index a list.
- Second call: one `post_json`, no retry in transport (transport.py:146-169); a retry mutation fails 9 tests.
- Known and documented, not a finding: a good reply landing in the last 0.1 s (ledger wait) becomes RRF order (rerank.py:136-137); no `llm_ledger` row for a call cancelled at the deadline (ticket, E2-T13).

## Question 2: deletions
| deleted | still covered by |
|---|---|
| `_header_safe` for `voyage_api_key` | stays for Kong key, config.py:262-269; tests/test_settings.py:201 |
| `_url_safe` for `voyage_base_url`; `TestVoyageBaseUrl` accept and reject cases; `test_voyage_base_url_must_be_https` | validator stays for JWKS, config.py:271-276; reject: tests/unit/test_cognito_jwt.py:368-369 and tests/test_settings.py:188 (`_http_url` userinfo, hidden value); accept cases: note 2 |
| `_unfilled_is_unset` for `voyage_api_key` | stays for `persist_bucket`, config.py:254-260; tests/test_settings.py:286 |
| `test_bad_voyage_key_rejected` | tests/test_settings.py:201 (Kong key) |
| `test_voyage_key_loaded` | .env.example read check kept, tests/test_settings.py:272; repr hiding tests/test_settings.py:229 |
| `.env.example` comment on optional `PERSIST_BUCKET` | moved, .env.example:123-124 |
| `VoyageClient`, `voyage_post`, `VoyageError`, `PROVIDER`, `SpendCallback`, old `RerankUnavailable`, `Callable` import | no remaining reference (git grep, mypy); `_finite` still used, embeddings.py:41-48 |
| config fields `voyage_api_key`, `voyage_base_url` | arch 12.10 "Removed"; an old `.env` line is ignored (`extra="ignore"`, config.py:82) |
| pyproject.toml Voyage comment, README bullet | describe removed code |
| `voyage_rerank.json` | replaced by `openai_rerank.json` |
| test_top6_by_score | tests/unit/test_rerank.py:160, :113 |
| test_timeout_falls_back_to_rrf (and default 700) | test_rerank.py:322 `[hang]`; tests/test_settings.py:291 |
| test_http_errors_fall_back_no_retry, test_other_status_falls_back, test_transport_error_falls_back_no_retry, test_invalid_reply_falls_back | test_rerank.py:322 (status, connect and shape cases, call count), :97 |
| test_fewer_than_six, test_empty_list_makes_no_call, equal-scores, top-n, degraded-input, cancel/programming error, no-logs, gate | kept: test_rerank.py:362, :372, :379, :390, :397, :354, :406, :419 |
| test_replay_makes_no_live_calls | test_rerank.py:160 |
| test_no_key_falls_back_without_a_call | no subject left (Kong key is required at boot) |
| test_spend_callback_runs_before_validation | spend is recorded in the transport before the client validates (transport.py:167-169); ledger row asserted at test_rerank.py:160 |

## Acceptance criteria
| # | code | test | result |
|---|---|---|---|
| 1 | rerank.py:163-165 | tests/unit/test_rerank.py:97 `test_sends_first_15_once` | met, passed |
| 2 | rerank.py:114-134, :173-175 | test_rerank.py:160 `test_replay_keeps_top_6`, :113 `test_request_body` | met, passed |
| 3 | rerank.py:92-93 | test_rerank.py:191 `test_unknown_id_ignored` | met, passed |
| 4 | rerank.py:80-99, :138-152, :166-171; config.py:138,142 | test_rerank.py:322 `test_failures_keep_rrf_order`; tests/test_settings.py:291 `test_rerank_defaults` | met, passed |
| 5 | config.py:324-325 | tests/test_settings.py:307 `test_rerank_model_must_equal_aux_model` | met, passed |
| 6 | gate_thresholds.json:4,6 | tests/unit/test_gate.py:100 `test_committed_config_loads_and_is_labelled_demo`; both scripts exit 0 | met |
| 7 | deletions | grep prints nothing (rc 1); `make test-unit` 894 passed, 132 deselected | met |
| 8 | config.py:324 | test_gate.py:156, tests/test_model_lifecycle.py:96, tests/test_probes.py:109 | met, passed |
| 9 | rerank.py:107-152 | tests/integration/test_rerank_stub_kong.py:17 `test_rerank_through_stub_kong`; count pin tests/test_service_gate.py:58, :292 | code and test read, pin passed; the integration test was NOT run (tester) |

## Diff files (21), all accounted for
Source and config: rerank.py, embeddings.py, config.py, .env.example, docker-compose.yml, backend/pyproject.toml, gate_demo_set.json, gate_thresholds.json. Docs: README.md, docs/testing.md. Tests: test_rerank.py, test_rerank_stub_kong.py, openai_rerank.json, voyage_rerank.json (deleted), test_cassettes.py, test_payload.py, test_model_lifecycle.py, test_probes.py, test_service_gate.py, test_settings.py, test_gate.py. No unrelated hunk; no new skip, xfail, `type: ignore` or lowered limit (`noqa: N818` carries the old exception's reason).

## Commands (backend/, env of ci-backend.yml backend-static, through worktree.py)
- `pytest tests/unit/test_rerank.py tests/unit/test_gate.py tests/test_settings.py tests/test_model_lifecycle.py tests/test_probes.py tests/llm_gateway tests/test_service_gate.py`: 431 passed
- `python scripts/fit_gate.py --check`: rc 0, `GATE_SCORE_MIN=0.68 GATE_GAP_MIN=0.37999999999999995`, 7/7, recall 1.00 (demo set)
- `python scripts/check_gate_committed.py`: rc 0, `thresholds match RERANK_MODEL=gpt-6-luna`
- `ruff check .`: All checks passed. `ruff format --check .`: 139 files already formatted. `mypy src/`: no issues in 41 files (one note on unused override sections)
- `git grep -niE 'voyage|rerank-3' -- backend/src backend/scripts .env.example docker-compose.yml .github backend/pyproject.toml`: no output, rc 1 (other hits are migrations, their tests and docs/spikes/S-V1.md)
- Extra: `make test-unit` 894 passed; `tests/ci` 71 OK; `check_no_litellm.sh` rc 0; rerank.py coverage 100% (87/87, 75 passed)

## Mutations (scratch copy outside the worktree)
| mutation | failing test(s) in test_rerank.py unless said |
|---|---|
| drop repeated-id check | `test_failures_keep_rrf_order[id-repeat]`, `[id-repeat-equal]` |
| catch only `httpx.HTTPError` | 6, among them `[bad-url]`, `[surrogate]`, `[not-json]`, `[not-utf8]` |
| drop `asyncio.timeout` | `[hang]` |
| drop finish_reason check | `[finish-length]`, `[finish-content-filter]`, `[finish-null]` |
| drop repeated-key hook | `[repeated-key]` |
| drop candidate slice | 7, among them `test_sends_first_15_once` |
| retry once on HTTPError | 9, among them `test_sends_first_15_once`, `[500]` |
| drop missing-candidate check | `[missing-candidate]` |
| drop id range check | 5 `test_unknown_id_ignored` cases |
| drop Kong key printable check | test_settings.py `test_bad_kong_key_rejected` |
| drop unfilled-is-unset | test_settings.py `test_unfilled_optional_keys_read_as_unset` |
| drop equal-model check | test_settings.py `test_rerank_model_must_equal_aux_model` |
| refuse local http JWKS URL | none, survives (note 2) |

## Checked and fine
- Arch 12.2 (15, one call, 1,500 ms, ignore unknown ids), 12.4 (explicit cache mode, no breakpoint, `store: false`), 12.10 (keys, defaults, equal-model boot check) match the code. 12.11: `gate.py` untouched as the ticket says (E2-T11).
- No caller of `rerank_passages` or the client outside tests (git grep); E2-T11 wires it.
- Logs hold a status or class name only, no cause or context on the error.
- Import border: `retrieval` imports only `llm_gateway.types`.
- Worktree clean after the review (`git status --short` empty); HEAD unchanged.

## Not checked
- Integration tests, `make test-integration`, docker compose, `check_compose.sh`: the tester owns that stack.
- Live OpenAI through Kong (reply shape, Kong passing the body fields, latency against 1,500 ms): no key, UNVERIFIED.
- `poetry check --lock`: not run (comment-only change to pyproject.toml).
