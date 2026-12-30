verdict: PASS

Attempt 2. W = `context/.runtime/sde/worktrees/E2-T2` (head 71110ce, clean). Ticket = `context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-spikes-s-l1-s-e1.md`.

| check | result | evidence (file:line or command) |
|---|---|---|
| repair: p50 and p95 for embedding, rerank 15, rerank 30 | ok | plan.md: `latency_text` and "Latency metrics" bullet in the s_e1 contract, Rows table, edit 7; test `test_s_e1_script.py::test_live_note` (regex and the `[100,200,300]` example, recomputed 200 / 290 with python3 -I) plus `_check_note` |
| repair: luna full-answer estimate | ok | plan.md: "Record-only labels", edit 6; test `test_s_l1_script.py::test_live_note` and `_check_note` |
| repair: requests per minute without the 600 floor | ok | plan.md: "Record-only labels" (per route, as read, TBD if absent), edit 6; test with 500 / 5000 and a no-header run; rate line stays max(600, ...) = 5000 |
| repair broke nothing else | ok | `diff history/attempt-1/plan.md plan.md`: only criterion 1, those contract bullets, three rows' threshold text, the test notes and edits 6-7 changed |
| shared names and note formats equal in test and edit parts | ok | the three labels and `latency_text` are spelled the same in contract, test notes and edits; `### <label>` under `## Record only` matches `_check_note` and does not split its `^## ` sections; stub records stay UNVERIFIED, as the all-Result assert needs; row names equal NOTES in research/scripts-tests-ci.md |
| every acceptance criterion has a test or a valid `after merge` | ok | plan.md "Criteria" 1-6 against ticket "Acceptance criteria"; live run needs a key (decision.md D5); up.sh is by hand per ticket "Tests" |
| `after merge` not used to dodge | ok | live path tested with MockTransport |
| every ticket metric has a plan step | ok | S-L1 and S-E1 "Record" lists against `summarize` keys, record list, rows. Note, not a defect: the luna TTFT and first-sentence record labels do not spell the p50/p95 text; `summarize` holds both, so the editor writes both |
| paths and symbols exist or are marked new | ok | `ls` of W s_k1, spikes, tests/spikes, docs/spikes; `stub_openai.py`, `fit_gate.py`, `run.sh` render lines, Makefile `test-unit`, `worktree.py --slot compose` read |
| callers of changed symbols | ok | grep `stub_openai` in W backend/tests, backend/scripts, .github, tests, Makefile, scripts: only `s_k1/run.sh:57`; no run.sh hit for the stub's content text or vector values |
| change-together table | ok | no setting, dependency, integration test, CI job, table or top folder added |
| arch match | ok | 12-ai-system.md 12.2 (rerank 1.5 s, 0.3% of 1,000, hedge 700 ms, about 124 tok/s), 12.3 routes and prices, 12.4 body and schema; 12-1 12.15 0.41M / 0.55M and Build cap; ADR-056, 057, 060, 061 |
| D5, D11, D12 | ok | decision.md: stub never PASS; plain D4 chat services, embeddings on `preserve`; `model` in every chat body; placeholder rendered in the container |
| stale providers | ok | none added |
| finadvisor-map rules | ok | no product code, DB or config; error messages carry route and status only |
| scope | ok | only additions to the ticket's tests are the two `test_live_note`, recorded as a decision; "Out of scope" respected |
| prove-it commands exist or are added | ok (not run) | `up.sh` and both scripts are added by the plan; nothing executed, no code yet |

## Fix
none
