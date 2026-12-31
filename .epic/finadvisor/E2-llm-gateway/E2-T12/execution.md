## Tests written

sha: 8fb7cc385fdd611bd6b2fb3f09e85bb8f5013602

Run: unit set `59 failed, 441 passed`; `make test-integration` `1 failed, 191 passed`. ruff check and format clean. Criteria numbers are those of plan.md.

Short forms: CLOCK = `TypeError: LLMGateway.__init__() got an unexpected keyword argument 'clock'`; ERR = events are `error UNAVAILABLE` (or one call less) where degrade is expected. `LG/` = `backend/tests/llm_gateway/`.

| Test | Criterion | Failure seen |
|---|---|---|
| LG/test_breaker.py: test_opens_after_5_in_30s, test_half_open_probe, test_window, test_429_does_not_open | 1 | CLOCK |
| LG/test_breaker.py: test_drop_counts_when_caller_stops_at_error, test_dropped_probe_reopens, test_malformed_probe_closes, test_cancelled_probe_does_not_block, test_one_probe_at_a_time | 1 | CLOCK |
| LG/test_degrade.py: test_terra_to_luna | 2 | ERR |
| LG/test_degrade.py: test_open_breaker_skips_terra | 2 | CLOCK |
| LG/test_degrade.py: test_retrieval_only | 3 | ERR |
| LG/test_degrade.py: test_no_degrade_mid_stream | 3 | passes already: the mid-stream rule is E2-T6's |
| LG/test_degrade.py: test_fallback_needs_top_up[allow_then_refuse, always_refuse] | 8 | ERR |
| LG/test_degrade.py: test_transport_error_degrades | 9 | ERR |
| LG/test_degrade.py: test_fallback_saved_cached_and_metered_as_luna | done-when | saved model is terra |
| LG/test_degrade.py: test_cancel_starts_no_new_call[4 ids] | done-when | DID NOT RAISE CancelledError |
| LG/test_degrade.py: test_skipped_terra_needs_no_top_up[shed, breaker] | done-when | CLOCK |
| LG/test_degrade.py: test_terra_400_does_not_degrade | done-when | passes already: today's behaviour, a guard |
| LG/test_concurrency.py: test_queue_full_busy, test_slot_held_through_degrade | 4 | no `Busy` in src.errors |
| LG/test_concurrency.py: test_slot_freed[5 ids], test_cancel_releases, test_disconnect_frees_the_slot | 4 | second stream is not queued (no slot) |
| LG/test_retry.py: test_client_has_no_connection_limit | 4 | 100 != sys.maxsize |
| backend/tests/chat_pipeline/test_busy.py: test_error_busy | 5 | no `Busy` in src.errors |
| LG/test_shed.py: test_terra_short_uses_luna[low_tokens, slow_down, at_20_percent], test_luna_short_stops_optional, test_both_refuse, test_kong_429_starts_no_level | 6 | CLOCK |
| LG/test_shed.py: test_recovery_from_header[2 ids], test_recovery_after_10s, test_cancelled_test_call_does_not_block, test_late_low_reply_keeps_refused[2 ids] | 7 | CLOCK |
| backend/tests/integration/test_degrade_stub_kong.py: test_degrade_and_shed_headers | 10 | turn 1 gives `['error']` |
| backend/tests/test_settings.py: test_gateway_limit_settings | settings | no `llm_max_inflight` |
| backend/tests/test_settings.py: test_embed_dim_capped | E2-T13 item 2 | 1025 accepted |
| backend/tests/unit/test_cognito_jwt.py: test_https_jwks_url_is_accepted | E2-T13 item 3 | passes already: missing coverage, not missing behaviour |
| backend/tests/integration/test_llm_ledger.py: test_backfill_as_owner (changed) | E2-T13 item 1 | passes already: the editor still has to prove it red once with `AT TIME ZONE 'UTC'` removed from 0007, then restore |

