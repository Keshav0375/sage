# E2-T1 execution

## Tests written

sha: dffb6d7

| Test | Criterion | Failure seen |
|---|---|---|
| `backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row` | 2 (14 rows, results, fallbacks, addendum), 3 (a FAIL has its fallback and the addendum names it), 4 (rows 9, 10, 11 required by name) | `FileNotFoundError: .../E2-T1/docs/spikes/S-K1.md` (1 failed, 16 passed in `tests/spikes`) |

- Checker `_check_s_k1` tried from a scratch file (not committed) on made-up notes: all PASS, rows 1 and 9 FAIL, all FAIL, and `recorded:` on rows 7 and 14 pass. The four bad copies (row removed, `x-ratelimit-*` renamed, fallback changed, PASS turned into FAIL with no addendum line) each raise `AssertionError`.
- `ruff check .` and `ruff format --check .` pass.
- For the note writer: the table header must be `| question | command or check | result | fallback |`; each row starts with `| <question> |`; no bare `|` in a cell; `## ADR-054 addendum` is the last H2; a FAIL needs one line holding both the exact question and its exact fallback.
- The test builds its four bad copies from the real note, so it passes for any mix of PASS and FAIL.

## Attempt 1

sha: 0146b09

### Edits (plan 2 to 9)

- `backend/scripts/spikes/s_k1/plugins/kong/plugins/s-k1-hello/{handler.lua,schema.lua}`: the plugin (row 8).
- `backend/scripts/spikes/s_k1/stub_openai.py`: stdlib stub, shape of plan step 3.
- `backend/scripts/spikes/s_k1/kong.yml`: the yaml block of research.md, unchanged.
- `backend/scripts/spikes/s_k1/run.sh` (mode 755): two Kong starts, one `checks.py` heredoc, 14 rows, completion flag.
- `docs/spikes/S-K1.md`: written from the final run below.
- `kong.yml` and the plugin were not changed after the first run; no check was loosened and no row ever printed FAIL in a real run.

### Commands

| Command | Summary |
|---|---|
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` | exit 0, 14 lines, 14 PASS; no container or network left |
| mutation copy (plan step 7) | exit 0; FAIL on rows 9, 10, 11 only; the other 11 verdicts equal the real run |
| mutation copy with the unbound variable | exit 2, `S_K1_UNBOUND: unbound variable`, nothing left |
| `S_K1_KONG_IMAGE=kong:does-not-exist` | exit 2, `could not run: cannot pull`, nothing left |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `109 files already formatted` |
| `pytest tests/spikes` | `17 passed` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `make test-unit` | `590 passed, 127 deselected, 5 warnings` |
| `scripts/check_no_litellm.sh` | exit 0 |
| `gitleaks dir` on `s_k1` and `docs/spikes` | `no leaks found` |

Not run here, left to CI as the plan says: `make test-integration`, the model lifecycle and gate checks.

### Findings fixed

- shellcheck SC2155 in `run.sh` (a failing `od` was masked by `export`), and a Kong container dying between two calls of the ready loop would have exited without its log. Both fixed; the real run, the mutation run and both exit 2 paths were then repeated. The output below is from after the fix. The remaining SC2015 note is intended.

### Decisions

- Row 2 also needs the whole sent body equal at the stub and the `top_k` control removed (research.md: the guard of that row).
- Row 8 needs exactly one new log line for its one stream, and row 1 PASS on the same route.
- `TMP` is made after the EXIT trap is set, so a failing `mktemp` also exits 2.
- The mutation copies were left in `mktemp -d` folders under the scratchpad (recursive delete is refused here).
- The note's addendum has four changed items and no "model egress confirmed": body limit on chat, no body limit on `preserve`, another `model` refused, no blank line after `[DONE]`.

### For later tickets (measured here)

- E2-T5: `response_buffering: false` is required (default setting: 0.00 s spread, the stream is held back). `max_request_body_size` 1048576 is not an exact cap (1048577 passes).
- E2-T8: `preserve` sent a 1500000 byte body upstream; the caller must enforce the size itself or Kong needs another cap.
- E2-T6: another `model` gets 400; the SSE reader must accept `data: [DONE]` with no blank line.
- Executor: paste the addendum of `docs/spikes/S-K1.md` into ADR-054. research.md's follow-ups that no check shows stay "from source": `upstream_path` ignored when `upstream_url` is set, `model` not checked on `preserve` over the limit, `client_max_body_size` for an exact cap, `model.name` needed on embeddings, vault fails open.

The full output of attempt 1 is replaced by the attempt 2 output below.

## Attempt 2

sha: f532186022d24fe5104ce1415d6ed6242d384391

### Edits

- `backend/scripts/spikes/s_k1/run.sh`: row 2 sends 8 equal requests and compares the key order of `response_format` (`object_pairs_hook=list`); row 7 gets the edge probe (one write against headers first, 5 tries each) and the 1310000 / 1330000 sizes; row 8 also sends the split usage line; row 14 gets the 1500000 byte `preserve` body with another model; third Kong start and its detail lines; HUP trapped. The single "observed edge" line is gone, since the edge is not one number.
- `backend/scripts/spikes/s_k1/kong-fallback.yml` (new): (a) `/llm/d4`, plain service + `request-transformer`; (b) `/llm/preserve-chat`, `ai-proxy` `preserve` with the vault key; `s-k1-hello` on both.
- `docs/spikes/S-K1.md`: rows 2, 7, 8, 14, a section "Chat route fallbacks (measured, no row)" and the addendum, from the output below.
- `kong.yml`, the stub and the plugin are unchanged.

### Commands

| Command | Summary |
|---|---|
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` | exit 0, 14 lines: 13 PASS, 1 FAIL (row 2); no container or network left |
| mutation copy | exit 0; rows 9, 10, 11 change to FAIL, no other verdict changes |
| mutation copy with the unbound variable | exit 2 after the 14 lines, nothing left |
| `S_K1_KONG_IMAGE=kong:does-not-exist` | exit 2, nothing left |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `109 files already formatted` |
| `pytest tests/spikes` (has `test_s_k1_has_every_row`) | `17 passed` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `make test-unit` | `590 passed, 127 deselected, 5 warnings` |
| `scripts/check_no_litellm.sh` | exit 0 |
| `gitleaks dir` on `s_k1` and `docs/spikes` | `no leaks found` |
| `shellcheck run.sh` | one SC2015 info, intended (there since attempt 1) |

