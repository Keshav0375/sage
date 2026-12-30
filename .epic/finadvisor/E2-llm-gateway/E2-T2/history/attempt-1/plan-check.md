verdict: FAIL plan-missing-criterion

Paths: `plan.md`, ticket = `context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-spikes-s-l1-s-e1.md`, W = `context/.runtime/sde/worktrees/E2-T2` (head 71110ce).

| check | result | evidence (file:line or command) |
|---|---|---|
| every acceptance criterion has a test or a valid `after merge` | ok | plan.md "Criteria" 1-6 against ticket "Acceptance criteria"; live run needs a key (decision.md D5); up.sh is by hand per ticket "Tests", commands given |
| `after merge` not used to dodge | ok | the live path is still tested with MockTransport (`test_live_note`, both scripts) |
| every S-L1 metric found in a plan step | fail | found: TTFT and first-sentence p50/p95, tok/s, full p95, output tokens, schema-valid share, quote accuracy, sufficient=false, cached/write tokens, store=false, tokens per minute (plan `summarize` keys, edit 6). Missing: luna full-answer estimate (edit 6 luna records stop at "full call p95"; ticket S-L1 "Record per model: ... full-answer estimate"); requests per minute of the tier (plan "Rows" rate tier and records hold tokens only; the only use is `max(600, ...)`, which hides a lower value; ticket S-L1 "requests and tokens per minute") |
| every S-E1 metric found in a plan step | fail | found: embed p95, vector length, rerank p95 at 15 and 30, failure rule, unknown ids, score range per id, top-6 share. Missing: p50 for embedding and for rerank 15 and 30 (ticket S-E1 "latency p50/p95"; no p50 in the plan's s_e1 contract, rows, records or edit 7) |
| score stability compares replies to one identical input | ok | edit 7: first `--n` valid replies of one fixed body per candidate count, 15 and 30 kept apart |
| every flag found | ok | plan "Command line": `--live`, `--n` 20, `--budget-usd` 1.0/4.0, `--out`, `--rerank-n` 1000, `--hedge-ms` off |
| shared names and note formats equal in test and edit parts | ok | row names and order equal `research/scripts-tests-ci.md` NOTES; `Threshold/Result/Verdict/Fallback`, `## Fallback`, `Addendum`, rate line, verdict group `(?: \(.+\))?` and test names match between contract, test notes and edits |
| stub spend against `--budget-usd` recomputed | ok | from stub usage (W `s_k1/stub_openai.py`) and plan prices: s_l1 22 terra x $0.02114 + 22 luna x $0.00211 = $0.51 of 1; s_e1 1000 x $0.00101 (15) + 1000 x $0.00199 (30) + 21 embeds $0.003 = $3.0 of 4; the last pre-call upper bound ($0.0028) still fits. Call counts 44, 2001, 21 match the flow |
| cost_usd examples and test_metrics numbers | ok | 1385, 1510, 7250 micro-USD; 400 ms, 300 ms, 200 tok/s, 1.9 s recomputed by hand |
| paths and symbols exist or are marked new | ok | W `s_k1/{stub_openai.py,kong.yml,kong-fallback.yml,run.sh}`, `docs/spikes/`, `Makefile:41`; `worktree.py` has `--slot compose` |
| callers of changed symbols | ok | grep `stub_openai` in W backend/tests, backend/scripts, .github, tests, Makefile: only `run.sh:57`; `chat_reply` and `chat_stream_events` are used inside the stub; run.sh checks read no content text the change alters |
| change-together table | ok | no setting, dependency, integration test, CI job, table or top folder added |
| arch match | ok | 12-ai-system.md 12.2 (rerank 1.5 s, 0.3% of 1,000, hedge 700 ms, 124 tok/s), 12.3 prices and routes, 12.4 body and schema; 12-1 12.15 0.41M/0.55M and Build cap; 10.1; ADR-056, 057, 060, 061 |
| D5, D11, D12 | ok | D4 chat routes, rendered auth placeholder, `model` in every body, stub verdict not PASS |
| stale providers | ok | none added |
| finadvisor-map rules | ok | no product code, DB or config; error messages carry route and status, no body |
| scope | ok | two `test_live_note` tests recorded as a decision; "Out of scope" respected |
| prove-it commands exist or are added | ok (not run) | `up.sh` and the scripts are added by the plan; none executed, no code yet |

## Fix
- S-E1: the embedding row and both rerank latency rows (or `## Record only` entries) must state p50 as well as p95 (`UNVERIFIED` in a stub note).
- S-L1: the luna records must include the full-answer estimate (`full_answer_s`, 0.5 s + full call p95).
- S-L1: the note must record requests per minute as read from `x-ratelimit-limit-requests` (per route or model, TBD if absent), in the rate tier result or a record, not only the floored `KONG_LLM_RATE_LIMIT_PER_MINUTE`.