Changed tests, all red now: test_retry.py (7 ids), test_retry_top_up.py::test_retry_needs_top_up, test_transport_ledger.py::test_interrupted_stream_upper_bound, test_cassettes.py[openai_answer_500_twice] (one `/llm/degrade` 500 entry added to the cassette), chat_pipeline/test_cache_rules.py::test_no_cache_write (red too, though the plan expected green: the saved model is terra today).

Also: support.py has `ManualClock`, `gateway_over(clock=)`, `send_stream(headers=)`; `ADDED_INTEGRATION` has the new file (plan edit 9, done here).

Differences from plan.md:
- test_error_busy parses the SSE data as JSON. The plan's substring `"code":"BUSY","retryable":true` could never match: `sse.py` writes `json.dumps` with spaces.
- test_slot_freed ids also assert that the second stream waits while the slot is held, so they fail without a slot.

Not exercised yet: assertions behind CLOCK and behind the `Busy` import have not run, including the 100-stream setup of test_queue_full_busy.

## Attempt 1

sha: 3155e8a6e31a6bb6221e5af9bb008dd87a8a4b72

Edits (plan edits 1 to 8 and 10; edit 9 was already in the test commit):
- `errors.py` `Busy`; `config.py` 4 keys and `EMBED_DIM` `le=1024`.
- New `llm_gateway/breaker.py` and `shed.py`.
- `transport.py`: no connection limit, `on_response` hook via `_observe`, `aread` on a streamed 429, `_kong_made` shared with `_unbilled`.
- `gateway.py`: `_TierError`, `_tier`, `_answer`, slot, `optional_aux_allowed()`, `_raise_if_cancelled()`, `_top_up(request, amount_usd)`, `_events` typed `AsyncGenerator`.
- `pipeline.py` (`Busy` code, luna model on `answer_model_unavailable`), `.env.example`, `docker-compose.yml`, `docs/repo-layout.md`.

Tests changed by me: none. No test was wrong.

Red-once proof (E2-T13 item 1): removed `AT TIME ZONE 'UTC'` from migration 0007, `make test-integration PYTEST='poetry run pytest tests/integration/test_llm_ledger.py -k test_backfill_as_owner'`: `1 failed, 1 deselected` (`date(2026, 11, 1) != date(2026, 12, 1)`). Restored with `git checkout`; `git diff origin/master -- backend/migrations` is empty.

Commands (all through `worktree.py run E2-T12`):
- targeted pytest set of plan.md: `502 passed`
- `ruff check`, `ruff format --check`, `mypy src`: `All checks passed!`, `194 files already formatted`, `Success: no issues found in 59 source files`
- `make test-unit`: `1068 passed, 192 deselected, 6 warnings` (warnings: un-awaited `AsyncMockMixin` in `db/rls.py`, a file this ticket does not touch)
- `--slot integration make test-integration`: `192 passed, 1068 deselected`
- model_lifecycle, `fit_gate.py --check`, `check_gate_committed.py`: exit 0 (`thresholds match RERANK_MODEL=gpt-6-luna`)
- `scripts/check_no_litellm.sh`: exit 0
- `--slot compose check_compose.sh`: exit 0 (`ok: down -v left no containers or volumes`)
- `unittest discover -s tests/ci`: `Ran 72 tests`, `OK`

No `sde-e2-t12*` container or volume is left.

Decisions: none beyond plan.md. UNVERIFIED (stubs only, live check E9-T1): the `x-ratelimit-*` names and duration format, `error.code == "slow_down"`.

PR text (plan "Also touched"): the httpx connection limit is lifted (beyond the ticket); S-K1 passed the `x-ratelimit-*` row, so headers drive the ladder.

## Attempt 2

sha: 47cabb823839bbb10336c06d9a874ccfeaadd6af

Fix round for `review.md` (`FAIL late-reply-shortens-shed-level`). Four files; nothing else in the diff changed.

