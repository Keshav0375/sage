verdict: PASS
sha: ec04a01b138c597d6c45a56a48b73b9213804267

All runs below are my own, through `worktree.py run E2-T17` on this sha.
- I = `--slot integration -- make test-integration`: 165 passed, 993 deselected, no skips (`test_conversations.py` 8/8, `test_migrations.py` 8/8).
- U = `make test-unit`: 993 passed. The two named unit tests were also run with `-v`: 2 passed.
- C = `--slot compose -- bash tests/compose/check_compose.sh`: exit 0.
TC = `backend/tests/integration/test_conversations.py`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1 `GET /v1/me`: six fields from the database, null `display_name`, 401 | met | I, `TC::test_me`: real token path with a claim role that differs from the row; all six equal the row; null then set; no token 401 `UNAUTHENTICATED` |
| 2 25 conversations: 20 newest first, then 5, null cursor | met | I, `TC::test_list_pages`: (20, 5), ids in newest-first order, walk ends on a null `next_cursor` |
| 3 chat turn: question then answer, `meta.message_id`, citations, steps | met | I, `TC::test_messages_after_turn` asserts each; steps are the finished `status` events without `sources`; U, `test_packed_steps` |
| 4 other user (also same tenant): 404, nothing changed, not listed, no feedback row | met | I, `TC::test_other_user_404` as `fa_app` under RLS: colleague, admin and other tenant; get, messages, delete, feedback 404; `deleted_at` null; message and feedback counts equal |
| 5 delete: 204; then list, get, messages, feedback, chat 404 or omit; rows stay | met | I, `TC::test_soft_delete`; also `test_chat.py::test_delete_during_turn`, `::test_foreign_conversation_404` |
| 6 feedback 1 then -1: one row, redacted comment, redactor error `GUARD_ERROR` and no row | met | I, `TC::test_feedback_upsert`: one row with -1, `feedback_score` -1, `[PHONE_REDACTED]`, 503 `GUARD_ERROR`, no row |
| 7 422 `INVALID_REQUEST`; cursor survives encode and decode | met | U, `tests/unit/test_conversation_schemas.py::test_validation_and_cursor`: score 0, unknown field, 2001 characters, bad cursor, round trip |
| 8 migration up and down on an empty database | met | I, `tests/test_migrations.py` 8 passed; `::test_downgrade_to_base_leaves_only_alembic_version` runs head then base. The file is integration-marked, so this evidence is I, not U as `tests.md` says |
| extra: both port sets of `check_compose.sh` under 32768 | met | 13 port literals at lines 42-46, 153-154, 158-162, 166: all 13xxx or 14xxx, none at or over 32768; C passed, including "second project ran side by side" and "alembic 0009" |
| extra: two `messages` indexes, used as `fa_app` | met | `migrations/versions/0009_conversation_routes.py` creates `messages_conversation_idx` and `messages_turn_idx`; I, `TC::test_query_plans` (role `fa_app`, `enable_seqscan = off`, generic plan) finds them in the plans of `_HISTORY`, `_SAVED`, `_MESSAGES` |
| extra: question before answer at equal `created_at`; page walk loses and repeats no row | met | I, `TC::test_message_pages` (53 rows, one `created_at`, pages 50 and 3, exact order) and `::test_list_pages` (25 rows, one `updated_at`) |
| extra: migration up and down on a database with rows | met | I, `tests/test_migrations.py::test_conversation_routes_roundtrip_with_rows`: rows kept, schema dump after downgrade equals the 0008 dump |
| extra: commit message of 03373ea says what an image rollback needs | met | `git log`: no `alembic downgrade` for 0009; old image ignores `deleted_at`; past E2-T8 needs `alembic downgrade 0007` |
| CI gates on the PR (backend, compose, kong, security) and the rollback text posted as a PR comment | after merge | only the PR can show them (D14, plan.md "PR text") |

Also checked: tree clean; HEAD matches `tests.md` and `review.md`; 3 commits ahead of origin/master, 0 behind, one 0009; diff holds only ticket and D19 files; `gitleaks` no leaks; no `.env`, TODO, FIXME, skip, xfail or Claude attribution. The only new `noqa` are F401/F811 on the imported `seed` fixture. ruff, format, mypy and `tests/ci` (72) pass. No `sde-e2-t17` containers or volumes left.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- After the PR: wait for every gate (D14) and post the rollback text with `gh pr comment`.
- Owner step: branch rules so that the gates are required.
- Not run: `backend/tests/docker/check_image.sh` (only its head pin changed; plan.md says it is red on master and in no workflow), `tests/kong/*` (no file of theirs changed).
- UNVERIFIED until E9: history and feedback on AWS (E9-T6, E9-T4); real Cognito login.
- From `review.md`: arch 17.10 against the streams' `no-cache`; `RegexRedactor` gaps (PII ticket); E3-T10 reloads page one after a turn; sage arch text for 05 5.3 and 06 6.1.
- Test note: the over-long cursor case covers only the list route.
