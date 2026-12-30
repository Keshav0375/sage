verdict: PASS
sha: 621d918b2b16334653e3a2f8fba7e3e2391d879d

All four code findings of the first review are closed, and so is the note at gateway.py:73. 621d918 is correct and in scope. No break found.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | no new finding | - | - |

## Tree
- `git rev-parse HEAD` -> `621d918b2b16334653e3a2f8fba7e3e2391d879d` (same after all runs)
- `git status --porcelain` -> empty (before and after)
- `git diff --stat 8d4aadf..621d918`:
```
 backend/src/llm_gateway/gateway.py      |  8 +++--
 backend/src/llm_gateway/types.py        |  2 +-
 backend/tests/llm_gateway/test_retry.py | 55 ++++++++++++++++++++++++++++++++-
 backend/tests/llm_gateway/test_types.py | 36 +++++++++++++++++++++
 4 files changed, 96 insertions(+), 5 deletions(-)
```
- No file outside these four changed since 8d4aadf.

## First findings
| finding | state | evidence |
|---|---|---|
| gateway.py:74 `emitted` guard untested | closed | mutation 1 fails `test_retry_rules[close_fails_after_answer]` |
| gateway.py:121 refusal as first token untested | closed | mutation 2 fails `test_retry_rules[drop_after_refusal]` |
| gateway.py:96 retry-after limits untested | closed | mutations 3a, 3b fail `[429_after_1.5]`, `[429_negative]` |
| transport.py:35 response close untested | closed | mutation 4 fails `test_response_closed_when_consumer_stops_early` |
| note gateway.py:73 failing close of a non-200 | closed | gateway.py:64, 77-79; mutation 5 fails `[400_close_fails]` |
| note types.py literals unpinned | closed | test_types.py::test_field_names_frozen now asserts `get_args` of both |

## Mutations
Each on its own copy of the worktree (scratchpad `r2/<name>`, no .git or .venv), run over `tests/llm_gateway` and the stub-Kong test. `src.llm_gateway.gateway.__file__` printed the copy's path in every run. Ids are under `backend/tests/llm_gateway/`.

| mutation | result |
|---|---|
| none | 136 passed |
| 1 remove `if emitted: return` | `test_retry.py::test_retry_rules[close_fails_after_answer]` (135 passed) |
| 2 drop `seen_token = True` in the refusal branch | `test_retry.py::test_retry_rules[drop_after_refusal]` (135 passed) |
| 3a `<=` to `<` | `test_retry.py::test_retry_rules[429_after_1.5]` (135 passed) |
| 3b remove `0 <=` | `test_retry.py::test_retry_rules[429_negative]` (135 passed) |
| 4 `await response.aclose()` to `pass` | `test_retry.py::test_response_closed_when_consumer_stops_early` (135 passed) |
| 5 `if reason is None` to always true | `test_retry.py::test_retry_rules[400_close_fails]` (135 passed) |
| extra: remove `hide_input_in_errors` | `test_types.py::test_errors_hide_input[seven_passages, question_not_a_string, extra_field]`, `::test_passage_errors_hide_input` (132 passed) |

## Gates (worktree)
- `pytest tests/llm_gateway` -> 135 passed
- `make test-unit` -> 815 passed, 127 deselected, 4 warnings (the ones shown come from tests/test_tracing.py and tests/unit/test_cell_directory.py, not from this diff)
- `ruff check .` -> All checks passed; `ruff format --check .` -> 132 files already formatted
- `mypy src/` -> no issues in 39 source files
- `pytest tests/integration/test_llm_gateway_stub_kong.py -m integration` (slot integration) -> 1 passed

## Acceptance criteria
Ids under `backend/tests/`. All ran in the unit or integration run above.

| # | result | test id |
|---|---|---|
| 1 | met | llm_gateway/test_payload.py::test_request_body_exact; test_types.py::test_field_names_frozen, ::test_limits (test_types.py changed: only additions) |
| 2 | met | llm_gateway/test_payload.py::test_cache_breakpoint (first review, file unchanged) |
| 3 | met | llm_gateway/test_parser.py::test_usage_event (first review, file unchanged); test_types.py::test_field_names_frozen |
| 4 | met | llm_gateway/test_parser.py::test_citation_count (first review, file unchanged) |
| 5 | met | test_import_boundary.py::test_only_transport_calls_kong (first review, file unchanged) |
| 6 | met | llm_gateway/test_parser.py::test_split_chunks (first review, file unchanged) |
| 7 | met | llm_gateway/test_parser.py::test_cut_off, ::test_sufficient_false (first review, file unchanged) |
| 8 | met | llm_gateway/test_parser.py::test_schema_break_releases_nothing (first review, file unchanged) |
| 9 | met | llm_gateway/test_retry.py::test_retry_rules, ::test_client_has_no_transport_retries |
| 10 | met | integration/test_llm_gateway_stub_kong.py::test_answer_stream (run now); test_service_gate.py::test_integration_selection_lists_every_former_requires_db_test |
| 11 | met | removal grep run now: no output, exit 1; unit suite above; `poetry check --lock`, `model_lifecycle`, full integration, check_compose.sh: first review, files unchanged |
| 12 | met | test_settings.py::test_model_id_defaults (first review, file unchanged) |
| 13 | met | test_settings.py::test_env_example_kong_url (first review, file unchanged) |
| 14 | met | test_settings.py::test_kong_url_http_hosts (first review, file unchanged) |

## Checked and fine
- gateway.py:64-79: `reason` is reset on each loop pass; `delay` is bound whenever `reason` is not None (both set after the status is read). On 200 `reason` stays None, so a drop before the first token still retries.
- Own probe, close raising `ReadError`: 429 retry-after 1 -> 2 calls after 1.0 s; 500 -> 2 calls after 0.3 s; 429 retry-after 5 -> 1 call, logged reason 429; 200 role-only then drop -> 2 calls.
- types.py:50: all gateway models inherit the flag. Own probe on nested message, passage label, duplicate labels and bad `as_of`: the marker is in neither `str`, `repr` nor the formatted traceback.
- Scope and gates: both source hunks serve a first-review finding; new `type: ignore` only in the two new tests; no noqa, skip or xfail added.
- Callers: `git grep` finds no use of `llm_gateway` in `backend/src` outside the package.

## Not checked
- Full integration suite, check_compose.sh, `poetry check --lock`, `python -m src.model_lifecycle` -> not rerun; nothing they read changed (first review's runs).
- Real OpenAI and real Kong -> no key; stubs only (UNVERIFIED).
