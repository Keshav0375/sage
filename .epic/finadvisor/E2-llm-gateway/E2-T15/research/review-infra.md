verdict: FAIL closed-port-case-vacuous
sha: b4b1bbce8b1e9bac929b1fa77c2a109656a46cd7

The plugin itself holds the hard rule in every run below (no Langfuse failure delayed or changed a call). The one `fix` is in the check script.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | tests/kong/check_langfuse_tracer.sh:130-135; tests/kong/langfuse_cases.py `case_langfuse_failure("closed")` | The "unreachable" mode never proves that an export was tried. `closed` only times 5 calls; `kong_log b` is saved and never searched for an export failure. | Reproduced in a copy: stack B `LANGFUSE_HOST` changed to `REPLACE_ME` (export off) -> all 7 cases `ok`, rc=0, `langfuse_failure` included. Any regression that turns the export off for that stack passes. | After `run langfuse_failure closed`, poll `compose logs kong` (up to about 15 s: 1 s coalescing delay plus connect) for `export failed: no response`, and fail without it. |
| note | handler.lua:post / Kong queue.lua | With Langfuse hanging and records queued, `docker stop -t 30` on Kong ran the full 30.3 s and was killed (137); without the plugin 3.9 s (rc 0). The in-flight 5 s stream completed in both. | Slower task replacement; queued records lost. No model call affected. research.md already measured it. | Record for E7 (stopTimeout). |
| note | Kong queue.lua:540; handler.lua:117-120 | Full queue logs one `err` line for every call (8159 lines in the run); the `langfuse_drop reason=queue_full count=5727` line appears only when a later batch is sent, and is lost at shutdown. | Log volume during a long outage. | None needed now. |
| note | handler.lua:keep, usage_of | Every gzip reply is buffered and inflated even when export is off or `X-FA-Trace-Sample: 0` (only `log` checks). The work in `log` is synchronous CPU on the worker. | 60 embeddings calls at 20 parallel, one worker: 250 KB gz wall 1.4 s -> 1.7 s, max 725 -> 950 ms; 4 MB gz wall 22.4 -> 25.6 s, max 10.2 -> 12.9 s, peak 292 -> 323 MiB. One run each. Not caused by a Langfuse failure. | Optional: in `body_filter` skip when not sampled or export off. |
| note | tests/kong/langfuse_cases.py `timed_calls` | Under Langfuse failure only non-stream answer and embeddings calls are timed, not a stream (the main answer path). | A stream-only delay under failure would not be seen. My runs with streams found none. | Add one streamed call to `timed_calls`. |
| note | tests/kong/langfuse_cases.py `case_bad_host` | For unset and `REPLACE_ME`, "0 connections at the stub" cannot fail (no address leads to the stub). The one log line and test_render carry those two. | Weak assertion only. | None needed. |
| note | handler.lua:28-43 | An error in `access` answers 500 (injected: 500 on all routes). Deliberate, to keep `X-FA-*` from OpenAI. I found no input that raises (duplicate, non-UTF8, 4 KB, symbol header names: all 200). | Only a plugin bug, never Langfuse. | None. |

## Each way to delay, break or change a call
Own runs: image built from a copy, one worker, stub OpenAI and stub Langfuse, demo keys; "base" = same image and config without the tracer lines.

