# E2 LLM gateway: execution plan

Base `origin/master` `dbd52461`. All 17 tickets are open. The engine does not wait for a whole wave; the waves show the expected run with `order` and the exclusions below.

## Waves

| Wave | Tickets | Why |
|---|---|---|
| 1 | E2-T1, E2-T3 | No dependencies. T1 is the spike that blocks the most; T3 splits CI, which T4, T5 and T10 build on. |
| 2 | E2-T2, E2-T10 | T2 (spike) needs T1. T10 needs only T3 and runs here, early: it cannot run beside T4 to T9, and T2 is the last chance to overlap it. |
| 3 | E2-T5, E2-T4 | T5 needs both spikes and T3, and waits for T10 (compose). T4 waits for T10 (CI, lock file) and may run beside T5. |
| 4 | E2-T6 | Freezes the gateway interface on T5's routes. Waits for T4 (CI file, lock file). |
| 5 | E2-T7 | Cost meter on T6; migration. |
| 6 | E2-T8 | Embeddings on T7's ledger; migration. |
| 7 | E2-T9, E2-T15 | T9 needs T8. T15 needs T5 and T7, and is held back while T8 runs. |
| 8 | E2-T11 | Answer workflow and SSE; needs T6, T9, T10. Waits for T15 (gateway.py). |
| 9 | E2-T14 | Starts the longest chain left (T14, T16, T17). |
| 10 | E2-T16 | Needs T14. |
| 11 | E2-T17 | Needs T16; migration. |
| 12 | E2-T13 | Alone: shares files with T12, T14, T16, T17. High risk, so before T12. |
| 13 | E2-T12 | Alone, for the same reason. |

Critical path: T1, T2, T5, T6, T7, T8, T9, T11, T14, T16, T17, then T13 and T12 one at a time.

## Not together

| Pair | Shared file |
|---|---|
| T4, T6 | `.github/workflows/ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T10 | `ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T11 | `backend/pyproject.toml`, `backend/poetry.lock` |
| T5, T10 | `docker-compose.yml`, `tests/compose/check_compose.sh` |
| T6, T10 | `docker-compose.yml`, `ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T7, T10 | `backend/migrations/versions/`, `test_leak_matrix.py`, `test_v3_schema.py` |
| T8, T10 | `backend/migrations/versions/`, `docker-compose.yml`, `test_v3_schema.py` |
| T9, T10 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T8, T15 | `docker-compose.yml` (`kong` env), `backend/tests/test_settings.py` (`KONG_ONLY_KEYS`) |
| T11, T15 | `backend/src/llm_gateway/gateway.py` |
| T12, T13 | `llm_gateway/transport.py`, `docker-compose.yml`, `backend/src/config.py` |
| T12, T14 | `backend/src/api/chat.py`, `docker-compose.yml` |
| T12, T15 | `llm_gateway/gateway.py`, `transport.py` |
| T12, T16 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T12, T17 | `backend/src/chat_pipeline/pipeline.py` |
| T13, T14 | `docker-compose.yml`, `backend/tests/integration/test_chat.py` |
| T13, T15 | `llm_gateway/transport.py` |
| T13, T16 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T13, T17 | `backend/migrations/versions/`, `test_v3_schema.py` |

Migrations (T7, T8, T10, T13, T17): no two can run at once. T7-T10, T8-T10 and T13-T17 are held apart above; the other seven pairs are ordered by `depends_on`.

## Spikes

| Spike | Can change | What |
|---|---|---|
| E2-T1 (S-K1, Kong egress) | T5, T6, T7, T8, T9, T12, T15 | route form, body size, key reference; passed fields and `model`; cache-write tokens; embeddings route; `response_format`; `x-ratelimit-*` headers; plugin loading and usage. Fallback D4. |
| E2-T2 (S-L1, S-E1) | T5, T6, T8, T9, T12 | rate limit, schema form and quote length, embed time limit, second rerank call, limits. D5: a stub result changes nothing. |

Both spikes are already ancestors of every ticket they can change. Re-plan after T1 if any chat-route check fails.

## Decisions

- `depends_on` is copied from the ticket files. No edge added; epico has no `extra_depends_on`.
- `not_together_with` is copied from epico's json block. No pair added or dropped.
- T10 is before T5 and T4 in `order`, so it takes the free slot when they become ready together. It cannot overlap T4 to T9, so going early adds no time.
- T15 starts beside T9 and can delay T11 if it runs longer. No edge was added to push it later: T11 uses nothing that T15 creates.
- T4 and T5 run together although both may edit `tests/ci/test_ci_workflow.py` (separate assertions); ship.py merges master first and the executor fixes a conflict.

## Engine input

```json
{"order": ["E2-T1", "E2-T2", "E2-T3", "E2-T10", "E2-T5", "E2-T4", "E2-T6", "E2-T7", "E2-T8", "E2-T9", "E2-T15", "E2-T11", "E2-T14", "E2-T16", "E2-T17", "E2-T13", "E2-T12"],
 "tickets": {"E2-T1": {"depends_on": [], "not_together_with": []},
             "E2-T2": {"depends_on": ["E2-T1"], "not_together_with": []},
             "E2-T3": {"depends_on": [], "not_together_with": []},
             "E2-T4": {"depends_on": ["E2-T3"], "not_together_with": ["E2-T6", "E2-T10", "E2-T11"]},
             "E2-T5": {"depends_on": ["E2-T1", "E2-T2", "E2-T3"], "not_together_with": ["E2-T10"]},
             "E2-T6": {"depends_on": ["E2-T2", "E2-T5"], "not_together_with": ["E2-T4", "E2-T10"]},
             "E2-T7": {"depends_on": ["E2-T6"], "not_together_with": ["E2-T10"]},
             "E2-T8": {"depends_on": ["E2-T7"], "not_together_with": ["E2-T10", "E2-T15"]},
             "E2-T9": {"depends_on": ["E2-T8"], "not_together_with": ["E2-T10"]},
             "E2-T10": {"depends_on": ["E2-T3"], "not_together_with": ["E2-T4", "E2-T5", "E2-T6", "E2-T7", "E2-T8", "E2-T9"]},
             "E2-T11": {"depends_on": ["E2-T6", "E2-T9", "E2-T10"], "not_together_with": ["E2-T4", "E2-T15"]},
             "E2-T12": {"depends_on": ["E2-T6", "E2-T11"], "not_together_with": ["E2-T13", "E2-T14", "E2-T15", "E2-T16", "E2-T17"]},
             "E2-T13": {"depends_on": ["E2-T7", "E2-T11", "E2-T8", "E2-T9"], "not_together_with": ["E2-T12", "E2-T14", "E2-T15", "E2-T16", "E2-T17"]},
             "E2-T14": {"depends_on": ["E2-T11", "E2-T10"], "not_together_with": ["E2-T12", "E2-T13"]},
             "E2-T15": {"depends_on": ["E2-T5", "E2-T7"], "not_together_with": ["E2-T8", "E2-T11", "E2-T12", "E2-T13"]},
             "E2-T16": {"depends_on": ["E2-T11", "E2-T14"], "not_together_with": ["E2-T12", "E2-T13"]},
             "E2-T17": {"depends_on": ["E2-T11", "E2-T16"], "not_together_with": ["E2-T12", "E2-T13"]}}}
```
