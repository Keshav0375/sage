verdict: PASS

Plan check attempt 2, `E2-T16/plan.md`. Worktree `context/.runtime/sde/worktrees/E2-T16` at `dff6d7f`, unchanged and clean. No container used. Run = `scratchpad/t16/run.py` (FinAdvisor `backend/.venv`) against `research/probe/whole_edge.py.txt` and two mutations of it.

| check | result | evidence (file:line or command) |
|---|---|---|
| diff of the two plans | ok | `diff history/attempt-1/plan.md plan.md`: line 23 (`test_forged_headers`), line 24 (`test_body_limit`), new line 81 (decision note). Nothing else |
| change outside the gaps (line 81) | ok, harmless | a note only, no edit or test changes; its claim holds: `backend/src/llm_gateway/transport.py:62-63` builds the headers from ids |
| chunk sizes add up, parts under the limit | ok | run: 16385 = 5 parts, 16384 = 4 parts, each <= 4096, sent with no `content-length`; probe gives 413 and 200, the 200 echoes 16384 bytes |
| per-chunk limit makes the test red | ok | run, `per_chunk` mutation: chunked 16385 returns 200 (the plan expects 413) |
| exact-name strip of `X-FA-Tenant-Hash` alone makes `test_forged_headers` red | ok | run, `exact_fa` mutation: `x-fa-not-listed` arrives; `git grep -i x-fa-not-listed` in the worktree finds nothing |
| count "none of the seven" | ok | plan.md:23 lists seven names |
| all 9 criteria have a test or a holding reason | ok | plan.md "Criteria" 1-9 against the ticket's 9 boxes; only `backend-gate` in 7 is left to the PR checks |
| inputs unchanged since attempt 1 | ok | mtimes: ticket, arch 08 and `research.md` (10:52) are all older than the attempt-1 check (10:58) |
| callers and paths | ok | `git grep` for the old middleware names, "one uvicorn" and `MAX_MESSAGE_BYTES`: `README.md:142`, `entrypoint.py:35`, `main.py:35,161-162,217`, `logging.py:40`, `pipeline.py:75,291`, all planned |
| stale providers | ok | `grep -niE "anthropic|voyage|ollama" plan.md` finds nothing |
| execution.md order | ok | `execution.md:160`: after T11 and T14, not with T12 or T13 |
| files table, red tests, arch match, change-together table, scope, commands exist | ok, carried over | attempt-1 rows in `history/attempt-1/plan-check.md`; not re-run, since those plan lines and inputs did not change |
| prove-it commands run | not checked | no code to prove yet |

## Fix
None.
