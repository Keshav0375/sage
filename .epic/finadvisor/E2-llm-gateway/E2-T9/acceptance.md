verdict: PASS
sha: 40e8ed3871afe44d064d46fe0c4ee21f36f37e2b

All commands run by the acceptance checker through `worktree.py run E2-T9`. Paths are under backend/.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. first 15 in RRF order, one call, also after a 500 | met | tests/unit/test_rerank.py::test_sends_first_15_once PASSED (asserts the sent list for 200 and 500, one request each) |
| 2. replay keeps top 6 with score/100, 0 live calls; request body | met | ::test_replay_keeps_top_6 and ::test_request_body PASSED; own capture over a real socket: model gpt-6-luna, reasoning_effort none, store false, mode explicit, max_completion_tokens 1000, no prompt_cache_breakpoint, strict true, 15 candidates |
| 3. extra id 99 ignored | met | ::test_unknown_id_ignored[99] PASSED (with -1, 15, huge, repeated-99) |
| 4. bad replies, 500, > 1,500 ms give RRF, degraded, no score; defaults 1500/15 | met | ::test_failures_keep_rrf_order 58 cases PASSED; tests/test_settings.py::test_rerank_defaults PASSED; own probe below |
| 5. RERANK_MODEL != AUX_MODEL fails boot naming both | met | tests/test_settings.py::test_rerank_model_must_equal_aux_model PASSED; src/config.py cross-field rule message names both |
| 6. gate scripts exit 0, thresholds gpt-6-luna and demo | met | fit_gate.py --check fit=0; check_gate_committed.py committed=0; src/retrieval/gate_thresholds.json rerank_model gpt-6-luna, demo_set true; test_gate.py::test_committed_config_loads_and_is_labelled_demo PASSED |
| 7. no voyage/rerank-3 left; make test-unit | met | git grep on the listed paths: no output, exit 1 (README.md, CLAUDE.md, docs/ without spikes: also none); make test-unit 894 passed |
| 8. gate, lifecycle, probes pass with the boot check | met | 251 passed in the targeted run, incl. test_stale_thresholds_detected, test_default_models_are_clean, test_readyz_ok_with_stub_db_and_default_models |
| 9. stub Kong integration test, pin count | met | tests/integration/test_rerank_stub_kong.py::test_rerank_through_stub_kong PASSED; tests/test_service_gate.py:58 count 1; test_integration_selection_lists_every_former_requires_db_test PASSED; make test-integration 132 passed |

Own probe (not from the tests; real KongTransport against a localhost server, 30 passages, default 1,500 ms):
finish_reason tool_calls, message as a string, choices as an object, empty content, fenced JSON, one-based ids,
"88%" scores, scores null, nested wrapper, empty 200, truncated body, hang-up, 1.6 s reply, HTTP 502.
All 14 gave RRF order (first 6), degraded=True, no score, exactly 1 call. A good reply as control gave scores, degraded=False.

Import rule: `grep -rn KongTransport src/retrieval` finds nothing (only KongPost from llm_gateway.types).
Tree clean; HEAD equals the sha of tests.md and review.md; diff holds no secret pattern, no TODO/FIXME, no
skip/xfail/type: ignore; .env not tracked; no Claude text in commits. noqa N818 moved with RerankUnavailable;
F811 is a fixture import in a test. Deleted Voyage tests are ordered by the ticket.

Not re-run by the checker (no criterion needs them): check_compose.sh, ruff, mypy (tests.md: exit 0; CI runs them).

## Follow-ups (after merge, needs a human, or unverified with demo values)
- CI gates on the PR: wait for each result after merge (D14).
- UNVERIFIED: live OpenAI through Kong, latency against 1,500 ms, score stability (E2-T2, E9-T1). The cassette is hand-made.
- Gate thresholds come from a synthetic demo set (real fit E5-T10).
- review.md N1 (lower bound for RERANK_CANDIDATES, by E2-T11) and N2 (accept test for COGNITO_JWKS_URL).
- Reply size cap in KongTransport.post_json.
- A developer .env with RERANK_MODEL=rerank-3-lite now fails boot, as intended.
