# E2-T7 research check (attempt 1)

verdict: PASS

Base: worktree at `79f2f17`. Probes ran on scratchpad copies (`/private/tmp/claude-501/s/498598513722/scratchpad/probe/`) with a
venv installed from `poetry.lock` and a throwaway `pgvector/pgvector:0.8.5-pg17` container (stopped). The worktree was not edited.

## Criteria

| # | code fact | file to change | test (research.md line) | result |
|---|---|---|---|---|
| 1 | nothing prices today | `prices.py`, `meter.py` | `test_prices.py`, three fixed names (178) | covered |
| 2 | transport reads no usage (`transport.py:28-42`) | `transport.py`, `gateway.py:66` | `test_stream_and_post_json_append` (179) | covered |
| 3 | `gateway.py:135-141`, `types.py:78` = 1200 | `transport.py`, interrupted cassette | `test_interrupted_stream_upper_bound` (180) | covered |
| 4 | `0002:250-259`, head 0006, `logging.py`, `principal.py:128-132` | `0007`, `meter.Ledger` | `test_append_new_columns`, `test_ids_from_contextvars` (181-182) | covered |
| 5 | no ledger today | `transport.py`, `FakeLedger` in `support.py` | `test_append_failure_does_not_fail_call` (183) | covered |
| 6 | `http_replay.py` loader and `ReplaySession` | seven cassettes, `docs/testing.md` | `test_all_replay_offline` (184) | covered |
| 7 | nothing today | `meter.py`, `prices.py` | `test_unpriced_model_billed_as_sol` (185) | covered |

## Claims

| claim or check | result | evidence |
|---|---|---|
| (a) `response.stream` holds undecoded bytes; `aiter_bytes` decoded; `aread` goes through it | true | `httpx/_models.py:978-1000` (0.28.1); `_client.py:120-122` |
| (a) a tap on `response.aiter_bytes` sees usage | probed, true | respx replay through `build_http_client()`, `MockTransport` with async-gen, bytes and gzip content, and a real gzip socket: all saw `usage` |
| (a) `asyncio.wait` leaves the task running | probed, true | wait timeout, `task.cancel`, a second cancel and an anyio scope cancel: the task was not cancelled and finished each time; `tasks.py:447-449,545-556` |
| (a) one row per exit path | probed on a stub of the design, true | full, `aclose` after delta, after done, cancel while reading, anyio cancel, hanging ledger, break without `aclose`: exactly 1 row each |
| (a) mypy needs `# type: ignore[method-assign]` | probed, true | without it `error: Cannot assign to a method`; with it `mypy src/` is clean |
| (b) retries, rows per 2xx response | true | `gateway.py:63-98` |
| (c) non-stream body is read inside `send` | true | `_client.py:1635-1643` |
| (c) ticket lines of E2-T8:25, E2-T9:26, E2-T13:42 | true | opened; each says what is quoted |
| (d) grants, policies, no GUC needed | probed, true | `0003:81,:239-240`; insert and read as `fa_app` with NULL and set `tenant_id` |
| (d) pool 30 s, connect 60 s, engine passes only `statement_timeout` | true | `pool/impl.py:76`, `connection.py:2090`, `src/db/session.py:8-20` |
| (f) costs 0.00839 and 0.01055 | probed, true | `Decimal` sum then `scaleb(-6)`; one embedding token is `2E-8` |
| (f) asyncpg types, str date fails, int4 overflow fails | probed, true | `Decimal`, UUID, `date`, UTC `ts` read back; str `month` and `2**31` raise `DBAPIError` |
| FORCE RLS: owner UPDATE changes 0 rows, SET NOT NULL fails | probed, true | as `fa_owner`: `UPDATE 0`, then `column "month" ... contains null values` |
| NO FORCE / UPDATE / FORCE in one transaction | probed, true | proposed 0007 as `fa_owner`: upgrade, downgrade, upgrade all rc 0; `2026-11-30 23:30-02` gave `2026-12-01`; FORCE on |
| (e) greps, hits missing from "Files to change" | none | re-run; the extra hits (`test_import_rules.py:74`, `test_types.py`, spikes, `test_entrypoint.py:177`, downgrades, README) need no change |
| Files and guards complete | probed, true | research design and its listed edits applied as stubs: 815 unit and 120 integration pass (baseline 815 and 118), ruff failures only from stub formatting, `tests/ci` and `tests/kong` pass |
| `grep -il` on the cassette directory without `-r` reads nothing | probed, true | `grep: dir: Is a directory` |
| Arch quotes (09#95, 09#99, 05#53, 05#54, 12#122, 12#124, 09#92) | true | opened; none under a Superseded heading (09.11) |
| Dependencies on `origin/master` | true | `llm_gateway/` present, head migration `0006_drop_answer_cache.py` |
| Decisions 1-5 against the ticket, E2-T8, E2-T9, E2-T13 | no contradiction | Decision 1 has a follow-up (note 1); Decisions 2-5 add marked choices where the ticket is silent or its assumption breaks |

## Notes for the plan (not failures)

1. Decision 1 leaves a window: the row may not exist when the call returns (probed: hanging ledger returns after 104 ms with 0
   rows; an anyio cancel returns with 0 rows). The E2-T13 ticket does not say to await `_writes`, and `settle` sums the ledger.
   Write this into `decision.md` for E2-T13, or a slow write is never counted in `used_usd`. `_writes` is private and
   `budget.py` has no transport handle, so T13 needs a drain method and that handle.
2. `research.md` wins over the parts, and two part statements are stale: the `transport.md` design block (`asyncio.shield`,
   `send(stream=True)`, 2 s) and `callers-and-tests.md` trap 3 (`{"data":[1]}` appends nothing; under Decision 2 it appends one
   `estimated` row).
3. The venv named in `research.md` has the cited library versions but lacks `boto3`, `valkey` and `moto` (17 collection errors).
   Run `poetry install --with dev` in the worktree before testing.

## Not probed

- Real OpenAI and Kong usage chunk, and whether `prompt_tokens` includes cache writes: no key (marked in the research).
- The 5 s limit against an unreachable database host: nothing in the criteria depends on it.
- `check_compose.sh`, `check_image.sh`: need image builds; their change is the head string only.
- OpenAI price page not re-fetched: the ticket fixes the numbers and arch 12.3 agrees.

## Missing

none
