verdict: FAIL paid-run-data-and-pass-rules
sha: a487aa9c8e536f23fb0f5fdaf00ce9a6f0c7c3af

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/scripts/spikes/s_l1.py:393 (s_l1.py:641, s_e1.py:423) | The folder of `--out` is checked only when the note is written, after every paid call; the note is not printed either. | `--live --out <missing folder>/x.md` (for example the documented `../docs/spikes/...` run from the repo root): FileNotFoundError after all requests (s_l1 6 with `--n 1`, s_e1 5 with `--n 1 --rerank-n 1`); a full run loses about $3 and about 2,000 calls of data. | In `arg_parser`/`main`, fail before the first request when `out.parent` is not a directory (or mkdir it). Add one test. |
| fix | backend/scripts/spikes/s_l1.py:453, 481-500 | Latency rows require `ok == calls` (HTTP 200), not one sample per call. Calls with no first sentence are dropped from the sample, and short `sufficient=false` answers enter the full-call p95. The row still prints `ok=20/20`. | 19 of 20 measured terra answers `{"sufficient":false,"sentences":[]}`, one fast real answer: "first sentence after first delta" PASS (one sample), "terra full answer" PASS 1.36 s, "strict-schema streaming" PASS 21/21. The reader sees n=20. Refusals do the same to "first content delta" (that case is caught by the schema row). | For the sentence row require `len(sentence) == calls` (or count only `sufficient=true` answers and require all), judge full answer on `sufficient=true` answers, and print the sample count `n=` in each row. |
| fix | backend/tests/spikes/test_s_l1_script.py:266 | No test asserts any S-L1 verdict or threshold (700/1800, 350/700, 124, 8 s, 410,000/550,000, all-valid). `_check_note` only checks that Fallback agrees with the Verdict. S-E1 asserts only PASS for latency, no FAIL above 350 or 700 ms. | Replacing any `passed=` expression in `_rows` with `True` leaves the suite green, so a later edit can write a wrong PASS on the paid run. (Today's rules are right: see boundary results below.) | One parametrized test on `_rows` with canned `AnswerResult`: at the limit PASS, just over FAIL; same for the S-E1 latency rows. |
| note | backend/scripts/spikes/s_l1.py:142-146, 280-282 | A `null` usage field is not treated as missing. | `prompt_tokens`, `completion_tokens` or `cache_write_tokens` = null in one reply: TypeError, run dies, nothing written (both scripts). `usage: null` and `prompt_tokens_details: null` are safe. OpenAI is not known to send these nulls. | `usage.get(k) if not None else bound`; append cached/written only when not None. |
| note | backend/scripts/spikes/s_l1.py:157, s_e1.py:185 | Budget abort writes nothing. | A run that passes the limit late (hedge with the default $4) loses the finished measurements. Estimate with OpenAI reporting no `cache_write_tokens`: about $3.9 of $4. Ticket asks for abort non-zero, so only raise the default or print partial stats. | Run live with `--budget-usd 8`. |
| note | backend/scripts/spikes/s_l1.py:433, 512 | `--n 0` gives "strict-schema streaming: PASS" (and the addendum lists PASS) from the two unanswerable calls only. `--n 1` can PASS every S-L1 row and the S-E1 embedding and rerank-latency rows from one sample. `--rerank-n 0` correctly FAILs. | Wrong PASS only on an odd command line; `n=` / `ok=` shows it. | Require `--n >= 1` (argparse). |
| note | backend/scripts/spikes/s_e1.py:337 | Rerank latency can PASS while most calls fail fast (500/429 are not latency samples). | The failures row then FAILs and the result prints the count, so it is visible. | none needed |
| note | backend/scripts/spikes/s_l1.py:92 | All passages end in the same padding sentence (most of each 2,400 chars). | A quote of the padding counts as a hit in any cited passage, so quote accuracy can read high; the rerank input is mostly filler. | Vary the padding if quote accuracy matters. |

## Acceptance criteria
| criterion | code | test |
|---|---|---|
| 1 bodies, metrics, over-budget | s_l1.py:106, 134, 157, 223, 266; s_e1.py:56-105 | test_s_l1_script.py::test_request_body, ::test_metrics, ::test_over_budget_aborts; test_s_e1_script.py::test_request_body, ::test_parse_scores (met) |
| 2 rerank failure rate, 3/4/999, hedge | s_e1.py:105, 141-215 | test_s_e1_script.py::test_rerank_failure_rate, ::test_rerank_hedge, ::test_rerank_hard_timeout (met) |
| 3 stub notes UNVERIFIED, no PASS | s_l1.py:326; docs/spikes/S-L1.md, S-E1.md | test_spike_result_files.py::test_s_l1_s_e1_notes (met) |
| optional live | s_l1.py:451, s_e1.py:318 | unmet by design (no key, D5); offline ::test_live_note |
| 5 one rate-limit line | s_l1.py:583; S-L1.md "## Rate limit" | ::test_s_l1_s_e1_notes (met) |
| 6 up.sh stub/live/down | s_k1/up.sh:54-67, 98 | no pytest (by hand, PR output); not run here, infra reviewer |

## Own-input results (input -> expected -> actual)
- role-only, "", null content deltas, then content at 0.5 s -> ttft 0.5 -> 0.5
- content cut inside `\"q` and after a `}` inside a string; first delta t=1, object closes in the 4th piece at t=4 -> sentence 3 s -> 3 s (not earlier)
- `"sentences":[]` -> no sentence time, valid -> None, valid
- tokens 300, first delta 2 s, end 5 s -> 100 tok/s -> 100.0
- percentile of 1..20 -> p50 10.5, p95 19.05 (inclusive) -> same
- quote: other case -> hit, hit; across line break -> hit, hit; wrong passage -> miss, miss; "" and blank -> miss, miss; S6 with 2 sources -> miss, miss
- cut stream -> status 0, excluded -> status 0; error event, non-dict chunk -> status 0
- refusal -> invalid, no ttft -> same; finish_reason length -> invalid -> same (its total time stays in the latency sample)
- boundaries: ttft 0.700 / sentence 0.350 / total 7.4999 -> PASS -> PASS; 0.701, 0.351, 7.5, 123 tok/s -> FAIL -> FAIL; tier 410,000/550,000 -> PASS
- rerank: httpx timeout, hard timeout, 500, transport error, non-JSON 200, missing id, repeated id, score 101 -> 1 failure each -> 1 each; unknown id -> 0 failures, unknown 1 -> same
- 3 of 1,000 -> PASS; 4 of 1,000 -> FAIL; 0 of 999 -> FAIL -> same
- hedge: first bad second good -> 0; first slow second good -> 0; both bad -> 1 -> same

## Checked and fine
- pytest tests/spikes (worktree.py) -> "47 passed in 1.38s"
- ruff check . -> "All checks passed!"
- ruff format --check . -> "114 files already formatted"
- request bodies vs arch 12.4 and D11/D12: model in every body, explicit cache mode, breakpoint only in S-L1
- live stub guard: chat id `chatcmpl-stub` stops both scripts before a note is written (existing tests, read)
- scope: 11 changed files all serve the ticket or plan; stub change keeps run.sh events count
- worktree clean after review

## Not checked
- up.sh, kong-live.yml, docker, port 8100 -> infra reviewer owns them
- mypy, make test-unit, run.sh regression -> not in my brief
- --live against OpenAI -> forbidden; real tier headers, strict-schema acceptance and real usage shape are UNVERIFIED
