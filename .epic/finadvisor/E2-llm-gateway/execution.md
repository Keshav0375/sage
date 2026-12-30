# E2 LLM gateway: execution plan (re-plan after spike E2-T2)

Base `origin/master` `b906a23`. E2-T1, T2, T3, T4 and T10 are merged; 12 tickets are open (T5 to T9, T11 to T17) and none runs. Migration head is now `0006`. S-L1 and S-E1 ran on the stub only, so no fallback starts and no arch default changes (D5, D15). No edge and no pair is added.

## Waves

The engine does not wait for a whole wave; the waves show the expected run.

| Wave | Tickets | Why |
|---|---|---|
| 1 | E2-T5 | Every other open ticket comes after it. All its dependencies are merged. |
| 2 | E2-T6 | Freezes the gateway interface on T5's routes. |
| 3 | E2-T7 | Cost meter on T6; migration (next after `0006`). |
| 4 | E2-T8 | Embeddings on T7's ledger; migration. |
| 5 | E2-T9, E2-T15 | T9 needs T8. T15 needs T5 and T7, and is held back while T8 runs. |
| 6 | E2-T11 | Needs T6, T9 and T10 (merged). Waits for T15 (`gateway.py`). |
| 7 | E2-T14 | Starts the longest chain left (T14, T16, T17). |
| 8 | E2-T16 | Needs T14. |
| 9 | E2-T17 | Needs T16; migration. |
| 10 | E2-T13 | Alone: shares files with T12, T14, T16, T17. High risk, so before T12. |
| 11 | E2-T12 | Alone, for the same reason. |

Critical path: T5, T6, T7, T8, T9, T11, T14, T16, T17, then T13 and T12 one at a time.

## Not together

| Pair | Shared file |
|---|---|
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

Migrations (T7, T8, T13, T17): no two can run at once. T13 and T17 are held apart above; the other pairs are ordered by `depends_on`.

## Spikes

| Spike | State | What it leaves |
|---|---|---|
| E2-T1 (S-K1, Kong egress) | merged | D11 to D13: chat routes use the plain D4 form. |
| E2-T2 (S-L1, S-E1) | merged: every row "FAIL (not measured)" | No live number. T5 and T9 take the items of D15. T6, T8 and T12 build as before. Live run is E9. |

No spike is left open, so no open ticket waits on a result.

## What each open ticket must carry

D14 holds for all 12: after the merge the executor waits until every gate on its PR has a result and names them; a later failure is fixed at once with a new PR.

**E2-T5.** Where the ticket or its criteria say `ai-proxy` for a chat route, D11 wins.
- D3: making `kong-gate` required is an owner step.
- D11: `/llm/answer`, `/degrade`, `/aux`, `/offline` are plain services with `request-transformer` adding the key, exact path, headers only. `/llm/embeddings` stays `ai-proxy` `preserve`.
- D11: `response_buffering: false`; test `Accept-Encoding: identity` on the chat routes.
- D11: a real size cap on every `/llm` route, proven by a test (`max_request_body_size` is not one; T5 picks the option).
- D11 and S-K1 follow-up: the rendered config holds the key in clear text; keep it out of git, logs and the image.
- D11 and S-K1 follow-up: `check_kong.sh` loads `key-auth` and `rate-limiting`.
- D12: `OPENAI_UPSTREAM_URL` sets the chat service `url`; keep the `*_MODEL` env on `kong` for T15.
- D12: `test_render.py` expects `ai-proxy` only on embeddings (this also changes `test_routes_and_plugins` and `test_body_size`); "no key in the rendered file" becomes "no key in the template, image, git or logs".
- D13: send `Accept-Encoding: gzip` on `/llm/embeddings` and test a gzip stub reply there in `check_kong.sh`.
- D13: the embeddings size cap lets one full T8 document batch through (`EMBED_BATCH_SIZE`, 64).
- D15 (E2-T2): `KONG_LLM_RATE_LIMIT_PER_MINUTE` is 600 (S-L1 says TBD).
- D15 (E2-T2, apikey follow-up): the caller's `apikey` never reaches the upstream on any of the five routes (`hide_credentials` or removal), proven with the stub in `check_kong.sh`.
- D12 and D15 (E2-T2): turn on upstream certificate verification on all routes (values in `backend/scripts/spikes/s_k1/up.sh`), proven in `check_kong.sh`. The ticket's stub is plain http, so T5's plan has to say how the proof works.
- E2-T2 also changed the spike stub that T5 copies (`s_k1/stub_openai.py`): copy the merged one.

**E2-T6**
- D11: the gateway sends `model` itself and a test checks that it matches the route.
- D5: E2-T2 changes nothing here. Schema form, quote length and the `cited_answer` name stay as the ticket has them.

**E2-T7**
- D6: takes the next migration number (`0007` today), moves the head pins and adds `month` in `test_leak_matrix.py`.

**E2-T8**
- D11 and D13: send `Accept-Encoding: gzip` on embeddings and test a gzip reply.
- D13: one full document batch must pass T5's size cap.
- D5: E2-T2 changes nothing here; `EMBED_QUERY_TIMEOUT_MS` stays 350.
- D6: next migration number after T7's.
- E2-T3 research: `retrieval` may not import `KongTransport`; use a Protocol in `llm_gateway/types.py` and let `main.py` pass the object.