Edits:
- F1 `shed.py`: a level records that a 429 started it (`_Level.limited`). While it is on (before its end time, or the first 10 s when it has none), a reply that is not a 429 does not replace it. A `slow_down` 429 still does not weaken a refusal.
- N2 `shed.py`: `MAX_LEVEL_S = 3600.0` bounds the end time from `retry-after` and from the reset header.
- F2 and N1 `transport.py`: `_read_error_body` replaces `response.aread()` on a streamed 429. `ERROR_BODY_LIMIT_S = 1.0` in total, `ERROR_BODY_MAX_BYTES = 65_536` decoded; past either, the body stays unread and the code is unknown. A caller cancel is not caught.
- F3, F4 and the tests of F1, F2, N1, N2: `tests/llm_gateway/test_shed.py` (real sockets through `stub_server` for the 429 body) and `test_breaker.py`.

Each new test seen red (the fix line removed or changed, then restored):

| Mutation | Test | Result |
|---|---|---|
| F1: no "429 level against non-429" guard | test_late_reply_keeps_a_429_level (terra and luna, with and without end time) | 4 failed |
| F1: no refusal guard | test_slow_down_keeps_refused | 1 failed |
| F4: `and not slow_down` dropped | test_luna_slow_down_keeps_degrade | 1 failed |
| F4: `and self._opened is None` dropped | test_late_failure_does_not_extend_open_time | 1 failed |
| N2: no `min` | test_huge_retry_after_is_capped | 1 failed |
| F3: the body read removed | test_slow_down_over_http | 1 failed |
| F2: `asyncio.timeout(None)` | test_dripped_429_body_is_cut_off | 1 failed at 2.5 s |
| N1: no byte check | test_too_big_429_body_is_unknown | 1 failed |
| F2: the read swallows the cancel and uncancels | test_cancel_during_429_body | 1 failed |

The refusal-guard mutation first showed `1 passed`: stale bytecode (the mutated file had the same size and second as the one before). Rerun with the `.pyc` deleted: `1 failed`. A plain `suppress(CancelledError)` would not turn the cancel test red, because `_raise_if_cancelled` in the gateway catches it later.

Commands (all through `worktree.py run E2-T12`):
- `pytest tests/llm_gateway tests/chat_pipeline`: `341 passed`
- `pytest tests/integration/test_degrade_stub_kong.py`: `1 passed`
- `ruff check`, `ruff format --check`, `mypy src/`: `All checks passed!`, `194 files already formatted`, `Success: no issues found in 59 source files`
- `make test-unit`: `1080 passed, 192 deselected, 6 warnings`
- Not run this round: the full `make test-integration`, `check_compose.sh`, `tests/ci` (no integration count, compose or workflow file changed). No docker container or volume was made.

Decisions:
- The guard also means a later low 200 does not lengthen a 429's level; the next reply after it ends starts a new one.
- `_read_error_body` sets `response._content` (what `aread` sets), because `aread` has no size limit.
- The byte cap is checked after each decoded network chunk, so one gzip chunk can be larger than the cap before the read stops (not measured).

## Attempt 3

sha: ab5322886fa3a802ed4e5e37038774130a53914c

Fix round for `review.md` (`FAIL level-guard-halves-untested`, F6). Tests only; `git diff 47cabb8 -- backend/src` is empty.

Edits: `backend/tests/llm_gateway/test_shed.py`, a `slow_down(retry_after)` reply helper and two tests.

| Half of the guard removed (`shed.py:75-76`) | Test | Result |
|---|---|---|
| `level.until is not None or` | test_late_reply_after_10s_keeps_a_429_end_time | 1 failed, 24 passed |
| `and not limited` | test_newer_429_moves_the_end_later | 1 failed, 24 passed |

Each run used an empty `PYTHONPYCACHEPREFIX`; `shed.py` was restored with `git checkout` after each.

Commands (all through `worktree.py run E2-T12`):
- `pytest tests/llm_gateway/test_shed.py`: `25 passed`
- `make test-unit`: `1082 passed, 192 deselected, 6 warnings`
- `ruff check`, `ruff format --check`, `mypy src/`: `All checks passed!`, `194 files already formatted`, `Success: no issues found in 59 source files`
- Not run: `make test-integration`, `check_compose.sh`, `tests/ci` (only a unit test file changed).

Decisions: F5 needs no change (decision.md: between two 429s the newer one sets the end time). N7 and N8 are optional in the review and were not taken.
