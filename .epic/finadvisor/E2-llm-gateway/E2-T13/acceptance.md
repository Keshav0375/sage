verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

12 of 12 criteria met, 0 not met, 0 after merge. All runs below are my own, on this sha.
B = `backend/tests/integration/test_budget.py`, E = `backend/tests/integration/test_ledger_export.py`. "Mutant" = one line broken in a scratch copy (`git archive`), and the named test turned red.

## Runs
| command (through `worktree.py run E2-T13`) | result |
|---|---|
| `--slot integration -- make test-integration` | exit 0, 191 passed, 0 skipped |
| same, `PYTEST="poetry run pytest -vv <B> <E>"` | exit 0, 26 passed (B 17, E 9, each name PASSED) |
| `make test-unit` | 1018 passed, 191 deselected |
| `ruff check`, `ruff format --check`, `mypy src/`, `fit_gate.py --check` | all clean |
| `check_gate_committed.py` with `.env.integration` | exit 0, thresholds match |
| `python3 -m unittest discover -s tests/ci` | 72 ran, OK |
| `--slot compose -- bash tests/compose/check_compose.sh` | exit 0, all `ok:`, alembic 0010, "down -v left no containers or volumes" |
| `gitleaks git` on `origin/master..HEAD` | 3 commits, no leaks |

## Criteria
| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1 first turn of a month or tenant | met | B::test_first_turn_of_new_month PASSED: 0.001 reserves 0.015, last month stays 1, a new tenant gets its January row under a frozen clock. Mutant (no 0.015 floor) red |
| 2 room for 3; top_up over limit; last-month top_up | met | B::test_parallel_reserves (3 and 17 None, `used_usd` 0.045 = limit), B::test_top_up PASSED. Mutant (no limit check in `_TOP_UP`) red |
| 3 dead turn | met | B::test_dead_turn PASSED (estimate 0.011 in last month, late settle changes nothing). Own probe, same month, the first process gone: estimate 0.011000, `used_usd` 0.030000 (0.015 real + 0.015 new), late settle changes nothing |
| 4 settle twice; failed append; row above amount | met | B::test_settle_twice, B::test_settle_failed_append PASSED. Mutant (settle keeps the reservation) red |
| 5 tenant at limit; other tenant live; ids on embed and rerank rows | met | B::test_chat_over_budget PASSED: `retrieval_only`, deltas, `done`, `kong.requests == []`; live turn has rows for `text-embedding-3-small` and `gpt-6-luna` with tenant, turn, month |
| 6 RLS and grants of the three roles | met | B::test_budget_grants_and_rls PASSED as `fa_app`, `fa_worker`, `fa_eval` sessions; `migrations/versions/0010_tenant_budgets.py` |
| 7 export/import round trip; open turn; bad line | met | E::test_roundtrip_keeps_tenant_totals (same ids, `KEYS` order, second import and export byte-equal), E::test_import_with_open_turn, E::test_bad_line (24 bad cases, 0 rows each) PASSED |
| 8 `mtd` exit codes; no global stop | met | E::test_mtd_exit_codes PASSED. Real `python -m src.llm_gateway.ledger_export mtd` (in-memory S3, no DB or Kong keys): no object 0, 19.99 0, 20 3, 21 3. The ticket's `grep -r` prints nothing (exit 1). B::test_no_global_stop PASSED; mutant (name added to `.env.example`) red |
| 9 unreached and 429 cost 0 | met | B::test_unreached_and_429_cost_zero PASSED (0 ledger rows, `used_usd` 0). Mutants (429 billable; `ConnectError` billable) both red |
| 10 default budget 0 | met | B::test_default_budget_zero PASSED |
| 11 database failing | met | B::test_reserve_db_error PASSED: reserve None, top_up False, `kong.requests == []` |
| 12 usage missing | met | B::test_settle_usage_missing PASSED: rerank timeout gives one row at the call bound; connect, 401, 404, 429, ALB 502/503/504 and provider 429 give none |

## D20, the long-history test
`backend/tests/chat_pipeline/test_budget_calls.py::test_no_answer_call_above_reservation` (ran, passed; mutant "no top_up before the answer" red). Question of 16,384 bytes plus 4 turns of 16,384 (user) and 4,800 (assistant).
Proves: when the answer request reaches Kong, the amount held minus 0.015 covers its worst case (body bytes as input tokens at the cache-write price, plus 1200 output tokens; above 0.1 USD), and the top_up equals `worst_case_usd(body)`. A refused top_up sends nothing to Kong, shows passages, ends `retrieval_only`, settles once.
Does not prove: it uses `FakeBudget`, so the Postgres limit check is proved by B::test_top_up, not here. "At most one token per byte" is UNVERIFIED until E9-T1. It is one history shape, not every size.

## D9
`docs/testing.md:63-67` says a tenant starts at 0 and how to set a limit. The merged chat tests share `allow_egress` (`tests/integration/test_chat.py`), which now sets 100; `test_chat.py`, `test_rate_limit.py` and `test_conversations.py` also run on `FakeBudget`. Own check: with every refused real `reserve`/`top_up` logged over those three files and B (49 passed), all refusals came from B tests that want one.

