# E2 rundown
Result: 17 of 17 merged, 0 blocked, 0 waiting. 43 h 53 min. $351.32. 27 loops.

## Merged
| ticket | PR | loops | note |
|---|---|---|---|
| E2-T1 | https://github.com/Keshav0375/FinAdvisor/pull/535 | 3 | Kong works without a licence; 13 of 14 checks passed, `response_format` order failed, so the chat routes are plain Kong services (D11) |
| E2-T2 | https://github.com/Keshav0375/FinAdvisor/pull/538 | 3 | stub only; every number is UNVERIFIED |
| E2-T3 | https://github.com/Keshav0375/FinAdvisor/pull/534 | 1 | PR 1 of 2; the path skip waits for the branch rules |
| E2-T4 | https://github.com/Keshav0375/FinAdvisor/pull/537 | 0 | coverage gates 80% total, 90% changed lines |
| E2-T5 | https://github.com/Keshav0375/FinAdvisor/pull/539 | 1 | |
| E2-T6 | https://github.com/Keshav0375/FinAdvisor/pull/541 | 3 | model calls go only through Kong |
| E2-T7 | https://github.com/Keshav0375/FinAdvisor/pull/542 | 0 | migration 0007 |
| E2-T8 | https://github.com/Keshav0375/FinAdvisor/pull/543 | 0 | migration 0008 |
| E2-T9 | https://github.com/Keshav0375/FinAdvisor/pull/544 | 0 | |
| E2-T10 | https://github.com/Keshav0375/FinAdvisor/pull/536 | 2 | migration 0006 |
| E2-T11 | https://github.com/Keshav0375/FinAdvisor/pull/546 | 3 | `POST /v1/chat`, resume, event contract for E3 |
| E2-T12 | https://github.com/Keshav0375/FinAdvisor/pull/551 | 3 | fallback to luna, then passages only |
| E2-T13 | https://github.com/Keshav0375/FinAdvisor/pull/550 | 4 | migration 0010; default budget is 0 |
| E2-T14 | https://github.com/Keshav0375/FinAdvisor/pull/547 | 0 | 6 per minute per user, 120 per tenant |
| E2-T15 | https://github.com/Keshav0375/FinAdvisor/pull/545 | 1 | Kong sends tokens and cost to Langfuse, no text |
| E2-T16 | https://github.com/Keshav0375/FinAdvisor/pull/548 | 2 | header strip, 16 KB body limit, request fuse |
| E2-T17 | https://github.com/Keshav0375/FinAdvisor/pull/549 | 1 | migration 0009 |

## Not done
| ticket | state | why (the last failure, plain words) | what was tried | what it needs |
|---|---|---|---|---|


## So we need these tickets
| new ticket (title) | type: story, spike or bug | epic | why | from |
|---|---|---|---|---|
| Redact card numbers without spaces, plus-addresses and names | bug | E4, before real users | chat questions and feedback comments keep part of this data | E2-T17-redactor-gaps |
| Add time limits for a frozen database outside the turn | bug | E2 or E7 | shutdown hangs until docker stops the api at 75 s; the user lookup can hang before the turn | E2-T11-frozen-database-limits |
| Stop giving PROJECT_TOKEN to code from a pull request branch, and harden the CI rule tests | bug | E2 | a branch in the repo can read the token | E2-T3-ci-hardening |
| Give the verifier the same text on a cache hit as on a live answer | story | E6-T1, first step | a stricter verifier can refuse correct cached answers | E2-T11-e6-verifier-and-guard |
| Allow only a fixed list of KONG_* variables on AWS, and refuse OPENAI_UPSTREAM_URL there | bug | E7-T8 | a wrong value can log the OpenAI key or send it to another host | E2-T15-kong-env-debug-injection, E2-T8-kong-debug-log-variables |
| Let the owner role set monthly_budget_usd, and seed the limits | story | E4-T10 | today only a superuser can set a budget | E2-T13-notes-for-later-tickets |
| Limit prompt and completion tokens of a provider reply | bug | E9, after E9-T1 | many wrong replies near 2^31 tokens could block a tenant | E2-T13-extreme-usage-replies |
| Limit the reply size in transport.py | bug | E2 or E9 | a packed 429 body of 1.8 KB grew to 2.4 GB in a test; only OpenAI or Kong can send it | E2-T12-notes-for-later-tickets |
| Skip CI work for unchanged paths (CI PR 2) | story | E2, after the branch rules | second half of E2-T3 | E2-T3-path-skip-pr2 |
| Make check_image.sh pass and decide if CI runs it | bug | E2 | red on master from before this run; CI does not run it | E2-T10-check-image-red-on-master |
| Merge master into main so that epic_flow.py and the weekly security scan are current | story | E8, before it closes | both run from main | E2-T4-epic-flow-on-main |
| Pin the coverage gate settings with tests | story | E2 | a later edit could weaken the gate with green tests | E2-T4-gate-test-hardening |
| Refuse bad values in KONG_LLM_BASE_URL and VALKEY_URL | bug | E2 and E8-T12 | a wrong URL starts, then each call fails; a Valkey query string can switch off TLS checks | E2-T6-kong-url-strictness, E2-T10-valkey-url-query-string |
| Decide no-store or no-cache for the two chat streams | story | E3 or E4 | arch 17.10 and the code differ; a browser can store answer text | E2-T17-notes-for-later-tickets |
| Use one switch to stop all Langfuse export, and harden the tracer tests | story | E8-T5 | LANGFUSE_ENABLED=false on the api does not stop Kong | E2-T15-export-stop, E2-T15-tracer-test-hardening |
| Choose the Kong stop timeout on AWS | story | E7 | Kong uses the whole stop time when Langfuse hangs | E2-T15-kong-stop-timeout |
| Test TLS and RBAC against a real ElastiCache | story | E8-T12 | read from the code only | E2-T10-elasticache-tls-unverified |

