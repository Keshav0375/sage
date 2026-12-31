verdict: FAIL body-read-bound-untested
sha: 1e6ce2c (1e6ce2ca0e9bde40ebec6d722c431f68bef2ae44; base dff6d7f)

The code is correct in every run. One test is missing, for the stop that bounds the body read before the token check. No source edit is needed.

| lens | result | report |
|---|---|---|
| review-code | FAIL body-read-bound-untested (1 fix, 8 notes) | research/review-code.md |
| review-security | PASS (5 notes) | research/review-security.md |

I read edge.py, main.py, logging.py, entrypoint.py, sse.py, the turn start in pipeline.py and test_edge.py. I ran nothing: "run" below means a part ran it.

## Standing findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | backend/src/api/edge.py:123, :129; the gap is in backend/tests/unit/test_edge.py:83-106 | No test holds the two stops of the body read | Run: with `and len(body) <= limit` removed at :129, test_body_limit stays green; with `more = True` at :123 it also stays green. Confirmed by reading: the test bodies are finite, so the check at :130 still gives 413 after the whole body is read. With the first mutation, an endless chunked body to any `/v1/` path is buffered with no bound, before the token check. This stop is the arch 08 8.3 row 4 control | code |
| note | edge.py:58, :60 | The method half of the fuse groups has no test | Run: dropping `method == "POST"` or `method == "GET"` leaves test_fuse green | code |
| note | edge.py:102 | The `/v1/` test reads `scope["path"]`, the router removes `root_path` first | Run with uvicorn `root_path=/api`: `POST /v1/chat` is served with no fuse and no byte limit. Nothing in the repo sets a root_path (grep) | security |
| note | edge.py:122-129 | The body is read before auth with no time limit | Run: a GET on the events route with `Content-Length: 100` and no body gets no reply while the client waits; dff6d7f answered at once. POST was already held on dff6d7f. Memory per request is about the limit plus one receive chunk | security |
| note | edge.py:94-99 | `started` is set before the log line and before `send` | Fault injection only: if the logger raises, the reply is the fixed 500 of Starlette's outer handler without `X-Request-Id`; if `send` raises on the start, uvicorn answers its plain 500. No exception text in either reply | security |
| note | edge.py:148-150 | A mid-body error in a response with a declared Content-Length logs `unhandled_error` twice | Run on a socket; no route in `src` does this | code |
| note | edge.py:86 | The log `path` is client text, decoded | Run: CR, LF, ESC and NUL are JSON-escaped, one line each, so no line injection. The field whitelist is E7-T18 | security |
| note | edge.py:140 | `unhandled_error` keeps exception text | Same as dff6d7f, and the ticket keeps that line | security |
| note | backend/src/observability/logging.py:27 | No test holds WriteLoggerFactory | Run: with PrintLoggerFactory the unit suite is green; broken lines need two processes under load | code |
| note | docker-compose.override.yml:11, backend/Dockerfile:57 | These start one uvicorn process and ignore API_WORKERS, but the fuse divides by it | Only with API_WORKERS > 1 in dev: the fuse is stricter than set | code |

### Smallest fix
One bare-middleware test in test_edge.py, built like `test_disconnect_while_body_is_read`: `receive` counts its calls and always returns 4,096 bytes with `more_body=True`, and raises after about 6 calls so that a broken stop fails and does not hang.
- No headers: 5 reads, then 413.
- `content-length: 16385`: 0 reads, 413.

The code part ran such a test in its copy: green at 1e6ce2c, red on both mutations. Two asserts for the method half of the fuse groups can go in the same commit (optional).

## Answers to done-when

1. **Bypass by path form: none found.** Run on a real uvicorn socket with the real `create_app()`:
   - `/%761/chat`, `/v1/%63hat`, `/v1%2Fchat`, absolute-form target: served by chat, counted as chat, 413 over the limit.
   - `//v1/chat`, `/V1/chat`, `/x/../v1/chat`: 404, no route. `/v1//chat`, `/v1/CHAT`, `/v1/chat%0A`: 404, counted as other, limited.
   - `/v1/chat/`: 307, counted as other, limited. HEAD, OPTIONS and GET on `/v1/chat`: 405, counted as other, limited.
   - `root_path` is the one gap (note above); nothing sets it.
   - Forged headers (case, underscore, repeats, padding): the route saw none of the names in the ticket.
