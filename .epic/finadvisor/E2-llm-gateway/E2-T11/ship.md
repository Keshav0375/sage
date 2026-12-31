---
result: "fail"
failure: "ci-backend-gate: checks failed: backend-gate, backend-integration"
sha: "88d58d92d558c905397ebb3e2a2932748510e5d9"
---
# E2-T11 ship

ci-backend-gate: checks failed: backend-gate, backend-integration

## backend-gate (FAILURE)
https://github.com/Keshav0375/FinAdvisor/actions/runs/52881646933/job/163713620549
```
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:41.0935377Z tests/integration/test_v3_schema.py::test_all_tables_exist PASSED        [ 89%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:42.3105851Z tests/integration/test_v3_schema.py::test_keys_checks_and_defaults PASSED [ 89%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:43.3015604Z tests/integration/test_v3_schema.py::test_hnsw_and_gin_indexes PASSED    [ 90%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:44.2593047Z tests/integration/test_v3_schema.py::test_bitemporal_constraints PASSED  [ 91%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:45.2335085Z tests/integration/test_v3_schema.py::test_fk_starts_with_tenant_id PASSED [ 91%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:48.7313578Z tests/integration/test_v3_schema.py::test_migration_roundtrip PASSED     [ 92%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:50.1880465Z tests/integration/test_wrong_cell.py::test_421_with_empty_query_log PASSED [ 93%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:51.3043090Z tests/integration/test_wrong_cell.py::test_home_cell_passes PASSED       [ 93%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:53.0272937Z tests/test_migrations.py::test_migrate_on_empty_database_reaches_head_and_is_idempotent PASSED [ 94%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:53.8708143Z tests/test_migrations.py::test_migrate_failure_names_the_revision_and_sqlstate PASSED [ 95%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:54.9519901Z tests/test_migrations.py::test_migrated_schema_is_identical_to_schema_sql PASSED [ 95%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:55.8223459Z tests/test_migrations.py::test_migrate_refuses_a_schema_sql_database_and_never_stamps PASSED [ 96%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:58.7131974Z tests/test_migrations.py::test_stamp_then_migrate_adopts_a_schema_sql_database PASSED [ 97%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:00.3844139Z tests/test_migrations.py::test_downgrade_to_base_leaves_only_alembic_version PASSED [ 97%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:04.5617643Z tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip PASSED [ 98%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:04.6095614Z tests/test_probes_integration.py::test_readyz_200_against_real_postgres PASSED [ 99%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455395Z tests/test_probes_integration.py::test_readyz_503_within_5s_on_closed_port PASSED [100%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455746Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455854Z =================================== FAILURES ===================================
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456141Z _____________________________ test_meta_message_id _____________________________
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456322Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456326Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456457Z The above exception was the direct cause of the following exception:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456643Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456682Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456824Z During handling of the above exception, another exception occurred:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457074Z Timeout connecting to server
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457186Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457304Z During handling of the above exception, another exception occurred:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457553Z Valkey not reachable: TimeoutError
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457794Z ========== 1 failed, 148 passed, 980 deselected in 203.42s (0:03:23) ===========
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:06.2772768Z ##[error]Process completed with exit code 1.
backend-gate	Gate	﻿2026-12-31T01:55:17.2130075Z ##[group]Run python3 .github/scripts/ci_gate.py results
backend-gate	Gate	2026-12-31T01:55:17.2130642Z ^[[36;1mpython3 .github/scripts/ci_gate.py results^[[0m
backend-gate	Gate	2026-12-31T01:55:17.5874403Z shell: /usr/bin/bash -e {0}
backend-gate	Gate	2026-12-31T01:55:17.5874740Z env:
backend-gate	Gate	2026-12-31T01:55:17.5875009Z   PYTHON_VERSION: 3.12
backend-gate	Gate	2026-12-31T01:55:17.5875277Z   POETRY_VERSION: 2.1.2
backend-gate	Gate	2026-12-31T01:55:17.5876019Z   NEEDS: {
backend-gate	Gate	  "backend-static": {
backend-gate	Gate	    "result": "success",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-unit": {
backend-gate	Gate	    "result": "success",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-integration": {
backend-gate	Gate	    "result": "failure",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-coverage": {
backend-gate	Gate	    "result": "skipped",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  }
backend-gate	Gate	}
backend-gate	Gate	2026-12-31T01:55:17.5876766Z ##[endgroup]
backend-gate	Gate	2026-12-31T01:55:17.6119854Z backend-integration: failure
backend-gate	Gate	2026-12-31T01:55:17.6120403Z backend-coverage: skipped
backend-gate	Gate	2026-12-31T01:55:17.6159231Z ##[error]Process completed with exit code 1.
```

