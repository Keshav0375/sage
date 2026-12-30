verdict: PASS
sha: 621d918b2b16334653e3a2f8fba7e3e2391d879d

All runs below are the acceptance checker's own, on this sha, through `worktree.py run E2-T6`. Paths are under `backend/`. Stub and fake transports only: no real OpenAI, no real Kong in the gateway tests.

Targeted run: `pytest tests/llm_gateway tests/test_import_boundary.py tests/test_settings.py tests/test_service_gate.py tests/integration/test_llm_gateway_stub_kong.py -v`: exit 0, 252 passed, 0 skipped.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. `POST {base}/answer`, `apikey`, exact body, `sufficient` first; field names; default 1200; 7 passages rejected | met | `test_payload.py::test_request_body_exact`, `test_types.py::test_field_names_frozen`, `::test_limits` passed. Own comparison of `src/llm_gateway/types.py` with the ticket: `GatewayRequest` (15 fields), `GatewayPassage`, the 7 events and their fields, the `degraded` and `done` values all match. `openai_adapter.py` `build_body` matches the ticket JSON. Renaming `tokens_cached_in`, or `max_length=7`, in a copy makes `test_types.py` fail |
| 2. Cache breakpoint for answer and degrade, none for aux | met | `test_payload.py::test_cache_breakpoint` 4 passed (answer, degrade, aux, offline) |
| 3. `usage` holds `cache_write_tokens` and 3 headers, else 0 and None; `turn_id` required | met | `test_parser.py::test_usage_event` 4 passed; `test_types.py::test_field_names_frozen` asserts `turn_id` missing is an error |
| 4. `citation_count`; sentence 0 emitted before sentence 1 is fed | met | `test_parser.py::test_citation_count` 5 passed; `released_before_next` asserts `pulled_at[:2] == [2, 2]` |
| 5. Only `config.py` and `transport.py` use `kong_llm_base_url` | met | `test_import_boundary.py::test_only_transport_calls_kong` passed; adding the name to `gateway.py` in a copy makes it fail |
| 6. Every character offset and split SSE bytes give the same events | met | `test_parser.py::test_split_chunks` 16 passed. Probe in a copy recorded the cuts the test drives: all 165 of 0..164 characters (`len(ANSWER)` 164), all 827 of 0..826 bytes |
| 7. Cut off on `length`; `sufficient=false` gives one refusal, no delta, usage | met | `test_parser.py::test_cut_off` 17 passed, `::test_sufficient_false` 7 passed |
| 8. Each schema break releases nothing from the bad part, ends `error MALFORMED_OUTPUT` | met | `test_parser.py::test_schema_break_releases_nothing` 37 passed, exact event lists. Ticket breaks: extra key = `extra_key_top_first`, `extra_key_sentence`, `extra_key_citation`, `extra_key_top_last`; `sentences` first = `sentences_first`; wrong type = `sufficient_type`, `sentences_type`, `item_type`, `text_type`, `citations_type`, `quote_type`; broken JSON = `broken_second_sentence`, `broken_then_good`, `unclosed_sentence`, `unclosed_document`; plain text = `plain_text` |
| 9. Retry rules; no transport retries; drop after first delta or no `finish_reason` | met | `test_retry.py::test_retry_rules` 25 passed (status, call count, events, minimum gap); `test_client_has_no_transport_retries`. In a copy, retrying aux makes 3 cases fail |
| 10. Real `httpx` client against a stub Kong server; integration count | met | `integration/test_llm_gateway_stub_kong.py::test_answer_stream` passed; `test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test` passed; entry in `ADDED_INTEGRATION` |
| 11. Removal grep; lock check; lifecycle; pytest; compose check | met | the ticket's `git grep`: exit 1, no output. Poetry 2.1.2 `poetry check --lock`: backend exit 0, root exit 0. `python -m src.model_lifecycle`: exit 0. `make test-unit`: exit 0, 815 passed. `make test-integration`: exit 0, 127 passed. `tests/compose/check_compose.sh`: exit 0, 10 `ok:` lines |
| 12. Model id defaults in `Settings` and `.env.example` | met | `test_settings.py::test_model_id_defaults` passed |
| 13. `.env.example` Kong URL | met | `test_settings.py::test_env_example_kong_url` passed |
| 14. URL host rule | met | `test_settings.py::test_kong_url_http_hosts` 10 passed, with the 7 URLs of the ticket |

## Extra proofs asked for
| claim | evidence |
|---|---|
| The gateway sends `model` itself, compared with the route's model | `test_payload.py::test_model_matches_route` 4 passed: wrong model raises `ValueError` with no HTTP call; path `/llm/{role}` and body `model` equal the role's model. Removing the check in `gateway.py` in a copy: 4 failed |
| A 413 before the body is sent: `error UNAVAILABLE`, one call | `test_retry.py::test_early_413_from_real_server_is_not_retried` (real server) passed; `test_retry_rules[kong_413]`. Retrying 413 in a copy: 2 failed |
| A body over the cap: `error UNAVAILABLE`, nothing sent | `test_retry.py::test_over_cap_body_is_not_sent` passed (0 connections). Turning the cap off in a copy: 1 failed |

## Tree, scope, secrets
- `git status --porcelain` empty; HEAD 621d918, same as `tests.md` and `review.md`.
- `git diff --stat origin/master...HEAD`: 38 files, all ticket work (the gateway, its tests, the settings swap, the removal, docs).
- No `.env` committed, no key-shaped string in added lines, no `TODO`/`FIXME`, no skip or xfail, no Claude attribution in commits. The five new `type: ignore` lines are in new tests.
- Removed tests (judge differs from answer, `llm_model_*` defaults) go with settings the ticket removes; the URL tests moved to `VOYAGE_BASE_URL`.
- Also: `ruff check`, `ruff format --check`, `mypy src/` exit 0; `tests/ci` 71 OK; `tests/kong` unit 9 OK.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- CI green on the PR: after merge gate (ship.py waits).
- UNVERIFIED: real OpenAI and the gateway through a real Kong (D5, E9-T1).
- Not run here: `backend/tests/docker/check_image.sh`, `trivy fs` on the new locks, `tests/kong/check_kong.sh`.
- The ticket text says `STATIC_POLICY` "with a loader": the code exposes `load_static_policy()` and `PROMPT_VERSION` in `gateway.py`, no `STATIC_POLICY` constant. No other E2-E9 ticket names that constant; E5-T13 replaces the loader.
- The notes and follow-ups in `review.md` (cancel kept when the close fails; `errors(include_input=False)` in E2-T11) and `follow-ups/E2-T6-*.md` stand.
