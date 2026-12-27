# Ticket fixes, attempt 2 (planner scope, 2026-12-27)
> Ticket keys in this file are the old numbers (before 2026-12-27). Old to new: `context/finadvisor/epic/ticket-renumber.md`.
Binding for the two writers and the checker, with ticket-rules.md and decision-v3.2.md. W = memory/workflows/wf-20261225-2343-175b,
EPIC = context/finadvisor/epic. Line numbers are approximate. Do not touch: E2-T9, any `issue:` or `status:` field, GitHub, the
FinAdvisor repo, arch files. Wrong arch: report it, do not edit it. Replace old text; never leave the old rule beside the new one.

## Writer A: E4, E5, E6, and the decision file
- **B1 E4-T11.** The seed sets `tenants.monthly_budget_usd`: 4 for each of 3 firms, 5 `public`, 8 `eval`. The constant
  `EVAL_TENANT_ID` exists in `backend/src/db/rls.py`, but only a test helper inserts the row, so the seed also creates the `eval`
  tenant row; check the migrations for `public` and create it too if none does. Upsert, so a second seed changes nothing. New test
  `test_synthetic_firms.py::test_seed_budgets` (5 values, sum 25). `depends_on` adds E2-T6. Fix the sentence that says the eval
  tenant is not seeded here. E5-T11 logs in as a user of the `eval` tenant: check which ticket creates that user; report if none.
- **B2 E5-T3:27, E5-T10:26.** `BudgetGuard` does not exist. E5-T3 defines its own small per-run cap (limit, spend so far, abort)
  with one test; E5-T10 reuses it. No `BudgetGuard` may remain in EPIC outside `_v2`.
- **B3 E5-T12:22.** The online judge reserves on the tenant of the turn with a new uuid as `turn_id`, settles after (also on an
  error), and skips the judge call if refused (ruling 17). One criterion with a test. `depends_on` adds E2-T6, `updated`.
  Check line 22: the `llm_ledger` grant for `fa_worker` now comes from E2-T6.
- **B3 count.** 36 existing tickets change. Correct every place that states the count as current in W/decision-v3.2.md, add E5-T12
  to section 6, and make context/finadvisor/library/research/r5/decision-v3.2.md identical. Change nothing else in that file.
- **M1 E4-T2:24** broken sentence ("...`failed`." then "Then: bronze write by sha256 ..."). **M2 E4-T2:28** name
  `backend/src/llm_gateway/budget.py` and its protocol (`reserve`, `settle`).
- **M3 E6-T1:42** the test lands with whichever of E6-T1 and E2-T13 merges second.
- **N1 E5-T11:34.** The runner sees only `degraded retrieval_only`, which also means no rerank score, shed or breaker. Do not add an
  SSE reason. `fa_eval` can already read `tenant_budget` and `tenants.monthly_budget_usd`. So: on a `retrieval_only` answer the
  run reads the `eval` tenant budget once through the `eval-probe` run-task. If `monthly_budget_usd - used_usd` is less than
  (parallel questions + 1) x 0.015 USD, abort with `aborted: budget`. Else it is another cause: count the answer as degraded in the
  report and go on. The abort errs on the safe side. The criterion tests both branches. If the `eval-probe` task cannot do
  this as written in E7 and E5, say what is missing.
- **R2 E5-T11.** The environment under test sets a higher `RATE_LIMIT_USER_PER_MIN` for the e2e quality run (6 a minute stops it).
  Say where it is set, give a value (ASSUMPTION), and test that the default stays 6.

## Writer B: E7, E8, E2, and the plan files
- **B4 E7-T21:24.** Start a one-off worker against the drill instance (with `VALKEY_URL`) before the erasure replay, stop it after;
  put both steps in the order test.