## E2-T13 items of the follow-up files
T = `tests/llm_gateway/test_transport_ledger.py`.

| item (file) | state | proof or reason |
|---|---|---|
| T7: drain pending writes before settle and at shutdown, public method | done | B::test_settle_waits_for_pending_write, T::test_drain_waits_then_leaves_pending, `test_lifespan.py::test_shutdown_drains_ledger_writes` |
| T7: estimate for calls with no status or a cut body, streams too | done | T::test_billable_outcomes_stay_missing, T::test_cancel_points_stay_missing, T::test_open_stream_is_missing, B::test_settle_usage_missing; limit at decision.md:117 |
| T7: `budget_month` ISO string; a bad id must not drop the row | done | B::test_first_turn_of_new_month, T::test_bad_id_writes_row_with_null |
| T7: cap pending writes below the pool; bound a frozen database | done | T::test_ledger_writes_are_capped (cap `DB_POOL_SIZE`; the engine adds `max_overflow=10`). Held connections are still not freed: `E2-T11-frozen-database-limits.md` |
| T7: choose the rounding of `used_usd` | done | B::test_small_cost_rounds_up; decision.md:118 |
| T7: align the arch text with that rounding | OPEN | `05-data-model-and-storage.md:53` still says money is `numeric(12,6)`; `llm_ledger.cost_usd` is plain `numeric`. A sage change, not this PR |
| T8: cancelled query embedding leaves no row | done | T::test_cancel_points_stay_missing, B::test_settle_usage_missing (settle estimate) |
| T9: cancelled rerank leaves no row | done | same two tests |
| T11: replace `AlwaysAllowBudget`; settle once per turn | done | `test_lifespan.py::test_lifespan_builds_and_closes_the_clients`, `test_budget_calls.py::test_reserve_and_settle`; no `AlwaysAllow` in `backend/src` |
| T11: settle closes the turn for a late reserve or top_up | done, one limit | B::test_reserve_against_settle, B::test_settle_cancelled; the zero-spend case at decision.md:115 |
| T11: call cancelled before headers leaves no row | done | T::test_cancel_points_stay_missing |
| T11: reservation assumes 6,100 input tokens | done | D20 test above; decision.md:120 |
| T14: a unit app for `/v1/chat` overrides `limit_chat`; more than 6 posts set the limit | n/a | no new unit app; B posts at most 2 per app |
| T14: `ApiError` sends headers | n/a | information only |
| T14: count new integration files in `ADDED_INTEGRATION` | done | `test_service_gate.py` (17 and 9), unit suite green |
| T16: unit app needs `app.state.settings`; `MAX_MESSAGE_BYTES` gone; UUID `X-Request-Id` | n/a | no new unit app, no use of the name, no client request id |
| T16: any new log keeps `cache_logger_on_first_use=False` with `WriteLoggerFactory` | done | the CLI uses `configure_logging` (`logging.py:27-28`); unit suite green |
| T17: next migration number and head pins (D6) | done | `0010`; `test_migrations.py:36`, `test_v3_schema.py` (integration green), `check_compose.sh` ran at 0010; `check_image.sh` pin changed, script not re-run |
| T17: `Packed.steps`; compose ports 13xxx and 14xxx | n/a | not used; compose check passed |

Items worded "next edit of" a file this ticket edited (no E2-T13 label):

| item | state | proof |
|---|---|---|
| T7: `max_completion_tokens: null`; ids read at stream open; `usage` on a chunk with choices | done | T::test_null_max_completion_tokens_is_estimated, T::test_ids_are_read_at_stream_open, T::test_usage_on_a_chunk_with_choices_is_estimated |
| T7: pin `AT TIME ZONE 'UTC'` in the backfill | OPEN | own mutant: removed it, `test_llm_ledger.py::test_backfill_as_owner` still passed |
| T8: allow only 1024 for `EMBED_DIM` | OPEN | `config.py` still `gt=0` |
| T9: accept test for an https `COGNITO_JWKS_URL` | OPEN | none in `test_settings.py` |

## Tree, scope, leftovers
- HEAD = sha of tests.md and review.md; `git status --porcelain` empty.
- 42 files, all ticket work. `rerank.py`, `gateway.py`, `meter.py`, `pipeline.py` changes follow D20 (decision.md:114, 120). The one removed test covered the removed always-allow class (now a test helper in `tests/llm_gateway/support.py`); `test_turn_amount` keeps the amount check.
- New `noqa`/`type: ignore`: two `N818` exception names (the repo does this already) and test typing only. No TODO, skip, xfail, `.env`, or Claude attribution.
- No `sde-e2-t13*` container, volume or network left.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- UNVERIFIED until E9-T1: real token counts against body bytes, real error headers. E9-T3: export and import on a real environment.
- review.md note 1: token counts have no upper bound beyond int32 over many open turns (fails closed).
- The four OPEN rows above; none is a criterion of this ticket.
- Not run here: `check_image.sh` (known red, `E2-T10-check-image-red-on-master.md`), Kong checks (no Kong file in the diff), coverage gate (tests.md: 98.58% total, 99% changed lines).
- CI green: ship.py waits for it.
