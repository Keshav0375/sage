verdict: PASS

Attempt 1. Worktree at 7333dc2. "W/" = the worktree backend. Static check only: no test or container was run.

| check | result | evidence (file:line or command) |
|---|---|---|
| Every acceptance criterion has a test | ok | plan.md Criteria 1-8 against the ticket's 8 boxes; all ticket test names appear; each needs a route, column or module that is absent (`test -e` of the 3 new modules: absent) |
| D19 items have an edit and a check | ok, see note 1 | indexes: probe/0009_conversation_routes.py + `test_query_plans` (asserts index names). Ports: edit 9; `check_compose.sh` and grep command 6 |
| No `after merge` dodge | ok | none used |
| Head and version pins | ok | W/migrations/versions ends at 0008; W/tests/test_migrations.py:36; `grep -rn 0008` gives check_compose.sh:152,155 and check_image.sh:139-140, all in edits 5, 9, 10 |
| Columns, nullable, defaults, unique pins | ok | W/tests/integration/test_v3_schema.py:50,111,127,269,307,334 and NULLABLE/DEFAULTS blocks; edit 6 |
| Leak matrix pin | ok | test_leak_matrix.py:29 order makes the messages row exist before feedback; seed_world's feedback row (rls_support.py seed_world) is why the new message is needed; edit 7 |
| Service gate counts | ok | test_service_gate.py: test_migrations 7 to 8 (module marker test_migrations.py:38), test_chat 19 to 20, new file 8 = the 8 tests listed in edit 3 |
| Both compose port sets | ok | `grep` of the ten old ports: only check_compose.sh:42-46,153-154,158-166; all new ports under 32768 |
| Equal created_at, second messages page, equal updated_at at a page border, up/down with rows | ok | `test_message_pages` (53 rows, one created_at, a pair split at 50); `test_list_pages` (25 equal updated_at); `test_conversation_routes_roundtrip_with_rows`; insert columns match W/migrations/versions/0002_v3_schema.py:40-59,148-172,275-285 |
| Comment redacted before insert, commit before response | ok | plan edit 14 `send_feedback` (redact before any query, commit in function) and `delete_conversation`; W/src/auth/principal.py:155 does not commit; app.state.redactor is main.py:84, W/src/pii/fallback.py:26 covers phones |
| Paths and symbols exist or marked new | ok | store.py:49,81,126,137,312,371; test_chat_route.py:35-48; support.py FakeDb; integration/conftest.py (world, valkey, conn, database); pipeline.py:324 |
| Callers listed | ok | `grep -rnwE 'pack\|seq0_status'`: store.py:312, pipeline.py:324, test_turn_stream.py:201,232, support.py:200, test_chat_route.py:155; signatures unchanged |
| Change-together table | ok | revision, test_v3_schema, leak matrix, service gate, repo-layout.md; no new key, dependency, job or table; no grant or policy needed (table-level grants) |
| Arch match | ok | 06 6.1 lines 13-17 (routes, fields, 204, 404, envelope, GUARD_ERROR with no status); 17.4 (operation_id, response model, error bodies, bearer); ADR-081 steps as ticket states |
| Stale providers | ok | none added |
| finadvisor-map rules | ok | RLS kept (no deleted_at in policy), no new knob, log carries error_type only, no transaction over a stream or the redactor |
| Scope | ok | extra tests come from D19 and done-when; "Out of scope" lists the ticket's items; pipeline.py unchanged is reasoned (all chat SQL is in store.py) |
| Prove-it commands exist | ok | backend/scripts/{fit_gate,check_gate_committed}.py, scripts/check_no_litellm.sh, diff-cover pyproject.toml:38 |
| Tests run | not checked | plan stage; no code yet |

Notes (not defects):
1. The port move has no deterministic red test: the old ports fail only at random. Grep command 6 is the proof and runs in no CI job.
2. research-check's known limit (a turn still running while a later one is saved can be missed by a messages cursor walk) is not written in the plan's Decisions.

## Fix
none
