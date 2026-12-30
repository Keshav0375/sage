verdict: PASS

Attempt 2. Paths: `plan` = E2-T11/plan.md; `ticket` = the E2-T11 ticket file; code paths are under the worktree `backend/` (base c6484e5). "Carried" = accepted in history/attempt-1/plan-check.md, and the diff shows the plan lines are unchanged.

| check | result | evidence (file:line or command) |
|---|---|---|
| only the findings' lines changed | ok | `diff history/attempt-1/plan.md plan.md`: items 28, 30, 32, 41, test_facts_hold_no_text, three new tests in slice 6, three Decisions lines; nothing else |
| finding 1: settle and end marks skipped on a shutdown cancel | answered | plan:236-263 nests try/finally; plan:269-283 limits save, put and settle; plan:338 gathers with return_exceptions=True; tests plan:314-316 |
| finding 2: no marker in the prompt | answered | plan:306 patches `pipeline.load_static_policy` (gateway.py:42) and asserts the recorded `GatewayRequest.system` |
| note 1: keyword-only `cache_key` | answered | plan:287 matches src/cache/answer_cache.py:59-72; `tier`, `jurisdictions` are on Principal (principal.py:42-48) |
| note 2: `reranked` unbound | answered | plan:290 `rerank_degraded = False`, set only when rerank ran |
| item 28 trace: cancel at stage, save, retry, put, settle, writer drain; deadline; hung save and settle without cancel | ok | ran scratchpad/t11/sim.py (asyncio copy with fakes, Python 3.14.8; project is 3.12-3.13): all 9 cases settle=1, client gets one `error` or `done` then None, writer gets None, no task left; a cancelled turn ends `cancelled=True` |
| item 41 bound against ticket:132 and 75 s | ok | turn_deadline_s + 5 + 8 = 73 s < 75 s; the outer `asyncio.wait` returns whatever the tasks do. A hung gateway is ended by the turn's own deadline, then limited cleanup; the +5 is the recorded decision (decision.md:91, research decision 6). See notes |
| 29 criteria have a named test; #10 | ok | carried; #10 now fixed (plan:306) |
| 12 carried items have a test; `after merge` unused | ok | carried |
| paths, symbols, callers, change-together, import rules | ok | carried; no new file or symbol outside pipeline.py and main.py; new tests sit in test_turn_limits.py, already in slice 6 (plan:206); integration count unchanged |
| arch match | ok | carried; 12-ai-system.md:46 turn rules (deadline, save, settle, SIGTERM) hold |
| no stale provider, no text in logs, no transaction across the stream, scope | ok | carried; new log lines carry class names only, plan:275 keeps asyncio from logging exception text |
| prove-it commands | not checked | not run; no code exists yet |
| fastapi 0.168.1 API | not checked | not installed; relied on research/probe-fastapi.md, unchanged |

## Fix
None.

## Notes (not failures)
- plan:420 counts 8 s as two saves, settle and drain; `put` can add 2 s when a first save fails and the retry succeeds. Valkey's 50 ms timeout makes this remote.
- The 73 s starts at lifespan shutdown, not at SIGTERM: uvicorn first waits for open responses (src/entrypoint.py:70 sets no graceful timeout). Only a stage that ignores its cancel (frozen database) could then pass 75 s; tracer shutdown and engine dispose share the last 2 s.
- A shutdown cancel that lands during `settle` abandons that call (plan:278-279). Harmless with AlwaysAllowBudget; E2-T13 should know it.
