# E2-T1 execution

Attempts 1 and 2: `history/attempt-4/execution.md`.

## Attempt 3

sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

Fix loop for review finding `preserve-unbuffered-condition-missing`.

Root cause: `fallback_lines` measured the stream only with a small body, so the note stated "unbuffered" for (b) with no condition. An unreadable body is an empty table in Kong 3.9.5 (`llm/plugin/ctx.lua:166-170`), so it sees no `stream` and buffers the reply (`shared-filters/normalize-request.lua:133-149`).

### Edits

- `backend/scripts/spikes/s_k1/run.sh`, `fallback_lines` (+6 lines): one streamed answer call of 1500000 bytes on each route; prints status, `data:` lines, first-to-last time and whether the bytes at the stub are equal. Detail only.
- `docs/spikes/S-K1.md`: table lines for the two body settings and the large-body SSE; "Chat fallbacks" bullet states the condition and that neither route enforces a size; one sentence each for the chunked cap and the gzip usage lines (both marked as seen in review); row 2 and the addendum take "4 of 8" and the SSE times from this run.
- No row verdict, check or `kong-fallback.yml` changed.

### Commands

| Command | Summary |
|---|---|
| `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` | exit 0, 14 lines: 13 PASS, 1 FAIL (row 2); no container or network left |
| mutation copy (plan step 7) | exit 0; rows 9, 10, 11 change to FAIL, no other verdict changes |
| mutation copy with the unbound variable | exit 2, nothing left |
| `S_K1_KONG_IMAGE=kong:does-not-exist` | exit 2, nothing left |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `109 files already formatted` |
| `pytest tests/spikes` | `17 passed` |
| `pytest ...::test_s_k1_has_every_row` | `1 passed` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `gitleaks dir` on `s_k1` and `docs/spikes` | `no leaks found` |

Not run this time: `make test-unit`, `make test-integration` (no `src/` or test file changed; CI runs them).

### Findings fixed

- `preserve-unbuffered-condition-missing`: (a) 1500000 bytes, status 200, 1.51 s; (b) status 200, 0.00 s. The note says so and names the condition.
- Review notes 1 to 3 (chunked cap, no size limit on either route, gzip and usage lines): in the note.

### Decisions

- The 1310000 / 1330000 and 12000 byte edges of `preserve` are quoted as seen in review; `run.sh` measures 1500000 only, the smallest change the finding asks for.

### Final run, full output (exit 0)

```
image: kong:3.9.5 kong@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683
PASS `ai-proxy` chat SSE is not buffered
  detail: response_buffering false: status=200 data_lines=6 first_to_last=1.51s needed>=1.20s stream_bytes=904
  detail: default response_buffering: status=200 data_lines=6 first_to_last=0.00s needed>=1.20s stream_bytes=904
FAIL `response_format` passes through
  detail: status=200 on 8 of 8 equal requests; response_format values equal: yes; whole body values equal: yes; keys that differ: none
  detail: response_format key order at the stub as sent: 0 of 8 requests
  detail: schema properties at the stub with sufficient first: 4 of 8 requests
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
  detail: (a) SSE first_to_last=1.50s needed>=1.20s unbuffered: yes
  detail: (a) streamed 1500000 byte body: status=200 data_lines=6 SSE first_to_last=1.51s unbuffered: yes; raw body bytes equal at the stub: yes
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
  detail: (b) SSE first_to_last=1.53s needed>=1.20s unbuffered: yes
  detail: (b) streamed 1500000 byte body: status=200 data_lines=6 SSE first_to_last=0.00s unbuffered: no; raw body bytes equal at the stub: yes
  detail: (b) data payloads equal the stub's: yes (6 of 6); usage chunk back once: yes
  detail: (b) s-k1-hello usage log lines per stream: 1 with the whole usage line, 1 with it cut in two by the stub
  detail: (b) x-ratelimit headers as sent: streamed 6 of 6, non-streamed 6 of 6
  detail: (b) cache_write_tokens: streamed 5813 (stub 5813), non-streamed 6199 (stub 6199)
  detail: (b) the stub got the run's key in place of the caller's header: yes; header_value in the rendered config is the vault reference, not the value: yes
  detail: (b) no model: status=200 stub model=missing
  detail: (b) model gpt-6-luna: status=400 stub model=stub not called message="cannot use own model - must be: gpt-6.1-terra"
  detail: (b) model gpt-6-luna, 1500000 bytes: status=200 stub model="gpt-6-luna"
```

### Mutation run, verdict lines that differ from the final run

```
9,11c9,11
< PASS `x-ratelimit-*` response headers (requests and tokens) come back to the caller
< PASS `prompt_cache_options` and `prompt_cache_breakpoint` pass through
< PASS `cache_write_tokens` comes back in `usage`
---
> FAIL `x-ratelimit-*` response headers (requests and tokens) come back to the caller
> FAIL `prompt_cache_options` and `prompt_cache_breakpoint` pass through
> FAIL `cache_write_tokens` comes back in `usage`
```
