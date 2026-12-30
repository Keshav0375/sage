verdict: FAIL row7-size-claims
sha: 0146b0906d671eca65e95e4cc17ed55f041143db

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/scripts/spikes/s_k1/run.sh:406-413 (with :642); docs/spikes/S-K1.md:21,34 | Row 7 prints PASS when Kong's `max_request_body_size` did nothing. The main start also sets a 1m body buffer, and the plugin limit applies only to a body nginx spilled to a file (kong395 `pdk/request.lua:719-737`: `get_body_data()` returns first, no size test). The note does not say this. | Input: copy with chat `max_request_body_size: 1` (diff: kong.yml line 17). Command: `env -u OPENAI_API_KEY bash <copy>/run.sh`. Outcome: row 7 PASS, 1048576 and 1048577 bytes pass whole. The same result came with 524288. The setting alone, default buffer, is an exact cap: 1048576 -> 200, 1048577 -> 400. So "set both to 1 MB" (arch 6.5) gives a cap near 1.25 MB, not 1 MB, and E2-T5 would not know. | In row 7, start or probe with the limit and the default buffer (1 MB passes, 1 MB + 1 gets 400), and write in the note that with a 1m buffer the plugin limit does not cap bodies held in memory. |
| fix | docs/spikes/S-K1.md:21,34; backend/scripts/spikes/s_k1/run.sh:129 and the `largest =` block at :572 | The no-setting edge ("10241 bytes pass", "largest that passes=10241") depends on how the client's bytes arrive. It is not a property of Kong. | Kong on the defaults config, 25 posts each. 10240, 10241, 10300, 11000: 200 25/25 with http.client and with one write; 400 25/25 with headers, 50 ms pause, body. 9000: always 200. 12288: always 400. Command: `bash /private/tmp/claude-501/s/498598513722/scratchpad/rev-code/edge.sh`. A reader takes 10241 as safe; a client that sends the body later gets 400. | Record that with no setting the edge is about 8-11 KB and depends on timing (8k buffer x 1.25, plus what arrives with the headers). Do not report one "largest" value, or measure it with headers and body sent apart. |
| note | backend/scripts/spikes/s_k1/run.sh:332-349 | The "split usage line" variant never asserts that the stub split the line. | Copy with `request-transformer` removing `X-Stub-Split` on the chat route: row 4 still prints "split usage line: ... PASS". Today's run is real: on the unchanged config the stub received `x-stub-split: 1`. | Optional: assert `reply.rec["headers"].get("x-stub-split") == "1"`. |

## Rows 1 to 7

Mutations ran on copies in /private/tmp/claude-501/s/498598513722/scratchpad/rev-code (a, b, c; logs a.log, b.log, c.log). Unchanged copy: 14 PASS, exit 0.

| row | check asserts | mutation or reading | printed |
|---|---|---|---|
| 1 | status 200, request reached stub, >=4 `data:` lines, first to last >= 1.2 s | a: chat route only `response_buffering: true` in the main config | FAIL, 0.00 s (unchanged: 1.51 s). The setting alone causes it; the note's claim holds |
| 2 | `response_format` and whole body equal (canonical JSON); control `top_k` removed | a: stub record with changed effort, store, schema `strict`; b: three fields dropped | FAIL both, "keys that differ: reasoning_effort, response_format, store" |
| 3 | stub got the sent effort, `none` and `low` | a: swapped; b: dropped | FAIL both |
| 4 | `include_usage` at stub; caller payloads equal the stub's; one usage chunk; `[DONE]` last | a: one byte changed on the wire (`part2` -> `part9`); grep of llm/ and ai-proxy: no `include_usage` injection | FAIL ("equal the stub's: no"). b: split header removed -> still PASS (note above) |
| 5 | stub got `store` is False | a: True; b: dropped | FAIL ("store=true", "store=missing") |
| 6 | 200, `POST /v1/embeddings`, raw bytes equal, key added | a: one byte changed in the stub record; c: Kong `upstream_path: /v1/other` | FAIL ("bytes equal: no"; "status=404 stub got POST /v1/other") |
| 7 | 4096 passes with no setting and 1048576 passes with the settings | c: chat limit 1; a: limit 524288 | PASS both times: false attribution, first finding |

## Acceptance criteria

| # | path:line | seen |
|---|---|---|
| 1 | backend/scripts/spikes/s_k1/run.sh:587, :616 (print), :20-28 (cleanup) | exit=0, 14 PASS/FAIL lines, 0 containers and 0 networks named fa-s-k1-66346-* after the run; with FAIL rows (copies a, b) still exit 0; `S_K1_KONG_IMAGE=kong:no-such-tag` -> "could not run: cannot pull", exit 2 |
| 2 | backend/tests/spikes/test_spike_result_files.py:137 (`test_s_k1_has_every_row`); docs/spikes/S-K1.md:21 and the addendum section | 17 passed. The test fails its own four bad variants (row removed, row renamed, fallback `TBD`, unnamed FAIL), so it can fail |
| 3 | test_spike_result_files.py:129-134 | wrong fallback and unnamed FAIL raise (same run); the note has no FAIL row |
| 4 | run.sh row_09 (:442), row_10, row_11 | each prints its own PASS. "Missing prints FAIL" read in source only (`.get != value`, `mark == explicit`, `==` constants); rows 9-11 belong to another reviewer |
| 5 | - | `cd backend && poetry run ruff check . && poetry run pytest tests/spikes -q` -> "All checks passed!", "17 passed in 0.04s" |

## Checked and fine
- Scope: 7 files, all in the ticket's create list or its test. Worktree left unchanged.
- D4 fallbacks: the note's cells equal the test's table, taken from D4 and the research lines.

## Not checked
- Rows 8 to 14: other reviewers.
- Bodies under 10240 with a delayed body, and the 1048577 / chunked results under delayed arrival: not measured.
- Real OpenAI behaviour: stub only, UNVERIFIED.
