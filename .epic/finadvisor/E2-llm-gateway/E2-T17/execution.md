# E2-T17 execution

## Tests written

sha: 4a9e15a

Paths are under `backend/tests/`. Edits 1 to 10 of `plan.md` are done. No source file and no migration is committed.

### How they failed at 4a9e15a
- Unit (`pytest -m "not integration"`): 2 failed, 991 passed.
- Integration (`make test-integration`, without 0009): 32 failed, 133 passed. That run was before a one-string fix in `test_v3_schema.py`, in a test that fails without 0009 either way.
- Integration with `research/probe/0009_conversation_routes.py` copied in for one run, then removed: 23 failed, 142 passed. All 23 are missing route or store behaviour. This run includes the fix.

### New tests
| Test | Criterion | Failure seen (with 0009 where it differs) |
|---|---|---|
| `unit/test_conversation_schemas.py::test_validation_and_cursor` | 7 | 404 `Not Found`, want 422 |
| `chat_pipeline/test_turn_stream.py::test_packed_steps` | 3 | `Packed` has no attribute `steps` |
| `integration/test_conversations.py::test_me` | 1 | 404, want 200 |
| `::test_list_pages` | 2, 11 | 404, want 200 |
| `::test_message_pages` | 11 | 404 (without 0009: no column `messages.created_at`) |
| `::test_messages_after_turn` | 3 | 404 |
| `::test_other_user_404` | 4 | owner's GET is 404, want 200 |
| `::test_soft_delete` | 5 | 404 |
| `::test_feedback_upsert` | 6 | feedback POST 404, want 204 |
| `::test_query_plans` | 10 | cannot import `conversations` from `src` |
| `integration/test_chat.py::test_delete_during_turn` | 5 | DELETE 404, want 204 |
| `test_migrations.py::test_conversation_routes_roundtrip_with_rows` | 8 | fails without 0009; passes with it |

### Changed tests
| Test | Criterion | Failure seen |
|---|---|---|
| `test_chat.py::check_saved` (13 tests use it) | 3 | `steps` is NULL (without 0009: `KeyError: 'steps'`) |
| `::test_foreign_conversation_404` | 5 | deleted conversation answers 200, want 404 |
| `::test_meta_conversation_id` | c5 pipeline | `updated_at` does not move after a turn |

### Pins (edits 5 to 10)
- `test_migrations.py` (`HEAD = "0009"`), `test_rls_roles.py` (imports it) and `test_v3_schema.py`: red without 0009, green with it.
- `test_leak_matrix.py` and `test_service_gate.py` (conversations 8, chat 20, migrations 8): green.
- `tests/compose/check_compose.sh` (13xxx and 14xxx ports, head 0009) and `tests/docker/check_image.sh` (head 0009).

### Checks
- `ruff check .` and `ruff format --check .`: pass. `tests/ci`: 72 passed. The old port numbers are gone from `check_compose.sh`.

### Not run locally
- `check_compose.sh` and `check_image.sh`: the new ports and head pins are unproven. The PR check `compose` covers the first.
- `mypy`, coverage, `diff-cover`.
- Assertions after the first failing line of each new test have never run against real routes. `test_query_plans` stops at the import, so its plans are unproven by this file (the research probe measured them).

### For the editor
- `test_feedback_upsert` expects `src.conversations.log` and the event `redaction_failed`, as edit 14 says.

## Attempt 1

sha: 03373ea (source), on top of 4a9e15a (tests)

### Edits (plan.md 11 to 19, all made)
- New: `backend/migrations/versions/0009_conversation_routes.py` (copy of the probe file), `backend/src/conversations.py`, `backend/src/api/me.py`, `backend/src/api/conversations.py`.
- Changed: `api/envelope.py`, `auth/principal.py`, `main.py`, `chat_pipeline/store.py`, `docs/repo-layout.md`.
- No test changed in this attempt.

### Commands (through `worktree.py run E2-T17`)
| plan.md command | Result |
|---|---|
| 1 `poetry install --with dev` | ok |
| 2 targeted unit tests | 60 passed |
| 3 `make test-unit` | 993 passed |
| 4 ruff check, format check, mypy | pass (56 source files) |
| 5 `tests/ci` | 72 ran, OK |
| 6 old compose ports grep | exit 0 |
| 7 model lifecycle, fit gate, gate committed, no litellm | exit 0 (synthetic DEMO set) |
| 8 as written (unit coverage only, diff-cover 90) | **exit 1, 76%** (see below) |
| 9 `make test-integration` | 165 passed, no skips |
| 10 `check_compose.sh` (slot compose) | exit 0; containers and volumes removed by the script |

### Command 8
It measures unit tests only, so route and SQL code that only the integration tests run counts as missed. CI does not gate this way: `ci-backend.yml` combines unit and integration data and runs `backend/scripts/coverage_gate.sh origin/<base>`. Run that way here: exit 0, total 98.42%, changed lines 90% (19 of 197 missed, so little margin). No test was added to make command 8 pass as written.

### Decisions
- `src.conversations` imports `RegexRedactor` from `src.pii.fallback`: mypy refuses the re-export through `src.pii`.

## Attempt 2

sha: ec04a01b138c597d6c45a56a48b73b9213804267

Fix loop for review `no-store-missing`. The text above is copied from `history/attempt-1/execution.md`.

### Edits
- `backend/src/api/edge.py`: new `_no_store(send)` wrapper, `setdefault("Cache-Control", "no-store")` on `http.response.start`, applied to `send` for `/v1/` paths. It wraps `send` and not `tracked`, so the edge's own 500 (sent past `tracked`) gets the header too.
- `tests/unit/test_edge.py::test_request_id`: header on the 413, 429 and 500 of `/v1/`; none on `/healthz` or a non-`/v1/` 500.
- `tests/unit/test_conversation_schemas.py::test_validation_and_cursor`: header on each refused GET; the long cursor now decodes and is over 200 characters (review note 1).
- `tests/integration/test_conversations.py`: header on the 200 of `test_me` and each 404 of `test_other_user_404`; an admin of the same tenant is one of the strangers (review note 3). Still 8 tests.

### Seen red
- Without the edge line: `test_validation_and_cursor` and `test_request_id` (unit), `test_me` (200) and `test_other_user_404` (404) (integration) all failed with `None == 'no-store'`.
- With `max_length` removed from the route: `test_validation_and_cursor` failed, `503 == 422`. Source restored.

### Commands (through `worktree.py run E2-T17`, on ec04a01 or the same tree before the commit)
| command | result |
|---|---|
| ruff check, format check, mypy | All checks passed; 182 files already formatted; no issues in 56 source files |
| `make test-unit` | 993 passed |
| `make test-integration` | 165 passed |
| unit and integration with coverage, as `ci-backend.yml` | 993 passed; 165 passed |
| `scripts/coverage_gate.sh origin/master` | exit 0, total 98.45%, changed lines 91% |
| `tests/ci` | 72 ran, OK |

Worktree clean. No `sde-e2-t17` container, volume or network left.

### Not run
- `check_compose.sh`, `check_image.sh`: this attempt changes no file they read besides `edge.py`.
- No assert on `/readyz`: it takes the same non-`/v1/` path as `/healthz`.

### Note
- The laptop slept (lid closed, 12:59 to 13:45 with short wake-ups), so the coverage runs took about 45 minutes of wall time. Nothing hung.
