# E2-T2 execution

## Tests written

sha: 4613b3f (18 test functions, `backend/tests/spikes/`)

Run 2026-12-30. ruff check and format check pass. The older tests in `tests/spikes` pass (17 passed, the new note test deselected, the two new files ignored).

Failures seen:
- A: collection error, `ImportError: cannot import name 's_l1' from 'scripts.spikes'` (no test in the file runs)
- B: the same for `s_e1`
- C: `FileNotFoundError: docs/spikes/S-L1.md`

| Test | Criterion | Failure |
|---|---|---|
| `test_s_l1_script.py::test_request_body` | 1 | A |
| `::test_client_url_and_headers` (3 cases) | 1 (URL, `apikey`, identity encoding) | A |
| `::test_metrics` | 1 | A |
| `::test_invalid_output_is_not_valid` (3 cases) | 1 (schema-valid share) | A |
| `::test_failed_calls_have_no_times` | 1 (errors, timeouts) | A |
| `::test_over_budget_aborts` | 1 (abort, cost rule) | A |
| `::test_live_note` | 4; luna full-answer estimate, requests per minute, rate limit line | A |
| `::test_live_refuses_stub_and_failed_warm_up` | 4 | A |
| `test_s_e1_script.py::test_request_body` | 1 | B |
| `::test_parse_scores` | 1 (id checks) | B |
| `::test_rerank_failure_rate` (6 cases) | 2 | B |
| `::test_rerank_hard_timeout` | 2 | B |
| `::test_rerank_hedge` (4 cases) | 2 | B |
| `::test_rerank_over_budget_sends_nothing` | 1 | B |
| `::test_stability_and_pace` | 1 (score stability, pacing) | B |
| `::test_live_note` | 1, 4; embedding and rerank p50/p95 with hand-worked values | B |
| `::test_main_aborts` | 1, 4 | B |
| `test_spike_result_files.py::test_s_l1_s_e1_notes` | 3, 4, 5 | C |

Criterion 6 (`up.sh`) has no pytest: run by hand (plan.md, "Commands to prove it").

For the editor: `s_e1.py` must `import time` and time calls with `time.perf_counter()`; `test_s_e1_script.py::test_live_note` patches it.