Smaller notes for later tickets are in the `*-notes-for-later-tickets.md` files. Already done in this run: E2-T1-arch-10-1-open, E2-T1-chat-routes, E2-T2-apikey-on-embeddings, E2-T5-entrypoint-hardening, E2-T10-notes-for-T11-and-T14, E2-T15-bind-ids-before-rerank, E2-T15-client-request-id, E2-T16-compose-check-ports, and items 1 and 2 of E2-T8-kong-debug-log-variables.

Follow-up files:
- follow-ups/E2-T1-arch-10-1-open.md
- follow-ups/E2-T1-chat-routes.md
- follow-ups/E2-T10-check-image-red-on-master.md
- follow-ups/E2-T10-elasticache-tls-unverified.md
- follow-ups/E2-T10-notes-for-T11-and-T14.md
- follow-ups/E2-T10-valkey-url-query-string.md
- follow-ups/E2-T11-e6-verifier-and-guard.md
- follow-ups/E2-T11-frozen-database-limits.md
- follow-ups/E2-T11-notes-for-later-tickets.md
- follow-ups/E2-T12-notes-for-later-tickets.md
- follow-ups/E2-T13-extreme-usage-replies.md
- follow-ups/E2-T13-notes-for-later-tickets.md
- follow-ups/E2-T14-notes-for-later-tickets.md
- follow-ups/E2-T15-bind-ids-before-rerank.md
- follow-ups/E2-T15-client-request-id.md
- follow-ups/E2-T15-export-stop.md
- follow-ups/E2-T15-kong-env-debug-injection.md
- follow-ups/E2-T15-kong-stop-timeout.md
- follow-ups/E2-T15-tracer-test-hardening.md
- follow-ups/E2-T16-compose-check-ports.md
- follow-ups/E2-T16-notes-for-later-tickets.md
- follow-ups/E2-T17-notes-for-later-tickets.md
- follow-ups/E2-T17-redactor-gaps.md
- follow-ups/E2-T2-adr-addenda.md
- follow-ups/E2-T2-apikey-on-embeddings.md
- follow-ups/E2-T2-docker-leftovers.md
- follow-ups/E2-T2-live-run.md
- follow-ups/E2-T3-ci-hardening.md
- follow-ups/E2-T3-path-skip-pr2.md
- follow-ups/E2-T3-run-branch-rules.md
- follow-ups/E2-T4-epic-flow-on-main.md
- follow-ups/E2-T4-gate-not-required.md
- follow-ups/E2-T4-gate-test-hardening.md
- follow-ups/E2-T5-entrypoint-hardening.md
- follow-ups/E2-T5-notes-for-later-tickets.md
- follow-ups/E2-T5-require-kong-gate.md
- follow-ups/E2-T6-kong-url-strictness.md
- follow-ups/E2-T6-notes-for-later-tickets.md
- follow-ups/E2-T7-notes-for-later-tickets.md
- follow-ups/E2-T8-kong-debug-log-variables.md
- follow-ups/E2-T8-notes-for-later-tickets.md
- follow-ups/E2-T9-local-env-rerank-model.md
- follow-ups/E2-T9-notes-for-later-tickets.md

## Only you can do
1. Required checks: update the local FinAdvisor `master`, then run `python3 .github/scripts/branch_rules.py` there. It makes ticket-title, backend-gate, security-gate, compose-gate and kong-gate required on `master`, and the same without ticket-title on `main`. After it, nobody can push directly to either branch, admins included. Its write step was tested only with a stub; the old rules are in a comment on PR 534.
2. Local `.env`: add `OPENAI_API_KEY` and `KONG_LLM_API_KEY`; set `EMBED_MODEL=text-embedding-3-small`, `RERANK_MODEL=gpt-6-luna`, `RERANK_TIMEOUT_MS=1500`; delete `VOYAGE_API_KEY` and `VOYAGE_BASE_URL`.
3. Local budget: set `monthly_budget_usd` for the local tenant (`docs/testing.md` in FinAdvisor). Without it the chat shows only source passages.
4. OpenAI key with credit for E9-T1 and for S-L1 and S-E1 (ESTIMATE $0.24 and $3.05; the S-E1 hedge option can reach $8.27). Commands: `follow-ups/E2-T2-live-run.md`.
5. Image rollback: run `alembic downgrade` from the new image first. To an image from before E2-T8: `0007`; from before E2-T10: `0005`. An image from before E2-T17 needs none for 0009, but its chat ignores deleted conversations. The case of 0010 (E2-T13) is not recorded.
6. Docker leftovers, all stopped: `t11-tests-pg`, `t11-tests-vk`, and 8 containers and 3 networks with the label `fa.spike=rc-e2t2-12153`. An agent was refused permission to remove the labelled ones.
7. Sage history: commit `cec96be` holds throwaway TLS test keys (2-day test CA, reported as trusted nowhere). Probe folders are in the Trash.

