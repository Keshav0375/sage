verdict: PASS
sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861

The checker's own runs on this sha, through `worktree.py run E2-T6`. Stub and fake transports only: no real OpenAI, no real Kong in the gateway tests.

Targeted run: `pytest tests/llm_gateway tests/test_import_boundary.py tests/test_settings.py tests/test_service_gate.py tests/integration/test_llm_gateway_stub_kong.py -v`: exit 0, 252 passed, no skip or xfail. Test paths below are under `backend/tests/`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. `POST {base}/answer`, `apikey`, exact body; field names; default 1200; 7 passages rejected | met | `llm_gateway/test_payload.py::test_request_body_exact`, `test_types.py::test_field_names_frozen`, `::test_limits` passed |
| 2. Cache breakpoint for answer and degrade, none for aux | met | `test_payload.py::test_cache_breakpoint` 4 passed |
| 3. `usage` fields, else 0 and None; `turn_id` required | met | `test_parser.py::test_usage_event` 4 passed; `test_types.py::test_field_names_frozen` passed |
| 4. `citation_count`; sentence 0 released before sentence 1 | met | `test_parser.py::test_citation_count` 5 passed |
| 5. Only `config.py` and `transport.py` use `kong_llm_base_url` | met | `test_import_boundary.py::test_only_transport_calls_kong` passed |
| 6. Split chunks give the same events | met | `test_parser.py::test_split_chunks` 16 passed |
| 7. Cut off on `length`; `sufficient=false` refusal with usage | met | `test_parser.py::test_cut_off` 17 passed, `::test_sufficient_false` 7 passed |
| 8. Schema breaks end `error MALFORMED_OUTPUT` | met | `test_parser.py::test_schema_break_releases_nothing` 37 passed |
| 9. Retry rules; no transport retries; drop or no `finish_reason` | met | `test_retry.py::test_retry_rules` 25 passed (asserts call count, events, gap); `::test_client_has_no_transport_retries` passed |
| 10. Real `httpx` client against a stub Kong; integration count | met | `integration/test_llm_gateway_stub_kong.py::test_answer_stream` passed; `test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` passed |
| 11. Removal grep; lock check; lifecycle; pytest; compose check | met | ticket's `git grep`: exit 1, no output. `poetry check --lock` backend and root exit 0 (host Poetry 2.5.1; `tests.md` shows exit 0 on 2.1.2). `python -m src.model_lifecycle` exit 0. `make test-unit` exit 0, 815 passed. `make test-integration` exit 0, 127 passed. `tests/compose/check_compose.sh` exit 0, 10 `ok:` lines |
| 12. Model id defaults in `Settings` and `.env.example` | met | `test_settings.py::test_model_id_defaults` passed; `.env.example:68-71` |
| 13. `.env.example` Kong URL | met | `test_settings.py::test_env_example_kong_url` passed; `.env.example:73` |
| 14. URL host rule | met | `test_settings.py::test_kong_url_http_hosts` 10 passed |

## Extra proofs asked for
| claim | evidence |
|---|---|
| The model sent equals the route's model | `test_payload.py::test_model_matches_route` 4 passed: a wrong model raises `ValueError` with no HTTP call; path `/llm/{role}` and body `model` are the role's (`src/llm_gateway/gateway.py`, check at the top of `stream`) |
| Early 413: `error UNAVAILABLE`, no retry | `test_retry.py::test_early_413_from_real_server_is_not_retried` passed (one request); `test_retry_rules[kong_413]` passed |
| Body over the cap: `error UNAVAILABLE`, no retry | `test_retry.py::test_over_cap_body_is_not_sent` passed (0 connections) |

## Tree, scope, secrets
- `git diff 621d918 940ce3c --stat`: only `README.md` and `docs/architecture.svg`.
- `git status --porcelain` empty after the runs; HEAD 940ce3c, same as `tests.md` and `review.md`.
- `git diff --stat origin/master...HEAD`: 38 files, all ticket work.
- No tracked `.env`, no key-shaped string, `TODO`, `FIXME`, skip or xfail in added lines; no Claude attribution in commits. The `type: ignore` lines are in tests.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- CI green on the PR: after merge gate (ship.py waits).
- UNVERIFIED: real OpenAI and the gateway through a real Kong (D5, E9-T1).
- Not run: `backend/tests/docker/check_image.sh`, `trivy fs` on the new locks, `tests/kong/check_kong.sh`.
- The code exposes `load_static_policy()` and `PROMPT_VERSION`, no `STATIC_POLICY` constant (ticket wording: "with a loader"); E5-T13 replaces the loader.
- The three README notes in `review.md` and `follow-ups/E2-T6-*.md` stand.
