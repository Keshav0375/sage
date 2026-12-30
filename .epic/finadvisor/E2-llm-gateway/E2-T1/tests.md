verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

| command | exit | passed/failed/skipped |
|---|---|---|
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` | 0 | 13 PASS / 1 FAIL (row 2, `response_format`, the expected finding) / 0 skipped; 14 result lines |
| `docker ps -aq --filter label=fa.spike=s-k1` | 0 | empty output (no leftover containers) |
| `bash -c 'cd backend && ruff check . && ruff format --check . && pytest tests/spikes && mypy src/'` | 0 | ruff: all checks passed; format: 109 files already formatted; pytest tests/spikes: 17 passed, 0 failed, 0 skipped; mypy: no issues in 32 files |
| `make test-unit` | 0 | 590 passed, 0 failed, 0 skipped (127 deselected by `-m "not integration"`) |
| `make test-integration` (slot integration) | 0 | 127 passed, 0 failed, 0 skipped (590 deselected by `-m integration`); stack torn down |
| `bash scripts/check_no_litellm.sh` | 0 | no output |
| `gitleaks dir backend/scripts/spikes/s_k1` (plan.md) | 0 | no leaks found |
| `gitleaks dir docs/spikes` (plan.md) | 0 | no leaks found |

Note on command 1: the first run's exit code was not captured. The script was run a second time with the exit code and the output saved; that second run is the one reported above (exit 0, 14 result lines, 13 PASS, 1 FAIL). Both runs printed the same row results.

Command 1 row results (PASS/FAIL line text):
- PASS `ai-proxy` chat SSE is not buffered
- FAIL `response_format` passes through (expected finding of this spike)
- PASS `reasoning_effort` passes through
- PASS `stream_options` passes through, and the `usage` chunk comes back
- PASS `store: false` passes through
- PASS `route_type: preserve` with `upstream_path: /v1/embeddings` works
- PASS `ai-proxy` body size default
- PASS The custom plugin loads (`KONG_PLUGINS=bundled,s-k1-hello`) and reads `usage` from a stream in `body_filter`
- PASS `x-ratelimit-*` response headers (requests and tokens) come back to the caller
- PASS `prompt_cache_options` and `prompt_cache_breakpoint` pass through
- PASS `cache_write_tokens` comes back in `usage`
- PASS `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve`
- PASS The provider auth header can come from an env vault reference (`{vault://env/...}` holding `Bearer <key>`)
- PASS What `ai-proxy` does when the body's `model` is absent or differs, per route type

## Failures
Command 1, row 2 `response_format` passes through. Expected finding of this spike, per the goal. Key detail lines:
- `status=200 on 8 of 8 equal requests; response_format values equal: yes; whole body values equal: yes; keys that differ: none`
- `response_format key order at the stub as sent: 0 of 8 requests`
- `schema properties at the stub with sufficient first: 5 of 8 requests`
- `control: top_k sent to the chat route was removed before the stub: yes`

Row 2 is the spike finding the goal names as expected, so it does not fail the verdict.

## Not run
- Command 1 sub-check "checks of criterion 1" (plan.md line 85): not in the goal's list; not run.
- `make test-integration` is run through the integration slot (`--slot integration`), as the test-integration skill requires.
- Left to CI per plan.md: `src.model_lifecycle`, `fit_gate.py --check`, `check_gate_committed.py`. Not run here (not in the goal's list; the plan says nothing they read changed).
