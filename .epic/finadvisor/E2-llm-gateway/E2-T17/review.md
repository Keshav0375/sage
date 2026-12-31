verdict: FAIL no-store-missing
sha: 03373eaa5dc77f638a5fecece755f71d7858b096

One small `fix` stands. No blocker: isolation, redaction, paging, concurrency and the migration all held on a real Postgres.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | backend/src/api/conversations.py:15 and backend/src/api/me.py:15 (one place to fix: backend/src/api/edge.py:91-96) | The 6 new routes send no `Cache-Control`. Arch 17.10 (`17-frontend.md:194`): "`/v1/*` \| `no-store` from the api; CloudFront caching off \| personal data". | `GET /v1/conversations/{id}/messages` returns questions and answers, and nothing tells the browser not to store them, so on a shared machine they can stay in its cache after logout. No live path today (no SPA, no deployment). | security |

Why it is not dropped or deferred: these are the first `/v1` routes that return saved personal data as JSON. No ticket builds the header. E7-T12:25 only takes it for granted ("the api sends `no-store`"), and no test checks it. A grep of the backend finds `Cache-Control` only on the chat stream.

Smallest fix: in `tracked`, on `http.response.start`, for paths under `/v1/`: `MutableHeaders(scope=message).setdefault("Cache-Control", "no-store")`. `setdefault` keeps the `no-cache` of the chat stream, which E2-T11 fixes and `test_chat_route.py:175` pins. Add an assert on a new route that goes red without the line.

## Result per lens
| lens | verdict | report |
|---|---|---|
| sde:review-code | PASS, 3 notes | research/review-code.md |
| sde:review-security | FAIL no-store-missing, 2 notes | research/review-security.md |
| sde:review-database | PASS, 3 notes | research/review-database.md |

Run by the reviewers: `make test-unit` 993 passed; ruff, format and mypy clean; `tests/ci` 72 OK; the 5 integration files 71 passed; gitleaks no leaks.

## Questions of the header
- **Another user's row, also for an admin caller: no.** Run as `fa_app` with role admin in the same tenant, and as a user of another tenant: the reads never return the target, `_DELETE` returns 0 rows, `_TOUCH` changes 0 rows, `_UPSERT` is refused by row-level security. Only the `users` policy has an admin branch, and `_DISPLAY_NAME` also tests the caller's id (principal.py:40). The admin case is proved in SQL, not by an HTTP test.
- **Unredacted comment stored or logged: not as received.** Redaction runs before the first query and an error stores nothing (conversations.py:217-222). A 422, a database error and a redactor error log no text. Limit: the shared regex redactor, not in this diff, misses some patterns (follow-up 1).
- **Order and page walk: correct.** Messages sort by the unique `id`, and the question's id is made first. The list sorts by `(updated_at, id)`. With equal times, 53 messages (50 + 3) and 25 conversations (20 + 5) each came back once.
- **Two turns saving at once: safe.** Both had inserted before either updated the conversation: one waits, then both commit, with no deadlock and 4 messages. 30 saves at once: 0 failures, slowest 0.278 s against the 2 s limit.
- **A delete that meets a save: stays deleted.** Before, during and after the save, `deleted_at` is kept and the owner gets 404. The rows are written and stay hidden, as plan.md decides. With a delete held open for 2.6 s (artificial) the save timed out at 2.0 s and wrote nothing.
- **Vacuity.** All 8 tests of `test_conversations.py`, `test_delete_during_turn`, the 0009 roundtrip, `test_packed_steps` and `test_validation_and_cursor` went red when their code was broken in a copy. One case inside the last one cannot fail (first note below). Read only, not mutated: the changed asserts in `check_saved`, `test_foreign_conversation_404` and `test_meta_conversation_id`.
- **Clean-up.** The worktree is unchanged; no container, network or volume of this review is left. Docker answered and was not restarted.

## Notes (do not fail)
- tests/unit/test_conversation_schemas.py:37: the 201-character cursor is also refused by the decoder, so the case stays green without `max_length`. Cheap to close in the same round: send a decodable cursor padded past 200 characters.
- src/chat_pipeline/store.py:91: `now()` is the start of the transaction, so of two overlapping saves the one that commits last can move `updated_at` back by up to the 2 s save limit. The ticket asks for `now()`. Optional: `GREATEST(updated_at, now())`.
- tests/integration/test_conversations.py:306: no admin among the strangers. Optional: add one to the loop.
- src/conversations.py:224-227: a delete between the check and the upsert leaves one hidden feedback row of the caller.

## Dropped findings
- `value.encode()` (conversations.py:124) can be removed with the test still green: the surrogate is still refused with 422, so nothing fails.
- 0009:29 fails on duplicate feedback rows: no code on master writes feedback, so no such rows exist.
- No HTTP test for a missing token or a wrong cell on each route: all 6 use the same `get_principal`, and a probe got 401 and 421 on all 6 with no database session opened.

## Follow-ups (real, but outside this ticket)
1. PII ticket: `RegexRedactor` (pii/fallback.py:24-29) stores `4111111111111111 john+tag@x.com` as `411111[PHONE_REDACTED] john+[EMAIL_REDACTED]`, and matches no names. Chat questions use it too.
2. E3-T10: a forward walk does not show a concurrent turn that saves late with smaller ids. Load again from the first page after a turn ends.
3. Sage arch text (already in plan.md): 05 5.3 and 06 6.1 do not have the new columns, `steps`, `INVALID_REQUEST` or the status of `GUARD_ERROR`.

## Not checked
- `tests/compose/check_compose.sh` was read, not run: all ports are under 32768 and the head pin is 0009. `check_image.sh` was not run.
- diff-cover, PR checks, the migration under live traffic, and a resume stream already open when the delete commits (read only: just a request authorised before the delete gets there).
- execution.md was not read, although the header lists it: the reviewer role judges the code only.
