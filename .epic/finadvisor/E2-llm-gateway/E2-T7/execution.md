# E2-T7 execution

## Tests written

sha: 3320d261bb8ce261e275f30f1cee3da2bb00e318 (paths under `backend/tests/`)

| Test | Criterion | Failure seen |
|---|---|---|
| `llm_gateway/test_prices.py::test_answered_request_cost`, `::test_cache_write_price` | 1 | collection: `ImportError: cannot import name 'meter' from 'src.llm_gateway'` |
| `::test_every_model` (4 rows), `::test_cached_and_written_above_input` | 1 | same |
| `::test_unpriced_model_billed_as_sol` | 7 | same |
| `llm_gateway/test_transport_ledger.py::test_stream_and_post_json_append` | 2 | collection: same `ImportError` |
| `::test_interrupted_stream_upper_bound` | 3 | same |
| `::test_ids_from_contextvars` | 4 | same |
| `::test_append_failure_does_not_fail_call`, `::test_hanging_ledger_does_not_delay_call` | 5 | same |
| `::test_retry_gives_one_row_per_2xx` (3), `::test_cancel_while_reading_keeps_one_row` (2), `::test_cancel_during_append_keeps_one_row` (2) | 2, 3 | same |
| `::test_consumer_closes_keeps_one_row` (2), `::test_close_failure_still_appends`, `::test_usage_read_across_chunk_boundaries` (2) | 2, 3 | same |
| `::test_unreadable_chunk_is_estimated`, `::test_post_json_without_usage_is_estimated` (9), `::test_no_row_for_error_status` (6) | 3 | same |
| `llm_gateway/test_cassettes.py::test_all_replay_offline` (7) | 6 | `TypeError: KongTransport.__init__() takes 3 positional arguments but 4 were given` |
| `integration/test_llm_ledger.py::test_append_new_columns` | 4 | `ModuleNotFoundError: No module named 'src.llm_gateway.meter'` |
| `integration/test_llm_ledger.py::test_backfill_as_owner` | 4 | `UndefinedColumnError: column "month" does not exist` |

Changed tests that now fail for the same missing behaviour:
- `test_payload.py`, `test_retry.py`, `test_parser.py` (through `support.gateway_over`), `test_llm_gateway_stub_kong.py`: constructor `TypeError`.
- `test_migrations.py`, `test_v3_schema.py`: head `['0006'] == ['0007']`, missing columns. `test_leak_matrix.py`: no column `month`.
- `test_service_gate.py` (3 tests): collection fails on the missing `meter` module.

Runs: `tests/llm_gateway tests/test_service_gate.py tests/test_no_hardcoded_models.py`: 137 failed, 39 passed, 2 collection
errors. Integration files above: failures as listed. `ruff check tests` and `ruff format --check tests` pass.
`grep -ril 'authorization\|api-key' backend/tests/fixtures/cassettes` prints nothing.

Checked against today's gateway: the events of all seven cassettes, and of the gzip, chunk-split, bad-chunk and
failing-close streams. Not run: the bodies of `test_prices.py` and `test_transport_ledger.py` (they cannot import yet).

Names the tests rely on (all from plan.md): `meter.log`, `meter.cost_usd`, `meter.Ledger`, `prices.PRICES`,
`transport.log`, `LEDGER_WAIT_S`, `LEDGER_WRITE_LIMIT_S`, `KongTransport._writes`; `Ledger.append` is called with all
ten arguments as keywords, `None` included.

Left to the editor: `src/`, migration 0007, `check_compose.sh` and `check_image.sh` pins, the hardcoded-models
exemption for `prices.py`, docs.