- **B5 E7-T17:33.** Task definitions for the erase and the replay run-task, and a task role that covers `erasure/tombstones/` and
  `erasure/replay-done/`. **E7-T18:** the api role can read `erasure/replay-done/`; the persist bucket setting; `ERASURE_REPLAY_SINCE`
  (default empty). One plan test in each ticket. Use the names of E4-T10, E4-T12 and E8-T7.
- **M4 E7-T22:28** also record budget-row lock time, memory with 2 Presidio processes, and search time.
- **M5 alarms.** `alarms.tf` (E8-T4) exists only with `profile = demo`, all 4 alarms. `alarms_prod.tf` (E8-T9) creates all 12 in prod,
  `fa-api-5xx` and `fa-ttft-p95` included. So the default of `rollback_alarm_names` in E7-T20 names alarms of E8-T9:
  E7-T20 `depends_on` adds E8-T9 and its text names that file. State it in all three tickets; E8-T4 gets a criterion that the
  prod plan has none of its alarm resources. Check that E8-T9 does not depend on E7-T20 or E7-T22.
- **M6 E8-T9:30.** "1% of calls" = `100 * SUM(openai_429_total) / (3 * SAMPLE_COUNT(chat_total_ms))` > 1 for 15 min. 3 = embed, rerank
  and answer for each turn (ASSUMPTION; cache hits make the true number of calls lower). No turns = no alarm. Test the expression.
- **M7 E8-T9:31,54.** No log metric filter: it would be a 15th metric. Use `openai_shed_level`. E8-T3 defines its values (ASSUMPTION; the
  arch names no numbers): 0 normal, 1 luna low, 2 terra short, 3 luna refused, 4 a breaker is open; the highest that applies,
  emitted at each change. `fa-breaker-open` = maximum >= 4 in 5 min. Update the criteria of E8-T9 (names = exactly the 14 of
  E8-T3, no metric filter) and one criterion of E8-T3 (a breaker that opens emits 4).
- **M8 E7-T15:44** add "and no per-user limit".
- **E2 rulings.** R1: the replay format in E2-T4 is accepted; keep it. R3: E2-T4 keeps its 21 criteria. R4: these assumptions in
  E2-T4, E2-T13, E2-T14 are accepted, no change unless the text contradicts them: the 60 s deadline sends `UPSTREAM_INTERRUPTED`;
  only `POST /v1/chat` is limited and repeats count; an over-limit user does not raise the tenant counter; valkey-py; `VALKEY_URL`
  default `redis://valkey:6379/0`. E2-T5:31 has a stray ",,": fix it.
- **Plan files, last, after writer A has finished:** epic.md, EPIC/README.md and plan.md where a dependency, count or list changed;
  then `python3 W/check_plan.py --write`, `python3 W/check_plan.py` and `python3 W/links.py`, all clean.

## Checker (one Plan agent, after both writers)
Reads the files, not the writers' reports. Look first at R1: walk every client reconnect case in the arch (06 6.2, 12 12.8, 04 4.13):
turn still running, turn done and stream live, stream expired after 10 min, seq gap, producer dead, Valkey down while running and
after the end, refused, passages only, cache hit, failed turn, repeated `Idempotency-Key`, `turn_events` row expired. For each: what
the client gets, and whether that is what the arch says.
Then:
1. Each item above (B1-B5, M1-M8, N1, R1-R4), quoted from the ticket file with its line.
2. E2-T1 to T6 and T8 to T14 agree with each other, with decision sections 6 and 9, and with the arch. T4, T13 and T14 were never checked.
3. No cycle in `depends_on`; the E2 order of ticket-rules.md rule 6 still holds; each criterion can fail.
4. `links.py` and `check_plan.py` (no --write) are clean; the two decision files are identical.
Approved additions to the `depends_on` of section 6: E4-T11 and E5-T12 +E2-T6, E7-T20 +E8-T9.
Verdict: PASS or FAIL, with blocking and minor items apart. Blocking = a builder would build the wrong thing, or a check cannot fail.
