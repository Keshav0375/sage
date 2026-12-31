verdict: PASS
sha: ef723512d291f7a60e81caa75391911c730f0680

The 1 s limit is set only in tests and hides no defect in the answer cache or the resume stream. No blocker and no fix.

`git diff 88d58d9 --stat`:

```
 backend/tests/conftest.py              | 3 +++
 backend/tests/integration/conftest.py  | 7 ++++---
 backend/tests/integration/test_chat.py | 8 +++++++-
 3 files changed, 14 insertions(+), 4 deletions(-)
```

Nothing under `backend/src` changed, and no prompt, cassette or eval file changed.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/tests/unit/test_answer_cache_valkey.py:95-109 | Older than this commit: the silent-server test covers `get` only. | A later change that made `put` or the stream writer hang on a silent Valkey would not turn it red. Today they do not (measured below). | Optional: add `put` to that test. |

## A slow or silent Valkey is a miss at the 50 ms default

- `tests/unit/test_answer_cache_valkey.py::test_silent_server_is_a_miss` (default client, `get` returns None): PASSED. Its own bound is 1 s, so the 50 ms value is pinned by `::test_build_valkey_options` (`socket_connect_timeout` and `socket_timeout` == 0.05): PASSED. `::test_down_is_a_miss`: PASSED. With `tests/test_lifespan.py`: 5 passed, on a `git archive` copy.
- Probe at the defaults against a silent local server: `get` None in 52 ms, `put` None in 52 ms, `write_stream` with 2 events returned in 104 ms; each logged `valkey_error` / `TimeoutError`, none raised.
- The turn waits for the stream writer at most `WRITER_DRAIN_S`, then cancels it (pipeline.py:377-381, by reading; unchanged).
- The test patches are `monkeypatch` (function scope), so the 0.05 assertions are not affected. `functools.partial` gives the default only: main.py:92 still passes 15 s for XREAD.

## Did an integration test rely on 50 ms?

No, by reading (not run).

- `test_chat.py::test_valkey_stopped`: uses a closed port. The connection is refused, so no limit is reached.
- `test_chat.py::test_shutdown_waits_for_turns` and the two `TURN_DEADLINE_S=1` tests (`< 6` s): run on a healthy Valkey, where a longer limit adds no time. `test_db_down` closes the database port, not Valkey's.
- `test_chat.py::test_failure_replay_resume`, `::test_no_cache_write`, `::test_cache_key_and_sources`, `::test_cache_hit_replay`, `::test_foreign_resume_404`: need Valkey to answer. `cache_names(...) == set()` or unchanged could pass for the wrong reason if a `put` timed out; 1 s makes that less likely.
- `test_answer_cache.py` (all users of the `valkey` fixture, incl. `test_cross_tenant_miss`): socket limit was already 1 s; only the connect limit grew. A `get` that timed out would have looked like the expected miss, so the longer limit is stricter here.
- A grep of `tests/integration` for `valkey`, `pause`, `silent`, `closed_port` found no test with a slow or silent Valkey.

## Checked and fine

- HEAD ef72351, `git status --short` empty. No container started, no paid or live call.
- The 88d58d9 results for this lens carry over: the source is byte-for-byte the same.

## Not checked

- `tests/integration`: needs compose. That 1 s is enough on a busy CI runner is UNVERIFIED.

## Carried over from 88d58d9

verdict: PASS
sha: 88d58d92d558c905397ebb3e2a2932748510e5d9

Second AI review. Paths are under `backend/`. No blocker and no fix in `1622d86..HEAD`.

`git diff --stat 1622d86..HEAD` (commits 2e63e7f, 88d58d9):

```
 backend/src/chat_pipeline/pipeline.py           |  92 ++++++++--------
 backend/src/chat_pipeline/store.py              | 113 ++++++++++++-------
 backend/src/main.py                             |   4 +-
 backend/tests/chat_pipeline/support.py          |  21 +++-
 backend/tests/chat_pipeline/test_cache_rules.py |  29 +++++
 backend/tests/chat_pipeline/test_turn_limits.py | 139 +++++++++++++++++++++++-
 backend/tests/integration/test_chat.py          |  18 +++
 backend/tests/unit/test_chat_route.py           |  66 ++++++++++-
 8 files changed, 390 insertions(+), 92 deletions(-)
```

Nothing outside the fix changed. `llm_gateway`, `retrieval`, `cache`, `config.py`, prompts, cassettes, `sse*.py` and `turn_stream.py` have no diff. The source diff is: stages in their own task, the `emit` guard, `_bounded` moved to `store.bounded`, a limit on `open_turn`/`seq0_status`/`replay`, and 4+9 s shutdown constants. The first report's results for this lens carry over.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | src/chat_pipeline/pipeline.py:384-402 | A stage that swallows the cancel and returns within `STAGE_CANCEL_S` runs on as normal: `emit` blocks only after `done`/`error`. Only a stub does this. | Measured (turn deadline and shutdown cancel): a stub swallow at reserve, then embed, rerank and answer are all POSTed after expiry; the turn ends `done`, saved `complete`, cache written, then `settle`. Events, status and cache agree, and each sentence was verified. The log still says `turn_failed UPSTREAM_INTERRUPTED` for that turn. | Optional: in `_Turn.start`, raise if `asyncio.current_task().cancelling()`. |
| note | src/chat_pipeline/pipeline.py:240, src/llm_gateway/gateway.py:99-111 | After a swallowed cancel the task is never cancelled again, and `emit` is the only stop. It does not cover the gateway retry, or a call already open. Only a stub does this. | Measured: (a) `top_up` stub returns after the turn ended: `save, settle, ENDED, top_up, POST:answer`, one paid call after settle. (b) reserve swallow returns in the 1 s, then the answer hangs: `error` and `settle` run, the answer call stays open (1 task left, no ledger row yet). `AlwaysAllowBudget.top_up` has no await, so no cancel can land there today. | E2-T13 follow-up 2 below. |