## Demo values and unverified
Nothing in E2 ran against real OpenAI, Langfuse, Cognito, S3 or AWS. E9 must prove:
- the whole turn, its latency, the exact request body and the reply shapes of answer, embed and rerank;
- that one token is never less than one byte (the budget is a safe limit only then);
- that the 5 s read timeout does not send a slow answer call twice (OpenAI may bill both);
- the `x-ratelimit-*` header names and format, the `slow_down` code, and how Kong's own 429 differs from OpenAI's;
- that the static policy text is long enough for prompt caching;
- the Langfuse generations, and the ledger export and import on a real bucket (E9-T3).

From the script:
- E2-T1: s_k1/stub_openai.py instead of OpenAI, OPENAI_API_KEY=demo-openai-api-key
- E2-T1 unclear: Fallback is TBD in the ticket. Decision D4: if the ai-proxy chat route fails, use a plain Kong route that adds the key, record it in the ADR-054 addendum text and re-plan.
- E2-T2: stub upstream instead of OpenAI, OPENAI_API_KEY=demo-openai-api-key
- E2-T2 unclear: No OpenAI key, so no live number. Decision D5: mark each number UNVERIFIED, give no PASS verdict, and later tickets build the arch defaults.
- E2-T3: GitHub branch rules: owner step, command in the PR
- E2-T3 unclear: The ticket asks for two PRs with a branch-rule change between them. Decision D1: ship PR 1 only (split and gates, no path skip); the branch rules are an owner step and the path skip is a follow-up.
- E2-T4 unclear: The text assumes a changes job that T3 does not ship. Decision D2: backend-coverage always runs unless backend-gate is already required on master.
- E2-T5: OPENAI_API_KEY=demo-openai-api-key, KONG_LLM_API_KEY=demo-kong-llm-key, tests/kong/stub_openai.py, GitHub branch rules: owner step, command in the PR
- E2-T5 unclear: Making kong-gate required is a GitHub setting. Decision D3: owner step. The rate limit default is 600.
- E2-T6: KONG_LLM_API_KEY=demo-kong-llm-key, hand-made OpenAI response samples
- E2-T7: hand-made cassettes
- E2-T7 unclear: The ticket does not name every test its migration breaks. Decision D6 lists them.
- E2-T8: hand-made embedding cassettes, tests/kong/stub_openai.py
- E2-T9: hand-made rerank cassettes, demo gate set, still labelled demo
- E2-T9 unclear: The second rerank call depends on a live measurement. Decision D5: build one rerank call.
- E2-T11: hand-made answer cassettes
- E2-T11 unclear: messages has no order column for the last 4 turns. Decision D7: write message ids with src/ids.py and order by messages.id. Decision D8 covers the SSE library and the ping.
- E2-T12: tests/kong/stub_openai.py for 429 and 5xx answers
- E2-T13: moto for the S3 export bucket
- E2-T13 unclear: A default budget of 0 turns existing chat tests into passages only. Decision D9: every test that posts to /v1/chat sets a budget. D6 lists the head pins to move.
- E2-T15: tests/kong/stub_langfuse.py, tests/kong/stub_openai.py
- E2-T16 unclear: The body limit is UNCONFIRMED with FastAPI. Decision D10: add Starlette RequestBodyLimitMiddleware and test it with a chunked body; else count bytes.
- E2-T17 unclear: The ticket names only test_migrations.py. Decision D6 lists the other head pins to move.

