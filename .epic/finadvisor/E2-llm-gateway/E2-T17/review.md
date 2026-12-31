verdict: PASS
sha: ec04a01b138c597d6c45a56a48b73b9213804267

The one finding of attempt 1 (`no-store-missing`) is closed. No blocker or fix stands.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| none | | | | |

## Result per lens
| lens | verdict | report |
|---|---|---|
| sde:review-code | PASS, 2 notes | research/review-code.md |
| sde:review-security | PASS, 2 notes | research/review-security.md |
| sde:review-database | PASS, 3 notes carried over | research/review-database.md |

Run by the reviewers on ec04a01: `make test-unit` 993 passed; ruff, format and mypy clean; `tests/ci` 72 OK; the 5 integration files 71 passed on a real Postgres, no skips; gitleaks no leaks.

## What changed since 03373ea
`git diff --stat 03373ea ec04a01`: `backend/src/api/edge.py` (+13), `tests/integration/test_conversations.py`, `tests/unit/test_conversation_schemas.py`, `tests/unit/test_edge.py`. Nothing else, so the evidence of attempt 1 on isolation, redaction, paging, concurrency and the migration carries over (history/attempt-2/review.md and the `## Earlier report` part of each lens report).

## Questions of the header
**Does every /v1/ answer carry no-store? Yes, except the two chat streams, which keep `no-cache`.** Each answer below had exactly one `Cache-Control: no-store`.

| status | evidence |
|---|---|
| 200 | `/v1/me`, list, one, messages: over real HTTP on a real Postgres (database report) and on a fake database (security report) |
| 204 | DELETE and feedback: the same two probes |
| 404 | hidden row on the 4 id routes, unknown path; `test_other_user_404` |
| 422 | bad cursor, bad id, empty chat body; `test_validation_and_cursor` |
| 429 | edge fuse and chat limiter; `test_request_id` for the fuse |
| 413 | edge body limit; `test_request_id` |
| 500 | only on a route added by the test or probe that raises. `ChatRoute` turns errors of the real routes into 503 |
| 307, 401, 405, 421, 503 | security probe |

`/healthz` has no such header, as before.

**Does the chat stream still stream and keep no-cache? Yes.** Raw ASGI: the 200 start came first with one `no-cache`, then 18 body parts with `more_body=True`, then the empty end. `_no_store` (edge.py:49-57) edits only the start message and passes each message on. `X-Request-Id`, `set-cookie`, `location`, `allow` and `x-accel-buffering` were neither lost nor doubled.

**Do the new asserts go red without the code? Yes.** Mutations in copies outside the worktree:

| change | result |
|---|---|
| `_no_store` removed | red: test_edge.py:213 (413, 500 and 429, each alone too), test_conversation_schemas.py:58, test_conversations.py:162 (200) and :322 (404) |
| `setdefault` made a plain set | red: test_chat_route.py:175, `'no-store' == 'no-cache'` |
| the 500 path sent without the wrapper | red: test_edge.py:213 |
| the `/v1/` test removed | red: test_edge.py:206, and :214 when :206 is taken out |
| an admin read policy added on `conversations` | red only for the new admin caller of `test_other_user_404` (200 instead of 404) |
| cursor `max_length` removed on the list route | red: test_conversation_schemas.py:57 |

No committed assert covers `no-store` on a 204. The probes above show it, and one wrapper serves all statuses.

**Clean-up.** The worktree was clean before and after for each reviewer, HEAD ec04a01. The containers, network, volumes and image of this review (`e2t17-dbrev2`) are gone. The `sde-e2-t17*` images were not made by this review and were left. Docker answered and was not restarted.

## Earlier findings and notes
- `no-store-missing` (fix): fixed.
- Cursor length case that could not fail: fixed for the list route, see the first note below.
- No admin among the strangers: fixed.
- `updated_at` can move back by up to one save, and a delete between the check and the upsert leaves one hidden feedback row: unchanged, still notes.

## Notes (do not fail)
- tests/unit/test_conversation_schemas.py:41: the padded cursor goes only to the list route. With `max_length` removed from the messages route alone, the tests stay green. One more path closes it: `f"/v1/conversations/{uuid.uuid4()}/messages?cursor={too_long}"`.
- src/api/edge.py:88: with `uvicorn --root-path /api` the path test misses, so personal data was sent without the header (the older fuse and body limit use the same test). Checked: nothing in the repo sets a root path or a mount. Matters only if a prefix is ever deployed.

## Dropped findings
- Chat streams send `no-cache` where arch 17.10 says `no-store` (chat.py:61): not from this diff. Ticket E2-T11 line 28 asks for `no-cache` and a test pins it. Kept as follow-up 1.
- `ADD UNIQUE` in 0009 fails on duplicate feedback rows: no code on master writes feedback, so none exist.

## Follow-ups (real, but outside this ticket)
1. Settle arch 17.10 against E2-T11 line 28: `GET /v1/chat/{turn_id}/events` returns answer text, and `no-cache` lets a browser store it. Either `no-cache, no-store` on the streams, or an exception in 17.10. Before the SPA goes live.
2. PII ticket: `RegexRedactor` (pii/fallback.py:24-29) leaves part of a card number without spaces and of a plus-address, and matches no names.
3. E3-T10: load messages again from the first page after a turn ends; a forward walk can miss a turn that saves late.
4. Sage arch text (already in plan.md): 05 5.3 and 06 6.1 do not have the new columns, `steps`, `INVALID_REQUEST` or the status of `GUARD_ERROR`.

## Not checked
- `check_compose.sh`, `check_image.sh`, diff-cover and the PR checks were not run on ec04a01.
- Kong and the api container were not in the path of the HTTP probes. No browser or CloudFront cache was tested.
- pip-audit and trivy: not run, no lock file or Dockerfile in the diff.