**E2-T9**
- D15 (E2-T2): add `max_completion_tokens` 1000 (ASSUMPTION) to the rerank body; the ticket's request has no cap.
- D5: one rerank call, no second one; 15 candidates and 1,500 ms stand.
- D12: the body sends `model`; Kong no longer refuses a `RERANK_MODEL` that differs from `AUX_MODEL` (the ticket's boot check is now the only guard).
- E2-T3 research: the same Protocol rule as T8.

**E2-T11**
- E2-T10 follow-up: pass `Principal.tenant_id` to the cache `get` and `put`; citations as `model_dump(mode="json")`.
- E2-T10 follow-up: XREAD gets its own client, closed at shutdown, with BLOCK shorter than the socket timeout.
- D7 (message order) and D8 (SSE ping) still hold.

**E2-T12**
- D5: E2-T2 changes nothing here; the limits and the shed ladder stay as the ticket has them.
- S-K1 passed the `x-ratelimit-*` row, so the ladder reads those headers; the ticket's 429-only branch is not used.

**E2-T13**
- D6 (migration) and D9 (budget in tests) still hold.

**E2-T14**
- E2-T10 follow-up: INCR and EXPIRE in one MULTI on `app.state.valkey`; catch `ValkeyError` to fail open and log the class only.

**E2-T15**
- D11: keep the tail buffer in `body_filter`; read `usage` from the upstream chunks on the D4 routes.
- D11 and S-K1 follow-up: prove trace export.
- D11: the route plugins are what T5 ships plus `langfuse-tracer`.
- D12: prove the embeddings token count with a gzip stub (on `preserve` Kong asks for gzip).

**E2-T16**
- D10 (body limit middleware) still holds.

**E2-T17**
- D6: migration, head pins; D7: may order by `created_at`, then `id`.

## Outside the tickets

- **ADR addenda (D13, D15).** No ticket and no ticket agent writes them. After the run, when the E2 tickets are through, they go into `context/finadvisor/arch/decision-logs.md` as one sage change; the rundown lists it as open until then. Sources on master: ADR-054 from `## ADR-054 addendum` of `docs/spikes/S-K1.md`; ADR-056 from the `Addendum S-E1` line of `docs/spikes/S-E1.md`; ADR-057 from the `Addendum S-L1` line of `docs/spikes/S-L1.md`.
- **User steps:** remove the containers and then the networks labelled `fa.spike=rc-e2t2-12153`; run `.github/scripts/branch_rules.py` (D14 stands in until then).
- **E9:** the live run of S-L1 and S-E1.
- **No open ticket fixes:** `check_image.sh` red on master (E2-T10 follow-up). T6, T7, T8, T13 and T17 edit that script but it stays no gate.

## Decisions

Compared with attempt-3. Added edges: none. Added pairs: none. E2-T2's new items for T5 sit in `kong/`, `tests/kong/` and compose, and nothing can run beside T5.

| Removed | Reason |
|---|---|
| entry E2-T2 and its edge on T1 | T2 is merged. |
| entry E2-T4 and its edge on T3 | T4 is merged. |
| entry E2-T10 and its edge on T3 | T10 is merged. |
| pair T4, T6 | T4 is merged. |
| pair T4, T10 | Both are merged. |
| pair T4, T11 | T4 is merged. |
| pair T5, T10 | T10 is merged. |
| pair T6, T10 | T10 is merged. |
| pair T7, T10 | T10 is merged. |
| pair T8, T10 | T10 is merged. |
| pair T9, T10 | T10 is merged. |

The `depends_on` lists of the open tickets are unchanged and keep the merged keys T1, T2, T3 and T10. `order` is attempt-3's without the three merged tickets.

## Engine input

```json
{"order": ["E2-T5", "E2-T6", "E2-T7", "E2-T8", "E2-T9", "E2-T15", "E2-T11", "E2-T14", "E2-T16", "E2-T17", "E2-T13", "E2-T12"],
 "tickets": {"E2-T5": {"depends_on": ["E2-T1", "E2-T2", "E2-T3"], "not_together_with": []},
             "E2-T6": {"depends_on": ["E2-T2", "E2-T5"], "not_together_with": []},
             "E2-T7": {"depends_on": ["E2-T6"], "not_together_with": []},
             "E2-T8": {"depends_on": ["E2-T7"], "not_together_with": ["E2-T15"]},
             "E2-T9": {"depends_on": ["E2-T8"], "not_together_with": []},
             "E2-T11": {"depends_on": ["E2-T6", "E2-T9", "E2-T10"], "not_together_with": ["E2-T15"]},
             "E2-T12": {"depends_on": ["E2-T6", "E2-T11"], "not_together_with": ["E2-T13", "E2-T14", "E2-T15", "E2-T16", "E2-T17"]},
             "E2-T13": {"depends_on": ["E2-T7", "E2-T11", "E2-T8", "E2-T9"], "not_together_with": ["E2-T12", "E2-T14", "E2-T15", "E2-T16", "E2-T17"]},
             "E2-T14": {"depends_on": ["E2-T11", "E2-T10"], "not_together_with": ["E2-T12", "E2-T13"]},
             "E2-T15": {"depends_on": ["E2-T5", "E2-T7"], "not_together_with": ["E2-T8", "E2-T11", "E2-T12", "E2-T13"]},
             "E2-T16": {"depends_on": ["E2-T11", "E2-T14"], "not_together_with": ["E2-T12", "E2-T13"]},
             "E2-T17": {"depends_on": ["E2-T11", "E2-T16"], "not_together_with": ["E2-T12", "E2-T13"]}}}
```
