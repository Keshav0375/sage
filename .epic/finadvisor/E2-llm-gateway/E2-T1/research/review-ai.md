verdict: FAIL preserve-stream-held-back-unstated
sha: f532186022d24fe5104ce1415d6ed6242d384391

Lens: AI behaviour. `S` = `/private/tmp/claude-501/s/498598513722/scratchpad/rev2-ai`. All runs are against a stub; nothing here shows what OpenAI does.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | docs/spikes/S-K1.md:39, :55; backend/scripts/spikes/s_k1/run.sh:800, :716-717 | On (b) the stream is unbuffered only while Kong can read the request body. The note states it with no condition. It was measured with a body of about 1 kB. | (b), 1 MB buffer, `stream: true`: 1,310,000 bytes 1.51 s; 1,330,000 and 1,500,000 bytes 0.00 s (status 200, all 6 lines at once). Default buffer: 1,048,576 bytes 1.51 s; 1,310,000 bytes 0.00 s. Without `max_request_body_size` and with the default buffer: 7,000 bytes 1.51 s; 12,000, 20,000 and 60,000 bytes 0.00 s (`S/size-1m.log`, `size-def.log`, `nolimit.log`). (a) stayed at about 1.5 s at every size. Cause: Kong cannot parse the body, so it does not see `stream` and buffers the response. A (b) plan that drops either setting holds back every real answer, with no error. | Say in the SSE row and the addendum: (b) streams only for a body Kong can read; it needs `max_request_body_size` 1048576 (or the 1 MB buffer) and a size cap in front of the route. |
| note (limit of the table) | docs/spikes/S-K1.md:40-43; run.sh:705-727; stub_openai.py (never compresses) | The `usage` rows hold only for an uncompressed upstream. (b) sends `Accept-Encoding: gzip, identity` upstream whatever the caller sends (`llm/drivers/openai.lua:186`), so the api cannot turn it off. (a) passes the caller's header on. | Stub that gzips (`S/gz.log`). (b), caller sends none, `identity` or `gzip`: stream 200, caller gets gzip bytes with `Content-Encoding: gzip` even when it did not ask, 1.51 s, 6 lines after decoding, `s-k1-hello` usage lines **0**. (a), caller sends none or `identity`: the stub gets the same, 1 usage line. (a), caller sends `gzip` (httpx does by default): gzip to the caller, content intact, usage lines **0**. Whether OpenAI compresses SSE is UNVERIFIED. | The re-plan should say how the plugin gets plain bytes: (a) request-transformer removes `Accept-Encoding` or sets `identity`; (b) has no such setting that was tested. |
| note (outside the table, matters for the re-plan and for `/llm/embeddings`) | docs/spikes/S-K1.md:54-55 (`preserve` is offered); kong.yml llm-embeddings route | A `preserve` route cuts a non-streamed reply when the upstream gzips it and the caller did not ask for gzip. | `/llm/embeddings` and (b): 200, plain JSON cut at the compressed length. Embeddings `Content-Length: 143`, the body ends inside `"usage": {"p`; chat (b) 224 of 348 bytes (`S/gz3.log`, `gz2.log`; with a non-compressing stub 348 of 348, `gz2-plain.log`). A caller that sends `gzip` gets a whole gzip reply. Cause: in preserve mode `normalize-json-response.lua` returns before it sets `Content-Length`. | E2-T5: the client on `preserve` routes must send `Accept-Encoding: gzip`, and test it. Add a follow-up. |
| note (current chat route) | docs/spikes/S-K1.md row 4; `llm/v1/chat` | With a gzipped stream the `llm/v1/chat` route returns one error event and no usage. | Status 200, `data: {"error": true, "message": "empty or unsupported transformer response"}`, with every `Accept-Encoding` value (`S/gz2.log`). The stub flushes per event. OpenAI's behaviour is UNVERIFIED. | Matters only if the re-plan keeps this route. |
| note (for a plan on (a)) | kong-fallback.yml:12-18 | Not a defect of the diff, which adds only a header. If (a) ever sets a body field with request-transformer, a body larger than the buffer is replaced. | Scratch config with `add.body: model:injected` and a 1,500,000 byte body that named `gpt-6-luna`: the stub got model `injected` (`S/mut-wrong_key.log`). | Keep request-transformer on headers only. |

## The fallback table, 11 lines

Fresh values: `S/run-full.log` (full run without `OPENAI_API_KEY`, exit 0) and the runs named above.

