verdict: FAIL deadline-not-held-on-hung-db
sha: 1622d86b08928ace29048b39b1056befc4c14bb1

Base: origin/master c6484e5. Paths are under `backend/`. Attempt 1.

| Lens | Part said | After confirmation | Report |
|---|---|---|---|
| code | FAIL (1 blocker, 4 fix) | FAIL: 4 fix stand, 1 lowered to a note | `research/review-code.md` |
| security | PASS, 3 notes | PASS | `research/review-security.md` |
| ai | FAIL (1 fix) | PASS: the fix is lowered to a note with a follow-up that must be filed | `research/review-ai.md` |
| database | PASS, 3 notes | PASS | `research/review-database.md` |

How I confirmed: I read the code, the tests and the probe source. I have no shell, so I did not run anything again. "Measured" below means that a part ran it.

## Standing findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix (F1) | src/chat_pipeline/pipeline.py:353-354, 466-469 | The 60 s turn deadline is only a cancel, and `asyncio.timeout` waits until the cancelled code has unwound. A database call on a frozen connection does not unwind. | Measured with the real `Retriever` and a real Postgres, paused at `reserve`, `TURN_DEADLINE_S=3`: after 25 s there was no `error` event and 0 `settle` calls; the turn task was still alive at `_searching` with `cancelling()=1`. It ended only after the unpause, about 18 minutes later. The client gets only pings, and seq 0 stays `running`. | code |
| fix (F2) | src/chat_pipeline/pipeline.py:468 | No test proves "a hit cancels the retrieval" (ticket stage 2). | Mutant `retrieval.cancel()` -> `pass`: all 250 unit tests in the part's run stay green. A cached answer would then wait for the whole search. The code is right today. | code |
| fix (F3) | src/chat_pipeline/store.py:61 | No test proves which turns stay out of the history. | Mutant without `status = 'complete'`: all 19 tests of `test_chat.py` stay green. `test_history_rows` (test_chat.py:985) has one clean turn only, so half an answer of a failed turn could go to the model unseen. `model IS NOT NULL` (ticket: keep passages only out of history) also has no case there. | code |
| fix (F4) | src/chat_pipeline/pipeline.py:373 | No test has a `settle` that hangs. | Mutant without `_bounded` around `settle`: 250 tests stay green. `test_hanging_save_and_put_end` (test_turn_limits.py:152) has `save` and `put` only. E2-T13 makes `settle` a database call, and a hung one would then hold the client stream open. | code |

### What to change

- **F1.** The arch calls 60 s a hard deadline (12.2), and the E2-T13 clean-up of reservations older than 5 min relies on it (09 9.5). The plan already protects save, put and settle against a frozen database (`_bounded`), but not the stages. A direction that fits the code:
  - Run `_stages` in its own task and wait for it with `asyncio.wait` and the deadline. At the deadline cancel it, wait a short fixed time for it to unwind, then go on to `fail`, save and settle whatever it does.
  - Keep the short wait. In the normal case the gateway stream must be closed before `settle` (`test_reserve_and_settle` checks that order).
  - A shutdown cancel of the turn task must take the same path.
  - An abandoned stage task must not add events after the turn has ended: `emit` has to ignore them. It needs a strong reference and its exception read, as in `_bounded`.
  - `budget_month` is bound inside the stages. Check that the ledger rows still carry it.
  - Test: a retriever that swallows the cancel and waits for ever, on the fake clock. Expect one `error UPSTREAM_INTERRUPTED`, `settle` once, the iterator ended. Do it for the deadline and for a cancel of the turn task.
- **F1, same cause, not measured.** `open_turn` (store.py:217-220) also relies on `asyncio.timeout`, and `seq0_status` and `replay` have no limit at all. By reading, a frozen database holds the POST or the resume with no 503. Check these in the same round, and fix them or record why not.
- **F2.** A cached entry plus a retriever that never returns: the turn ends and the retriever saw the cancel.
- **F3.** Add a refused, an interrupted and a passages-only turn to the conversation, then assert `GatewayRequest.messages` of the next turn.
- **F4.** Add `settle` to the parameters of `test_hanging_save_and_put_end`.

## The item from `previous`: settle skipped on a shutdown cancel

Confirmed fixed. `settle` is in a `finally` of its own (pipeline.py:368-375), so a cancel that lands in the stages, in save or in the cache put still reaches it. `test_cancel_while_save_hangs` (first, retry) and `test_cancel_during_stream` assert one `settle`, and the part's mutant without the cancel branch goes red. One narrow case is left: note N1.

## Notes (do not fail the ticket)

