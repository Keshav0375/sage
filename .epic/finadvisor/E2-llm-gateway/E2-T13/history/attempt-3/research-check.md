# E2-T13 research check, attempt 1

```
verdict: PASS
```

No money path was found that loses spend or passes the limit beyond what research.md or its parts name.
The notes N1-N7 are for the plan; none needs a research re-run.

Paths: `B` = `context/.runtime/sde/worktrees/E2-T13/backend` (HEAD e477289 = origin/master).

## Checks

| claim or check | result | evidence |
|---|---|---|
| 12 criteria have facts, files, test | ok | research.md "Criteria" 1-12 match the ticket's 12 boxes; files in "Files to change"; tests in B/E and the table |
| file:line claims (over 25 opened) | ok | budget.py:15-59; transport.py:142,167-201,232-271; gateway.py:102-117; meter.py:17-23,86-87; pipeline.py:76,366-401,450-495,572-583,652-693; store.py:200-217; main.py:30,54-55,95-131; embeddings.py:126-190; rerank.py:114-140; session.py:19-20; 0002 llm_ledger, 0007, 0003:164-170,239-240 |
| every path in "Files to change" and "Tests" | ok | rls.py:49; test_migrations.py:36; check_compose.sh:152,155; check_image.sh:139-140; test_rls_roles.py:61-91; test_v3_schema.py:33,248,332,557; rls_support.py:94-161; test_leak_matrix.py:208-212; test_chat.py:199-200; test_retry_top_up.py:59; test_transport_ledger.py:109-111; chat_pipeline/support.py:375-393; test_turn_limits.py:196-201; test_service_gate.py:39-65; docs/repo-layout.md:21; docs/testing.md:63. 0010, ledger_export.py, test_budget.py, test_ledger_export.py do not exist yet |
| head pins (own grep `-w 0009`) | ok | only the listed pins. test_entrypoint.py:190 is an in-memory fake; test_migrations.py:339 uses explicit 0008 and head |
| RLS and table lists | ok | greps of pg_tables, pg_policies, information_schema add nothing: test_migrations.py:247,291 and test_wrong_cell.py:22 read the list, pin none |
| AlwaysAllowBudget | ok | 10 test files plus budget.py, main.py; equals the list |
| /v1/chat posts | ok | integration posts are in test_chat.py (229, 874, 1116), all via `seed`; unit ones use fakes; no script, compose or workflow |
| bytes / 3 | ok | gateway.py:110, transport.py:234, test_retry_top_up.py:59, test_transport_ledger.py:111. test_s_e1_script.py:217 is unrelated |
| LLM_MONTHLY_HARD_STOP_USD | ok | 0 hits |
| unit tests with the planned code (the research did not run them) | ok | scratchpad copy: baseline 629 passed; with worst_case_usd, the two D20 top_ups, rerank_body, gateway `_top_up`, bytes bound and the 2 listed test edits, 631 passed. Not applied: config base class, class move |
| pinned library versions | ok | poetry.lock: SQLAlchemy 2.0.49, asyncpg 0.31.0, httpx 0.28.1, httpcore 1.0.9, boto3 1.45.8, moto 5.2.7 |
| arch quotes | ok | 09 9.5 and 12-ai-system.md:46 verbatim; none from a Superseded section |
| dependencies | ok | Ledger, Budget, EmbedClient, LunaRerankClient are on master |
| probe results | ok, not re-run | budget-races.out:153 `checks=58 failed=0`; budget-races-2.out:18 `checks=4 failed=0`; migration 01-red 9 failed, 02-green 162 passed 1 skipped; Kong headers in gaps/run.out |
| SQL text and order against the probe | ok, one step differs (N3) | all 13 statements equal probe.py's (compared by script); reserve, close, top_up run in the research.md order |
| Docker leftovers | none | `docker ps -a` and `docker volume ls`, filter `t13-`: empty |

## The seven points and D20

