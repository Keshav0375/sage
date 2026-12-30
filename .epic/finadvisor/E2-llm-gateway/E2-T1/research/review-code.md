verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|

No findings.

## preserve-unbuffered-condition-missing: CLOSED

- Measured by run.sh:720-723. Fresh run: (a) 1500000 bytes 1.51 s "unbuffered: yes"; (b) 0.00 s "unbuffered: no", both status 200, 6 data lines, bytes equal. The one check prints both results.
- Note: docs/spikes/S-K1.md:39 names both settings of the third start, :41 adds the large-body SSE line, :60 states that `preserve` streams only for a body Kong can read and D4 at every measured size. The cause is marked "read in the 3.9.5 source"; I re-read it in the kong:3.9.5 image (`llm/plugin/ctx.lua:166-170`, `normalize-request.lua:133-149`, `pdk/request.lua:719-738`) and the line ranges match.

## Changed sentences and cells

`run` = /private/tmp/claude-501/s/498598513722/scratchpad/rev3-code/run-full.log (exit=0). `S` = /private/tmp/claude-501/s/498598513722/scratchpad.

| S-K1.md | changed text | proof | result |
|---|---|---|---|
| :16, :59 | `sufficient` first in 4 of 8 | run row 2: 6 of 8; 0 of 8 in sent order | random count, expected |
| :39 | (a) 1 MB buffer; (b) same plus `max_request_body_size` 1048576 | run.sh start_kong for kong-fallback.yml; kong-fallback.yml `max_request_body_size` on (b) only | true |
| :40 | small body 1.50 s / 1.53 s | run (a) 1.51 s, (b) 1.51 s | true (timing) |
| :41 | 1500000 bytes: status 200, 6 data lines, bytes equal; 1.51 s / 0.00 s held back | run "(a)/(b) streamed 1500000 byte body" | true |
| :52-53 | usage lines 1 / 1 need no compression; gzip stub: (b) none for any caller, (a) none for a caller that asks for gzip; not printed by run.sh | S/rev2-ai/gz.log: (b) all usage_log_lines=0; (a) streamed gzip callers 0, others 1 | true, marked |
| :60 | both kept body bytes, `usage` chunk, six headers, `cache_write_tokens` | run (a)/(b) lines: equal, 6 of 6, 5813/6199 | true |
| :60 | with these settings `preserve` streams only for a readable body, D4 at every measured size; 1.51 / 0.00 s, status 200, no error | run large-body lines; S/rev2-ai/size-1m.log (a) 8000 to 1500000 all 1.50-1.51 s | true |
| :60 | reason: unreadable body is an empty table, reply buffered | source in image, see above | true, marked |
| :60 | with both settings 1310000 streamed, 1330000 did not | S/rev2-ai/size-1m.log (b): 1.51 s / 0.00 s | true, marked |
| :60 | with neither, 12000 did not | S/rev2-ai/nolimit.log buffer=None: 12000 0.00 s | true, marked |
| :60 | neither route enforces a size: 1500000 reach upstream, 200 | run large-body lines (status 200, bytes equal at stub) | true |
| :60 | D4 passes any model, key in clear in container; `preserve` keeps vault ref, refuses another model only in a small body | run (a)/(b) key and model lines | true |
| :61 | two sizes had Content-Length; chunked 1100000 and 1310000 get 400; not printed by run.sh | S/rev2-infra/chunked.log: 400 x20 each | true, marked |

No changed sentence is false or has an unmarked source.

## Delta (f532186..4bf860d, one commit)

| file | hunk | serves |
|---|---|---|
| backend/scripts/spikes/s_k1/run.sh:708-709, 720-723 | one streamed 1500000 byte request per fallback route and its output line | finding (detail only, decides no row) |
| docs/spikes/S-K1.md:16, :59 | random count | rerun values |
| docs/spikes/S-K1.md:39-41 | settings row, SSE rows | finding |
| docs/spikes/S-K1.md:52-53 | gzip sentence | note (compression) |
| docs/spikes/S-K1.md:60 | Chat fallbacks bullet | finding, plus note (no size cap) |
| docs/spikes/S-K1.md:61 | chunked sentence | note (chunked) |

No other file changed.

## Checked and fine

- run.sh: all 14 rows print (13 PASS, 1 FAIL), results match the note; exit 0; OPENAI_API_KEY unset.
- Leftovers: `docker ps -a` and `docker network ls` on label fa.spike=s-k1 are empty after the run.
- `cd backend && poetry run ruff check . && poetry run pytest tests/spikes`: All checks passed, 17 passed.
- Worktree: `git status --short` clean, HEAD 4bf860d.

## Not checked

- The 14 rows, other acceptance criteria and unchanged lines: covered by the two earlier full reviews; this is a delta review.
- The "seen in review" sentences were compared with the attempt-5 logs, not measured again.
- What OpenAI does: stub only, UNVERIFIED.
