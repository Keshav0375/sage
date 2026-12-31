verdict: PASS
sha: a18dc19 (a18dc194074ee58fa1ec8621b236003e5fd01fe9; first review 1e6ce2c, base dff6d7f)

The one fix of the first review is closed, and no source line changed since. No blocker and no fix stands.

| lens | result at a18dc19 | report |
|---|---|---|
| review-code | PASS | research/review-code.md (first report kept below the new one) |
| review-security | PASS (5 old notes open, 1 new note) | research/review-security.md (same) |

I read edge.py and test_edge.py at a18dc19 and both reports. I ran nothing: "run" below means a part ran it.

## What changed since the first review
`git diff 1e6ce2c a18dc19 --stat` (run by both parts, same output):
```
 backend/tests/unit/test_edge.py | 30 ++++++++++++++++++++++++++++++
 1 file changed, 30 insertions(+)
```
`git diff 1e6ce2c a18dc19 -- backend/src` is empty, and so is the diff of everything outside test_edge.py. The worktree is clean. So the first review's results on the source still hold: the path table, header strip, request ids, errors in the middleware, cut stream and logging (history/attempt-3/review.md).

## Earlier fix: body-read-bound-untested, closed
Run by the code part, one scratch copy per mutation. I followed each one through edge.py and the tests by reading, and the asserts agree.

| mutation of edge.py | result | failing test and assert |
|---|---|---|
| :129 without `and len(body) <= limit` | red | test_endless_body[headers0-5]: `(9, 500, []) == (5, 413, [])` |
| :123 `more = True` | red | test_endless_body[headers1-0]: `(5, 413, []) == (0, 413, [])` |
| :58 without `method == "POST" and` | red | test_fuse :151: `405 == 429` |
| :60 without `method == "GET" and` | red | test_fuse :151: `405 == 429` |
| none | green | test_edge.py: 10 passed, `src` imported from the copy (checked) |

The new tests cannot hang (`receive` raises after 8 calls), do not use the real clock for a result, and pass in reverse order. ruff check, ruff format --check (test_edge.py) and mypy src/ are clean. gitleaks on 1e6ce2c..a18dc19: no leaks.

Live run by the security part, real uvicorn, no token, endless chunked `POST /v1/chat`: 413 after 20,480 body bytes, 5 reads by the api.

## Standing findings (all notes)

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | edge.py:102 | The `/v1/` test reads `scope["path"]`, the router removes `root_path` first | Run in the first review with uvicorn `root_path=/api`: `POST /v1/chat` is served with no fuse and no byte limit. Nothing in the repo sets a root_path (grep, again at a18dc19) | security |
| note | edge.py:122-129 | The body is read before auth with no time limit | A request that declares a body and sends none is held while the client waits. The size is bounded, and that bound now has a test | security |
| note | edge.py:94-99, :141 | `started` is set before the log line and before `send` | Fault injection only: the reply is then Starlette's or uvicorn's 500, not ours. No exception text in either | security |
| note | edge.py:148-150 | A mid-body error in a response with a declared Content-Length logs `unhandled_error` twice | No route in `src` does this | code |
| note | edge.py:86 | The log `path` is client text, decoded | JSON-escaped, one line each, so no line injection. The field whitelist is E7-T18 | security |
| note | edge.py:140 | `unhandled_error` keeps exception text | Same as dff6d7f, and the ticket keeps that line | security |
| note | backend/src/observability/logging.py:27 | No test holds WriteLoggerFactory | With PrintLoggerFactory the unit suite is green; broken lines need two processes under load | code |
| note | docker-compose.override.yml:11, backend/Dockerfile:57 | These start one uvicorn process and ignore API_WORKERS, but the fuse divides by it | Only with API_WORKERS > 1 in dev: the fuse is stricter than set | code |
| note (new) | edge.py:130-135 | After a 413 a keep-alive connection stays open | Run: the socket took 2,002,944 more bytes, which uvicorn drops and does not buffer. Costs bandwidth and CPU, no memory and no paid call. Source is the same as at 1e6ce2c | security |

Closed since the first review: the fix above, and the note on the untested method half of the fuse groups.

## Criteria
All nine are met in the code, as in the first review; criteria 2 and 3 now have stronger tests. For criterion 7 the grep is empty, but `backend-gate` was not seen: it runs on the PR.

## Dropped findings
No new finding was dropped. Dropped in the first review, for the same reasons now:
- edge.py:120-121 not covered (non-numeric Content-Length): uvicorn refuses it with 400 first, and the count decides anyway.
- edge.py:88 `log_ids` is redundant: harmless, a matter of taste.
- edge.py:126-127, no `http_request` line when the client leaves during the body: there is no response to log.
- Cut stream looks complete at HTTP level: same bytes as dff6d7f, and the chat stream has its own end mark (`done`).
- `/v1/chat%0A` as a bypass: disproved, it gets 404.

## Follow-ups (real, but outside this ticket)
- E7-T18: log the route template in place of the raw path, and drop exception text from `unhandled_error` (arch 08 8.5).
- Any ticket that sets a `root_path`: the edge must then test the path that the router matches.
- arch 08 8.3 row 4 still names Starlette `max_body_size`; the measured result is our own count (decision.md, E2-T16 research).

## Not checked
The full unit suite at a18dc19 (only test_edge.py was run; 988 passed at 1e6ce2c, and one test failed only because the copy had no .git), integration tests, compose, Docker, Linux, `backend-gate`, diff-cover, heavy load with 2 workers, shutdown with open streams.
