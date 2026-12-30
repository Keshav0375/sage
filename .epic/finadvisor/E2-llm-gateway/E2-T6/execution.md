# E2-T6 execution

## Tests written

sha: a5e2466 (worktree `context/.runtime/sde/worktrees/E2-T6`)

Run (from the sage root):
`python3 -I factory/sde/scripts/worktree.py run E2-T6 -- sh -c 'cd backend && poetry run pytest tests/llm_gateway tests/test_import_boundary.py tests/test_settings.py tests/test_service_gate.py tests/test_model_lifecycle.py tests/test_probes.py tests/test_entrypoint.py tests/test_lifespan.py tests/test_no_hardcoded_models.py tests/unit/test_import_rules.py tests/integration/test_llm_gateway_stub_kong.py -q --continue-on-collection-errors'`

Result: 47 failed, 133 passed, 5 collection errors. `ruff check` and `ruff format --check` clean on `backend/tests`. `tests/ci` unittest: 71 OK.

| File (under `backend/`) | Tests | Criterion | Failure seen |
|---|---|---|---|
| `tests/llm_gateway/test_payload.py` | `test_request_body_exact`, `test_cache_breakpoint`, `test_model_matches_route`, `test_post_json`, `test_static_policy` | 1, 2, D11 | `ModuleNotFoundError: No module named 'src.llm_gateway'` (collection) |
| `tests/llm_gateway/test_types.py` | `test_field_names_frozen`, `test_limits` | 1, 3 | same |
| `tests/llm_gateway/test_parser.py` | `test_split_chunks`, `test_usage_event`, `test_citation_count`, `test_sufficient_false`, `test_cut_off`, `test_schema_break_releases_nothing` | 3, 4, 6, 7, 8 | same |
| `tests/llm_gateway/test_retry.py` | `test_retry_rules`, `test_client_has_no_transport_retries`, `test_early_413_from_real_server_is_not_retried`, `test_over_cap_body_is_not_sent`, `test_real_dropped_connection_retries_once` | 9 | same |
| `tests/integration/test_llm_gateway_stub_kong.py` | `test_answer_stream` | 10 | same |
| `tests/test_import_boundary.py` | `test_only_transport_calls_kong` | 5 | assert: the set of users is empty |
| `tests/test_settings.py` | `test_model_id_defaults`, `test_env_example_kong_url`, `test_kong_url_http_hosts`, `test_bad_kong_key_rejected`, `KONG_LLM_API_KEY` rows, the two `.env.example` guards | 12, 13, 14 | fields missing (`AttributeError`), `KeyError` on `.env.example`, no `ValidationError` |
| `tests/test_service_gate.py` | count of `test_llm_gateway_stub_kong.py` | 10 | collection fails on the missing module (3 tests) |
| `tests/test_model_lifecycle.py`, `tests/test_probes.py` | new `*_MODEL` names, invented lifecycle rows | 11, 12 | the new env names are ignored |
| `tests/test_entrypoint.py` | `KONG_LLM_API_KEY` row | 11 | field not known |

Also edited, passing already: `conftest.py`, `test_lifespan.py` (test deleted), `test_no_hardcoded_models.py` (wider pattern), `tests/ci/test_ci_workflow.py`, the Langfuse-rule tests.

Criterion 11 has no pytest test: the plan's "Commands to prove it" prove it.

The five gateway test files never ran their bodies (the module does not exist). Checked instead: collection with throwaway stand-in modules lists 126 tests; the stub server, SSE builders and mock drop helper work against plain `httpx`.

### Notes for the editor
- `support.collect` returns `event.model_dump(mode="json")` dicts, not event objects (the plan says `list[GatewayEvent]`), so expected lists are literals.
- `test_citation_count[released_before_next]` needs chunks read one at a time: no buffering ahead of the yield.
- `test_client_has_no_transport_retries` reads `http._transport._pool._retries`.
- Not in the plan: `test_bad_kong_key_rejected` (header-safe check, edit 14) and `ANSWER_MAX_COMPLETION_TOKENS=0` rejected.

### Plan and ticket differ (tests follow the plan)
- Disclaimer: the plan adds "not an authorised firm" (arch 8.7); the ticket does not have it.
- No usage chunk: no `usage` event (plan decision 9). The ticket only settles a missing field (0) and missing headers (None).
- Client retries: the ticket's AC lists them under `test_retry_rules`; the plan and these tests use a separate `test_client_has_no_transport_retries`.
- User message layout `[S1] title | section_path` and the text order are ticket ASSUMPTIONs, now pinned by `test_request_body_exact`. An empty title is not pinned.
