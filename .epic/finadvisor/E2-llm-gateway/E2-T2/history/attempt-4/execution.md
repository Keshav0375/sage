# E2-T2 execution

## Attempt 1 (fix loop: review `live-run-not-safe` at a487aa9)

sha: b9d8964474381cb2d19e691c58bf1533e2387a87 (tree clean)

### Findings fixed
| # | edit | test that fails without it |
|---|---|---|
| 1 | `up.sh`: after `remove_all`, exit 1 when something answers on 127.0.0.1:8100 | by hand, below |
| 2 | `kong-live.yml`: `/llm/embeddings` removes `apikey`; the warning in both scripts corrected | by hand, below |
| 3 | `s_l1.make_client`: `trust_env=False` | `test_client_url_and_headers` |
| 4 | without `--live`, a 200 chat reply that is not the stub's stops both scripts | `test_live_flag_must_match_the_upstream[False]`, `test_no_live_flag_refuses_a_real_upstream` |
| 5 | terra latency rows need one first-sentence sample per call, the rate row one speed sample; counts printed | `test_terra_rows_need_a_sample_from_every_call` |
| 6 | `--out` checked while parsing (parent folder missing, or the path is a folder), before any request | `test_bad_out_path_sends_nothing` (both files) |
| 7 | `_rows` limit tests: six S-L1 rows, embedding and two rerank latency rows | `test_row_limits` (both files) |
| 8 | both live recipes (note and docstring) end with `up.sh down` | none (text) |

No existing assertion was changed or removed. `stub_openai.py` is unchanged, so `run.sh` was not run again.

### Proof that the new tests fail without the fixes
- Both scripts put back to a487aa9: `9 failed, 50 passed` (fixes 3, 4, 5, 6). Restored after.
- Each of the 9 rows of fix 7 forced to `passed = True`, one at a time: `test_row_limits` failed 1 or 2 cases every time.

### Commands (all through `worktree.py run E2-T2`)
| command | summary |
|---|---|
| `pytest tests/spikes` | `77 passed` |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `114 files already formatted` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `make test-unit` | `652 passed, 127 deselected, 5 warnings` |
| `scripts/check_no_litellm.sh` | exit 0 |
| `shellcheck up.sh` | exit 0 |
| `gitleaks git --log-opts=71110ce..HEAD` | `no leaks found` |
| `s_l1.py --out ../docs/spikes/S-L1.md` (stub, default size) | `spend (estimate): $0.5116 of $1.00` |
| `s_e1.py --out ../docs/spikes/S-E1.md` (stub, default size) | `spend (estimate): $3.0489 of $4.00` |

Notes after the stub runs: only the warning and live-run lines differ, no `Verdict: PASS`, rate limit `TBD`.

### up.sh output (`OPENAI_API_KEY` unset unless shown)
```
== another process on 127.0.0.1:8100 (python http.server)
up.sh: another process listens on 127.0.0.1:8100; stop it first; nothing was started
exit 1
containers: [] networks: []
requests the other process got: 0
== up.sh stub, three times (runs 2 and 3 over its own running stack)
up.sh: Kong is ready on http://127.0.0.1:8100/llm (stub)     exit 0   (x3)
== four routes, caller sends `apikey: dummy-caller-key`
answer 200 / degrade 200 / aux 200 / embeddings 200
/v1/chat/completions apikey: absent | authorization: Bearer demo-stub   (x3)
/v1/embeddings apikey: absent | authorization: Bearer demo-stub
answer/x 404
fa-s-k1-live-kong 8001/tcp, 8443-8444/tcp, 127.0.0.1:8100->8000/tcp
up.sh down       exit 0, no s-k1-live container or network left
up.sh live       (no key, then "   ")  "OPENAI_API_KEY is blank; nothing was started"  exit 2
```
Port 8100 is free. The 8 `rc-e2t2-12153` containers and their networks were not touched.

### Decisions and limits
- Fix 6 also refuses an `--out` that is a folder (same loss). An unwritable folder is not checked.
- One run of my own test check hung in real pacing (old code, `--live`, 2,000 MockTransport calls); I stopped that pytest process, which was mine, and gave the test `--n 1 --rerank-n 1`. No real upstream was called.
- Unverified, as before: `up.sh live` with a key and every `--live` path against OpenAI.
- The review's "Notes" were left, as asked.