| # | line | note (a) / (b) | fresh (a) / (b) | verdict |
|---|---|---|---|---|
| 1 | raw body bytes, streamed and non-streamed | equal / equal | equal / equal; 8 of 8 odd bodies each; equal up to 1,500,000 bytes | true |
| 2 | SSE first to last | 1.52 s / 1.52 s | 1.52 s / 1.52 s | (a) true. **(b) true only under a condition the note does not state** (body readable by Kong) |
| 3 | `data:` payloads and `usage` chunk | 6 of 6, once / same | same / same | true; with gzip the content is intact but arrives encoded |
| 4 | usage lines per stream, whole / cut | 1/1 / 1/1 | 1/1 / 1/1 (3 streams each) | true only for an uncompressed upstream (0 with gzip, second finding). The split does reach the plugin in two pieces |
| 5 | six `x-ratelimit-*` | 6 of 6 / 6 of 6 | 6 of 6 / 6 of 6 | true |
| 6 | `cache_write_tokens` | 5813 / 6199 both | same both | true for an uncompressed upstream; (b) non-streamed loses it when the reply is cut (third finding) |
| 7 | key | added, caller's replaced / same | same / same | true |
| 8 | how the key is stored | clear text in rendered config, not in git / vault reference | same / same | true |
| 9 | no `model` | 200, none / 200, none | same / same | true |
| 10 | `model` `gpt-6-luna` | 200 passed on / 400 | same / same, same message | true |
| 11 | `gpt-6-luna`, 1,500,000 bytes | 200 passed on / 200 passed on | same / same | true |

Addendum line "Chat fallbacks: ... both kept the body bytes, the unbuffered stream, ...": bytes, `usage` chunk, headers and `cache_write_tokens` true (with the gzip limit). "Unbuffered stream" is true for (b) only under the condition of the first finding. The D4 and `preserve` sentences on `model` and key storage are true.

**Row 2 (`response_format`, FAIL) is right.** Fresh: 0 of 8 requests in the sent order, `sufficient` first in 2 of 8 (note: 5 of 8; the order is random per call, so this number does not repeat). Values equal, `top_k` removed. The same order check can pass: (a) and (b) kept the bytes 8 of 8, `llm/v1/chat` 0 of 8. The chat route also rewrites numbers and drops a duplicate key (`123456789012345678901234567890` to `1.234567890123457e+29`, `1.00000000000000001` to `1`; `S/bytes.log`).

## Checked and fine

- Each check can fail. Scratch configs and stub, run through the real `fallback_lines` of run.sh (`S/mut-*.log`, `buf.py` output):
  - changed body byte (pre-function): "bytes equal: streamed no, non-streamed no" on (a) and (b)
  - held-back stream (`enable_buffering`): 0.00 s on chat, (a), (b)
  - lost usage chunk: payloads 5 of 6, chunk once "no", usage lines 0 / 0, streamed `cache_write_tokens` missing
  - dropped header: 5 of 6, streamed and non-streamed
  - wrong key: "key in place of the caller's header: no"; literal `header_value` shows `Bearer wrong` instead of the reference; a template that holds the value is detected (the git-file expression, checked against a scratch file)
  - `model` lines: an injected body field shows up as `stub model="injected"`
- `response_buffering: true` or no setting does **not** hold the stream back on (a) or (b) (1.50 to 1.52 s); only `llm/v1/chat` goes to 0.00 s. So the mutation used above is `enable_buffering`.
- "1 / 1" on the cut line: with the `tail` join removed, chat still logs 1 / 1 (Kong re-frames, the plugin gets whole events); (a) 1 / **0** and (b) 1 / **0**, 3 streams each (`S/tail.log`). So only (a) and (b) give the plugin two pieces, and the `tail` join is needed there.
- Byte equality: 8 requests each on (a) and (b) with odd spacing, tabs, CRLF, raw and `\u` non-ASCII, escaped slashes, empty array and object, large integers, duplicate key: 8 of 8 (`S/bytes.log`).
- Sizes, `stream: true`, 1 MB buffer (usage log lines in brackets):

| size | chat | (a) | (b) |
|---|---|---|---|
| 60,000 | 1.51 s (1) | 1.51 s (1) | 1.51 s (1) |
| 1,000,000 | 1.51 s (1) | 1.51 s (1) | 1.51 s (1) |
| 1,500,000 | 400, no stream (0) | 1.51 s (1) | **0.00 s** (1) |

- `git status --short` in the worktree is empty. No `rev2ai` container or network is left.

## Not checked

- Real OpenAI: whether it compresses JSON or SSE, and whether it follows schema key order. No key; UNVERIFIED.
- Brotli, and error replies (429, 500) on (a) and (b): the table claims nothing about them.
- Client disconnect mid-stream on (a) and (b): not in scope.
- The other rows of the main table, except row 2: not this run's task (they printed the same PASS values as the note).
