verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

Finding preserve-unbuffered-condition-missing is CLOSED. No new finding. AI lens on the delta `f532186..4bf860d` only. Upstream is a stub.
`S` = /private/tmp/claude-501/s/498598513722/scratchpad, `K` = S/kong395/kong. Note = docs/spikes/S-K1.md.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| - | - | none | - | - |

## Checked and fine

### "What closes the finding"
| point | state | evidence |
|---|---|---|
| 1 large streamed request per route in `fallback_lines` | closed | run.sh:708-709, :720-723; S/final-run.log: (a) status=200 data_lines=6 1.51s yes, (b) status=200 data_lines=6 0.00s no |
| 2 both settings, large-body line, condition in the bullet, cause marked as source | closed | Note:39 (matches run.sh third start `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m` and kong-fallback.yml `max_request_body_size: 1048576`), note:41, note:60 "read in the 3.9.5 source" |
| 3 values from a new run | closed on the builder's log | S/final-run.log (06:09, commit 06:12): 1.50 / 1.53 / 1.51 / 0.00 s and `sufficient` first 4 of 8 equal note:16, :40, :41, :59. A fresh run is the other reviewer's job |
| 4 optional notes | done | chunked note:61, no size cap note:60, gzip note:52-53 |

### Changed sentences
| sentence | true/false | evidence | source named in note |
|---|---|---|---|
| :39 settings of the third start | true | run.sh third `start_kong`, kong-fallback.yml | config names |
| :40 small body 1.50 / 1.53 s | true | final-run.log (a)/(b) SSE lines | run.sh (table) |
| :41 1500000 bytes: 1.51 s / held back; 200, 6 lines, bytes equal | true | run.sh:720-723; final-run.log; S/rev2-ai/size-1m.log (a) and (b) 1500000 | run.sh |
| :60 `preserve` streams only for a readable body, D4 at every measured size | true | size-1m.log, size-def.log: (a) 1.50-1.52s up to 1500000; (b) 1310000 1.51s, 1330000 0.00s | run.sh values |
| :60 cause: unreadable body is an empty table, no `stream`, reply buffered | true | K/llm/plugin/shared-filters/parse-request.lua:41-50 (nil body returns before the table is stored); ctx.lua:166-170; normalize-request.lua:133-149 | Kong source |
| :60 both settings: 1310000 streamed, 1330000 not; neither: 12000 not | true | size-1m.log (b) lines; nolimit.log buffer=None 12000 0.00s | review |
| :60 no body size enforced on either, 200 | true | final-run.log large body: status 200, bytes equal yes, on both | run.sh |
| :52-53 usage lines 1 / 1 without compression; gzip: (b) none for any caller, (a) none when the caller asks for gzip | true | S/rev2-ai/gz.log: (b) usage_log_lines=0 for AE none, identity, gzip, "gzip, deflate"; (a) 1 for none and identity, 0 for both gzip callers. Kong sets the upstream header at K/llm/drivers/openai.lua:186 | review, "not printed by run.sh" |
| :61 chunked 1100000 and 1310000 get 400 | true | S/rev2-infra/chunked.log: 400 x20 each | review |

### New run.sh check, false-result read
- `stream: true` is kept: `sized` pads only `messages[1].content` of `answer_body()`. The stub streams only when `body["stream"] is True` (stub_openai.py:122), so `data_lines=6` proves it arrived.
- Non-200 is visible: `status=` is in the line. Empty stream is visible: `data_lines=0`, spread 0.0, `unbuffered: no`. Stub not reached: `raw body bytes equal: no`. A connection error raises, so exit 2.
- "unbuffered: no" alone cannot tell a failure from a held stream; status and data_lines on the same line do.

## Not checked
- No docker run of my own: each claim already had a log. No container started, worktree unchanged.
- `response_streaming: always` on `preserve` (normalize-request.lua:133-135) might force streaming for an unreadable body: UNVERIFIED, not run. The note's claim is limited to the named settings, so it is not wrong. Possible line for the re-plan.
- OpenAI behaviour, including whether it compresses SSE: UNVERIFIED (stub).
- Rows, security and the rest of the diff: not redone, per the task.
