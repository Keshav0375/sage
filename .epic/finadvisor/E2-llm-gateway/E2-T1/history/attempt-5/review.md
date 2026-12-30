verdict: FAIL preserve-unbuffered-condition-missing
sha: f532186022d24fe5104ce1415d6ed6242d384391

Lens results: code PASS, security PASS, infra FAIL, ai FAIL. Reports: `research/review-code.md`, `review-security.md`, `review-infra.md`, `review-ai.md`.
Paths are relative to the worktree. `S` = `/private/tmp/claude-501/s/498598513722/scratchpad`, `K` = `S/kong395/kong`.
The upstream is always a stub; nothing here shows what OpenAI does.

One finding stands. The three earlier findings are closed, all 14 rows are sound, and 10 of the 11 fallback lines are true as written.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | docs/spikes/S-K1.md:39, :55 (measured only with a body of about 1 kB, run.sh:705, :716-717) | "SSE 1.52 s" for (b) and "both kept ... the unbuffered stream" are true only while Kong can read the request body. The note gives no condition and does not name the two settings the third start uses. | (b), `stream: true`, 1 MB limit and buffer: 1310000 bytes 1.51 s; 1330000 and 1500000 bytes 0.00 s, status 200, all 6 lines at once (`S/rev2-ai/size-1m.log` lines 19-21). With neither setting: 7000 bytes 1.51 s; 12000, 20000 and 60000 bytes 0.00 s (`nolimit.log` lines 5-8). (a) streams at every size (`size-1m.log` 8-14, `size-def.log` 8-14). Cause: an unreadable body gives an empty table, so Kong sees no `stream` and calls `enable_buffering()` (`K/llm/plugin/shared-filters/normalize-request.lua:133-149`). There is no error to see. It is a real difference between (a) and (b), and the re-plan chooses from this table. | ai |
| note | docs/spikes/S-K1.md:56, :21 | "The cap is not 1 MB: 1310000 bytes pass" holds for a body with Content-Length. | Chunked: 1100000 and 1310000 bytes get 400, 20 of 20 each (`S/rev2-infra/chunked.log`). | infra |
| note | docs/spikes/S-K1.md:55 | The "Chat fallbacks" bullet does not say that neither route enforces a body size. | 1500000 bytes: 200 on both, all bytes at the stub (`S/rev2-infra/probe.log` lines 81-96). Table line :48 shows it, :57 says it for `preserve`. | infra |
| note | docs/spikes/S-K1.md:41 | The usage lines "1 / 1" hold for an upstream that does not compress. | Stub that answers gzip: 0 usage lines on (b) for every caller, because Kong always sends `Accept-Encoding: gzip, identity` (`K/llm/drivers/openai.lua:186`); 0 on (a) only when the caller sends gzip (`S/rev2-ai/gz.log`). Whether OpenAI compresses SSE is UNVERIFIED. | ai |
| note | docs/spikes/S-K1.md:57; run.sh:620-622 | "with Kong's key" for the large `preserve` body is not printed by run.sh. | The statement is true (`S/rev2-code/mut.log` line 5). | code |
| note | docs/spikes/S-K1.md:21 | "12288 and more get 400" holds for small request headers. | With a 6000 byte header in one write: 200 (`S/rev2-infra/probe.log` line 51). | infra |
| note | run.sh:347-348 | Row 2 also needs `top_k` removed, so a route that forwards the body unchanged would print FAIL. | `S/rev2-code/mut.log` line 2. No effect on today's verdict: the order check fails by itself. | code |

## What closes the finding

1. `run.sh`, `fallback_lines`: add one streamed request with a 1500000 byte body on each route and print its first-to-last time. Expected: (a) about 1.5 s, (b) 0.00 s.
2. `S-K1.md`: say that the third start uses `max_request_body_size` 1048576 on (b) and a 1 MB body buffer; add the large-body SSE line to the table; put the condition in the "Chat fallbacks" bullet: (b) streams only for a body Kong can read, (a) at every size. Mark the cause as read in the 3.9.5 source.
3. Run `run.sh` again and take every value from that run.
4. Optional, same edit: the first three notes, one sentence each. They do not fail the ticket.

No change to a row, a check or `kong-fallback.yml` is needed.

## Earlier findings

