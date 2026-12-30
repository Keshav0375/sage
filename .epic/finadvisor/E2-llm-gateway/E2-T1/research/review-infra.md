verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | docs/spikes/S-K1.md:60 | "with both settings 1310000 bytes streamed and 1330000 did not" holds for a body with Content-Length; only line 61 says so, for its own sizes. | Inferred, not measured on `preserve`: it reads the body by the same `parse-request.lua:41` call, and on the chat route a chunked 1100000 byte body is unreadable (`S/rev2-infra/chunked.log` line 2), so a chunked client would get a held-back stream below 1310000. The stated condition ("a body Kong can read") stays true. | add "with a Content-Length" |
| note | docs/spikes/S-K1.md:62 | "with Kong's key" for the large `preserve` body is neither printed by `run.sh` nor marked so (carried over, not in this delta). | `run.sh` `row_14` prints status and model only for that request. The statement itself is true (`S/rev2-code/mut.log` line 5, as the last review recorded). | print the key check, or mark it |

`S` = `/private/tmp/claude-501/s/498598513722/scratchpad`, `K` = `S/kong395/kong`. `run.sh` and `kong*.yml` are under `backend/scripts/spikes/s_k1/`. Upstream is a stub.

## Checked and fine

Which start uses which body setting (all TRUE)

| start | setting | evidence |
|---|---|---|
| 1, defaults | no `max_request_body_size`, no buffer setting, no `response_buffering` | `run.sh:46-47` strips them; `start_kong "$TMP/defaults.yml"` sets no buffer env |
| 2, main | 1048576 on chat and `preserve` embeddings, buffer 1m | `kong.yml:17`, `:42`; `run.sh` second `start_kong` with `KONG_NGINX_HTTP_CLIENT_BODY_BUFFER_SIZE=1m` |
| 3, fallbacks | buffer 1m for both; 1048576 on (b) only; (a) has no `ai-proxy` | `run.sh` third `start_kong`; `kong-fallback.yml:17-22`, `:39` |

Changed sentences (`S/final-run.log` is the run with the new `run.sh` lines)

| note line | statement | mark | evidence |
|---|---|---|---|
| :16, :59 | `sufficient` first in 4 of 8 | TRUE | final-run.log; random per run |
| :39 | third start's settings | TRUE | table above |
| :40 | small body 1.50 s / 1.53 s | TRUE | final-run.log, (a) and (b) SSE lines |
| :41 | 1500000 bytes: 1.51 s / 0.00 s, 200, 6 lines, bytes equal | TRUE | final-run.log, (a) and (b) "streamed 1500000 byte body" |
| :52-53 | gzip stub: usage lines lost | not re-judged here (ai lens, last review's `gz.log`) | marked as not printed |
| :60 | same settings, `preserve` streams only for a readable body, D4 at every measured size | TRUE | final-run.log; `S/rev2-ai/size-1m.log` (a) 8000-1500000 all 1.50-1.51 s |
| :60 | "read in the 3.9.5 source": unreadable body is an empty table | TRUE | `K/pdk/request.lua:719-738` gives nil and an error; `llm/plugin/shared-filters/parse-request.lua:41-49` then returns without setting a table; `K/llm/plugin/ctx.lua:166-170` returns `EMPTY_REQUEST_T` |
| :60 | so no `stream` is seen and the reply is buffered | TRUE | `K/llm/plugin/shared-filters/normalize-request.lua:133-149`, `enable_buffering()` |
| :60 | both settings: 1310000 streamed, 1330000 did not | TRUE (Content-Length, note above) | size-1m.log (b): 1.51 s and 0.00 s |
| :60 | neither setting: 12000 did not stream | TRUE | `S/rev2-ai/nolimit.log`, buffer=None 12000: 0.00 s |
| :60 | neither route enforces a size, 1500000 reaches upstream, 200 | TRUE | final-run.log (a), (b) large stream; `kong-fallback.yml` has no other size limit |
| :61 | limit acts only on a body nginx wrote to a file | TRUE | `K/pdk/request.lua:719-738`: a body from `get_body_data()` returns with no size check |
| :61 | cap with Content-Length: 1310000 pass, 1330000 get 400 | TRUE | final-run.log, start 2 lines |
| :61 | chunked: 1100000 and 1310000 get 400 | TRUE | `S/rev2-infra/chunked.log` lines 2-3, 20 of 20 each; `kong.yml` unchanged since |

Marking of statements `run.sh` does not print: :52-53, :60 (review sizes) and :61 (chunked) each say "seen in review" / "not printed by `run.sh`". One unmarked, at :62 (note above).

Other: delta is `run.sh` (+6) and the note only. `git status --short` in the worktree is empty.

## Not checked

- No docker run of my own: each changed statement had a log. So I started no container or network. `fa-s-k1-87728-*` seen running belongs to another run.
- `preserve` with a chunked body between 1048576 and 1310000: no log; first note is inference.
- Terraform, workflow, compose and Kong-image checks of `sde:review-infra`: the delta changes none of them.
- Full fresh run: another reviewer's.