| point | answer | attack tried | test | holds |
|---|---|---|---|---|
| (a) drain, 2 s | 1 s drain inside 2 s; 1 s at shutdown, 74 < 75 s | write queued behind the semaphore, late row, abandoned settle: bound counted or reservation stays | test_drain_waits_then_leaves_pending, test_shutdown_drains_ledger_writes | yes |
| (b) zero and estimate | allowlist costs 0, all else counted | cancel at each point, 5xx and 429 retries, cache hit, post_json body cut | test_unbilled_/billable_/cancel_points_/open_stream | yes; see N7 |
| (c) bad ids | stored NULL | bad tenant_id | test_bad_id_writes_row_with_null | yes for today's callers; see N5 |
| (d) cap, frozen DB | Semaphore(DB_POOL_SIZE) | stuck permits: later writes fail, settle writes the estimate | test_ledger_writes_are_capped | yes |
| (e) rounding | ceil per turn in settle and import | export cost exact, S row totals the amount | test_small_cost_rounds_up | yes |
| (f) closed turn | advisory lock; ledger rows refuse reserve | late or cancelled reserve, top_up after settle, repeat key (store.py:43 DO NOTHING, no rerun) | test_reserve_against_settle | yes |
| (g) cancel, twice | one transaction; second finds no row | cancel before and during COMMIT (probed) | test_settle_cancelled, test_settle_twice | yes |
| D20, refused top_up | full answer worst case; rerank excess only; refused = passages only or skip rerank | base 0.015 against 3 embeds + rerank, retry, unreserved turn | test_budget_calls.py new cases | yes, bytes >= tokens is UNVERIFIED and marked (E9-T1) |

## Departures from the ticket

| Decision | judged | quote |
|---|---|---|
| 1 turn lock, row still deleted | allowed: adds a lock in front, the month row stays | 09 9.5 "This is the lock for every budget change." and "No row = already settled, stop." |
| 2 min(amount - sum, bounds) | allowed, arch over ticket wording | 09 9.5 "add an `estimated` ledger row for the missing part, up to the amount. Estimate only when the provider may have billed." |
| 3 proxied 5xx estimated | allowed. Narrow gap: Kong "connection refused" did not reach the provider but is counted, as it looks like "closed after request" (over-count) | 09 9.5 "A call that did not reach the provider (connect error, 502/503/504 from the internal ALB before any byte, Kong 401, 404 or 429), or that the provider refused with 429, costs 0" |
| 6 bytes, not bytes / 3 | allowed: makes E2-T7's row a real upper bound; changes a merged E2-T7 criterion that was marked ASSUMPTION | 09 9.5 "If the gateway already wrote its own upper bound for an interrupted stream (E2-T7), that row counts" |
| 12 fa_eval inserts eval only | allowed, it follows the ticket; arch 05 disagrees with itself | ticket "Every `fa_eval` policy, writes included, is also pinned to the `eval` tenant."; 05:68 "every policy pinned to the dedicated `eval` tenant plus `public` reads"; 05:70 "reads and inserts all rows" |

## Notes for the plan

- N1. The transport's bound has two definitions: P2 `bound_usd` (tolerant defaults) and P3
  `worst_case_usd` (`body["model"]`, output default 0). Compute it only when the call has a turn, and
  accept a missing `model` and `max_completion_tokens: null`. Measured: computed on every call with
  `worst_case_usd`, `test_payload.py::test_post_json[ok]`, `[server_error]` and
  `test_transport_ledger.py::test_null_max_completion_tokens_is_estimated` go red; computed only with
  a turn, 554 passed (chat_pipeline, llm_gateway, unit).
- N2. `FakeBudget` must keep top_up amounts in a new list: `test_budget_calls.py:57` asserts
  `budget.amounts == [turn_amount_usd(settings)]`. P3 calls that file unchanged for another reason.
- N3. Import: research.md inserts all rows in one transaction, then recomputes per month. The probe's
  `import_month` inserted under the month lock in the same transaction, so the split order was not
  measured. Arch 9.5 describes the split, and a settle in the gap is covered by the absolute
  recompute (reasoned). Add that order to `test_import_with_open_turn`.
- N4. Criterion 11 can pass vacuously: with the database down, `open_turn` answers 503 before
  `reserve`. Give only the budget a dead engine and keep the rest of the turn real.
- N5. Decision 8 names a NULL turn_id only. A NULL tenant_id row also leaves `used_usd` (settle and
  `_RECOMPUTE` filter on tenant_id). No caller can produce one today.
- N6. E7-T17 follow-up: not only turns reserved after the export are lost. A turn reserved before it
  can top up and spend afterwards; the file holds the amount at the snapshot. P5 L2 covers it.
- N7. P2 names one under-count that research.md's known limits drop: an ALB 502 after a Kong task
  dies mid-call costs 0, as the arch orders. Carry it into decision.md.

## Missing

none
