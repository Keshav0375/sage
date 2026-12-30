verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

No blocker or fix stands. All four lenses read the diff against origin/master again and each gives PASS. HEAD is f6c317d and the tree is clean (all four parts ran the two git commands). origin/master (f9f5fc3) is still an ancestor of HEAD.

"Reused" below means evidence from history/attempt-3/review.md at the same sha. The Docker suites were not repeated.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note M1 | kong/plugins/langfuse-tracer/handler.lua:87-89,151-162 | A negative or fractional token count is exported, not treated as unknown | `usage` with cached -3 gives a negative cached cost in Langfuse. OpenAI does not send this; the ledger is not touched | code |
| note M2 | tests/kong/langfuse_cases.py:160-169; stub_openai.py:245 | No tracer case sends `X-Stub-Split` | A later change that loses `usage` cut over two chunks might pass. The code is right today: 209 cut points tried, same export each time | code |
| note M3 | tests/kong/test_render.py:201-208 | Kong prices are compared with literals, not with `PRICES` of prices.py | A later price change in prices.py alone stays green, and Langfuse shows the old cost. All five are equal today (I compared them too) | ai |
| note M4 | tests/kong/check_langfuse_tracer.sh:38-47 | A failed run removes Kong without printing its log | A red `kong-plugin` job must be reproduced locally to find the cause | infra |
| note M5 | backend/src/llm_gateway/transport.py:63 | A bound empty-string `tenant_id` is hashed, not left out | Langfuse gets the hash of an empty string. No code binds one | code |

## Result per review skill

| skill | result | report |
|---|---|---|
| sde:review-code | PASS, 4 notes (M1, M2, M5, old N1) | research/review-code.md |
| sde:review-security | PASS, 1 note (dropped below) | research/review-security.md |
| sde:review-infra | PASS, 1 new note (M4), the rest known | research/review-infra.md |
| sde:review-ai | PASS, 1 new note (M3) | research/review-ai.md |

## New evidence at this sha

- Criteria: all 14 map to code and a test. Six were run now (5, 6, 9, 12, 13, 14); eight rest on the reused Docker runs (1, 2, 3, 4, 7, 8, 10, 11).
- Plugin logic: the real handler.lua ran in kong:3.9.5 with a fake `kong` and `ngx`, on about 20 odd inputs (every split, CRLF, null or repeated usage, empty body, 4xx and 5xx, cut gzip). Only M1 came out. This proves the Lua logic, not nginx chunking.
- Gateway: 55 stubbed cases on master and on HEAD give the same calls, bodies, events and ledger rows. Each retry and the degrade call sent the right request id, tenant hash, prompt version and sample flag. Bad context values never failed or changed a call.
- Export request: TLS is verified, redirects are not followed, odd keys never reach the output or the rendered file. Over 29 hosts, none that the api refuses turns Kong's export on.
- Certificate depth (security left this open): closed by research/queue-export.md:142-144. With the image defaults Kong got 200 from `cloud.langfuse.com` and `us.cloud.langfuse.com`; the chain has one intermediate, which depth 1 allows.
- Tests run now: `tests/llm_gateway` 200 passed; four backend files of this ticket 155 passed; tests/ci 72 OK; tests/kong 16 OK on macOS and on Linux; actionlint and compose config exit 0; gitleaks no leaks.
- shellcheck exits 1 for one info line, SC2016 at tests/kong/check_kong.sh:109, a line outside this diff. The new script and entrypoint.sh are clean.

## The earlier finding, closed-port-case-vacuous
Still fixed. I read check_langfuse_tracer.sh:131-142: it polls up to 15 s for `export failed: no response`, which is the text of handler.lua:105, and fails when it does not appear. The mutation proof is reused.

## Dropped findings
- "Kong exports although LANGFUSE_ENABLED=false" (security and infra, note): the ticket orders it (export stops when host or keys are unset or placeholders), .env.example:129-131 states Kong's rule, and follow-ups/E2-T15-export-stop.md gives the switch to E8-T5.

## Known notes that still stand
N1 to N4 of history/attempt-3/review.md, and notes 1, 2, 4 and 6 to 10 of history/attempt-2/review.md. Their lines are unchanged. None fails the ticket.

## Follow-ups (real, but outside this ticket)
- Already filed under follow-ups/: E2-T15-bind-ids-before-rerank, -client-request-id, -export-stop, -kong-env-debug-injection, -kong-stop-timeout.
- Optional, for the next ticket that opens these files: M1 to M5. Each is a change of a few lines.

## Not checked
- check_langfuse_tracer.sh, check_kong.sh, check_compose.sh, `make test-unit` in full, ruff and mypy: reused, not repeated.
- `kong-plugin` on a real GitHub runner (amd64): the PR checks show it.
- Real OpenAI and an authenticated export to real Langfuse (E9-T3); full `make test-integration`; more than one Kong worker; pip-audit and trivy.