Not run: `make test-integration`, the model lifecycle and gate checks (left to CI); the HUP trap was not exercised.

### Findings fixed

- `schema-key-order-lost` (blocker): row 2 is FAIL; 0 of 8 requests kept the order. Nothing in the Kong config was tuned.
- Large `preserve` body with another model: measured (200, passed on); the "refused" sentence is limited to bodies Kong can read.
- Body limit: the edge is shown as timing dependent, the cap with both settings is between 1310000 and 1330000.
- Note 12 (row 8 split line) and note 15 (HUP): done. Notes 13 and 14 are unchanged.

### Decisions

- Row 14 keeps its PASS rule (the four small cases); the large body is a detail line. The question is "record only".
- The D4 key is written into the config by the container start command, so the file in git holds only a placeholder.
- The note says why the limit does not act on a buffered body from the 3.9.5 source, and marks it as read, not run.
- On the chat route row 8 cannot show that the plugin saw two pieces; the note says so.

### For later tickets

- Re-plan of the chat routes: `follow-ups/E2-T1-chat-routes.md`.

### Final run, full output (exit 0)

```
image: kong:3.9.5 kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
PASS `ai-proxy` chat SSE is not buffered
  detail: response_buffering false: status=200 data_lines=6 first_to_last=1.51s needed>=1.20s stream_bytes=904
  detail: default response_buffering: status=200 data_lines=6 first_to_last=0.00s needed>=1.20s stream_bytes=904
FAIL `response_format` passes through
  detail: status=200 on 8 of 8 equal requests; response_format values equal: yes; whole body values equal: yes; keys that differ: none
  detail: response_format key order at the stub as sent: 0 of 8 requests
  detail: schema properties at the stub with sufficient first: 5 of 8 requests
  detail: control: top_k sent to the chat route was removed before the stub: yes
PASS `reasoning_effort` passes through
  detail: sent none, stub got "none", status=200
  detail: sent low, stub got "low", status=200
PASS `stream_options` passes through, and the `usage` chunk comes back
  detail: whole usage line: status=200 stream_options={"include_usage": true}; data payloads equal the stub's: yes (6 of 6); usage chunk once: yes; [DONE] last: yes; blank line after data: [DONE]: no
  detail: split usage line: status=200 stream_options={"include_usage": true}; data payloads equal the stub's: yes (6 of 6); usage chunk once: yes; [DONE] last: yes; blank line after data: [DONE]: no
PASS `store: false` passes through
  detail: status=200 stub got store=false
PASS `route_type: preserve` with `upstream_path: /v1/embeddings` works
  detail: no upstream_url: status=200 stub got POST /v1/embeddings; bytes equal: yes; key added by Kong: yes
PASS `ai-proxy` body size default
  detail: schema default in the container: max_request_body_size = { type = "integer", default = 8 * 1024, gt = 0, description = "max allowed body size allowed to be introspected"
  detail: no setting, 4096 bytes: status=200 stub_received=yes whole=yes
  detail: no setting, 8193 bytes: status=200 stub_received=yes whole=yes
  detail: no setting, 10241 bytes: status=200 stub_received=yes whole=yes
  detail: no setting, 12288 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: no setting, 16384 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: no setting, 20480 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: no setting, 1100000 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: no setting, 10000 bytes, 5 tries each: headers and body in one write: status 200 x5; headers first: status 200 x5
  detail: no setting, 10241 bytes, 5 tries each: headers and body in one write: status 200 x5; headers first: status 400 x5
  detail: no setting, 10800 bytes, 5 tries each: headers and body in one write: status 200 x5; headers first: status 400 x5
  detail: no setting, 11500 bytes, 5 tries each: headers and body in one write: status 400 x5; headers first: status 400 x5
  detail: with 1 MB limit and 1 MB buffer, 1048576 bytes: status=200 stub_received=yes whole=yes
  detail: with 1 MB limit and 1 MB buffer, 1048577 bytes: status=200 stub_received=yes whole=yes
  detail: with 1 MB limit and 1 MB buffer, 1310000 bytes: status=200 stub_received=yes whole=yes
  detail: with 1 MB limit and 1 MB buffer, 1330000 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: with 1 MB limit and 1 MB buffer, 1500000 bytes: status=400 stub_received=no whole=no message="request body doesn't contain valid prompts"
  detail: with 1 MB limit and 1 MB buffer, 1048577 bytes chunked: status=200 stub_received=yes whole=yes
  detail: preserve 1500000 bytes: status=200 stub_received=yes (1500000 bytes)
PASS The custom plugin loads (`KONG_PLUGINS=bundled,s-k1-hello`) and reads `usage` from a stream in `body_filter`
  detail: whole usage line: Kong log lines for this one stream: 1 (s-k1 usage prompt_tokens=7351 completion_tokens=2467 cache_write_tokens=5813)
  detail: split usage line: Kong log lines for this one stream: 1 (s-k1 usage prompt_tokens=7351 completion_tokens=2467 cache_write_tokens=5813)
  detail: plugin [error] lines: 0; row 1 on the same route with the plugin on: PASS
PASS `x-ratelimit-*` response headers (requests and tokens) come back to the caller
  detail: streamed: status=200 6 of 6 headers as sent
  detail: non-streamed: status=200 6 of 6 headers as sent
PASS `prompt_cache_options` and `prompt_cache_breakpoint` pass through
  detail: status=200 prompt_cache_options={"mode": "explicit"}
  detail: prompt_cache_breakpoint on the last of 2 system content parts={"mode": "explicit"}
PASS `cache_write_tokens` comes back in `usage`
  detail: streamed: status=200 cache_write_tokens=5813 (stub 5813)
  detail: non-streamed: status=200 cache_write_tokens=6199 (stub 6199); X-Kong-LLM-Model=openai/gpt-6.1-terra
PASS `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve`
  detail: /llm/answer: status=200 stub got /v1/chat/completions
  detail: /llm/embeddings: status=200 stub got /v1/embeddings
PASS The provider auth header can come from an env vault reference (`{vault://env/...}` holding `Bearer <key>`)
  detail: /llm/answer: status=200 stub saw the run's vault value: yes
  detail: /llm/embeddings: status=200 stub saw the run's vault value: yes
  detail: kong.yml: holds the vault reference: yes; holds the value: no
  detail: defaults variant: holds the vault reference: yes; holds the value: no
PASS What `ai-proxy` does when the body's `model` is absent or differs, per route type
  detail: chat, model absent: status=200 stub model="gpt-6.1-terra" body={"id": "chatcmpl-stub", "object": "chat.completion", "model": "gpt-6.1-terra", "choices": [{"index": 0, "message": {"role": "assistant", "content": "stub answer
  detail: chat, model different: status=400 stub model=stub not called body={"error":{"message":"cannot use own model - must be: gpt-6.1-terra"}}
  detail: preserve, model absent: status=200 stub model=missing body={"object": "list", "model": null, "data": [{"object": "embedding", "index": 0, "embedding": [0.1, 0.2, 0.3]}], "usage": {"prompt_tokens": 7351, "total_tokens":
  detail: preserve, model different: status=400 stub model=stub not called body={"error":{"message":"cannot use own model - must be: text-embedding-3-small"}}
  detail: preserve, model different, 1500000 bytes: status=200 stub model="text-embedding-3-large"
chat route fallbacks, third Kong start (detail only, they decide no row):
  detail: (a) is D4, a plain service with request-transformer on /llm/d4; (b) is ai-proxy with route_type preserve and the vault key on /llm/preserve-chat
  detail: (a) status: streamed 200, non-streamed 200
  detail: (a) raw body bytes equal at the stub: streamed yes, non-streamed yes
  detail: (a) SSE first_to_last=1.52s needed>=1.20s unbuffered: yes
  detail: (a) data payloads equal the stub's: yes (6 of 6); usage chunk back once: yes
  detail: (a) s-k1-hello usage log lines per stream: 1 with the whole usage line, 1 with it cut in two by the stub
  detail: (a) x-ratelimit headers as sent: streamed 6 of 6, non-streamed 6 of 6
  detail: (a) cache_write_tokens: streamed 5813 (stub 5813), non-streamed 6199 (stub 6199)
  detail: (a) the stub got the run's key in place of the caller's header: yes; the config file in git holds the value: no; the rendered /tmp/kong.yml in the container holds it in clear text: yes
  detail: (a) no model: status=200 stub model=missing
  detail: (a) model gpt-6-luna: status=200 stub model="gpt-6-luna"
  detail: (a) model gpt-6-luna, 1500000 bytes: status=200 stub model="gpt-6-luna"
  detail: (b) status: streamed 200, non-streamed 200
  detail: (b) raw body bytes equal at the stub: streamed yes, non-streamed yes
  detail: (b) SSE first_to_last=1.52s needed>=1.20s unbuffered: yes
  detail: (b) data payloads equal the stub's: yes (6 of 6); usage chunk back once: yes
  detail: (b) s-k1-hello usage log lines per stream: 1 with the whole usage line, 1 with it cut in two by the stub
  detail: (b) x-ratelimit headers as sent: streamed 6 of 6, non-streamed 6 of 6
  detail: (b) cache_write_tokens: streamed 5813 (stub 5813), non-streamed 6199 (stub 6199)
  detail: (b) the stub got the run's key in place of the caller's header: yes; header_value in the rendered config is the vault reference, not the value: yes
  detail: (b) no model: status=200 stub model=missing
  detail: (b) model gpt-6-luna: status=400 stub model=stub not called message="cannot use own model - must be: gpt-6.1-terra"
  detail: (b) model gpt-6-luna, 1500000 bytes: status=200 stub model="gpt-6-luna"
```

### Mutation run

```
diff -r /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T1/backend/scripts/spikes/s_k1/run.sh /Users/keshav/Projects/sage/context/.runtime/sde/tmp-E2-T1/mut/run.sh
289d288
<     body["messages"][0]["content"][-1]["prompt_cache_breakpoint"] = {"mode": "explicit"}  # row10-breakpoint
diff -r /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T1/backend/scripts/spikes/s_k1/stub_openai.py /Users/keshav/Projects/sage/context/.runtime/sde/tmp-E2-T1/mut/stub_openai.py
27d26
<     "x-ratelimit-reset-tokens": "7s",
70d68
<     details["cache_write_tokens"] = CACHE_WRITE_JSON
```

Failing rows (exit 0; the other 11 verdicts equal the run above):

```
FAIL `response_format` passes through
  detail: status=200 on 8 of 8 equal requests; response_format values equal: yes; whole body values equal: yes; keys that differ: none
  detail: response_format key order at the stub as sent: 0 of 8 requests
  detail: schema properties at the stub with sufficient first: 2 of 8 requests
  detail: control: top_k sent to the chat route was removed before the stub: yes
FAIL `x-ratelimit-*` response headers (requests and tokens) come back to the caller
  detail: streamed: status=200 5 of 6 headers as sent; x-ratelimit-reset-tokens=missing
  detail: non-streamed: status=200 5 of 6 headers as sent; x-ratelimit-reset-tokens=missing
FAIL `prompt_cache_options` and `prompt_cache_breakpoint` pass through
  detail: status=200 prompt_cache_options={"mode": "explicit"}
  detail: prompt_cache_breakpoint on the last of 2 system content parts=missing
FAIL `cache_write_tokens` comes back in `usage`
  detail: streamed: status=200 cache_write_tokens=5813 (stub 5813)
  detail: non-streamed: status=200 cache_write_tokens=missing (stub 6199); X-Kong-LLM-Model=openai/gpt-6.1-terra
```

Unbound variable (exit 2):

```
/Users/keshav/Projects/sage/context/.runtime/sde/tmp-E2-T1/mut/run.sh: line 802: S_K1_UNBOUND: unbound variable
```

Missing image (exit 2):

```
Error response from daemon: failed to resolve reference "docker.io/library/kong:does-not-exist": docker.io/library/kong:does-not-exist: not found
could not run: cannot pull kong:does-not-exist
```
