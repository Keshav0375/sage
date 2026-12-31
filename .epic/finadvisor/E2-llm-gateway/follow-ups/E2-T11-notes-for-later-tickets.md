# E2-T11 notes for later tickets

- type: story, epic: E2. Human only: no (the E9 item needs a real OpenAI key). Evidence: E2-T11/review.md, E2-T11/research.md.

- E2-T12: set `turn.model` on `degraded answer_model_unavailable`, else the fallback answer is saved under the name of the answer model. Map `Busy` to `error BUSY` in the pipeline. Use the same `top_up`.
- E2-T13:
  - Replace `AlwaysAllowBudget` in the lifespan; `pipeline.py` and `gateway.py` use the `Budget` protocol only. `settle` runs once per turn, also with no reservation, and is abandoned after 2 s.
  - `settle` must close the `turn_id`, so a later `reserve` or `top_up` is refused: an abandoned `reserve` can end after it, and a shutdown cancel can land inside `settle` (N1, N11, N12).
  - A provider call cancelled before its response headers leaves no ledger row (measured), also when a cache hit cancels the embed.
  - The reservation assumes 6,100 input tokens; 4 history turns of 16 KB plus a 16 KB question gave about 36,000 (measured).
- E2-T14: put 429 and other errors through `src/api/envelope.py` or `ApiError`; the chat router maps them in `ChatRoute`.
- E2-T16: broken JSON with no token gives 422, not 401. `FastAPI(max_body_size=...)` may exist after the 0.168.1 pin: check it before D10's middleware. The access log writes the raw path, so text in place of `turn_id` is logged (`src/main.py`; or E7-T18).
- E2-T17: add indexes on `messages` for `(tenant_id, conversation_id, id)` and `(tenant_id, turn_id)`: with 500,000 messages in one tenant the history read took 484 ms and the replay 145 ms (measured). The finished steps are in seq 0 `data.events`, without `sources`.
- E3: the contract is `docs/contracts/sse-events.json`. A stage that did not run sends one `skipped` and no `start`; `verifying start` comes before the first `delta`. `start` and `end` count Unicode code points, not UTF-16 units. `done` goes out before the save, so send the next turn after the stream closes. An empty resume stream means the turn has ended. After a 503 or `UPSTREAM_INTERRUPTED`, retry with a new `Idempotency-Key`.
- E4-T7: a save that fails twice leaves seq 0 `running`; the job marks it `interrupted`.
- E5-T10: sets `SIMILARITY_FLOOR`; unset, a turn with no rerank score sends passages only.
- E9-T1: UNVERIFIED on live OpenAI: the whole turn, its latency, and the size of 6,100 input tokens.
- Any later edit of `TURN_DEADLINE_S`: `stop_grace_period` of `api` must stay above deadline + 13 s.
- Later edit of `11-tech-stack` in sage: `fastapi.sse` of fastapi 0.168.1 with our own ping loop; `sse-starlette` is gone.
- Factory: in `worktree.py run`, exported ports win over `ENV_FILE`. Stopped containers `t11-tests-pg` and `t11-tests-vk` are left on this machine.
