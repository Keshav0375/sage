verdict: FAIL retry-guards-and-error-text
sha: 8d4aadf8c40d2a123d2a5f3cf7391b59eb8bd243

Field names, types, defaults and event order match the ticket. No text from an unreleased sentence came out, and no wrong retry was found on the ticket's cases. Five `fix` findings stand: one code line, and four guards with no test that notices their removal.

Paths are under `backend/`. "Mutation" = the code part changed a copy of `backend/` and all 126 gateway tests stayed green.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | src/llm_gateway/types.py:50 | `_Frozen` has no `hide_input_in_errors=True` (`Settings` has it, config.py:83) | A caller builds `GatewayRequest` with 7 passages, a non-str question or an extra field: the `ValidationError` text quotes question or passage text. In a route, main.py:155 (`str(exc)`), :157 and :181 (`exc_info=True`) log it. Arch 8.5 allows no prompts and no exception text in logs. No caller exists yet; E2-T11 is the first. Fix: add the flag, and assert that `str(exc)` holds no marker from the question or a passage | security |
| fix | src/llm_gateway/gateway.py:74 | the `emitted` guard has no test (mutation) | A 200 with the whole answer whose `aclose()` raises `httpx.ReadError`: without the guard the call is paid again and the answer is replayed. Fix: a retry row with a stream whose `aclose` raises, expect 1 call and the answer once | code |
| fix | src/llm_gateway/gateway.py:121 | a refusal delta counting as the first token has no test (mutation). `test_parser.py` `model_refusal` and `refusal_after_text` have no drop | `delta.refusal`, then `RemoteProtocolError`: without the line, `refusal POLICY` goes out and a second paid call streams an answer after it. Fix: that reply for `answer`, expect 1 call and `[refusal POLICY, error UPSTREAM_INTERRUPTED]` | code |
| fix | src/llm_gateway/gateway.py:96 | the `retry-after` limits have no test (mutations: `< 1.5`, and no `0 <=`). `test_retry.py` has only 1, 5, missing and "soon" | The ticket retries at 1.5; -1 must not retry. Either can flip unseen. Fix: rows for `1.5` (2 calls) and `-1` (1 call) | code |
| fix | src/llm_gateway/transport.py:35 | closing the response has no test (mutation: `aclose` replaced by `pass`) | A consumer that stops early, or each failed first attempt, would keep its pool connection. Fix: read one event, `await stream.aclose()`, assert that the response is closed | code |
| note | src/llm_gateway/gateway.py:130 | a stream with a `finish_reason` and no content is retried when it then drops | `content_filter`, then `ReadError`: 2 calls, the first one's usage is lost. The ticket's "before the first content token" allows it. One-line change if wanted: `if finish is None and not seen_token and not done: raise` | code, ai |
| note | src/llm_gateway/gateway.py:73 | an error while closing a non-200 reply replaces its "no retry" | Traced by the reviewer, not run: 400 sets `delay = None`, `aclose()` raises `ReadError`, line 77 sets 0.3 s and the 400 is sent again. Needs a close that raises; not seen with the real client | reviewer |
| note | src/llm_gateway/gateway.py:52 | `stream` is typed `AsyncIterator`, which has no `aclose` | After `break` the connection stays open until the generator is deleted; `aclose()` closes it at once. E2-T11 and E2-T12 must close it. `AsyncGenerator[GatewayEvent, None]` is still an `AsyncIterator` and would let them use `contextlib.aclosing` with types | code |
| note | src/llm_gateway/types.py:114, :137 | `answer_model_unavailable` (degraded) and `retrieval_only` (done) are pinned by no test (mutations) | The values are right today; losing one breaks E2-T12. Cheap to add to `test_field_names_frozen` | code |
| note | src/config.py:279 | the Kong URL check accepts a query, fragment, tab, newline, leading space and bad port | Operator mistake only, no host bypass: `http://kong/llm\n` or `:abc` boots, then `httpx.InvalidURL` leaves `stream` on every call; `#f` drops the role from the path | security |
| note | src/llm_gateway/gateway.py:111, transport.py:37 | no total time limit on a stream; `timeout_s` of `post_json` is per operation | Endless small events were still read at 8 s; a slow reply took 4.5 s with `timeout_s=0.7` | security |
| note | src/llm_gateway/transport.py:18 | gzip is unpacked before the 1 MiB line cap | A 200 MiB line took 575 MB of memory. The only peer is Kong | security |
| note | src/llm_gateway/types.py:67 | `repr(GatewayRequest)` holds question, history, passages and system; a lone surrogate raises `UnicodeEncodeError` whose `repr` holds the body | No production code logs a repr. So "prompt text in no repr" is not met; "in no log" is met today | security |
| note | src/llm_gateway/parser.py:185 | a sentence with broken syntax plus `finish_reason="length"` ends `done(length)` | Nothing is released; the ticket asks for `MALFORMED_OUTPUT` only with `stop` | ai |

## Results per review skill
| skill | part verdict | report | main evidence |
|---|---|---|---|
| sde:review-code | FAIL weak-retry-tests | research/review-code.md | all 14 criteria met; unit 805, integration 127, ruff, mypy, both lock checks, removal grep and `check_compose.sh` pass; own retry, early-close and cancel runs |
| sde:review-security | FAIL gateway-validation-error-text | research/review-security.md | 64 URL values, no accepted `http` value reaches a host outside the rule; the key in no log, event or repr of ours; gitleaks and pip-audit clean |
| sde:review-ai | PASS | research/review-ai.md | 16,166 fuzz cases (seed 20261230) against an independent oracle, 0 counterexamples; bodies of four roles equal the ticket |

Tests that do fail when the behaviour is removed: `test_model_matches_route` (all 4 roles) without the model check; `test_split_chunks` with the SSE tail dropped or with incomplete JSON treated as broken.

How findings were confirmed: the reviewer read each cited line and the gateway tests. The reviewer has no shell, so runs and mutation results are the parts' own.

## Dropped findings
- None dropped. Lowered from `fix` to `note`: the literal values in types.py:114 and :137. The code is right, `retrieval_only` of `degraded` is already used in `test_types.py:67`, and E2-T12's own tests would show a loss at once.
- Not raised again, settled in plan.md: the 5 s default read timeout can resend a call that may be paid (decision 3); broken data before the first token is not retried (decision 8).

## Not checked
- Real OpenAI, and the gateway through a real Kong: stubs only (D5, E9-T1).
- `trivy fs` on the new locks and `check_image.sh`: not run by any part.

## Follow-ups (real, but outside this ticket)
- E2-T11: put `TURN_DEADLINE_S` around the stream, close the generator when it stops early, never log `repr` of an exception or a request.
- E2-T8: wrap `post_json` in `asyncio.timeout`, because `timeout_s` is not a total.
- Config: refuse query, fragment, whitespace and a bad port in `KONG_LLM_BASE_URL`.