## Decisions taken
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
- E2-T10 build: check_image.sh is not a gate for this ticket: its pytest step fails with the same names on base 122d042 and CI does not run it; its 8 other checks must pass at revision 0006 (E2-T10/execution.md, follow-ups/E2-T10-check-image-red-on-master.md)
- **D11 (T2, T5, T6, T15; re-plan after E2-T1), chat routes use D4.** `/llm/answer`, `/llm/degrade`, `/llm/aux` and `/llm/offline` are plain Kong services with `request-transformer` that adds the key, on an exact path, headers only. Reason: `ai-proxy` `llm/v1/chat` shuffles the key order of `response_format` (S-K1 row 2 FAIL), and `preserve` holds a stream back with status 200 and no error when the body is too large to read; D4 streamed at every measured size. Cost: Kong's rendered config holds the key in clear text inside the container; T5 keeps that file out of git, logs and the image. `/llm/embeddings` stays on `ai-proxy` `preserve`, as in arch 6.5.
  - T2: `kong-live.yml` uses the D4 chat route.
  - T5: `response_buffering: false`; prove a real size cap on every `/llm` route, because `max_request_body_size` is not one (the cap option is not measured yet, T5 picks it); test `Accept-Encoding: identity` on the chat routes; load `key-auth` and `rate-limiting` in `check_kong.sh`.
  - T6: Kong does not pin the model on D4, so the gateway sends the model and tests that it matches the route.
  - T8: send `Accept-Encoding: gzip` on embeddings and test a gzip reply (S-K1 review: cut reply without it).
  - T15: keep the tail buffer in `body_filter`; read `usage` on the D4 route; prove trace export.
- **D12 (T2, T5, T9, T15; re-plan after E2-T1, adds to D11; from `docs/spikes/S-K1.md` and its review).**
  - T2: scripts send `model` in every chat body (the D4 route adds none). `kong-live.yml` holds a placeholder for the auth header, rendered inside the container at start as `run.sh` does for `kong-fallback.yml`; `request-transformer` cannot read the vault.
  - T5: `OPENAI_UPSTREAM_URL` sets the chat service `url`. `test_render.py` expects `ai-proxy` only on `/llm/embeddings`, and "no key in the rendered file" becomes "no key in the template, image, git or logs". Keep the `*_MODEL` env on `kong` for T15. Not measured: check that Kong verifies the upstream certificate on the plain services.
  - T9: its body already sends `model`; Kong no longer refuses a `RERANK_MODEL` that differs from `AUX_MODEL`.
  - T15: on `preserve`, Kong asks the upstream for gzip and the spike plugin then read no `usage`; prove the embeddings token count with a gzip stub.