| # | file:line | note | lens |
|---|---|---|---|
| N1 | src/chat_pipeline/pipeline.py:809-812, src/main.py:55 | A cancel that lands inside `settle` stops that call (measured: 0 completed). It needs a shutdown, a turn at its deadline and stores that hang for more than 5 s together. | code |
| N2 | src/chat_pipeline/pipeline.py:498-523 | On a cache hit the verify hook gets the child text and the `as_of` version; live it gets the parent text and the passage's version. No effect with the hook of this ticket, which reads labels only. | ai |
| N3 | src/chat_pipeline/pipeline.py:771-778 | If a save commits but its reply is lost, the retry hits the primary key. The rows are right, but the log says `turn_save_failed` and the cache put is skipped. | database |
| N4 | src/chat_pipeline/pipeline.py:356-357, src/chat_pipeline/sse.py:53 | Two more lines that no test holds: the `cancelling()` branch and `pending.cancel()` at a disconnect. | code |
| N5 | src/chat_pipeline/pipeline.py:370, 715 | `done` goes out before the save, as the ticket orders. A next turn sent at once finds no history. | code |
| N6 | src/chat_pipeline/turn_stream.py:122-132 | A `Last-Event-ID` above the last seq gives an empty stream for a finished turn. No duplicate and no false `done`. | code |
| N7 | src/api/chat.py:63 | Broken JSON with no token gives 422, not 401. No data and no echo. | security |

## Dropped findings

| Finding | Part's severity | Now | Why |
|---|---|---|---|
| Deadline on a frozen database | blocker | fix (F1) | It is real and fails the ticket. But it needs a frozen database, no data is lost or leaked, and criteria 22 and 23 pass as written. |
| Cancel inside `settle` | fix | note N1 | `settle` is called, which is what the plan promises. No effect with `AlwaysAllowBudget`; E2-T13 settles reservations older than 5 min itself. |
| Verifier input on a cache hit | fix | note N2 | No wrong output exists today. The research gives this work to E6-T1 (research.md:321). It becomes a real defect if the follow-up is not filed. |

No finding was dropped as false.

## Follow-ups (real, but outside this ticket)

The executor files these:

1. **E6-T1 (must be filed before the merge; its ticket does not name it).** On a cache hit, re-read the parent text and keep the passage's `doc_version` in the cache entry, before a stricter hook runs. Treat a stored sentence that fails as a miss; today it gives `refusal UNVERIFIED` until the TTL ends. Kept citations must be the same objects the hook got, because pipeline.py:540 looks them up by value.
2. **E2-T13.** N1; an embed call cancelled by a cache hit leaves no ledger row (measured); the reservation assumes 6,100 input tokens, but 4 history turns of 16 KB plus a 16 KB question gave a body of about 36,000 tokens (measured).
3. **E2-T12.** Set `turn.model` on `degraded answer_model_unavailable`; else the fallback answer is saved under the name of the answer model.
4. **E2-T17.** Add indexes on `messages` for `(tenant_id, conversation_id, id)` and `(tenant_id, turn_id)`: with 500,000 messages in one tenant the history read took 484 ms and the replay 145 ms (measured).
5. **E3.** N5 and N6: send the next turn after the stream closes; treat an empty resume stream as ended.
6. **E7-T18 or E2-T16.** The access log writes the raw path, so text in place of `turn_id` is logged (src/main.py:244, unchanged code). The free-text `X-Request-Id` is already in `follow-ups/E2-T15-client-request-id.md`.
7. **No owner yet.** No `pool_pre_ping` (src/db/session.py:14): the first statement after a Postgres restart can fail.
8. **Factory.** In `worktree.py run`, exported ports win over `ENV_FILE`; a second stack needs `env POSTGRES_HOST_PORT=... make ...`.

## Checked with no finding

- Security: strangers get the same 404 for "unknown" and "not yours" on both routes, with no new row; no token gives 401. The owner check comes before each Valkey read, and each key uses the principal's tenant. No marker text in logs, error bodies, `status` facts, outbox or seq 0. gitleaks and pip-audit are clean.
- AI: no paid call before or without `reserve`; amounts recomputed (0.014725 USD per turn); each cache key field changes the key; the forbidden turns write no cache entry; NUL and lone surrogates from the model end as `MALFORMED_OUTPUT` with the message saved.
- Database: each query ran as `fa_app` for the owner, a colleague, another tenant and no tenant. 40 parallel turns held 0 connections in model waits, at most 2 per turn, with no deadlock. Races on an equal key end right.
- Code: all 29 criteria have a test. Unit 965 passed, integration 151 passed; ruff, format and mypy clean.

## Not checked

- Live OpenAI, Kong or Cognito; trivy; the built api image.
- A frozen Valkey, and a frozen database at `open_turn`, `context`, `source_meta`, resume and `dispose_engine`.