| Way | Evidence |
|---|---|
| error in `access` | injected -> 500 on answer and embeddings (deliberate, note above) |
| error in `body_filter` | `error()` inside `keep` -> stream, plain and embeddings 200, bytes equal to base; 3 `body_filter failed` lines |
| error in `log` | `error()` in `record` -> 200, bytes equal; `langfuse_drop reason=internal` |
| enqueue failure | `enqueue` forced to `nil` -> 200, bytes equal; `reason=enqueue_failed` |
| queue handler throws or fails | `send` wraps `post` in pcall and runs in a timer, not in the request (handler.lua:send) |
| stuck queue (Langfuse hangs) | 100 sequential and 1000 at 100 parallel, streams and plain, 2 rounds: all 200, same two bodies. Plugin med 101-107 ms, p99 140-150, max 140-152; base med 101-111, p99 143-173, max 143-173 |
| full queue (over 10000) | 16000 calls at 100 parallel while hanging: all 200; plugin med 100.9, p99 112.1, max 151 ms; base 101.1 / 111.8 / 178. `queue full` lines present, so the queue did fill |
| 500, 401, hang, closed port | check_langfuse_tracer.sh `langfuse_failure` ok (under 1 s, same bytes) |
| Kong shutdown | note above; in-flight stream complete, 12 data events and `[DONE]` |
| large gzip embeddings, one at a time (median of 5, base / plugin) | gz 250 KB (raw 605 KB) 61 / 60 ms; 1 MB 136 / 108; 4 MB (raw 9.8 MB) 405 / 403; 7.9 MB (raw 19 MB) 764 / 840; 8.6 MB (over the limit) 843 / 838. Bytes equal. Longest parallel small call at 7.9 MB: 773 / 953 ms |
| size of real replies | The app sends 64 inputs x 1024 dims (config.py:169-170), about 600 KB raw. At the `EMBED_BATCH_SIZE` maximum of 1000: about 9.4 MB raw, 4 MB gzip (calculated from the measured ratio), under 8 MiB. Only a direct Kong caller with about 2048 x 1536 dims (well inside 1 MiB of request) goes over; then tokens and cost are left out, nothing else |
| bytes, headers | `ngx.arg` never assigned; `X-FA-*` removed; `headers_stripped` ok; `check_kong.sh` ok |

## Checked and fine
- tests/kong unit: `worktree.py run E2-T15 -- python3 -m unittest discover -s tests/kong -p 'test_*.py'` -> `Ran 16 tests ... OK`
- tests/ci unit: same form -> `Ran 72 tests ... OK`
- `--slot compose -- bash tests/kong/check_kong.sh` -> `ok: check_kong.sh::config_parse` ... `ok: check_kong.sh all`, rc 0
- `--slot compose -- bash tests/kong/check_langfuse_tracer.sh` -> `ok:` generation_fields, cost_unknown, sample_flag, no_text_exported, langfuse_failure, headers_stripped, bad_host
- `--slot compose -- bash tests/compose/check_compose.sh` -> `ok: check_compose.sh::kong_healthy_with_plugin` ... `ok: down -v left no containers or volumes`, rc 0
- `actionlint .github/workflows/ci-kong.yml` through worktree.py -> rc 0
- `pytest tests/test_settings.py tests/llm_gateway/test_trace_headers.py tests/test_tracing.py` -> 135 passed
- 1 s limit is real: `timed_calls` times only the Kong call, the reference call is outside the timer (langfuse_cases.py)
- failure modes: hang and 500 wait for a POST before timing; 401 waits for every request id afterwards. `ok` mode arrival is proven by `generation_fields`
- cleanup on failure: `trap cleanup EXIT` with `set -euo pipefail`; removes the three services and only a network this run made
- a case that never ran: unknown case name exits non-zero through `run`; `set -e` stops before the `ok` lines
- job `kong-plugin`: `needs: changes`, same `if`, same `ci_gate.py changed` filter, checkout pinned by SHA, `timeout-minutes: 20`, no secret, `permissions: contents: read`, in `kong-gate` needs
- gate cannot pass red: `ci_gate.py results` accepts `skipped` only when `changes.outputs.run == 'false'`; `if: always()`
- image: plugin folder and files root:root 0755, `test -w` as kong -> not writable, `Config.User=kong`, no new `USER root` or `RUN`
- compose, `.env.example`, `test_settings.py` in step (135 passed; comment only in `.env.example`)
- no secret in Kong log under failure (`demo-lf-secret`: 0 hits)
- worktree unchanged (`git status --short` empty); my containers, network and images removed

## Not checked
- Real Langfuse and real OpenAI: stubs only (UNVERIFIED; E9-T3)
- amd64 and more than one worker: arm64, one worker
- DNS failure and TLS stall to a real host in my own runs: relied on research.md measurements
- Whether `kong-gate` is a required check on GitHub: owner step (D3, D14)