- **D13 (T5; adds to D11, from the plan check).** T5 also sends `Accept-Encoding: gzip` on `/llm/embeddings` and tests a gzip reply on that route in its Kong checks; T8 does the same in the client. The embeddings size cap that T5 sets must let one full T8 document batch through. The ADR-054 addendum of `docs/spikes/S-K1.md` goes into the sage decision log as a sage change after the run, not in a ticket; the rundown lists it.
- E2-T2 research: stub verdict is "FAIL (not measured)" with fallback "not started (D5)"; the scripts render the notes, so a stub run cannot write PASS (E2-T2/research.md Decisions 1, 2)
- E2-T2 research: rerank sends max_completion_tokens 1000 (ASSUMPTION, ticket names no cap); a point for E2-T9, whose body has none (E2-T2/research.md Decision 8)
- E2-T2 research: Kong does not verify upstream certificates by default; up.sh live turns it on with three KONG_NGINX_PROXY_PROXY_SSL_* env values, a point for E2-T5 (E2-T2/research.md Library facts)
- E2-T10 review: E2-T11 passes Principal.tenant_id and JSON-safe citations to the cache and gives XREAD its own client with BLOCK shorter than the socket timeout; E2-T14 logs only the class of a Valkey error (follow-ups/E2-T10-notes-for-T11-and-T14.md)
- E2-T4 research: fail_under is 80; combined line coverage measured 99.11% on 38894fe before the limit was set; no changes job, because backend-gate is not a required check today (E2-T4/research.md, D2)
- E2-T4 research: the gate also fails when a data file is missing or a changed src file is not in coverage.xml, because plain combine and diff-cover pass in silence (E2-T4/research.md Decision 3)
- E2-T4 research: PR and commit text never say Refs or Closes #525; the measured value goes into docs/ci.md and the commit message, because the PR body of ship.py is fixed (E2-T4/research.md Decisions 6, 10)
- E2-T4 review: PASS with 9 notes; the code part said FAIL for two missing test pins, lowered to notes because the shipped gate is right (E2-T4/review.md, follow-ups/E2-T4-gate-test-hardening.md)
- E2-T4 ship: the PR log shows TOTAL 99.11% and the diff-cover section (job 163282665980); #537 merged before that job ended, because backend-gate is not required yet (follow-ups/E2-T4-gate-not-required.md)
- E2-T2 review: in S-L1 a sufficient=false reply gives no sentence sample; first delta gates on its own samples, first sentence, full answer and output rate need at least 80% samples (ASSUMPTION), because arch 12.4 expects 2-10% such replies (E2-T2 review of b9d8964)
- **D14 (all later tickets), green gates are checked by the executor.** GitHub does not require `backend-gate`, `security-gate` or `compose-gate` until the owner runs `branch_rules.py`, so auto-merge can land a PR before they finish (PR 537 did). After the merge, each executor waits until every gate on its PR has a result and names them in its reply. A gate that fails after the merge is a defect of that ticket: fix it at once with a new PR and say so. Branch protection stays an owner step.
- E2-T2 review: for E2-T5, ai-proxy preserve forwards the caller apikey upstream unless a plugin removes it (reproduced; follow-ups/E2-T2-apikey-on-embeddings.md)
- **D15 (re-plan after E2-T2; T5, T9).** S-L1 and S-E1 ran on the stub only, so no fallback starts and no arch default changes (D5). T5 uses 600 for `KONG_LLM_RATE_LIMIT_PER_MINUTE`, removes the caller's `apikey` header on all five `/llm` routes, turns on verification of the upstream certificate, and proves both with the stub in `check_kong.sh`. T9 takes the rerank token cap of 1000 (ASSUMPTION) from the E2-T2 entries. The ADR-056 and ADR-057 addenda (`follow-ups/E2-T2-adr-addenda.md`) have the same owner and time as the ADR-054 addendum in D13. The docker leftovers of E2-T2 are a step for the user.
- E2-T5 plan: no .trivyignore entry for CVE-2026-150246; kong/Dockerfile upgrades login and passwd with one apt-get RUN step, because the fixed package 4ubuntu3.4 exists and trivy 0.77.0 then finds 0 HIGH on arm64 and amd64 (executor probe on the pinned base; replaces E2-T5/research.md Decision 10). The RUN step means the kong CI jobs that build arm64 run on the native ubuntu-24.04-arm runner
- E2-T5 review: PASS with 14 notes; the security part said FAIL key-guard-bypass, lowered by the reviewer because both cases need write access to the env of kong, which already holds the key (E2-T5/review.md, follow-ups/E2-T5-entrypoint-hardening.md)
- **D16 (T8, not T15), Kong entrypoint hardening.** `follow-ups/E2-T5-entrypoint-hardening.md` must be done before `EMBED_MODEL` becomes a shared variable. T8 makes it shared, and T15 is held back until T8 ends, so T8 does the hardening: an allow-list for `KONG_LOG_LEVEL`, refuse `__` in `EMBED_MODEL` and `OPENAI_UPSTREAM_URL`, a test for each in `tests/kong/test_render.py`, and the anchored command checks in `tests/ci/test_ci_workflow.py`. No conflict pair changes: T8 already runs apart from T15.
- E2-T6 research: the caller sets request.model from its role's setting; LLMGateway.stream raises before any HTTP when it differs from that role's setting (ASSUMPTION, D11; E2-T6/research.md)
- E2-T6 research: KongTransport checks the 1 MiB cap before sending and gives a local 413, because a server that closes early can lose its 413 as ReadError; real transport errors still retry once (E2-T6/research.md)
- E2-T6 research: no usage chunk means no usage event; the httpx client uses trust_env=False so the apikey never goes to a proxy; types.py gets the post_json Protocol now (E2-T6/research.md)
- E2-T6 research: the five "Missing" answers in E2-T6/research-check.md are accepted; for E2-T11: the caller fills request.max_completion_tokens from ANSWER_MAX_COMPLETION_TOKENS, model from its role's setting, and turn_id, which the T11 ticket omits
- E2-T6 plan: the static policy holds the rules it needs and is not padded to the ~1.8k tokens arch 12.4 estimates; whether it is long enough for prompt caching is measured in E9 (E2-T6/plan-check.md note 2)
- E2-T6 plan: refusal.reason and error.code are plain str in the frozen types; anything after [DONE] is ignored (ASSUMPTION, E2-T6/plan.md)
- E2-T6 review: LLMGateway.stream stays typed AsyncIterator as ticket and arch 12.1 say; E2-T11 may narrow it to AsyncGenerator, which breaks no caller, if it needs aclosing() (E2-T6/review.md)
- E2-T6 review: a drop after finish_reason but before any content still retries once, because the ticket allows a retry until the first content token (E2-T6/review.md)
- E2-T7 research: the transport taps aiter_bytes and starts one ledger write task when a stream ends; the caller waits at most 0.1 s and the write goes on up to 5 s (ASSUMPTION; E2-T7/research.md)
- E2-T7 research: a complete 2xx post_json without usable usage writes one estimated row; a timeout or cancel before the full body writes none (ASSUMPTION; E2-T7/research.md)
- E2-T7 research: for E2-T13: drain the pending ledger writes of the transport before settle sums the ledger, and add an estimate for calls that got no status or no full body (E2-T7/research.md)
- E2-T7 research: 0007 backfills month with NO FORCE, UPDATE, FORCE, because the RLS policy hides the rows from fa_owner (probed; E2-T7/research.md)
- E2-T7 review: corrects the research entry above: on a frozen database the 5 s write limit does not free the connection (held past 90 s), and 40 blocked writes took all 15 pool connections; callers still waited about 0.1 s; for E2-T13 (E2-T7/review.md notes 4, 5)
- E2-T7 review: PASS with 10 notes; an id or budget_month that does not parse drops the whole ledger row (logged); no code triggers it today (E2-T7/review.md note 1, follow-ups/E2-T7-notes-for-later-tickets.md)
- E2-T8 research: the retriever compares EMBED_MODEL with the active generation model_id and falls back to full text on a mismatch, because nothing else stops old and new vectors mixing (E2-T8/research.md Decision 1)
- E2-T8 research: an old api image on a 0008 database is not covered by that check; run `alembic downgrade 0007` before an image rollback (E2-T8/research-check.md N1)
- E2-T8 plan: a finite embedding value above 65504 (the halfvec limit) counts as a bad body and gives EmbedUnavailable (E2-T8/plan-check.md N1)
- E2-T8 review: PASS with 15 notes; the code part said FAIL voyage-post-unpinned, lowered by the reviewer because the code is right, no product code builds VoyageClient, and E2-T9 deletes it (E2-T8/review.md N1)
- E2-T8 review: D16 closes the two known holes; KONG_LOG_LEVEL_FILE and KONG_NGINX_PROXY_ERROR_LOG can still switch on debug logging with the key, open before this ticket (follow-ups/E2-T8-kong-debug-log-variables.md)
- **D17 (T15), Kong debug log.** T15 already edits `kong/entrypoint.sh`, so it takes items 1 and 2 of `follow-ups/E2-T8-kong-debug-log-variables.md`: refuse `KONG_LOG_LEVEL_FILE` and every `KONG_NGINX_*ERROR_LOG`, with a test for each. Item 3 (`OPENAI_UPSTREAM_URL` in AWS) stays with E7-T8.
- E2-T9 research: the client is typed KongPost and also catches InvalidURL, ValueError and RecursionError; the two exceptions of the ticket let a non-JSON body escape (E2-T9/research.md Decisions 1, 2)
- E2-T9 research: only finish_reason stop with no refusal and no repeated JSON key passes (ASSUMPTION); no reply size cap in the client, it would belong in the transport (E2-T9/research.md Decisions 5, 8)
- E2-T9 review: PASS at 40e8ed3 with 2 notes, both in follow-ups/E2-T9-notes-for-later-tickets.md (RERANK_CANDIDATES lower bound; accept test for the JWKS URL) (E2-T9/review.md)
- E2-T15 research: embeddings keep gzip and the plugin inflates a copy in the log phase; this replaces the ticket line Accept-Encoding identity, which can cut a reply with status 200 (measured; E2-T15/research.md Decision 2)
- E2-T15 research: plugin priority 760; a call that Kong itself refuses (401, 413, 429) gives no generation (E2-T15/research.md Decision 1)
- E2-T15 research: embeddings has five plugins, the chat routes four, because D11 and D13 put request-transformer beside ai-proxy (E2-T15/research.md)
- E2-T15 research: D17 is widened to every KONG_*ERROR_LOG, with one exception: the exact value our own image sets (measured; E2-T15/research.md Decision 9)
- E2-T15 plan: cached tokens above prompt tokens count as unknown: no input_cached_tokens, no cost (executor, from research-check.md notes)
- E2-T15 review: PASS at f6c317d after one fix round; for E2-T11: bind request_id and tenant_id before the rerank call (E2-T15/review.md, follow-ups/E2-T15-bind-ids-before-rerank.md)
- E2-T15 review: the executor merged master after the review stage opened, so the engine marked the PASS at f6c317d stale; a third, short review runs on the same sha (process slip, no code change)
- **D18 (E2-T11), event order criterion (ticket line 110).** The one `status` between the last `citation` and `done` is read as "one or more": `answering done` and `verifying done` both really end there. The steps table, arch 06 6.2 and ADR-081 win. The test pins the exact list, which is stricter; acceptance uses this reading (E2-T11/research.md Decision 1)
- E2-T11 research: a stage that never ran sends one `skipped` and no `start`; `verifying start` goes before the first delta (E2-T11/research.md Decisions 1, 10)
- E2-T11 research: SSE library is fastapi.sse of fastapi 0.168.1 (EventSourceResponse, format_sse_event, KEEPALIVE_COMMENT) with our own SSE_PING_S loop; sse-starlette is removed; its telemetry is switched off because it can log exception text (D8; E2-T11/research.md Decisions 2, 3, 24)
- E2-T11 research: XREAD "15 s" is the socket timeout of its own client, BLOCK is 12 s, because equal values raise (measured; E2-T11/research.md Decision 5)
- E2-T11 research: shutdown waits turn_deadline_s + 5 s for running turns, then cancels; api gets stop_grace_period 75s (E2-T11/research.md Decision 6)
- E2-T11 research: check_input(text, request_as_of) and VerifyResult with the kept citations, the shapes of E6-T2 and E6-T1; arch 12.1 names one argument (E2-T11/research.md Decision 26)
- E2-T11 research: answer(principal, ChatRequest, idempotency_key) is awaited, so 404, 409 and 503 come before the stream (E2-T11/research.md Decision 4)
- E2-T11 research: no migration; seq 0 data holds the finished steps until E2-T17 adds messages.steps (E2-T11/research.md)
- E2-T11 plan: save, cache put and settle each get 2 s (STORE_LIMIT_S, ASSUMPTION) and are abandoned after it; settle and the end mark also run after a shutdown cancel (E2-T11/plan.md item 28)
- E2-T11 plan: shutdown waits at most turn_deadline_s + 13 s (73 s by default, under stop_grace_period 75s); a larger TURN_DEADLINE_S needs a larger grace (E2-T11/plan.md item 41)
- E2-T11 plan: a skipped step carries duration_ms 0; a guard failure saves no message rows; settle runs also with no reservation (E2-T11/plan.md Decisions)
- E2-T11 build 2: the turn deadline holds on a frozen database: the stages run in their own task and are abandoned 1 s after the cancel; the shutdown bound stays turn_deadline_s + 13 s (measured on a paused Postgres; E2-T11/execution.md)
- E2-T11 build 2: shutdown grace is 4 s and the cancel wait 9 s (was 5 and 8); the sum of 13 s does not change (88d58d9)
- E2-T14 research: the limit is a decorator dependency on POST /v1/chat, after 401 and before 422 and the Idempotency-Key check, so every POST with a valid token and decodable JSON counts (E2-T14/research.md Decisions 1, 2)
- E2-T14 research: ApiError gets a headers field for Retry-After; the rate check catches Exception, not only ValkeyError, so an unknown client error still allows (E2-T14/research.md Decisions 3, 4)
- E2-T14 ship: PR 547 merged as dff6d7f; backend, compose, kong and security gates are green on the PR and on master (D14; gh check-runs of dff6d7f)
- E2-T16 research: D10 falls back to our own byte count in a plain ASGI EdgeMiddleware; Starlette max_body_size answers plain text when the length is declared and ChatRoute turns the chunked case into 422 (measured; E2-T16/research/body-limit.md)
- E2-T16 research: MAX_MESSAGE_BYTES is bound to request_max_bytes here, 2 lines (E2-T16/research.md)
- E2-T16 research: JSON logs use WriteLoggerFactory because lines of 2 workers break each other (measured; E2-T16/research/order-sse-workers.md)
- E2-T16 ship: compose was red once on PR 548 because host port 38100 was in use on the runner (ephemeral range); the failed job was run again, no code change (run 52999831112, follow-ups/E2-T16-compose-check-ports.md)
- E2-T16 ship: PR 548 merged as 7333dc2; the merge came 1 to 3 s before compose-gate and kong-gate reported, all jobs under them were green by then (D14)
- **D19 (T17), extra items.** T17 edits `tests/compose/check_compose.sh` for the head pin, so it also moves the two port sets of that file under 32768 (`follow-ups/E2-T16-compose-check-ports.md`): `compose` can go red at random until then. Its migration also adds the two `messages` indexes that E2-T11 measured as missing: `(tenant_id, conversation_id, id)` and `(tenant_id, turn_id)`, or the same with `created_at` if the T17 queries sort by it; a query plan proves the use.
- E2-T17 research: messages sort by id alone (ids of new_id sort by time, question first); created_at is only shown (E2-T17/research.md)
- E2-T17 research: GUARD_ERROR on feedback is 503, not retryable (ASSUMPTION); compose check ports move to 13xxx and 14xxx, as 15432 and 25432 collide (E2-T17/research.md)
- E2-T17 build: every /v1/ answer gets Cache-Control no-store in edge.py unless the route sets its own; the chat streams keep no-cache (arch 17.10, E2-T17/review.md)
- E2-T17 build: a deleted conversation is 404 also for a same-key replay and the events route; 0009 has a third index for the conversation list (E2-T17/plan.md)
- E2-T17 ship: PR 549 merged as e477289 at 19:11:15Z, before backend-coverage (+14 s), backend-gate (+24 s), kong-plugin (+51 s) and kong-gate (+60 s) had a result, as they are not required checks; all ended green, and all gates on master are green (D14)
- **D20 (T13), size of the reservation.** T11 reserves for 6,100 input tokens, but 4 history turns of 16 KB plus a 16 KB question gave about 36,000 (measured). Arch 09 9.5 says no paid call without a reservation, so the reservation must cover the call. Before the answer call, compare the worst case of the real request with what is reserved and `top_up` the difference; refused = passages only, as for a refused `reserve`. This may change `pipeline.py` of T11 for this one step; it overrules the ticket line "Change nothing else in the E2-T11 code". Another method is allowed if it gives the same guarantee.
- E2-T13 research: a per-turn advisory lock closes a turn and settle deletes the reservation; a late reserve is released by settle or never commits, top_up after settle is False, reserve of a turn with ledger rows is refused. Limit: a fresh reserve of a turn that settled with zero spend is accepted; no code path does it and it can only over-count (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: the settle estimate is the smaller of amount minus ledger sum and the sum of the bounds of unanswered calls; arch 09 9.5 "the missing part, up to the amount" wins over the ticket wording, else each cached answer costs about 0.015 USD. A failed append and a dead turn still count the whole rest (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: a 5xx that Kong proxied is estimated, as its 502 "refused" and "closed after the request" look the same; Kong-made and ALB-made (server: awselb/) 5xx, connect errors and other 4xx cost 0. Known small under-count that the arch orders: an ALB 502 after a Kong task dies in mid-call costs 0 (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: used_usd and amount_usd stay numeric(12,6), llm_ledger.cost_usd stays plain numeric; settle and import round the sum of each turn up to 6 places, so 0.0000004 is 0.000001 and never 0 (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: missing usage is priced at body bytes, not bytes / 3 (changes the E2-T7 assumption), so the bound is never below the real cost; hidden provider tokens are UNVERIFIED until E9-T1 (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: D20 is a top_up of the full worst case of the answer body just before the answering step; refused gives passages only. Rerank tops up only its excess over 0.015; refused skips the rerank (E2-T13/research.md, research-check.md PASS)
- E2-T13 research: fa_eval may insert ledger rows only for the eval tenant (ticket line 28; arch 05 5.4 disagrees with itself) (E2-T13/research.md, research-check.md PASS)
- E2-T13 accept: three "next edit" items of T7, T8 and T9 are not done here: a test for AT TIME ZONE in the 0007 backfill, EMBED_DIM limited to 1024, an accept test for an https COGNITO_JWKS_URL. None touches budgets; they are listed for E2-T12 in follow-ups/E2-T13-notes-for-later-tickets.md (E2-T13/acceptance.md)
- E2-T13 review: cached and written token counts of a reply must be within prompt_tokens, else the call is priced at its byte bound; one bad reply could lock a tenant for good (commit 9f5e6bc, E2-T13/review.md)
- E2-T13 ship: PR 550 was held as a draft until every check had a result, then set ready so that pr-ticket turns auto-merge on again; the required list leaves out coverage and the gates (D14; owner step: branch_rules.py)
- E2-T13 ship: PR 550 merged as eac206a at 22:19:50Z after all 18 PR checks passed; backend, compose, kong and security gates are green on master (D14; gh check-runs of eac206a)
- E2-T12 research: breaker, shed level and slot live in the gateway instance, role answer only; Kong own 429 is told by its x-kong-response-latency header and starts no level (E2-T12/research.md)
- E2-T12 research: a luna 429 slow_down is "low", any other luna 429 is "refused"; if terra was never sent, the D20 top-up pays the luna call (E2-T12/research.md)
- E2-T12 research: the httpx limit of 100 connections is lifted, else 100 held streams starve the rerank; beyond the ticket, name it in the PR (E2-T12/research.md)
- E2-T12 plan: a luna answer is saved and metered as luna but never cached, because the cache key names terra (E2-T12/plan.md Decision 1)
- E2-T12 plan: retrieval_only comes without answer_model_unavailable when luna is not tried (E2-T12/plan.md Decision 3)
- E2-T12 plan: a failed send counts as sent, so the full luna amount is reserved; it over-reserves at worst (E2-T12/plan.md Decision 7)
- E2-T12 review: a level lasts at most one hour (MAX_LEVEL_S), so a nonsense header cannot keep a model off for all tenants; a longer real limit gives a new 429 (E2-T12/review.md N2)
- E2-T12 review: between two 429s the newer one sets the end time, also when it is earlier, because it is the latest word of the provider; only a reply that is not a 429 may not shorten the level (E2-T12/review.md F5, narrows plan Decision 9)
- E2-T12 review: the error body of a 429 is read for at most 1 s and 64 KB, then its code is unknown (E2-T12/review.md F2)
- E2-T12 accept: on a client disconnect the turn runs on, so its slot is freed when the turn ends, not at the disconnect (E2-T12/acceptance.md)
- E2-T12 ship: PR 551 was held as a draft until all 18 checks passed, then merged as ff6bfc3 at 2027-01-01T00:04:51Z; backend, compose, kong and security gates are green on master (D14; gh check-runs of ff6bfc3)

## Arch notes to record in sage
- ADR-054 addendum (chat routes are plain Kong services with `request-transformer`): text in FinAdvisor `docs/spikes/S-K1.md`.
- ADR-056 and ADR-057 addenda: texts in `docs/spikes/S-E1.md` and `S-L1.md`; they say "not measured".
- 05 5.3: new columns, three indexes and the feedback unique key (E2-T17); `llm_ledger.cost_usd` is plain `numeric`, with a round-up per turn (E2-T13).
- 05 5.4: `fa_eval` inserts ledger rows for the eval tenant only.
- 06 6.1: `steps`, `INVALID_REQUEST`, and `GUARD_ERROR` on feedback as 503.
- 08 8.3 row 4: the api counts the body bytes itself; Starlette `max_body_size` gives plain text or a 422.
- 09 9.5: the turn lock, the byte bound, and how the estimate row is calculated.
- 11 tech stack: `fastapi.sse` of fastapi 0.168.1 with our own ping; `sse-starlette` is gone.
- 17.10: `no-store` in the arch, `no-cache` on the two chat streams in the code.
