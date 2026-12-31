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
