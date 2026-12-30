# E2 LLM gateway: execution plan (re-plan after spike E2-T1)

Base `origin/master` `71110ce`. E2-T1 and E2-T3 are merged, E2-T10 is running, 14 tickets are todo: 15 open. Spike result: `docs/spikes/S-K1.md`; binding choice: D11 in `decision.md`. No edge and no pair changes; what T2, T5, T6, T8 and T15 build does.

## Waves

The engine does not wait for a whole wave; the waves show the expected run.

| Wave | Tickets | Why |
|---|---|---|
| now | E2-T10 (running), E2-T2 | T2 is the open spike. Its only dependency (T1) is merged and it shares no file with T10, so it starts now. |
| 1 | E2-T4, E2-T5 | T4 waits for T10 (CI, lock file). T5 waits for T10 (compose) and T2. T4 and T5 may run together. |
| 2 | E2-T6 | Freezes the gateway interface on T5's routes. Waits for T4 (CI file, lock file). |
| 3 | E2-T7 | Cost meter on T6; migration (next number after T10's). |
| 4 | E2-T8 | Embeddings on T7's ledger; migration. |
| 5 | E2-T9, E2-T15 | T9 needs T8. T15 needs T5 and T7, and is held back while T8 runs. |
| 6 | E2-T11 | Answer workflow and SSE; needs T6, T9, T10. Waits for T15 (`gateway.py`). |
| 7 | E2-T14 | Starts the longest chain left (T14, T16, T17). |
| 8 | E2-T16 | Needs T14. |
| 9 | E2-T17 | Needs T16; migration. |
| 10 | E2-T13 | Alone: shares files with T12, T14, T16, T17. High risk, so before T12. |
| 11 | E2-T12 | Alone, for the same reason. |

Critical path: T2, T5, T6, T7, T8, T9, T11, T14, T16, T17, then T13 and T12 one at a time. T5 also needs T10 to be merged.

## Not together

The T10 pairs hold for as long as T10 runs.

| Pair | Shared file |
|---|---|
| T4, T6 | `.github/workflows/ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T10 | `ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T11 | `backend/pyproject.toml`, `backend/poetry.lock` |
| T5, T10 | `docker-compose.yml`, `tests/compose/check_compose.sh`, `tests/ci/test_ci_workflow.py` |
| T6, T10 | `docker-compose.yml`, `ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T7, T10 | `backend/migrations/versions/`, `test_leak_matrix.py`, `test_v3_schema.py` |
| T8, T10 | `backend/migrations/versions/`, `docker-compose.yml`, `test_v3_schema.py` |
| T9, T10 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T8, T15 | `docker-compose.yml` (`kong` env), `backend/tests/test_settings.py` (`KONG_ONLY_KEYS`), `llm_gateway/transport.py` |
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

| Spike | State | Can change | What |
|---|---|---|---|
| E2-T1 (S-K1, Kong egress) | merged: 13 PASS, 1 FAIL | T2, T5, T6, T8, T15 | chat routes move to D4; see below. T7 (ledger takes `model` from the request body), T9 (its body already sends `model`) and T12 (`x-ratelimit-*` headers come back) need no new edge or file. |
| E2-T2 (S-L1, S-E1) | todo | T5, T6, T8, T9, T12 | rate limit, schema form and quote length, embed time limit, second rerank call, limits. D5: a stub result changes nothing. |

T2 is an ancestor of every ticket it can change.

## What the changed tickets take from D11

Where a ticket's text or acceptance criteria say `ai-proxy` for a chat route, D11 wins. D12 holds the items marked (D12), D13 those marked (D13).

**E2-T2**
- `kong-live.yml`: `/llm/answer`, `/llm/degrade`, `/llm/aux` are plain services with `request-transformer` on an exact path, headers only. `/llm/embeddings` stays `ai-proxy` `preserve`.
- (D12) The auth header is a placeholder rendered inside the container at start, as `run.sh` does for `kong-fallback.yml`; `request-transformer` cannot read the vault.
- (D12) The scripts send `model` in every chat body: the D4 route adds none.

**E2-T5**
- `/llm/answer`, `/llm/degrade`, `/llm/aux`, `/llm/offline`: D4 routes, exact path (a prefix path would forward sub-paths with the key), headers only (a body change re-encodes the JSON). `/llm/embeddings` as in the ticket.
- `response_buffering: false`. Test `Accept-Encoding: identity` on the chat routes.
- A real size cap on every `/llm` route, proven by a test. `max_request_body_size` is not one; T5 picks the option (none is measured).
- The rendered config holds the key in clear text: keep it out of git, logs and the image.
- Load `key-auth` and `rate-limiting` in `check_kong.sh`.
- (D13) Send `Accept-Encoding: gzip` on the `/llm/embeddings` calls and test a gzip reply from the stub on that route in `check_kong.sh` (without it a `preserve` reply can come back cut, status 200).
- (D13) The size cap on `/llm/embeddings` must let one full T8 document batch through (`EMBED_BATCH_SIZE`, default 64).
- (D12) `test_render.py`: `ai-proxy` only on embeddings; "no key in the rendered file" becomes "no key in the template, image, git or logs".
- (D12) `OPENAI_UPSTREAM_URL` sets the chat service `url`. Keep the `*_MODEL` env on `kong` for T15. Check that Kong verifies the upstream certificate on the plain services (not measured).

**E2-T6**
- The gateway sends `model` itself and a test checks that it matches the route: Kong no longer pins or refuses it.

**E2-T8**
- Send `Accept-Encoding: gzip` on embeddings and test a gzip reply (without it a `preserve` reply can come back cut, status 200).
- The embeddings size cap that T5 sets must let one document batch through.

**E2-T15**
- Keep the tail buffer in `body_filter`; read `usage` from the upstream chunks on the D4 routes; prove trace export.
- Plugins per route are what T5 ships plus `langfuse-tracer`: `request-transformer` on chat, `ai-proxy` on embeddings, and T5's size cap if it is a plugin.
- (D12) On `preserve`, Kong asks the upstream for gzip, and the spike plugin read no `usage` then: prove the embeddings token count with a gzip stub.

## Decisions

Compared with the plan before the spike:

- Edges added: none. D11 changes config and tests inside tickets; every ticket it changes already comes after T1, and T15 and T6 already come after T5.
- Edges removed: none. `depends_on` keeps the merged keys T1 and T3.
- Pairs added: none. The new work stays in files each ticket already owns (`s_k1/`, `kong/`, `tests/kong/`, `llm_gateway/`); T8's header change in `transport.py` meets only T15, already held apart, and tickets that come after T8.
- Pairs removed: none. No shared file goes away: `ai-proxy` is route config inside `kong/`, which no pair rested on.
- T1 and T3 leave `order` and `tickets`: merged. T10 stays in both as an open ticket.
- T2 is first in `order`: the only spike left, and ready now.
- (D13) ADR-054 addendum: no ticket and no ticket agent does it. After the run, `## ADR-054 addendum` of `docs/spikes/S-K1.md` is pasted into `context/finadvisor/arch/decision-logs.md` as a sage change. The rundown lists it as still open.

## Engine input

```json
{"order": ["E2-T2", "E2-T10", "E2-T5", "E2-T4", "E2-T6", "E2-T7", "E2-T8", "E2-T9", "E2-T15", "E2-T11", "E2-T14", "E2-T16", "E2-T17", "E2-T13", "E2-T12"],
 "tickets": {"E2-T2": {"depends_on": ["E2-T1"], "not_together_with": []},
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
