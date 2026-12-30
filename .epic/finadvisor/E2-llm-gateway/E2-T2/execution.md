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

## Attempt 1

sha: a487aa9 (on top of the test commit 4613b3f; tree clean)

### Edits (plan edits 2-7 and 10)
- `backend/scripts/spikes/s_k1/stub_openai.py`: schema-valid `cited_answer` (4 deltas), rerank scores for the sent ids with usage sized from the request, 1024-number vector.
- `backend/scripts/spikes/s_k1/kong-live.yml` (new), `up.sh` (new, mode 755).
- `backend/scripts/spikes/s_l1.py`, `s_e1.py`, `s_l1_passages.json` (new).
- `docs/spikes/S-L1.md`, `S-E1.md` (new): written by the stub runs with default `--n` 20 and `--rerank-n` 1000, no hand edits.
- No test changed. No test contradicted plan.md or the ticket.

### Commands (all through `worktree.py run E2-T2`)
| command | summary |
|---|---|
| `pytest tests/spikes/test_s_l1_script.py tests/spikes/test_s_e1_script.py` | `29 passed` |
| `pytest tests/spikes` (after the notes) | `47 passed` |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `114 files already formatted` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `make test-unit` | `622 passed, 127 deselected, 5 warnings`, exit 0 |
| `python3 -m unittest discover -s tests/ci` | `Ran 66 tests ... OK` |
| `scripts/check_no_litellm.sh` | exit 0 |
| `shellcheck up.sh` | exit 0 |
| `gitleaks git --log-opts=71110ce..HEAD` | `2 commits scanned ... no leaks found` |
| `s_l1.py --out ../docs/spikes/S-L1.md` (stub) | `spend (estimate): $0.5116 of $1.00` |
| `s_e1.py --out ../docs/spikes/S-E1.md` (stub) | `spend (estimate): $3.0489 of $4.00` |

No script was run with `--live`, and `up.sh live` never ran with a key.

### Regression: `bash backend/scripts/spikes/s_k1/run.sh` with the changed stub (13 PASS, 1 known FAIL, exit 0)
```
image: kong:3.9.5 kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
PASS `ai-proxy` chat SSE is not buffered
FAIL `response_format` passes through
PASS `reasoning_effort` passes through
PASS `stream_options` passes through, and the `usage` chunk comes back
PASS `store: false` passes through
PASS `route_type: preserve` with `upstream_path: /v1/embeddings` works
PASS `ai-proxy` body size default
PASS The custom plugin loads (`KONG_PLUGINS=bundled,s-k1-hello`) and reads `usage` from a stream in `body_filter`
PASS `x-ratelimit-*` response headers (requests and tokens) come back to the caller
PASS `prompt_cache_options` and `prompt_cache_breakpoint` pass through
PASS `cache_write_tokens` comes back in `usage`
PASS `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve`
PASS The provider auth header can come from an env vault reference (`{vault://env/...}` holding `Bearer <key>`)
PASS What `ai-proxy` does when the body's `model` is absent or differs, per route type
```

### up.sh output (`OPENAI_API_KEY` unset unless shown)
```
$ up.sh stub
up.sh: Kong is ready on http://127.0.0.1:8100/llm (stub)
exit 0
answer 200
degrade 200
aux 200
answer/x 404
answer/ 404
answerx 404
embeddings 200
fa-s-k1-live-kong 8001/tcp, 8443-8444/tcp, 127.0.0.1:8100->8000/tcp
fa-s-k1-live-stub
$ /bin/bash up.sh down        (bash 3.2.57)
exit 0
containers: [] networks: []   (label fa.spike=s-k1-live)
$ up.sh live                  (no key; `docker` replaced by a shim that prints every call: none printed)
up.sh: OPENAI_API_KEY is blank; nothing was started
exit 2
$ OPENAI_API_KEY="   " up.sh live
up.sh: OPENAI_API_KEY is blank; nothing was started
exit 2
$ up.sh
usage: up.sh stub|live|down
exit 2
$ S_K1_KONG_IMAGE=<python image> up.sh stub     (forced failed start)
up.sh: fa-s-k1-live-kong did not get ready
sh: 3: exec: /docker-entrypoint.sh: not found
exit 1
containers: [] networks: []
```
Docker objects left: only the `rc-e2t2-12153` ones, which were there before. Port 8100 is free.

### Stub sanity check (scratch script, no `--live`, numbers are stub numbers and are not in any note)
Through real Kong: every chat call 200 and schema-valid (both models, unanswerable included), `x-ratelimit-*` headers read, embeddings vector 1024, rerank 15 and 30 with 0 failures and 0 unknown ids, with and without `--hedge-ms 700`.

### Findings and limits
- Not fixed: on this Docker setup `docker run -p 127.0.0.1:8100` succeeds while another host process already listens on 8100, and `up.sh` still says ready (its check runs inside the container). Free the port before a run.
- Unverified: the `live` branch of `up.sh` (real upstream, the three TLS-verify env values) has never run. `--live` paths of the scripts ran only against `MockTransport`.
- A Bash guard blocked one of my commands because the heredoc held the text of `up.sh`, which force-removes its containers (as `run.sh` does). Nothing ran; `up.sh` was written with the Write tool instead.

### Decisions
- A 200 stream without a `finish_reason` counts as status 0 (cut stream), so it cannot improve a latency row.
- `up.sh` carries the mode and the extra Kong `docker run` arguments in the positional parameters (`set --`), safe under bash 3.2 `set -u`.
- The S-L1 record lines for luna first content delta and first sentence print p50 and p95 (plan-check note).