| finding | state | evidence |
|---|---|---|
| 1 blocker, row 2 false PASS | closed | run.sh:173-178, :341, :348 compare nested key order over 8 requests. Fresh runs: FAIL, 0 of 8 in the sent order (`S/rev2-ai/run-full.log` line 7, `S/rev2-infra/run-full-73679.log` line 7). Kept order gives PASS, a changed value gives FAIL (`S/rev2-code/mut.log` lines 3, 4). Note :16 and :54 say FAIL with the D4 fallback. |
| 2 fix, large `preserve` body with another model | closed | run.sh:620-622 prints 200 and `text-embedding-3-large`; note :28, :57, :58 limit "refused" to a body Kong can read. |
| 3 fix, chat edge and cap | closed | Edge probed both ways: 10241 and 10800 give 200 in one write, 400 headers first. Cap 1310000 / 1330000 printed and equal both ways. Source reason checked (`K/pdk/request.lua:719-738`). Chunked: note above. |
| note, row 8 sends no split | closed | run.sh:503-508. |
| note, HUP not trapped | closed | run.sh:31; exit 2, nothing left. |
| note, row 4 does not assert the split | open, note | It does split: without `tail`, (a) and (b) log 0 lines for the cut case. |
| note, embeddings `usage` not asserted | open, note | No note cell claims it. |

## The fallback table against fresh runs

Fresh values: `S/rev2-ai/run-full.log` lines 67-90 and `S/rev2-infra/run-full-73679.log` lines 67-90. All values equal the note (times within 0.01 s). Each check was shown able to fail (`S/rev2-ai/mut-*.log`).

| line | (a) D4 | (b) `preserve` | extra proof |
|---|---|---|---|
| raw body bytes equal | true | true | 8 of 8 odd bodies each (`bytes.log`); equal up to 1500000 bytes |
| SSE first to last | true at every size | **true only for a readable body** | the finding |
| `data:` payloads, `usage` chunk | true | true | |
| usage lines 1 / 1 | true | true | without `tail` 1 / 0, so the plugin really gets two pieces (`tail.log`); gzip: note |
| six `x-ratelimit-*` | true | true | |
| `cache_write_tokens` | true | true | |
| key added, caller's header replaced | true | true | no caller header: added; two caller headers: 400 |
| how the key is stored | true | true | `request-transformer` has no referenceable field: a vault reference arrives as literal text |
| no `model` | true | true | |
| `gpt-6-luna`, small | true | true | |
| `gpt-6-luna`, 1500000 bytes | true | true | |

Third start: Kong loads `/tmp/kong.yml`; it differs from `kong-fallback.yml` only in the key line. Retries, timeouts and `response_buffering` match arch 6.5. INT, TERM, HUP and a broken config in this phase: exit 2, no container, network or temp dir left (`S/rev2-infra/signals.log`).

All 14 result cells and the image digest match the fresh runs. "`sufficient` first in N of 8" is random per run (5 in the note; 2 and 3 here), as the note says.

Secrets: gitleaks, 3 commits, no leaks. The run key is not in the output, the Kong logs, the docker arguments or a host file. Ports are on 127.0.0.1 only.
Unit and lint: `ruff check` clean, 17 passed in `tests/spikes`.

## Dropped findings

- Infra fix "chat cap holds only with Content-Length": kept as a note. The measured values are right, a chunked body is refused earlier and not let through, and no FinAdvisor caller is known to send chunked bodies.
- Infra fix "neither fallback enforces a body limit": kept as a note. The table shows 1500000 bytes passing on both, :57 says it for `preserve`, and `follow-ups/E2-T1-chat-routes.md` already asks for a cap on the chat routes.
- Security note, D4 route forwards sub-paths: not a defect of the spike; moved to the follow-ups.

## Follow-ups (real, but outside this ticket)

For the re-plan and E2-T5 / E2-T15, to add to `follow-ups/E2-T1-chat-routes.md`:

- If (b) is chosen: both body settings and a real size cap in front of the route are needed, or long answers are held back with no error.
- Compression: decide how the usage plugin gets plain bytes. (a) can set `Accept-Encoding: identity` with `request-transformer` (not run). For (b) no setting was tested.
- `preserve` with a gzip upstream and a caller that does not ask for gzip: a non-streamed reply comes back cut, with status 200. Embeddings: 143 bytes, ends inside `usage` (`S/rev2-ai/gz3.log`). E2-T5 and E2-T8: send `Accept-Encoding: gzip` and test it.
- D4 with a prefix path forwards sub-paths with Kong's key: `/llm/d4/extra` reaches the upstream (`S/rev2-security/probe/routes-kong.log` line 62). Arch 6.5 wants 404 for a path that is not listed, so use an exact path.
- Keep `request-transformer` on headers only on (a).
- Arch 10.1 also lists trace export and the unlicensed plugin set for S-K1; this ticket has no row for them.