### Money paths after the deadline or a shutdown cancel

Real `LLMGateway`, `KongTransport`, `EmbedClient`, `LunaRerankClient`, `Ledger` stand-in, over `MockTransport`; the stub swallows the cancel. Both ends (deadline, shutdown cancel) gave the same result. All measured.

| stub stuck at | returns within 1 s | returns after the turn ended | can the real code swallow there? |
|---|---|---|---|
| reserve | embed, aux, answer; `done`, cached; then settle | no call | No: `AlwaysAllowBudget.reserve` has no await. E2-T13: unknown (by reading). |
| embeddings | aux, answer; `done`, cached | no call | No: 0 swallowed, real httpx on a local socket (below). |
| aux (rerank) | answer; `done`, cached | no call | No: same run. |
| answer (before headers) | the same call finishes; `done`, cached | no event, no new call, row written | No: same run. |
| gateway retry (`top_up`) | second answer POST; turn ends `error`, message `interrupted`, no cache (the 0.3 s backoff ran into the end of the 1 s) | second answer POST after settle | No today: `top_up` has no await; `gateway.py:100` turns a close error that replaced the cancel back into `CancelledError`; `_top_up` turns any exception into "no retry". |

Real-httpx run: `task.cancel()` at random offsets against a local server (silent, 500, reset, 200) for embed, rerank and answer: about 3,900 cancels, 0 swallowed.

DB awaits before rerank and answer (by reading): a swallow needs the session cleanup to raise in place of the `CancelledError`. `_lookup` (`except Exception` = miss, pipeline.py:552) would then continue. A frozen connection that unwinds after the 1 s hits the `emit` guard at `turn.end`/`turn.start` before rerank or answer (that guard is measured; the DB behaviour is not).

### Ledger rows and bound context

Measured with a real (not swallowed) cut by the deadline. The context inside each POST held `turn_id=3020a1c5-...`, `tenant_id=cccccccc-...`, `budget_month=2026-03-01` for embeddings, aux and answer.

| cut at | ledger rows (model, turn_id, tenant_id, month, estimated) |
|---|---|
| answer mid-body | embed (yes, yes, 2026-03-01, false); rerank `gpt-6-luna` (same, false); answer `gpt-6.1-terra` (yes, yes, 2026-03-01, true) |
| answer before headers | embed and rerank rows; no answer row |
| rerank | embed row; no rerank row |
| embed | no row |

A call cancelled before its response headers has no row (`transport.py` `post_json`/`stream` record only after `_send`). That code is unchanged and it is the same gap as the first review's follow-up 2 (E2-T13); the deadline is one more way into it. A row that exists carries all three ids, also when written after the turn ended.

### Follow-ups (outside this ticket)

1. E2-T13, late reserve: measured order `save, settle, ENDED, reserve returns`. No paid call follows, but with a real budget the hold (0.014725 USD) would be made after its only `settle` and stay until the older-than-5-min sweep. `settle` should mark the `turn_id` closed so a later `reserve`/`top_up` is refused.
2. E2-T13, late top_up: after a real `top_up` with a database or Valkey call, check `asyncio.current_task().cancelling()` before the retry (gateway.py:108), or refuse `top_up` on a settled turn (follow-up 1 covers it).

### Checked and fine

- No paid call without a reservation: the order `_reserve` -> `_searching` -> rerank -> answer is unchanged; `_NoEmbed` and `reserved=False` paths unchanged. Every run above shows `reserve` first and one `settle`.
- Turn ended by deadline or cancel, stage returns late: no cache entry, saved `failed`, no event after `error` (measured, all five stub points). An abandoned task cannot set `status`: it is set only after `emit("done")`, which raises.
- Unverified release: the only model-text `delta` is still in `_release`, after `await turn.verify`; a late `emit` raises (by reading, plus the measured guard).
- A stage that ends `done` in the 1 s: `done` event, message `complete`, one cache entry, agreement (measured, 8 runs: four stub points x deadline and cancel).
- `budget_month` bound inside the stages task reaches embed (child task), rerank, answer and their rows; `_run` itself does not need it (`settle` takes tenant and turn only).
- No added line in the source diff with a provider URL, key name or model id.
- `tests/llm_gateway`, `tests/chat_pipeline`, `tests/unit/test_chat_route.py`, `tests/test_lifespan.py` at HEAD: 263 passed (on a `git archive` copy).
- Worktree `git status --short` empty, HEAD 88d58d9 at the end. No compose project started.

### Not checked

- `tests/integration` (including the changed `test_chat.py`): needs compose; not this lens's done-when.
- Cancel behaviour of real SQLAlchemy/asyncpg and valkey-py (by reading only).
- Live OpenAI or Kong, model quality: no paid or live call. UNVERIFIED.
