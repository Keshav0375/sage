verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

Lens results: code PASS, security PASS, infra PASS, ai PASS. Reports: `research/review-code.md`, `review-security.md`, `review-infra.md`, `review-ai.md`.
Scope: the delta `f532186..4bf860d` (`run.sh` 6 lines, `docs/spikes/S-K1.md`; no other file). The 14 rows and the rest were reviewed in full in attempts 3 and 5.
`S` = `/private/tmp/claude-501/s/498598513722/scratchpad`, `K` = `S/kong395/kong`, fresh run = `S/rev3-code/run-full.log` (one run of `run.sh` at 4bf860d, exit 0).
The upstream is a stub; nothing here shows what OpenAI does.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | docs/spikes/S-K1.md:62 | "with Kong's key" for the large `preserve` body is not printed by `run.sh` and not marked so (old text, not in the delta). | The statement is true (`S/rev2-code/mut.log` line 5, attempt 5). | infra |
| note | docs/spikes/S-K1.md:60 | "1310000 bytes streamed and 1330000 did not" was measured with a Content-Length; the sentence does not say so. | On the chat route a chunked 1100000 byte body is already unreadable (`S/rev2-infra/chunked.log` line 2), so a chunked `preserve` stream is probably held back earlier. Inferred, not measured. The stated condition, "a body Kong can read", stays true. | infra |

## Finding preserve-unbuffered-condition-missing: CLOSED

| what had to change | evidence |
|---|---|
| `run.sh` measures a large streamed body per route | run.sh:708-709, :720-723. Fresh run line 72: (a) 1500000 bytes, status 200, 6 `data:` lines, 1.51 s, unbuffered yes. Line 84: (b) the same request, status 200, 6 lines, 0.00 s, unbuffered no. Bytes equal on both, so `stream: true` arrived. A non-200 or an empty stream would show in the same line. |
| the note names the settings of the third start | S-K1.md:39; matches run.sh:806 and kong-fallback.yml:39 |
| the note has the large-body line and the condition | S-K1.md:41 and :60 ("streams only for a body Kong can read, D4 at every measured size") |
| the cause is marked as read in the source, and is right | `K/llm/plugin/ctx.lua:166-170` returns an empty table; `K/llm/plugin/shared-filters/normalize-request.lua:133-149` then calls `enable_buffering()` |

## Changed sentences of the note

| S-K1.md | statement | proof | result |
|---|---|---|---|
| :16, :59 | 0 of 8 in the sent order; `sufficient` first in 4 of 8 | fresh run lines 7-8: 0 of 8; 6 of 8 | true; the second count is random per run, as the note says |
| :39 | body settings of the third start | run.sh:806, kong-fallback.yml:39 | true |
| :40 | small body 1.50 s / 1.53 s | fresh run lines 71, 83: 1.51 s / 1.51 s | true (timing) |
| :41 | large body 1.51 s / 0.00 s, status 200, 6 lines, bytes equal | fresh run lines 72, 84 | true |
| :52-53 | gzip stub: no usage line on (b) for any caller, none on (a) for a caller that asks for gzip | `S/rev2-ai/gz.log` lines 9-24 | true, marked "seen in review" |
| :60 | body bytes, `usage` chunk, six headers, `cache_write_tokens` kept on both | fresh run lines 70-76, 82-88 | true |
| :60 | D4 streams at every measured size | `S/rev2-ai/size-1m.log` lines 8-14 | true |
| :60 | both settings: 1310000 streamed, 1330000 did not; neither: 12000 did not | `size-1m.log` lines 19-20; `nolimit.log` line 6 | true, marked; first note above |
| :60 | no body size enforced on either route | fresh run lines 72, 84 | true |
| :60 | `model` and key handling of both routes | fresh run lines 77-80, 89-92 | true |
| :61 | chunked 1100000 and 1310000 get the 400 | `S/rev2-infra/chunked.log` lines 2-3, 20 of 20 each | true, marked |

The "seen in review" sentences were compared with the logs of attempt 5, not measured again.

## Other checks

- Fresh run: 14 rows, 13 PASS and 1 FAIL (`response_format`), equal to the note; no container or network left.
- `ruff check` clean; `pytest tests/spikes` 17 passed; worktree clean.
- gitleaks `origin/master..HEAD`: 4 commits, no leaks. The new `run.sh` lines print only a size, a status, counts, a time and yes/no.

## Dropped findings

None. Both notes from the infra lens are kept as notes; neither gives a wrong result.

## Follow-ups (real, but outside this ticket)

- `follow-ups/E2-T1-chat-routes.md:8-9` still says `preserve` "also passed every measured point". Lines 24-26 of the same file say the opposite for a large body. Correct line 9 before the re-plan reads it.
- `response_streaming: always` on `preserve` might keep the stream open for an unreadable body (`normalize-request.lua:133-135`). Not run; worth one probe if the re-plan leans to `preserve`.
- The other follow-ups of attempt 5 are already in that file, except one: arch 10.1 also lists trace export and the unlicensed plugin set for S-K1, and this ticket has no row for them.
