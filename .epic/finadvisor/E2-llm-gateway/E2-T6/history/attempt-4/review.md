verdict: PASS
sha: 621d918b2b16334653e3a2f8fba7e3e2391d879d

All five `fix` findings of the first review (8d4aadf, `history/attempt-2/review.md`) are closed. No blocker or fix stands. Only `gateway.py`, `types.py`, `test_retry.py` and `test_types.py` changed since 8d4aadf, so the first review's evidence still holds for every other file.

Paths are under `backend/`.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | src/llm_gateway/gateway.py:74-79 | a caller cancel is lost, and the call sent again, if the close then raises `httpx.RequestError` before any event went out (same at 8d4aadf) | Stub only: a content token, then a hang, `asyncio.timeout(0.1)`, `aclose` raises: 2 calls, full answer, no `TimeoutError`. Not reached with the real client: 80 real-socket cancels gave 1 call and `TimeoutError` each. Cause read in httpcore: a cancelled read closes the body itself (`_async/http11.py:336-342`, `_async/connection_pool.py:405-407`), so the later close does nothing | ai |
| note | src/llm_gateway/types.py:50 | `exc.errors()` and `exc.json()` still hold the input; so do `str(exc)` of `TypeAdapter(list[GatewayPassage])` and of an assignment to a frozen field | No code in `src/` logs or returns these for gateway types | security |

## The five earlier findings
"Test" = fails when the guard is removed. Each mutation ran alone in a copy of `backend/`; the unchanged copy was green.

| finding | state | test |
|---|---|---|
| types.py:50 validation errors quote question and passage text | closed: `hide_input_in_errors=True` | `test_types.py::test_errors_hide_input[seven_passages, question_not_a_string, extra_field]`, `::test_passage_errors_hide_input` |
| gateway.py `emitted` guard untested (now :75) | closed | `test_retry.py::test_retry_rules[close_fails_after_answer]` |
| gateway.py refusal as first token untested (now :123) | closed | `test_retry.py::test_retry_rules[drop_after_refusal]` |
| gateway.py `retry-after` limits untested (now :98) | closed | `<` for `<=`: `test_retry_rules[429_after_1.5]`; no `0 <=`: `test_retry_rules[429_negative]` |
| transport.py:35 response close untested | closed | `test_retry.py::test_response_closed_when_consumer_stops_early` |

Two earlier notes are closed too: the failing close of a non-200 (gateway.py:64, 77-79; `test_retry_rules[400_close_fails]`) and the unpinned literals in types.py (`test_field_names_frozen`). The other earlier notes are on unchanged lines and stay notes.

## Retry loop, run with stubs (role answer; also traced by the reviewer)
| case | calls | result |
|---|---|---|
| 400, close raises | 1 | `error UNAVAILABLE` |
| 429 `retry-after: 1`, close raises | 2, gap 1.003 s | answer |
| 429 `retry-after: 5`, close raises | 1 | `error UNAVAILABLE` |
| 500, close raises (once / twice) | 2, gap 0.303 s / 2 | answer / `error UNAVAILABLE` |
| transport error on the first try only | 2, gap 0.302 s | answer |
| transport error on the second try (after 500, after 429) | 2 | `error UNAVAILABLE` |
| transport error on both tries | 2 | `error UNAVAILABLE` |
| close error after a full answer | 1 | the answer once |
| close error after a refusal | 1 | the refusal once |
| aux and offline: 500, transport error | 1 | `error UNAVAILABLE` |

`reason` is reset on each pass (:64) and `delay` is always set in the same pass as `reason`, so the first try never decides the second.

## Results per review skill
| skill | verdict | report | main evidence |
|---|---|---|---|
| sde:review-code | PASS | research/review-code.md | six mutations each caught by its own test; unit 815, gateway 135, stub-Kong integration 1; ruff, format, mypy clean; 14 criteria met |
| sde:review-security | PASS | research/review-security.md | no marker in `str`, `repr`, traceback or log line in 6 error cases; key in no log, event or exception; gitleaks clean; lock files unchanged |
| sde:review-ai | PASS | research/review-ai.md | the retry runs above; parser, adapter and prompt unchanged, so the 16,166 fuzz cases still apply |

sde:handoff was used for the helper briefs; it has no review lens.

How confirmed: the reviewer read the changed code, the new tests and the cited httpcore lines. The reviewer has no shell, so runs and mutation results are the parts' own.

## Dropped findings
- None dropped. The lost cancel stays a `note`: it needs a close that raises after a cancelled read, which the pinned httpcore does not do.

## Not checked
- execution.md was in the inputs but was not read: the reviewer's rules forbid it. The parts ran their own mutations instead.
- Not run again, inputs unchanged since the first review: the full integration suite, `check_compose.sh`, `poetry check --lock`, `python -m src.model_lifecycle`, pip-audit.
- Never run in either review: `trivy fs` on the new locks, `check_image.sh`, real OpenAI, the gateway through a real Kong (stubs only; D5, E9-T1).

## Follow-ups (real, but outside this ticket)
- E2-T11: with the turn deadline, keep a cancel even when the close fails (raise `CancelledError` when `asyncio.current_task().cancelling()` is set).
- E2-T11: if a handler reports a gateway `ValidationError`, use `errors(include_input=False)`.
- The first review's follow-ups are already in `follow-ups/E2-T6-notes-for-later-tickets.md` and `follow-ups/E2-T6-kong-url-strictness.md`.
