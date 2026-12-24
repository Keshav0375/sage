# E1 epic-review A: test counts at 9fa3233

Run by a general-purpose agent, not builder:runner: the boss plugin refused builder:runner because an epic-level run has no ticket. 2026-12-24. One run of each suite, both at the same time; no test was rerun.

## HEAD

- `git -C /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review rev-parse HEAD`: 9fa323360e5ee5e3811839ef6cc6aa8b35f53c16
- `git -C /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review status --short` before the run: (empty)

## Exact commands

Setup, in `/Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend`, VIRTUAL_ENV unset, `POETRY_VIRTUALENVS_IN_PROJECT=true` (CI installs `--with dev`, no extras):

```
poetry env use /Users/keshav/.local/bin/python3.12
poetry check --lock
poetry install --with dev --no-interaction
```

Unit (the CI command and CI's two dummy env values, plus `-rA` and junit; `make test-unit` is the same selection with `-q`):

```
cd /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend && ANTHROPIC_API_KEY=ci-unused-anthropic-key ANTHROPIC_BASE_URL=https://api.anthropic.com poetry run pytest -m "not integration" -v --tb=short -rA --junitxml=/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/unit.xml > /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/unit.log 2>&1
```

Integration (PYTEST_ADDOPTS set on this command only):

```
cd /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review && PYTEST_ADDOPTS="-rA --junitxml=/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/integration.xml" make test-integration ENV_FILE=/Users/keshav/Projects/sage/memory/workflows/wf-20261223-2257-8e42/env/E1-review.env INTEGRATION_PROJECT=fa-e1-review > /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/integration.log 2>&1
```

Both exit codes: 0. Env file used unchanged (ports 35432, 35092, 35800, 8000 were free; no fa-e1-review project or container existed beforehand; `fa-e1-review-c` belongs to another agent and was not touched).

## Interpreter

- `src.__file__`: /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend/src/__init__.py
- `sys.executable`: /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend/.venv/bin/python (3.12.16)
- `poetry run which pytest`: /Users/keshav/Projects/FinAdvisor/.worktrees/E1-review/backend/.venv/bin/pytest. The make target runs `poetry run pytest` in `backend/`, so it uses this environment.

## Versions

- Image: pgvector/pgvector:0.8.5-pg17
- PostgreSQL 17.10 (Debian 17.10-1.pgdg12+1), aarch64
- pgvector 0.8.5 (extension `vector` in the migrated database)
- Read from a running container in a second, separate start of the same compose services after the test run (the capture during the run failed on a quoting error in my script). Log: /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/pg-version.log. That stack was removed with `down -v`.
- Differences from CI: host psql/pg_dump are 18.6 (CI installs 17); Poetry 2.5.1 (CI 2.1.2); macOS arm64 (CI ubuntu-24.04).

## Totals

| suite | passed | failed | errors | skipped | deselected | xfailed | warnings |
|---|---|---|---|---|---|---|---|
| unit | 587 | 0 | 0 | 0 | 124 | 0 | 5 |
| integration | 124 | 0 | 0 | 0 | 587 | 0 | 0 |

Last summary lines, verbatim:

unit.log:

```
=============== 587 passed, 124 deselected, 5 warnings in 23.17s ===============
```

integration.log:

```
124 passed, 587 deselected in 96.89s (0:01:36)
```

Logs and junit (scratchpad is temporary; copy if they must be kept):

- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/unit.log
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/integration.log
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/unit.xml
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/integration.xml
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/collect.log
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/collect-compose.log
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/install.log
- /private/tmp/claude-501/s/253091863168/scratchpad/e1-review-A/pg-version.log

## Integration counts per file

| file | passed | skipped | failed |
|---|---|---|---|
| tests/helpers/test_race_harness.py | 1 | 0 | 0 |
| tests/integration/test_answer_cache.py | 14 | 0 | 0 |
| tests/integration/test_embedding_cache_s3.py | 3 | 0 | 0 |
| tests/integration/test_generations.py | 14 | 0 | 0 |
| tests/integration/test_kafka_reachable.py | 1 | 0 | 0 |
| tests/integration/test_kafka_stopped_fixture.py | 2 | 0 | 0 |
| tests/integration/test_leak_matrix.py | 29 | 0 | 0 |
| tests/integration/test_principal.py | 6 | 0 | 0 |
| tests/integration/test_retrieval_sql.py | 16 | 0 | 0 |
| tests/integration/test_rls_roles.py | 23 | 0 | 0 |
| tests/integration/test_v3_schema.py | 6 | 0 | 0 |
| tests/integration/test_wrong_cell.py | 2 | 0 | 0 |
| tests/test_migrations.py | 5 | 0 | 0 |
| tests/test_probes_integration.py | 2 | 0 | 0 |
| total | 124 | 0 | 0 |

All eight required files are present (test_leak_matrix.py, test_rls_roles.py, test_retrieval_sql.py, test_principal.py, test_wrong_cell.py, test_generations.py, test_answer_cache.py, test_v3_schema.py), each with 0 skipped.

## Failures, skips, flakes

No failures, errors, skips or xfails. No reruns, so this single run says nothing about flakiness.

The 5 unit warnings are one RuntimeWarning (`src/db/rls.py:77`, coroutine `AsyncMockMixin._execute_mock_call` never awaited) in tests/test_lifespan.py (2 tests), tests/test_tracing.py (2 tests) and tests/unit/test_cell_directory.py::test_signature_checked[None]. Probable cause: the DB engine is mocked with AsyncMock. The `ERROR` lines in unit.log are captured application log records, not test errors.

## Tests that run in neither suite

None, for this make run. `KAFKA_COMPOSE=1 pytest --collect-only -q` (no marker filter) collects 711 = 587 + 124, and the two executed sets do not overlap. No `slow`, `spike` or `live` test is deselected (tests/spikes ran in the unit suite).

Without KAFKA_COMPOSE=1, collection gives `709/711 tests collected (2 deselected)`: a hook in tests/integration/conftest.py deselects the `compose_only` marker. CI's backend-integration job runs `pytest -m integration` without KAFKA_COMPOSE, so (from reading ci.yml, not from a CI log) these two do not run in that job:

- tests/integration/test_kafka_stopped_fixture.py::test_broker_is_not_running_inside_the_fixture
- tests/integration/test_kafka_stopped_fixture.py::test_broker_is_healthy_again_after_the_block

Collection note: parametrized ids of tests/unit/test_cognito_jwt.py::test_malformed_token_rejected_without_a_fetch embed a JWT built from the current time, so those node ids differ between runs. Counts are unaffected. JWTs are shortened to `<jwt>` below.

## Cleanup

After both the test run and the version check: no fa-e1-review containers (`docker ps -a`), no compose projects (`docker compose ls -a` is empty), no fa-e1-review volumes or network.

Final `git -C R status --short`: (empty)

## Deselected tests, unit suite (124; marker `integration`)

Two of them also carry `compose_only` (listed above).

### tests/helpers/test_race_harness.py (1)
- test_detects_and_reproduces_race

### tests/integration/test_answer_cache.py (14)
- test_ttl_expiry
- test_expiry_is_on_the_database_clock
- test_miss_after_new_version
- test_incomplete_turns_not_cached
- test_cross_tenant_miss
- test_put_replaces_the_entry
- test_put_refuses_citations_without_a_chunk_id
- test_database_errors_do_not_hold_bound_values
- test_refetch_returns_every_cited_chunk
- test_refetch_misses_a_chunk_hidden_by_rls[tier]
- test_refetch_misses_a_chunk_hidden_by_rls[jurisdiction]
- test_refetch_misses_a_chunk_of_another_tenant
- test_refetch_misses_a_chunk_not_valid_at_as_of
- test_refetch_misses_a_superseded_chunk

### tests/integration/test_embedding_cache_s3.py (3)
- test_second_run_zero_calls
- test_corrupt_object_is_reembedded
- test_cache_needs_a_bucket

### tests/integration/test_generations.py (14)
- test_activate_gate
- test_activate_refuses_a_bad_record[validation0-recall]
- test_activate_refuses_a_bad_record[validation1-validation record]
- test_public_tenant_flips_first
- test_activate_needs_the_tenants_chunks
- test_update_of_no_row_is_an_error
- test_start_and_retire
- test_register_gives_up_on_a_held_lock
- test_concurrent_flips_wait_for_each_other
- test_flip_no_downtime
- test_rollback
- test_rebuild_embeds_only_cache_misses
- test_app_cannot_flip
- test_downgrade_of_0005

### tests/integration/test_kafka_reachable.py (1)
- test_broker_answers_a_list_topics_request

### tests/integration/test_kafka_stopped_fixture.py (2)
- test_broker_is_not_running_inside_the_fixture
- test_broker_is_healthy_again_after_the_block

### tests/integration/test_leak_matrix.py (29)
- test_cross_tenant_read[fa_app]
- test_cross_tenant_read[fa_worker]
- test_cross_tenant_read[fa_eval]
- test_eval_is_pinned_whatever_the_tenant_setting
- test_cross_user_read[fa_app]
- test_cross_user_read[fa_eval]
- test_cross_user_write
- test_each_role_can_do_its_own_work
- test_cross_tenant_insert[fa_app]
- test_cross_tenant_insert[fa_worker]
- test_cross_tenant_insert[fa_eval]
- test_update_into_public[fa_app]
- test_update_into_public[fa_worker]
- test_update_into_public[fa_eval]
- test_app_cannot_write_public_even_as_public_principal
- test_admin_cannot_update_public_users
- test_delete_in_public[fa_app]
- test_delete_in_public[fa_worker]
- test_delete_in_public[fa_eval]
- test_fk_existence_probe_app
- test_fk_existence_probe_worker
- test_tier_and_jurisdiction[fa_app]
- test_tier_and_jurisdiction[fa_eval]
- test_advisor_self_escalation
- test_advisor_self_escalation_other_roles[fa_worker]
- test_advisor_self_escalation_other_roles[fa_eval]
- test_pooled_connection_reuse[fa_app]
- test_pooled_connection_reuse[fa_worker]
- test_pooled_connection_reuse[fa_eval]

### tests/integration/test_principal.py (6)
- test_unknown_user_401
- test_unknown_tenant_401
- test_header_ignored_and_settings_tx_local
- test_role_comes_from_the_users_row_and_is_cached
- test_lookup_finds_only_that_user_of_that_tenant
- test_without_idp_sub_the_lookup_policy_gives_no_row

### tests/integration/test_retrieval_sql.py (16)
- test_as_of_hard_filter
- test_tenant_isolation_and_same_id_in_public
- test_rrf_k60_math
- test_active_generation_only_and_hnsw_used
- test_degrades_to_fts_only
- test_both_legs_time_out
- test_ef_search_is_set_for_the_dense_leg
- test_other_database_errors_propagate
- test_database_errors_do_not_carry_the_query
- test_unknown_guc_is_logged_and_ignored
- test_hostile_query_text["unclosed]
- test_hostile_query_text[a & | ! <-> (]
- test_hostile_query_text[?!.,;:]
- test_hostile_query_text[]
- test_hostile_query_text['; DROP TABLE chunks; --]
- test_hostile_query_text[cus\x00tody]

### tests/integration/test_rls_roles.py (23)
- test_roles_and_force_rls
- test_unset_setting_fails_closed
- test_grants_are_exact
- test_policies_are_exactly_the_expected_ones
- test_worker_cannot_read_answer
- test_startup_refuses_unsafe_role
- test_assert_role_safe_refuses_attribute_or_membership[ALTER ROLE {role} BYPASSRLS-role has BYPASSRLS]
- test_assert_role_safe_refuses_attribute_or_membership[ALTER ROLE {role} REPLICATION-role has REPLICATION]
- test_assert_role_safe_refuses_attribute_or_membership[ALTER ROLE {role} CREATEROLE-role has CREATEROLE]
- test_assert_role_safe_refuses_attribute_or_membership[ALTER ROLE {role} CREATEDB-role has CREATEDB]
- test_assert_role_safe_refuses_attribute_or_membership[GRANT fa_worker TO {role}-role is a member of: fa_worker]
- test_assert_role_safe_refuses_attribute_or_membership[GRANT pg_execute_server_program TO {role}-member of: pg_execute_server_program]
- test_app_roles_cannot_create_temporary_tables
- test_assert_role_safe_checks_the_schema[ALTER TABLE chunks NO FORCE ROW LEVEL SECURITY-RLS not forced on: chunks]
- test_assert_role_safe_checks_the_schema[DROP POLICY chunks_worker ON chunks-missing policies: chunks.chunks_worker]
- test_assert_role_safe_checks_the_schema[UPDATE pg_extension SET extversion = '0.7.4' WHERE extname = 'vector'-pgvector 0.8 or later is required]
- test_no_unexpected_security_definer
- test_owner_can_migrate_again
- test_owner_owns_every_table
- test_concurrent_migrations_repair_role_attributes
- test_non_superuser_admin_migrates_up_and_down
- test_admin_not_owning_the_database_is_refused
- test_downgrade_removes_grants_and_leaves_roles_usable

### tests/integration/test_v3_schema.py (6)
- test_all_tables_exist
- test_keys_checks_and_defaults
- test_hnsw_and_gin_indexes
- test_bitemporal_constraints
- test_fk_starts_with_tenant_id
- test_migration_roundtrip

### tests/integration/test_wrong_cell.py (2)
- test_421_with_empty_query_log
- test_home_cell_passes

### tests/test_migrations.py (5)
- test_migrate_on_empty_database_reaches_head_and_is_idempotent
- test_migrated_schema_is_identical_to_schema_sql
- test_migrate_refuses_a_schema_sql_database_and_never_stamps
- test_stamp_then_migrate_adopts_a_schema_sql_database
- test_downgrade_to_base_leaves_only_alembic_version

### tests/test_probes_integration.py (2)
- test_readyz_200_against_real_postgres
- test_readyz_503_within_5s_on_closed_port

## Deselected tests, integration suite (587; no `integration` marker)

These are exactly the tests that passed in the unit run.

### tests/helpers/test_compose_only.py (6)
- test_compose_only_items_are_deselected_without_compose
- test_compose_only_items_are_kept_with_compose
- test_hook_reports_deselected_items_and_trims_the_list[None-kept0]
- test_hook_reports_deselected_items_and_trims_the_list[0-kept1]
- test_hook_reports_deselected_items_and_trims_the_list[1-kept2]
- test_configure_registers_the_marker

### tests/helpers/test_env.py (7)
- test_unset_or_blank_gives_the_default
- test_a_set_value_is_cast_and_trimmed
- test_a_bad_value_names_the_variable_and_the_value[abc]
- test_a_bad_value_names_the_variable_and_the_value[1.5]
- test_a_bad_value_names_the_variable_and_the_value[0]
- test_a_bad_value_names_the_variable_and_the_value[-2]
- test_a_bad_value_names_the_variable_and_the_value[nan]

### tests/helpers/test_http_replay.py (31)
- test_replay_serves_recorded_get
- test_replay_serves_async_clients
- test_unmatched_request_fails
- test_unmatched_request_swallowed_by_the_code_still_fails_the_test
- test_method_and_query_are_part_of_the_match
- test_credential_query_param_is_ignored_when_matching
- test_repeated_requests_follow_the_recorded_order_then_repeat_the_last
- test_non_strict_lets_an_unmatched_request_reach_the_network
- test_one_cassette_per_test_and_bad_names_are_refused
- test_missing_cassette_says_how_to_record
- test_close_without_a_cassette_is_a_no_op
- test_no_auth_headers_in_cassettes
- test_scrub_drops_credential_headers_and_framing
- test_scrub_url_drops_credential_params_and_fragment
- test_load_rejects_a_cassette_that_mentions_a_credential
- test_load_rejects_malformed_cassettes[not json]
- test_load_rejects_malformed_cassettes[{"version": 2, "interactions": []}]
- test_load_rejects_malformed_cassettes[{"version": 1}]
- test_save_refuses_a_body_that_mentions_a_credential
- test_binary_bodies_round_trip
- test_record_then_replay_round_trip_is_scrubbed
- test_record_mode_captures_async_clients
- test_record_with_nothing_requested_writes_no_cassette
- test_config_from_env[environ0-True-False]
- test_config_from_env[environ1-False-False]
- test_config_from_env[environ2-True-False]
- test_config_from_env[environ3-True-True]
- test_config_from_env[environ4-True-False]
- test_config_cassette_dir_override
- test_config_refuses_live_requests_in_ci
- test_record_refused_in_ci

### tests/helpers/test_kafka_control.py (23)
- test_parse_ps[-expected0]
- test_parse_ps[{"Service": "kafka", "State": "running", "Health": "healthy"}-expected1]
- test_parse_ps[[{"Service": "kafka", "State": "exited", "Health": ""}]-expected2]
- test_parse_ps[{"Service": "kafka", "State": "running", "Health": "starting"}\n-expected3]
- test_parse_ps_rejects_unreadable_or_ambiguous_output[{not json]
- test_parse_ps_rejects_unreadable_or_ambiguous_output[{"Service": "kafka", "State": "running", "Health": "healthy"}\n{"Service": "kafka", "State": "exited", "Health": ""}]
- test_parse_ps_rejects_unreadable_or_ambiguous_output[[]]
- test_parse_ps_rejects_unreadable_or_ambiguous_output[[1]]
- test_state_flags
- test_kafka_state_asks_compose_with_an_argv_list
- test_stop_checks_that_the_broker_is_not_running
- test_start_waits_for_healthy_and_checks_it
- test_config_defaults_and_env_overrides
- test_a_bad_knob_fails_naming_the_variable[COMPOSE_WAIT_TIMEOUT_S-soon]
- test_a_bad_knob_fails_naming_the_variable[COMPOSE_WAIT_TIMEOUT_S-1.5]
- test_a_bad_knob_fails_naming_the_variable[COMPOSE_WAIT_TIMEOUT_S-0]
- test_a_bad_knob_fails_naming_the_variable[KAFKA_DOCKER_TIMEOUT_S--3]
- test_a_bad_knob_fails_naming_the_variable[KAFKA_DOCKER_TIMEOUT_S-fast]
- test_timeouts_are_read_from_the_environment_at_each_call
- test_a_failing_compose_call_raises_with_its_output
- test_docker_missing_or_hanging_is_a_control_error[error0]
- test_docker_missing_or_hanging_is_a_control_error[error1]
- test_kafka_off_stops_inside_and_starts_after_even_when_the_block_fails

### tests/helpers/test_otlp_sink.py (2)
- test_spans_from_bodies_rejects_garbage
- test_spans_from_bodies_of_nothing_is_empty

### tests/helpers/test_race_harness.py (17)
- test_schedule_is_fixed_by_the_seed_and_keeps_each_actors_steps
- test_in_memory_race_is_detected_and_reproduced
- test_atomic_pair_never_violates
- test_violation_raises_with_the_seeds
- test_violation_message_is_capped_at_ten_seeds
- test_cleanup_runs_after_every_interleaving_even_when_a_step_fails
- test_a_step_that_never_finishes_fails_with_its_seed
- test_a_bad_step_timeout_fails_naming_the_variable[soon]
- test_a_bad_step_timeout_fails_naming_the_variable[0]
- test_a_bad_step_timeout_fails_naming_the_variable[-1]
- test_a_bad_step_timeout_fails_naming_the_variable[nan]
- test_step_timeout_defaults_and_reads_the_environment
- test_a_raising_cleanup_does_not_mask_the_failure_of_the_interleaving
- test_a_raising_cleanup_alone_fails_naming_the_seed
- test_bad_arguments_are_refused[0-steps_a0-steps_b0]
- test_bad_arguments_are_refused[1-steps_a1-steps_b1]
- test_bad_arguments_are_refused[1-steps_a2-steps_b2]

### tests/spikes/test_s_c2_script.py (9)
- test_s_c2_script_reports_names_and_codes_and_deletes_its_pools
- test_s_c2_script_deletes_the_pool_after_an_error[admin_create_user]
- test_s_c2_script_deletes_the_pool_after_an_error[admin_initiate_auth]
- test_s_c2_script_does_not_record_another_error_as_the_outcome
- test_s_c2_script_names_a_pool_it_could_not_delete
- test_s_c2_script_exits_clearly_without_boto3
- test_s_c2_script_exits_clearly_without_credentials
- test_s_c2_script_main_prints_the_error_code_only
- test_s_c2_script_main_uses_timeouts_and_no_retries

### tests/spikes/test_s_v1_script.py (5)
- test_s_v1_script_measures_all_items
- test_s_v1_script_retries_rate_limit
- test_s_v1_script_exits_clearly_without_printing_the_key[-200-VOYAGE_API_KEY is not set]
- test_s_v1_script_exits_clearly_without_printing_the_key[unit-voyage-key-401-HTTP 401]
- test_s_v1_script_hides_the_key_on_transport_error

### tests/spikes/test_spike_result_files.py (2)
- test_s_v1_has_numbers_and_verdict
- test_s_c2_has_claim_names_and_verdict

### tests/test_check_no_litellm.py (5)
- test_real_repo_is_clean
- test_litellm_in_source_fails
- test_allowlisted_paths_pass
- test_litellm_in_dependency_files_fails[backend/poetry.lock]
- test_litellm_in_dependency_files_fails[backend/pyproject.toml]

### tests/test_entrypoint.py (16)
- test_bogus_command_exits_2
- test_incomplete_or_unknown_commands_exit_2[argv0]
- test_incomplete_or_unknown_commands_exit_2[argv1]
- test_incomplete_or_unknown_commands_exit_2[argv2]
- test_incomplete_or_unknown_commands_exit_2[argv3]
- test_api_serves_on_all_interfaces_with_one_process
- test_api_port_comes_from_port_env
- test_invalid_config_exits_nonzero_without_running
- test_migrate_upgrades_to_head_with_the_repo_alembic_ini
- test_invalid_config_logs_field_names_and_types_but_never_values
- test_config_errors_names_model_level_errors_settings
- test_migrate_turns_on_the_unversioned_schema_check
- test_migrate_refuses_a_schema_sql_database_with_one_clear_line
- test_migrate_failure_is_nonzero_and_hides_the_password
- test_redact_removes_raw_and_url_quoted_password
- test_migrate_against_closed_port_fails_fast_without_leaking_password

### tests/test_langfuse_stub.py (32)
- test_ignore_mode_returns_202_and_trace_stays
- test_error_mode_first_500_then_202
- test_error_mode_counts_single_and_batch_calls_together
- test_honour_mode_is_eventually_consistent
- test_honour_mode_default_removes_at_once
- test_get_missing_trace_is_404
- test_single_delete_of_missing_trace_is_404
- test_batch_delete_ignores_unknown_ids
- test_batch_delete_rejects_bad_body_with_400[body0]
- test_batch_delete_rejects_bad_body_with_400[body1]
- test_batch_delete_rejects_bad_body_with_400[body2]
- test_batch_delete_rejects_bad_body_with_400[body3]
- test_batch_delete_rejects_bad_body_with_400[body4]
- test_batch_delete_rejects_bad_body_with_400[body5]
- test_batch_delete_rejects_invalid_json_with_400
- test_bad_or_missing_basic_auth_is_401
- test_unknown_route_is_404
- test_ingestion_creates_traces
- test_ingestion_rejects_bad_body[body0]
- test_ingestion_rejects_bad_body[body1]
- test_ingestion_rejects_bad_body[body2]
- test_ingestion_rejects_invalid_json
- test_accept_status_knob_sets_the_success_code
- test_env_overrides_the_knobs
- test_defaults_without_env
- test_bad_env_value_fails_fast[LANGFUSE_STUB_ACCEPT_STATUS-teapot]
- test_bad_env_value_fails_fast[LANGFUSE_STUB_ACCEPT_STATUS-404]
- test_bad_env_value_fails_fast[LANGFUSE_STUB_DELETE_DELAY_S--1]
- test_bad_env_value_fails_fast[LANGFUSE_STUB_DELETE_DELAY_S-soon]
- test_bad_env_value_fails_fast[LANGFUSE_STUB_ERROR_COUNT--2]
- test_unknown_mode_is_rejected
- test_url_before_start_raises

### tests/test_lifespan.py (2)
- test_lifespan_client_uses_configured_base_url_and_key
- test_lifespan_client_defaults_to_direct_anthropic

### tests/test_logging.py (10)
- test_configure_logging_json
- test_configure_logging_console
- test_json_output_format
- test_contextvars_binding
- test_error_hierarchy
- test_authorization_error_returns_403
- test_unmapped_finadvisor_error_returns_500
- test_unhandled_error_returns_500_generic
- test_request_context_middleware_sets_request_id
- test_request_context_middleware_generates_request_id

### tests/test_migration_guard.py (5)
- test_empty_database_passes
- test_versioned_database_with_baseline_tables_passes
- test_unrelated_tables_without_version_table_pass
- test_schema_sql_database_is_refused_with_the_stamp_command
- test_partial_baseline_without_version_table_is_refused

### tests/test_model_lifecycle.py (23)
- TestCheckModels::test_retired_answer_model_is_a_fatal_problem
- TestCheckModels::test_retired_on_the_retirement_day
- TestCheckModels::test_retiring_soon_is_fatal
- TestCheckModels::test_retiring_model_outside_the_window_is_clean
- TestCheckModels::test_warn_window_is_the_settings_knob
- TestCheckModels::test_warn_window_boundary_is_inclusive
- TestCheckModels::test_default_models_are_clean
- TestCheckModels::test_disabled_fallback_is_still_checked
- TestCheckModels::test_judge_model_is_checked
- TestCheckModels::test_unknown_model_id_is_fatal
- TestCheckModels::test_deprecated_without_retirement_date_warns
- TestCheckModels::test_each_bad_key_is_reported_once
- TestCheckModels::test_negative_warn_days_rejected_at_boot
- TestCli::test_retired_model_exits_1_and_names_the_key
- TestCli::test_default_models_exit_0
- TestCli::test_retiring_soon_exits_1
- TestCli::test_retiring_model_outside_window_exits_0
- TestCli::test_deprecated_without_date_exits_0_but_prints_the_key
- TestCliConfigErrors::test_missing_env_prints_one_line_with_names_and_exits_1
- TestCliConfigErrors::test_invalid_values_are_named_never_printed
- TestCliConfigErrors::test_cross_field_error_names_the_variables
- TestModuleEntryPoint::test_running_as_main_exits_with_the_check_result
- TestLifecycleTableInConfig::test_table_lives_in_config_and_covers_the_default_models

### tests/test_no_hardcoded_models.py (1)
- test_no_hard_coded_claude_model_ids_outside_config

### tests/test_pii.py (9)
- TestRegexRedactor::test_redacts_ssn
- TestRegexRedactor::test_redacts_phone_with_dashes
- TestRegexRedactor::test_redacts_phone_with_parens
- TestRegexRedactor::test_redacts_email
- TestRegexRedactor::test_redacts_account_number
- TestRegexRedactor::test_redacts_multiple_pii_types
- TestRegexRedactor::test_no_pii_returns_unchanged
- TestPIIRedactorMocked::test_dlp_redactor_calls_deidentify
- TestFactory::test_returns_regex_by_default

### tests/test_probes.py (21)
- test_readyz_ok_with_stub_db_and_default_models
- test_readyz_fails_on_retired_model_and_healthz_stays_up
- test_readyz_ok_when_model_only_deprecated
- test_readyz_db_error_leaks_nothing
- test_readyz_503_for_an_unsafe_database_role
- test_readyz_db_timeout_fails_fast
- test_readyz_reports_both_failures
- test_healthz_touches_no_dependency
- test_v2_api_router_is_not_mounted
- test_readiness_timeout_default_and_override
- test_readiness_timeout_must_be_positive[0]
- test_readiness_timeout_must_be_positive[-1]
- test_concurrent_readyz_calls_share_one_db_probe
- test_readyz_result_is_cached_until_ttl_then_probed_again
- test_failing_readyz_result_is_cached_for_the_ttl_too
- test_readiness_cache_lives_on_app_state_not_shared_between_apps
- test_readyz_model_check_uses_utc_today[today0-200]
- test_readyz_model_check_uses_utc_today[today1-503]
- test_utc_today_is_a_utc_date
- test_app_starts_with_retired_model_and_readyz_reports_it
- test_readiness_cache_ttl_default_override_and_bounds

### tests/test_rls.py (6)
- test_scram_verifier_is_salted_and_holds_no_password
- test_scram_verifier_refuses_text_the_server_would_normalise[p\xe4ssword]
- test_scram_verifier_refuses_text_the_server_would_normalise[line\nbreak]
- test_role_statement_carries_the_verifier_not_the_password
- test_migration_names_the_missing_password_variables
- test_settings_refuse_a_placeholder_role_password

### tests/test_service_gate.py (33)
- test_build_database_url_uses_the_settings_keys
- test_build_database_url_port_defaults_to_the_settings_default
- test_build_database_url_is_none_when_a_required_key_is_absent[DB_HOST]
- test_build_database_url_is_none_when_a_required_key_is_absent[DB_NAME]
- test_build_database_url_is_none_when_a_required_key_is_absent[DB_USER]
- test_build_database_url_is_none_when_a_required_key_is_absent[DB_PASSWORD]
- test_build_database_url_is_none_for_a_blank_value
- test_build_database_url_does_not_leak_the_password_when_rendered
- test_require_service_returns_when_reachable
- test_require_service_skips_naming_the_service
- test_require_service_fails_when_services_are_required
- test_partition_items_marks_unmarked_tests_as_unit
- test_partition_items_deselects_live_tests_by_default
- test_partition_items_keeps_live_tests_on_opt_in
- test_greenlet_is_installed
- test_greenlet_and_confluent_kafka_are_pinned_dependencies
- test_unit_and_integration_markers_are_registered
- test_no_hardcoded_database_password_in_tests
- test_integration_tests_fail_when_services_are_required_and_the_db_is_down
- test_integration_tests_skip_naming_postgres_when_services_are_not_required
- test_integration_tests_skip_when_no_database_is_configured
- test_unit_selection_has_no_integration_tests
- test_integration_selection_lists_every_former_requires_db_test
- test_compose_only_tests_are_selected_only_with_kafka_compose
- test_make_deps_up_starts_postgres_kafka_and_migrate
- test_make_wait_timeout_is_a_variable
- test_make_deps_down_removes_containers_and_volumes
- test_make_test_unit_deselects_integration
- test_make_test_integration_requires_services_and_always_tears_down
- test_make_test_integration_defaults_to_the_demo_env_file
- test_make_test_integration_env_file_is_overridable_and_absolute
- test_make_other_targets_default_to_dot_env
- test_demo_env_file_boots_settings_without_real_secrets

### tests/test_settings.py (68)
- TestRequiredKeys::test_valid_env_builds
- TestRequiredKeys::test_missing_key_names_it[ANTHROPIC_API_KEY]
- TestRequiredKeys::test_missing_key_names_it[DB_PASSWORD]
- TestRequiredKeys::test_missing_key_names_it[DB_HOST]
- TestRequiredKeys::test_missing_key_names_it[DB_NAME]
- TestRequiredKeys::test_missing_key_names_it[DB_USER]
- TestRequiredKeys::test_missing_key_names_it[DB_POOL_SIZE]
- TestRequiredKeys::test_missing_key_names_it[DB_STATEMENT_TIMEOUT_MS]
- TestRequiredKeys::test_empty_value_rejected[ANTHROPIC_API_KEY]
- TestRequiredKeys::test_empty_value_rejected[DB_PASSWORD]
- TestRequiredKeys::test_empty_value_rejected[DB_HOST]
- TestRequiredKeys::test_empty_value_rejected[DB_NAME]
- TestRequiredKeys::test_empty_value_rejected[DB_USER]
- TestRequiredKeys::test_placeholder_secret_rejected[REPLACE_ME-ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[REPLACE_ME-DB_PASSWORD]
- TestRequiredKeys::test_placeholder_secret_rejected[changeme-ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[changeme-DB_PASSWORD]
- TestRequiredKeys::test_placeholder_secret_rejected[Change-Me-ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[Change-Me-DB_PASSWORD]
- TestRequiredKeys::test_placeholder_secret_rejected[PLACEHOLDER-ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[PLACEHOLDER-DB_PASSWORD]
- TestRequiredKeys::test_placeholder_secret_rejected[xxx-ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[xxx-DB_PASSWORD]
- TestRequiredKeys::test_placeholder_secret_rejected[ XXX -ANTHROPIC_API_KEY]
- TestRequiredKeys::test_placeholder_secret_rejected[ XXX -DB_PASSWORD]
- TestRequiredKeys::test_env_example_placeholder_rejected_for_every_secret
- TestRequiredKeys::test_short_other_secrets_still_ok
- TestRequiredKeys::test_non_positive_int_rejected[DB_POOL_SIZE]
- TestRequiredKeys::test_non_positive_int_rejected[DB_STATEMENT_TIMEOUT_MS]
- TestRequiredKeys::test_bad_profile_rejected
- TestLangfuse::test_enabled_without_keys_raises
- TestLangfuse::test_disabled_without_keys_ok
- TestLangfuse::test_enabled_with_keys_ok
- TestLangfuse::test_prompt_timeout_default_and_override
- TestModels::test_defaults
- TestModels::test_judge_equal_to_answer_raises
- TestModels::test_validation_error_does_not_echo_secrets
- TestAnthropicBaseUrl::test_accepted[https://api.anthropic.com]
- TestAnthropicBaseUrl::test_accepted[https://egress.example.com/proxy]
- TestAnthropicBaseUrl::test_accepted[http://localhost]
- TestAnthropicBaseUrl::test_accepted[http://localhost:8080]
- TestAnthropicBaseUrl::test_accepted[http://127.0.0.1:9000]
- TestAnthropicBaseUrl::test_accepted[http://[::1]:9000]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[http://example.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[http://api.anthropic.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[http://localhost.evil.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[ftp://localhost]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[api.anthropic.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[https://]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[https://user:s3cret-pw@api.anthropic.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[https://user@api.anthropic.com]
- TestAnthropicBaseUrl::test_rejected_names_var_and_hides_value[http://user:s3cret-pw@localhost]
- TestDsn::test_dsn_shape
- TestDsn::test_dsn_url_encodes_credentials
- TestDsn::test_dsn_for_other_database
- TestNoLeaks::test_repr_and_str_hide_secrets
- TestNoLeaks::test_langfuse_secret_hidden
- TestBootFailure::test_missing_anthropic_key_fails_boot
- test_voyage_key_loaded
- test_unfilled_optional_keys_read_as_unset[REPLACE_ME]
- test_unfilled_optional_keys_read_as_unset[ changeme ]
- test_unfilled_optional_keys_read_as_unset[]
- test_unfilled_optional_keys_read_as_unset[  ]
- test_bad_voyage_key_rejected[key\nsecond-line]
- test_bad_voyage_key_rejected[k\xe9y-value]
- test_voyage_base_url_must_be_https
- TestEngine::test_engine_uses_pool_size_and_statement_timeout
- test_cognito_keys_loaded

### tests/test_tracing.py (37)
- test_sensitive_span_exports_no_input_or_output
- test_non_sensitive_span_records_input_and_output
- test_sensitive_is_the_default
- test_non_sensitive_span_is_masked_before_export
- TestSpanMasker::test_masks_content_attributes
- TestSpanMasker::test_masks_sequences_of_strings
- TestSpanMasker::test_leaves_other_attributes_and_clean_values_alone
- TestSpanMasker::test_value_that_cannot_be_redacted_becomes_redacted
- TestSpanMasker::test_hook_failure_deletes_content_and_never_raises
- TestSpanMasker::test_total_failure_returns_an_empty_result
- TestSpanMasker::test_logs_a_failure_only_once
- test_init_tracing_disabled_returns_none_and_builds_no_client
- test_init_tracing_without_keys_is_a_clean_noop
- test_init_tracing_constructor_failure_returns_none
- test_init_tracing_passes_spike_parameter_names
- test_turn_completes_without_a_tracer
- test_lifespan_boots_without_langfuse_keys
- test_lifespan_initialises_and_shuts_down_the_tracer
- test_turn_survives_a_client_that_raises_on_every_call
- test_turn_survives_observations_that_raise_on_every_call
- test_turn_survives_a_broken_export_pipeline
- test_error_in_a_child_propagates_and_spans_close
- test_turn_records_one_trace_with_children
- test_turn_metadata_carries_env_id
- test_turn_exports_no_message_or_tool_content
- test_wrapper_calls_only_methods_the_sdk_has
- test_traced_marks_an_exception_as_error_and_reraises
- test_traced_tags_the_tenant
- test_traced_root_carries_user_and_metadata
- test_open_span_without_a_tracer_is_a_noop
- test_open_span_with_a_tracer_records
- test_flush_and_shutdown_reach_the_client
- test_prompt_is_none_without_a_tracer
- test_prompt_loaded_from_langfuse
- test_prompt_timeout_comes_from_settings
- test_prompt_falls_back_when_langfuse_fails
- test_langfuse_is_imported_only_in_the_tracing_module

### tests/unit/test_answer_cache_key.py (5)
- test_each_field_changes_key
- test_field_borders_cannot_collide
- test_jurisdictions_are_a_set
- test_as_of_is_a_date_not_an_instant
- test_ttl_setting_defaults_to_a_day_and_must_be_positive

### tests/unit/test_cell_directory.py (8)
- test_signature_checked[directory.json]
- test_signature_checked[directory.pub]
- test_signature_checked[directory.sig]
- test_signature_checked[None]
- test_missing_file_is_invalid
- test_sign_script_writes_the_public_key_and_signature_only
- test_unknown_running_cell_refuses_startup
- test_cached_principal_of_another_cell_gets_421

### tests/unit/test_cognito_jwt.py (57)
- test_valid_token_passes
- test_wrong_iss_rejected
- test_wrong_aud_rejected
- test_aud_list_rejected
- test_wrong_token_use_rejected
- test_access_token_rejected
- test_expired_rejected
- test_iat_ahead_of_the_api_clock_passes_and_exp_still_counts
- test_missing_claim_rejected[exp]
- test_missing_claim_rejected[iss]
- test_missing_claim_rejected[aud]
- test_missing_claim_rejected[sub]
- test_missing_claim_rejected[token_use]
- test_empty_sub_rejected
- test_missing_or_bad_tenant_rejected[None]
- test_missing_or_bad_tenant_rejected[]
- test_missing_or_bad_tenant_rejected[not-a-uuid]
- test_missing_or_bad_tenant_rejected[7]
- test_alg_none_rejected
- test_alg_hs256_with_public_key_rejected
- test_alg_other_than_rs256_rejected_even_with_the_right_key
- test_bad_signature_rejected
- test_malformed_token_rejected_without_a_fetch[]
- test_malformed_token_rejected_without_a_fetch[garbage]
- test_malformed_token_rejected_without_a_fetch[a.b.c]
- test_malformed_token_rejected_without_a_fetch[<jwt>]
- test_unknown_kid_refreshes_jwks
- test_random_kids_do_not_fetch_per_request
- test_concurrent_unknown_kid_fetches_once
- test_known_kid_uses_the_cache_until_its_lifespan_ends
- test_failed_refresh_keeps_the_last_good_keys_for_one_hour
- test_unreachable_jwks_without_keys_is_unavailable[error0]
- test_unreachable_jwks_without_keys_is_unavailable[error1]
- test_unreachable_jwks_without_keys_is_unavailable[error2]
- test_a_transient_fetch_error_is_retried
- test_a_jwks_without_rsa_keys_keeps_the_good_ones[payload0]
- test_a_jwks_without_rsa_keys_keeps_the_good_ones[payload1]
- test_refused_connection_is_unavailable
- test_a_usable_cached_key_does_not_wait_for_a_running_refresh
- test_a_key_past_the_stale_limit_waits_for_the_refresh
- test_fetch_runs_off_the_event_loop
- test_hanging_fetch_is_cut_off
- test_issuer_and_jwks_url_are_derived
- test_bad_auth_settings_are_refused[COGNITO_APP_CLIENT_ID-]
- test_bad_auth_settings_are_refused[COGNITO_REGION-evil.example/]
- test_bad_auth_settings_are_refused[COGNITO_USER_POOL_ID-pool/../x]
- test_bad_auth_settings_are_refused[COGNITO_JWKS_URL-http://jwks.example.com/keys]
- test_bad_auth_settings_are_refused[COGNITO_JWKS_URL-file:///etc/passwd]
- test_bad_auth_settings_are_refused[JWKS_STALE_TTL_S-10]
- test_principal_cache_expires_and_is_bounded
- test_principal_cache_ttl_comes_from_settings
- test_missing_or_bad_credentials_are_401[headers0]
- test_missing_or_bad_credentials_are_401[headers1]
- test_missing_or_bad_credentials_are_401[headers2]
- test_unreachable_jwks_is_503
- test_unconfigured_auth_is_503
- test_logs_name_the_caller_by_tenant_and_user_hash_only

### tests/unit/test_dump_policy_roles.py (1)
- test_dump_ignores_the_order_of_policy_roles_only

### tests/unit/test_fit_gate.py (18)
- test_fit_meets_precision
- test_fit_maximises_answered_recall
- test_fit_fails_without_a_precise_point[items0-zero refusals]
- test_fit_fails_without_a_precise_point[items1-no grid point]
- test_check_fails_when_thresholds_refuse_nothing
- test_items_the_thresholds_do_not_decide_are_not_refusals[no-candidates]
- test_items_the_thresholds_do_not_decide_are_not_refusals[no-scores]
- test_items_the_thresholds_do_not_decide_are_not_refusals[partly-scored]
- test_undecided_items_are_not_counted[no-candidates]
- test_undecided_items_are_not_counted[no-scores]
- test_undecided_items_are_not_counted[partly-scored]
- test_check_fails_on_weak_thresholds[0.0-0.0-zero refusals]
- test_check_fails_on_weak_thresholds[0.875-0.0-below]
- test_check_fails_when_the_set_changed
- test_bad_set_fails_cleanly[not json]
- test_bad_set_fails_cleanly[{"demo": true, "note": "DEMO", "rerank_model": "r", "items": []}]
- test_bad_set_fails_cleanly[{"demo": true, "note": "DEMO", "rerank_model": "r", "items": [{"id": "a", "question": "q", "answerable": false, "rerank_scores": []}]}]
- test_committed_thresholds_pass_the_check

### tests/unit/test_gate.py (31)
- test_refuse_and_answer_cases
- test_boundaries[scores0-True]
- test_boundaries[scores1-False]
- test_boundaries[scores2-False]
- test_boundaries[scores3-False]
- test_boundaries[scores4-True]
- test_boundaries[scores5-True]
- test_boundaries[scores6-False]
- test_boundaries[scores7-False]
- test_degraded_and_empty
- test_partly_missing_rerank_scores_refuse[scores0]
- test_partly_missing_rerank_scores_refuse[scores1]
- test_partly_missing_rerank_scores_refuse[scores2]
- test_partly_missing_rerank_scores_refuse[scores3]
- test_partly_missing_rerank_scores_refuse[scores4]
- test_partly_missing_rerank_scores_refuse[scores5]
- test_committed_config_loads_and_is_labelled_demo
- test_env_overrides_the_file
- test_gate_without_config_uses_file_and_env
- test_bad_env_value_fails_at_load[GATE_SCORE_MIN-high]
- test_bad_env_value_fails_at_load[GATE_SCORE_MIN-1.5]
- test_bad_env_value_fails_at_load[GATE_SCORE_MIN-nan]
- test_bad_env_value_fails_at_load[GATE_GAP_MIN--0.1]
- test_bad_env_value_fails_at_load[GATE_GAP_MIN-]
- test_bad_env_value_fails_at_load[RERANK_MODEL- ]
- test_bad_file_fails_at_load[None]
- test_bad_file_fails_at_load[not json]
- test_bad_file_fails_at_load[{}]
- test_bad_file_fails_at_load[{"GATE_SCORE_MIN": 7, "GATE_GAP_MIN": 0.25, "rerank_model": "rerank-3-lite", "fitted_on": "sha256:unit", "demo_set": true, "precision": 1.0, "date": "2026-12-24"}]
- test_stale_thresholds_detected
- test_release_check_fails_on_bad_config_or_file

### tests/unit/test_generations_sql.py (14)
- test_owner_sql_refuses[0-voyage-4-1024]
- test_owner_sql_refuses[32768-voyage-4-1024]
- test_owner_sql_refuses[2; DROP TABLE chunks-voyage-4-1024]
- test_owner_sql_refuses[True-voyage-4-1024]
- test_owner_sql_refuses[2-x', 1, 'active') ---1024]
- test_owner_sql_refuses[2--1024]
- test_owner_sql_refuses[2-voyage-4-1024]
- test_owner_sql_refuses_a_bad_lock_timeout[0]
- test_owner_sql_refuses_a_bad_lock_timeout[-1]
- test_owner_sql_refuses_a_bad_lock_timeout[True]
- test_owner_sql_refuses_a_bad_lock_timeout[2000]
- test_owner_sql_refuses_a_bad_lock_timeout[1ms'; DROP TABLE chunks; --]
- test_owner_sql_takes_a_lock_timeout
- test_owner_sql_inlines_the_checked_values

### tests/unit/test_ids.py (15)
- test_prefix_and_sortable
- test_ids_are_monotonic_across_threads
- test_uuid_round_trip_keeps_the_128_bits_and_the_order
- test_malformed_ids_are_refused[]
- test_malformed_ids_are_refused[01ARZ3NDEKTSV4RRFFQ69G5FAV]
- test_malformed_ids_are_refused[_01ARZ3NDEKTSV4RRFFQ69G5FAV]
- test_malformed_ids_are_refused[USE1_01ARZ3NDEKTSV4RRFFQ69G5FAV]
- test_malformed_ids_are_refused[use1_a_01ARZ3NDEKTSV4RRFFQ69G5FAV]
- test_malformed_ids_are_refused[use1-a_01ARZ3NDEKTSV4RRFFQ69G5FA]
- test_malformed_ids_are_refused[use1-a_01ARZ3NDEKTSV4RRFFQ69G5FAV0]
- test_malformed_ids_are_refused[use1-a_01ARZ3NDEKTSV4RRFFQ69G5FAV\n]
- test_malformed_ids_are_refused[use1-a_01arz3ndektsv4rrffq69g5fav]
- test_malformed_ids_are_refused[use1-a_01ARZ3NDEKTSV4RRFFQ69G5FAU]
- test_malformed_ids_are_refused[use1-a_81ARZ3NDEKTSV4RRFFQ69G5FAV]
- test_malformed_cell_id_is_refused

### tests/unit/test_passage_schema.py (1)
- test_schema_frozen

### tests/unit/test_rerank.py (36)
- test_top6_by_score
- test_timeout_falls_back_to_rrf
- test_http_errors_fall_back_no_retry
- test_fewer_than_six
- test_replay_makes_no_live_calls
- test_empty_list_makes_no_call
- test_equal_scores_keep_rrf_order_and_top_n_knob
- test_top_n_below_six_is_rejected
- test_degraded_input_stays_degraded
- test_invalid_reply_falls_back[<html>]
- test_invalid_reply_falls_back[body1]
- test_invalid_reply_falls_back[body2]
- test_invalid_reply_falls_back[body3]
- test_invalid_reply_falls_back[body4]
- test_invalid_reply_falls_back[body5]
- test_invalid_reply_falls_back[body6]
- test_invalid_reply_falls_back[body7]
- test_invalid_reply_falls_back[body8]
- test_invalid_reply_falls_back[body9]
- test_invalid_reply_falls_back[body10]
- test_invalid_reply_falls_back[body11]
- test_invalid_reply_falls_back[body12]
- test_invalid_reply_falls_back[body13]
- test_invalid_reply_falls_back[body14]
- test_invalid_reply_falls_back[body15]
- test_invalid_reply_falls_back[body16]
- test_invalid_reply_falls_back[body17]
- test_invalid_reply_falls_back[body18]
- test_no_key_falls_back_without_a_call
- test_other_status_falls_back[400]
- test_other_status_falls_back[401]
- test_transport_error_falls_back_no_retry
- test_programming_error_and_cancel_are_not_caught
- test_spend_callback_runs_before_validation
- test_no_query_document_or_key_in_logs
- test_gate_accepts_both_result_kinds

### tests/unit/test_retrieval_static.py (1)
- test_every_sql_has_valid_range

### tests/unit/test_voyage_embed.py (30)
- test_cache_hit_skips_call
- test_dim_mismatch_raises
- test_retry_then_unavailable
- test_query_not_cached
- test_request_shape_batches_and_spend
- test_empty_input_makes_no_call
- test_other_status_not_retried[400]
- test_other_status_not_retried[401]
- test_other_status_not_retried[302]
- test_transport_error_retried_then_unavailable[ConnectError]
- test_transport_error_retried_then_unavailable[ReadTimeout]
- test_query_deadline_covers_the_whole_call
- test_query_deadline_spans_batches
- test_bad_response_is_unavailable[<html>]
- test_bad_response_is_unavailable[{}]
- test_bad_response_is_unavailable[{"data": [], "usage": {"total_tokens": 1}}]
- test_bad_response_is_unavailable[{"data": [{"index": 1, "embedding": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]}], "usage": {"total_tokens": 1}}]
- test_corrupt_cache_entry_is_reembedded[short]
- test_corrupt_cache_entry_is_reembedded[string]
- test_corrupt_cache_entry_is_reembedded[strings]
- test_corrupt_cache_entry_is_reembedded[nan]
- test_corrupt_cache_entry_is_reembedded[bools]
- test_corrupt_cache_entry_is_reembedded[huge-int]
- test_undecodable_body_retried_then_unavailable[200]
- test_undecodable_body_retried_then_unavailable[503]
- test_spend_recorded_when_vectors_are_rejected
- test_cached_per_batch
- test_cache_failure_keeps_the_embedding
- test_missing_key_is_unavailable_without_a_call
- test_key_not_leaked

