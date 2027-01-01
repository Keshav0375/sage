verdict: PASS
sha: ab5322886fa3a802ed4e5e37038774130a53914c

| command | exit | passed/failed/skipped |
|---|---|---|
| `sh -c 'cd backend && poetry install --with dev'` | 0 | n/a (no packages to install) |
| `python3 worktree.py run E2-T12 -- bash -c 'cd backend && poetry run pytest -q tests/llm_gateway tests/chat_pipeline tests/test_settings.py tests/unit/test_cognito_jwt.py tests/unit/test_chat_route.py tests/unit/test_import_rules.py tests/test_import_boundary.py tests/test_service_gate.py'` | 0 | 516 / 0 / 0 |
| `sh -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src'` | 0 | n/a (ruff: all checks passed; format: 194 files formatted; mypy: 59 source files, no issues) |
| `make test-unit` | 0 | 1082 / 0 / 0 (192 deselected as integration) |
| `python3 -m unittest discover -s tests/ci -p 'test_*.py'` | 0 | 72 / 0 / 0 |
| `sh -c 'cd backend && poetry run pytest -q ../tests/ci'` (extra, see Not run) | 0 | 72 / 0 / 0 |
| `make test-integration` (slot integration) | 0 | 192 / 0 / 0 (1082 deselected; stack torn down, no volumes left) |
| `sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'` | 0 | n/a (gate-committed: thresholds match RERANK_MODEL=gpt-6-luna) |
| `bash scripts/check_no_litellm.sh` | 0 | n/a |
| `bash tests/compose/check_compose.sh` (slot compose) | 0 | n/a ("ok: down -v left no containers or volumes") |

Frontend: `git diff --name-only origin/master...HEAD -- frontend` printed nothing, so the frontend jobs did not apply.

Named acceptance tests (all in the runs above; exit 0, 0 failed, 0 skipped; each name confirmed to exist in the worktree):
- backend/tests/llm_gateway/test_breaker.py: test_opens_after_5_in_30s, test_half_open_probe, test_window, test_429_does_not_open, test_drop_counts_when_caller_stops_at_error, test_dropped_probe_reopens, test_malformed_probe_closes, test_cancelled_probe_does_not_block, test_one_probe_at_a_time: passed
- backend/tests/llm_gateway/test_degrade.py: test_terra_to_luna, test_open_breaker_skips_terra, test_retrieval_only, test_no_degrade_mid_stream, test_fallback_needs_top_up, test_transport_error_degrades, test_fallback_saved_cached_and_metered_as_luna, test_cancel_starts_no_new_call, test_skipped_terra_needs_no_top_up, test_terra_400_does_not_degrade: passed
- backend/tests/llm_gateway/test_concurrency.py: test_queue_full_busy, test_slot_freed, test_cancel_releases, test_disconnect_frees_the_slot, test_slot_held_through_degrade: passed
- backend/tests/llm_gateway/test_retry.py: test_client_has_no_connection_limit, test_retry_rules (changed ids): passed
- backend/tests/llm_gateway/test_shed.py: test_terra_short_uses_luna, test_luna_short_stops_optional, test_both_refuse, test_kong_429_starts_no_level, test_recovery_from_header, test_recovery_after_10s, test_cancelled_test_call_does_not_block, test_late_low_reply_keeps_refused: passed
- backend/tests/chat_pipeline/test_busy.py: test_error_busy: passed
- backend/tests/integration/test_degrade_stub_kong.py: test_degrade_and_shed_headers: passed (in the make test-integration run)
- backend/tests/integration/test_llm_ledger.py: test_backfill_as_owner: passed (in the make test-integration run)
- backend/tests/test_settings.py: test_embed_dim_capped, test_gateway_limit_settings: passed
- backend/tests/unit/test_cognito_jwt.py: test_https_jwks_url_is_accepted: passed

## Failures
None.

## Not run
- `backend/tests/ci` path from the step list: does not exist. The existing root `tests/ci` was run instead, through `pytest -q ../tests/ci`, from `backend/`. A first attempt with the non-existent path exited 4 ("no tests ran") and is not counted.
- `bash tests/kong/check_kong.sh` and `bash backend/tests/docker/check_image.sh`: not listed in plan.md "Commands to prove it"; the ticket changes no Kong or Dockerfile file (plan "No change: kong/").
- Frontend jobs (npm ci, lint, typecheck, coverage, build): no frontend diff against origin/master.
- `git status --porcelain` in the worktree is empty after the runs.
