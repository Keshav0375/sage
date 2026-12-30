# E2 decisions

Executors append below; do not rewrite earlier entries. Evidence is in `epico.md` and `research/`.

## From epico (before any build)

- **D1 (T3), one PR.** T3 asks for two PRs with a branch-rule change between them; the factory lands one PR per ticket. Ship PR 1 only: the split, the gates, the scripts and their tests, with no `changes` job and no path skip. Keep `test_move_has_no_path_skip`. Job ids stay the same, so the checks required today still report. Write two follow-ups: the owner runs `.github/scripts/branch_rules.py` (put the command in the PR, arch 16.4 step 15), then PR 2 adds the path skip.
- **D2 (T4), coverage always runs.** `backend-coverage` gets no `needs: changes`. Exception: if a read of the branch protection shows `backend-gate` is already required, T4 may add the `changes` job and its path skip. Measure the coverage first, then set the limits.
- **D3 (T5), `kong-gate`.** Making it required is an owner step, as in D1. `KONG_LLM_RATE_LIMIT_PER_MINUTE` defaults to 600; 6000 on AWS is E7 work.
- **D4 (T1), fallback for the "TBD".** If the `ai-proxy` chat route fails a check, use a plain Kong service with `request-transformer` that adds the key. Every call still goes through Kong and only Kong holds the key. Write it in the ADR-054 addendum text, then re-plan. If a cache or usage field is missing, price the call at its upper bound.
- **D5 (T2, T6, T8, T9), no live numbers.** Without an OpenAI key, T2 marks every number `UNVERIFIED (stub, no OpenAI key)` and gives no PASS verdict. "Not measured" does not start a fallback: T6, T8 and T9 build the arch defaults, and T9 makes one rerank call, with no second one. The live run is E9.
- **D6 (T7, T8, T10, T13, T17), migrations.** Each takes the next free number after the head on master (today `0005`). Each also moves the head pins in `backend/tests/test_migrations.py`, `tests/compose/check_compose.sh` and `backend/tests/docker/check_image.sh`, and updates `backend/tests/integration/test_v3_schema.py`. T7 also adds `month` to the ledger insert in `test_leak_matrix.py:134`.
- **D7 (T11), order of the last 4 turns.** `messages` has no time column until T17. T11 creates message ids with `to_uuid(new_id(settings.home_cell))` from `backend/src/ids.py`, the question before the answer, and orders by `messages.id`. These ids sort by time. Rows with random ids in test fixtures do not, so tests that check the order must use `new_id`. T17 may order by `created_at`, with `id` to break ties.
- **D8 (T11), SSE library.** `fastapi.sse` has a fixed 15 s ping in a private constant. For `SSE_PING_S`, send the ping from our own code or use `sse-starlette`; do not patch the private name. State the choice in the PR.
- **D9 (T13), budget in tests.** The default budget of 0 is right for safety. T13 sets a budget in every merged test that posts to `/v1/chat`; later tickets do the same in new tests.
- **D10 (T16), body limit.** FastAPI 0.136.1 does not expose `max_body_size`, but Starlette 1.11.2 (the locked version) has `RequestBodyLimitMiddleware` in `starlette/middleware/body_limit.py`. Add it as middleware and prove 413 with and without `Content-Length`, in our error shape. If that fails, count the bytes in our own middleware.
- E2-T3 research: branch_rules.py uses classic branch protection by PUT until E7-T4, not rulesets (E2-T3/research.md Decision 1; arch 16.4 step 15)
- E2-T3 research: for E2-T8 and E2-T9, retrieval may not import KongTransport from llm_gateway.transport; use a Protocol in llm_gateway/types.py and let main.py pass the real object (E2-T3/research.md Decision 9; arch 17.2)
- E2-T3 research: the weekly security scan stays inactive until ci-security.yml is on main, the default branch (E2-T3/research.md)
- E2-T1 research: fallback if the custom Kong plugin does not load or cannot read usage: the api reads usage itself and llm_ledger stays the spend truth; re-plan E2-T15 (arch 6.5:124)
- E2-T1 research: fallback if the env vault reference fails: D4 route, with the key rendered into the config inside the Kong container at start (request-transformer has no referenceable field, 3.9.5 source)
- E2-T1 research: upstream_path and upstream_url cannot be proven in one config, so run.sh starts Kong twice, defaults and main (llm/drivers/openai.lua:201-209)
- E2-T3 review: E2-T4 writes its `backend-coverage:` job key with no trailing comment, else test_move_has_no_path_skip fails (E2-T3/review.md, note on test_ci_workflow.py:46)
- E2-T1 review: ai-proxy llm/v1/chat re-encodes the body and shuffles JSON key order per call, so response_format loses "sufficient first" (arch 12.4); row 2 is FAIL and D4 applies to the chat routes (E2-T1/review.md)
- E2-T1 build 2: because row 2 fails, run.sh also measures two chat fallbacks, the D4 route (plain service + request-transformer) and ai-proxy with route_type preserve; both are detail lines, D4 stays the recorded fallback and the re-plan chooses
- E2-T10 research: 0006 drops answer_cache, which breaks the expand-only rule, as arch 05:55 orders; an api image from before E2-T10 does not start on a 0006 database until `alembic downgrade 0005` is run (E2-T10/research.md)
- E2-T10 research: pins are valkey-py 6.2.0 and valkey/valkey:8.1.13-alpine by digest; the 50 ms limit is per socket operation, so a cold connection can take a few times that (E2-T10/research.md)