## backend-integration (FAILURE)
https://github.com/Keshav0375/FinAdvisor/actions/runs/52881646933/job/163711577026
```
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:41.0935377Z tests/integration/test_v3_schema.py::test_all_tables_exist PASSED        [ 89%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:42.3105851Z tests/integration/test_v3_schema.py::test_keys_checks_and_defaults PASSED [ 89%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:43.3015604Z tests/integration/test_v3_schema.py::test_hnsw_and_gin_indexes PASSED    [ 90%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:44.2593047Z tests/integration/test_v3_schema.py::test_bitemporal_constraints PASSED  [ 91%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:45.2335085Z tests/integration/test_v3_schema.py::test_fk_starts_with_tenant_id PASSED [ 91%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:48.7313578Z tests/integration/test_v3_schema.py::test_migration_roundtrip PASSED     [ 92%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:50.1880465Z tests/integration/test_wrong_cell.py::test_421_with_empty_query_log PASSED [ 93%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:51.3043090Z tests/integration/test_wrong_cell.py::test_home_cell_passes PASSED       [ 93%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:53.0272937Z tests/test_migrations.py::test_migrate_on_empty_database_reaches_head_and_is_idempotent PASSED [ 94%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:53.8708143Z tests/test_migrations.py::test_migrate_failure_names_the_revision_and_sqlstate PASSED [ 95%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:54.9519901Z tests/test_migrations.py::test_migrated_schema_is_identical_to_schema_sql PASSED [ 95%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:55.8223459Z tests/test_migrations.py::test_migrate_refuses_a_schema_sql_database_and_never_stamps PASSED [ 96%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:54:58.7131974Z tests/test_migrations.py::test_stamp_then_migrate_adopts_a_schema_sql_database PASSED [ 97%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:00.3844139Z tests/test_migrations.py::test_downgrade_to_base_leaves_only_alembic_version PASSED [ 97%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:04.5617643Z tests/test_migrations.py::test_answer_cache_dropped_and_roundtrip PASSED [ 98%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:04.6095614Z tests/test_probes_integration.py::test_readyz_200_against_real_postgres PASSED [ 99%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455395Z tests/test_probes_integration.py::test_readyz_503_within_5s_on_closed_port PASSED [100%]
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455746Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4455854Z =================================== FAILURES ===================================
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456141Z _____________________________ test_meta_message_id _____________________________
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456322Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456326Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456457Z The above exception was the direct cause of the following exception:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456643Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456682Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4456824Z During handling of the above exception, another exception occurred:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457074Z Timeout connecting to server
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457186Z 
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457304Z During handling of the above exception, another exception occurred:
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457553Z Valkey not reachable: TimeoutError
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:05.4457794Z ========== 1 failed, 148 passed, 980 deselected in 203.42s (0:03:23) ===========
backend-integration	Integration tests (Postgres, Kafka, Valkey)	2026-12-31T01:55:06.2772768Z ##[error]Process completed with exit code 1.
backend-gate	Gate	﻿2026-12-31T01:55:17.2130075Z ##[group]Run python3 .github/scripts/ci_gate.py results
backend-gate	Gate	2026-12-31T01:55:17.2130642Z ^[[36;1mpython3 .github/scripts/ci_gate.py results^[[0m
backend-gate	Gate	2026-12-31T01:55:17.5874403Z shell: /usr/bin/bash -e {0}
backend-gate	Gate	2026-12-31T01:55:17.5874740Z env:
backend-gate	Gate	2026-12-31T01:55:17.5875009Z   PYTHON_VERSION: 3.12
backend-gate	Gate	2026-12-31T01:55:17.5875277Z   POETRY_VERSION: 2.1.2
backend-gate	Gate	2026-12-31T01:55:17.5876019Z   NEEDS: {
backend-gate	Gate	  "backend-static": {
backend-gate	Gate	    "result": "success",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-unit": {
backend-gate	Gate	    "result": "success",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-integration": {
backend-gate	Gate	    "result": "failure",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  },
backend-gate	Gate	  "backend-coverage": {
backend-gate	Gate	    "result": "skipped",
backend-gate	Gate	    "outputs": {}
backend-gate	Gate	  }
backend-gate	Gate	}
backend-gate	Gate	2026-12-31T01:55:17.5876766Z ##[endgroup]
backend-gate	Gate	2026-12-31T01:55:17.6119854Z backend-integration: failure
backend-gate	Gate	2026-12-31T01:55:17.6120403Z backend-coverage: skipped
backend-gate	Gate	2026-12-31T01:55:17.6159231Z ##[error]Process completed with exit code 1.
```
