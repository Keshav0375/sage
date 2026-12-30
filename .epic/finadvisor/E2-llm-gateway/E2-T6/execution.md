# E2-T6 execution

## Attempt 1

sha: 621d918b2b16334653e3a2f8fba7e3e2391d879d (on 8d4aadf; worktree clean; not pushed). Fixes the E2-T6 review of 8d4aadf.

### Edits
- `backend/src/llm_gateway/types.py`: `_Frozen` sets `hide_input_in_errors=True`.
- `backend/src/llm_gateway/gateway.py`: a transport error raised after a non-200 status was read (failing close) keeps the status decision.
- `backend/tests/llm_gateway/test_retry.py`: rows `429_after_1.5`, `429_negative`, `400_close_fails`, `drop_after_refusal`, `close_fails_after_answer`; `test_response_closed_when_consumer_stops_early`.
- `backend/tests/llm_gateway/test_types.py`: `test_errors_hide_input` (3 cases), `test_passage_errors_hide_input`; `test_field_names_frozen` pins `degraded.reason` and `done.stop_reason` values.

No existing test or assertion removed or weakened. No field name, type or event order changed.

### Mutations (mutate, `pytest tests/llm_gateway`, restore; 135 tests)

| Removed | Failed |
|---|---|
| `hide_input_in_errors=True` | `test_errors_hide_input[seven_passages]`, `[question_not_a_string]`, `[extra_field]`, `test_passage_errors_hide_input` |
| `if emitted: return` in `stream` | `test_retry_rules[close_fails_after_answer]` |
| `seen_token = True` for a refusal delta | `test_retry_rules[drop_after_refusal]` |
| `<=` to `<` on `retry-after` | `test_retry_rules[429_after_1.5]` |
| `0 <=` on `retry-after` | `test_retry_rules[429_negative]` |
| `await response.aclose()` in `KongTransport.stream` | `test_response_closed_when_consumer_stops_early` |
| `if reason is None:` | `test_retry_rules[400_close_fails]` |
| `answer_model_unavailable` | `test_field_names_frozen` |
| `retrieval_only` of `done` | `test_field_names_frozen` |

### Commands (all through `worktree.py run E2-T6`)

| What | Exit | Summary line |
|---|---|---|
| `pytest tests/llm_gateway -q` | 0 | `135 passed in 5.99s` |
| `ruff check`, `ruff format --check`, `mypy src/` | 0 | `All checks passed!`, `132 files already formatted`, `Success: no issues found in 39 source files` |
| `make test-unit` | 0 | `815 passed, 127 deselected, 4 warnings in 25.18s` |
| `make test-integration` (slot integration) | 0 | `127 passed, 815 deselected in 104.65s` |
| ticket's `git grep -niE` for the removed vendor | 1 (no match) | (prints nothing) |

### Findings fixed
- The five `fix` rows (types.py:50; gateway.py:74, :121, :96; transport.py:35) and the notes at gateway.py:73 and types.py:114, :137.

### Decisions
- The close fix is in `gateway.py`, not a suppress in `transport.py`, which would leave the `emitted` guard unreachable and untestable.
- A close after a fully read body raises inside `_events`, where it is already caught. The `emitted` guard is only reached when the body is left unread, so `close_fails_after_answer` adds bad bytes after `[DONE]`.
- Without the refusal `seen_token` line the `emitted` guard still stops a second call; what is lost is the `error UPSTREAM_INTERRUPTED` event (the review expected a second call).

### Not run
- `tests/compose/check_compose.sh`, lock checks, `model_lifecycle`: no input of theirs changed.
