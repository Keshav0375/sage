verdict: PASS

Attempt 1. Code = worktree at 7333dc2 (= origin/master). No container was started or changed; "measured" rows were compared with probe/out. "W/" = the worktree backend.

| claim or check | result | evidence |
|---|---|---|
| Criteria 1-8 each have code facts, files and a test | ok | research.md "Criteria", "Files to change", "Tests"; every ticket test name appears |
| D19 ports and indexes | ok | 13xxx/14xxx are under 32768; three indexes plus test_query_plans. Ports are proven only by the PR check `compose` (listed) |
| Head is 0008; next is 0009 | ok | origin/master versions end at 0008. `git grep -nw 0008`: test_migrations.py:36, check_compose.sh:152 (echo :155), check_image.sh:139-140; all pinned. test_entrypoint.py:190 is exec'd in memory, no clash |
| Column, default, nullable, unique pins | ok | test_v3_schema.py COLUMNS, NULLABLE, DEFAULTS, UNIQUE_KEYS are the only pins; no test pins a non-unique index |
| Positional `INSERT INTO users VALUES` (test_principal.py:208,222; not named in research) | safe | display_name is last and nullable, so six values still fit |
| Second feedback row in tests | ok | only test_leak_matrix.py test_each_role_can_do_its_own_work; the other feedback inserts fail RLS first |
| Integration counts | ok | test_service_gate.py:33 is 7 (to 8), :60 is 19 (to 20), new file 7 = the seven tests listed |
| Compose ports | ok | old numbers only in check_compose.sh:42-46,153-166; no workflow or tests/ci pin |
| Callers of `_STATUS`, `seq0_status`, `pack`, `Packed`, `_MESSAGE`, `ChatRoute` | ok, none missed | seq0_status: pipeline.py:324 only (fakes: support.py:200, test_chat_route.py:148-155); pack: store.py:312, test_turn_stream.py:201,232; `rebuild(*packed)` breaks with a fourth field, safe with a property; `_MESSAGE` store.py:321,337; ChatRoute chat.py:55 |
| Unit app recipe (FakeDb, build_app) | ok | FakeSession has sync_session (support.py:136-148); probe2.out: 503 without app.state.db, 422 with it |
| Sort key, two processes, equal times, old rows | ok, one caveat below | 13-behaviour.txt PASS lines (35 switches inside 1 ms); 08: distinct_created_at = 1 on 500190; ids.py monotonic per process; question id made first (pipeline.py:293-295) |
| List cursor, 25 equal updated_at | ok | 13: 28 rows, sizes 1/3/20 each once |
| Plan times before and after | ok | 21 vs 23: 176.9/0.076, 117.4/0.017, 130.7/0.118, 191.7/0.074; index names in 23 as claimed; 24: 7.5-13 ms without the list index |
| Index test goes red without the indexes | ok | 15-tiny.txt: primary keys after the drop; intended index at 8 and 20000 rows with seqscan off |
| Duplicates, up and down, old image, new SQL on 0008 | ok | 14: version 0008, 0 new columns; 12: SCHEMA AFTER DOWN EQUALS 0008; 25: exit 0; 22: UndefinedColumnError |
| `_STATUS` join: replay and events after delete | ok on code; not run, marked | conversation_id is in seq 0 data for every turn (store.py:253) and `\|\|` patch keeps it; `resume` is the only reader (chat.py:86, pipeline.py:304); read_turn never re-reads the status, so an open stream runs on; no test fixture reads a seq 0 row without a conversation through resume |
| Lock argument (delete or second save during a save) | ok on docs; not run, marked | KEY SHARE and NO KEY UPDATE do not conflict; no FK-usable unique index holds updated_at or deleted_at; new indexes are not unique. No test proves two parallel saves (said so) |
| Commit before the response | ok | routes/probe.out: failed commit in handler gives 503, in dependency exit gives 204 |
| Versions, score type | ok | poetry.lock 0.168.1, 1.11.2, 2.13.4, 2.0.49; Literal accepts 1.0 and true |
| Arch quotes, no superseded source | ok | 06 6.1, 6.2 Resume 1, 17.4, 05 5.3, 15.5 row "Database schema", ADR-081 |
| Open choices marked or reasoned | ok | GUARD_ERROR status, citations [], plain CREATE INDEX are ASSUMPTION. Decision 7 (updated_at) has its reason only in pipeline.md Decisions 2 |

Notes for the planner (none changes the plan's files or design; carry them):
- research.md:129 "no page loses or repeats a row" is true for stored rows only. migration-and-queries.md:150 says a turn still running while a later turn is already saved gets an older id and a cursor walk can miss it (not run). Id order stays valid (D7, D19). "created_at cannot order them" means created_at alone; D7 also allows (created_at, id).
- research.md:152: `compose` does not run check_image.sh. No workflow does; only its 0009 edit is needed.
- research.md:84: the probe patched the head, schema and leak pins only, not the ports or the two counts.
- No planned repo test walks the second page of messages (50 per page); only the probe did. Add it to test_messages_after_turn or a test in the same file.
- The messages route must decode the cursor before its exists query if the unit test uses that route: FakeSession has no `execute`, so the other order gives 503.
- Clock skew between two api tasks can reorder turns by id; not measured (migration-and-queries.md Unverified).
- Where the three parts differ from research.md (counts, ports, sort key), research.md wins.

## Missing
none