2. **Client value as request id: only a canonical UUID.** It is returned as sent and goes to the logs, the ledger and `x-fa-request-id`, as job 5 asks. Every other form tried was replaced. dff6d7f let any string through. The path still reaches the log (note above); the security part found no path or method in the ledger or in `/llm` headers.
3. **Request ids do not mix.** Run: overlapping requests, two pipelined requests on one connection, and an SSE turn whose client left while another request ran. Not observed: a log line that a detached turn writes after the other request. By reading it is safe: `create_task` (pipeline.py:314) copies the context, and `bind_request_context` clears only its own task's context.
4. **Error inside the middleware.** Settings missing or `receive` raising: our 500 with `X-Request-Id` (run). Not our 500: `send` or the logger failing at the response start (note above), and scopes that uvicorn cannot make. No exception text reached a client.
5. **Cut stream.** Yes, at HTTP level a client can take a cut chunked stream for a complete one: the last bytes are `0\r\n\r\n` and httpx reports a complete 200. The response bytes on dff6d7f are the same (run on both), so this is no regression. The difference is that the connection now stays open. The only stream is chat SSE: its end mark is the `done` event (arch 06 6.2, `error` also ends it), and `sse_frames` (sse.py:50) catches its own errors, so a cut chat stream ends without `done`. Accepted.
6. **Logging change.** Run with stdout as a pipe: `jobs migrate` (unreachable DB) and a bad config exit 1 and their JSON line arrives; api with 1 and with 2 workers gives whole lines. entrypoint.py has only `api` and `jobs migrate`; there is no ingest job yet. Code that never calls `configure_logging` keeps the structlog defaults.
7. **New tests, by mutation in a scratch copy** (full table in research/review-code.md):

| test | red when its behaviour is broken? |
|---|---|
| test_forged_headers | yes; only "no lower()" is green, and ASGI names are lower case already |
| test_body_limit | yes for the count, the declared refusal, the boundary and the error shape; **no for the two read stops** (the fix) |
| test_fuse | yes for groups, worker division, floor of 1, window, Retry-After, order before the token; no for the method half (note) |
| test_request_id | yes for each accepted bad form, the header on 500 and the case-sensitive compare; "accept a trailing \x01" is green because `uuid.UUID` already refuses it |
| test_ping_arrives | yes, with a buffering send and with an early disconnect |
| test_disconnect_while_body_is_read | yes |
| test_failure_after_response_start | yes |
| test_api_keep_alive_and_workers | yes for the workers; the keep-alive mutations were run on the whole file and were red |
| test_edge_settings | yes, 11 of 11 |

## Criteria
All nine are met in the code. For criterion 7 the grep is empty, but `backend-gate` was not seen: it runs on the PR.

## Dropped findings
- edge.py:120-121 not covered (non-numeric Content-Length): uvicorn refuses it with 400 first, and the count decides anyway.
- edge.py:88 `log_ids` is redundant: harmless, a matter of taste.
- edge.py:126-127, no `http_request` line when the client leaves during the body: there is no response to log.
- Cut stream looks complete (note of the code part): answered in 5, same bytes as dff6d7f.
- `/v1/chat%0A` as a bypass (my own question to the security part): disproved, it gets 404.

## Follow-ups (real, but outside this ticket)
- E7-T18: log the route template in place of the raw path, and drop exception text from `unhandled_error` (arch 08 8.5).
- Any ticket that sets a `root_path`: the edge must then test the path that the router matches.
- arch 08 8.3 row 4 still names Starlette `max_body_size`; the measured result is our own count (decision.md, E2-T16 research).

## Not checked
Integration tests, compose, Docker, Linux, `backend-gate`, diff-cover, heavy load with 2 workers, shutdown with open streams.
