verdict: FAIL schema-key-order-lost
sha: 0146b0906d671eca65e95e4cc17ed55f041143db

Lens results: code FAIL, security PASS, infra FAIL, ai FAIL. Reports: `research/review-code.md`, `review-security.md`, `review-infra.md`, `review-ai.md`.
Paths are relative to the worktree. `K` = `/private/tmp/claude-501/s/498598513722/scratchpad/kong395/kong`, `S` = `/private/tmp/claude-501/s/498598513722/scratchpad`.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| blocker | backend/scripts/spikes/s_k1/run.sh:150-155, :303-319; docs/spikes/S-K1.md:16, :32 | Row 2 is a false PASS. `canon()` sorts the keys, so the row cannot see that the chat route changes the key order of `response_format`. The note says "`response_format` and the whole body equal". | Kong re-encodes the chat body (`K/llm/plugin/shared-filters/normalize-request.lua:189-191`). Sent: `"properties":{"sufficient":...,"sentences":...}`. The stub got `"properties":{"sentences":...,"sufficient":...}`, and row 2 still printed PASS (`S/rev-ai/m4.log` lines 2, 3, 7, 8). The order also differs between equal requests of one run (`S/rev-ai/m6.log` lines 2-4). The ticket wants the field unchanged. Arch 12.4 needs `sufficient` first in the schema, so that it is known before any sentence, and E2-T6 (ticket lines 55, 59) turns a wrong key order into `MALFORMED_OUTPUT`. That OpenAI writes its output in schema order cannot be shown by a stub (UNVERIFIED); the changed request is measured. | ai |
| fix | docs/spikes/S-K1.md:36, :28 (tested only with tiny bodies, run.sh:526-528) | "A body with another `model` is refused with 400 on the chat and the `preserve` route" is false for a large `preserve` body. | Main config, 1500000 bytes, `model=text-embedding-3-large`, `/llm/embeddings`: 200, the stub got `text-embedding-3-large` with Kong's key. At 12288 bytes: 400. With no setting it already passes at 12288 (`S/rev-infra/p1` lines 31, 29, 13; p2 repeats the defaults result). Kong cannot read the body, so the model check at normalize-request.lua:107-111 sees no model. E2-T5 would trust the route to fix the model. | infra |
| fix | docs/spikes/S-K1.md:21, :34; run.sh:129, :571-576 | The no-setting edge "10241 passes" is client timing, not a Kong value. The note also does not say why 1048577 passes with a 1048576 limit. | 10241 and 10800 bytes: 200 when headers and body go in one write, 400 when the headers go first (`S/rev-infra/p1` lines 5-8; `review-code.md` has the same split, 25 of 25 each way). Cause: `max_request_body_size` is tested only for a body that nginx wrote to a file (`K/pdk/request.lua:719-738`). So with the 1 MB buffer the plugin limit does nothing for a body held in memory: with chat `max_request_body_size: 1`, 1048576 bytes still pass and row 7 prints PASS (`S/rev-code/c/kong.yml:17`, `c.log` line 28). The measured chat cap with both settings is between 1310000 (200) and 1330000 (400) bytes. E2-T5 would take 1 MB as the cap. | code, infra |
| note | run.sh:421 | Row 8 does not send `X-Stub-Split`, so it proves nothing about a usage event cut in two (for E2-T15). | With `tail` removed from the handler, row 8 still prints PASS. | ai |
| note | run.sh:332-349 | The split variant of row 4 does not assert that the stub split the line. Today it does. | With the header removed in Kong, row 4 still prints PASS. | code |
| note | run.sh:359, :489 | No row asserts `usage` in the embeddings reply at the caller. The row 14 output shows it comes back today. | A lost `usage` would still print PASS. | ai |
| note | run.sh:29 | HUP is not trapped. | It cleans up, but the exit status is 129, not 2. | infra |

## What closes the findings

1. Row 2: compare the key order too, for example with `json.loads(raw, object_pairs_hook=list)` on `response_format`. The order is random per call, so send several requests and print FAIL if any one differs. A single request can pass by luck.
2. Run it. If row 2 prints FAIL, as measured here, the note's row 2 says FAIL with the values, and one addendum line holds the question and the D4 fallback (`_check_s_k1` requires both). Remove "all 14 checks PASS ... no fallback applies". Then D4: re-plan the chat routes. Do not tune the check or the config to get PASS.
3. Row 14 and the addendum: add the large `preserve` body with another model to `run.sh`, and limit the "refused" sentence to bodies that Kong can read.
4. Row 7: send headers and body apart in the edge probe, or give the edge as a range that depends on timing. Print the measured cap with both settings (1310000 and 1330000 are good probe sizes), and say that the plugin limit does not act on a body held in the buffer.
5. Every value in the note must come from the new run of `run.sh`.

## Row by row: false PASS

| row | result | proof |
|---|---|---|
| 1 | sound | only `response_buffering: true` on the chat route: FAIL, 0.00 s; so "the setting is required" holds |
| 2 | **false PASS** | blocker above; changed or dropped fields do give FAIL |
| 3, 5 | sound | values swapped or dropped: FAIL |
| 4 | sound | one byte changed on the wire: FAIL |
| 6 | sound | one byte changed, and a wrong `upstream_path`: FAIL |
| 7 | the 1 MB body does pass; the limit is not what allows it | third finding |
| 8 | sound | plugin removed, logging twice, holding the stream: FAIL each time |
| 9, 10, 11 | sound | header or field dropped or changed: FAIL, and the line names it (criterion 4) |
| 12 | sound | `upstream_url` removed from one route: FAIL, 502 |
| 13 | sound | vault name that does not exist, and `auth` removed: FAIL on both routes |
| 14 | sound for small bodies | another configured name: FAIL; large `preserve` body: second finding |

Note against fresh runs (infra, 3 runs, bash 3.2.57): all 14 result cells and the image digest match what `run.sh` prints; only the row 1 time varies (1.47 to 1.51 s). The three findings are about what the note concludes, not about copy errors.

Cleanup: normal end, missing image, Kong that cannot start, INT, TERM and HUP left no container, network or temp dir. Exit 2 when a check could not run (HUP: 129). Neither image declares a volume.

Secrets: gitleaks found no leaks; a marker in `OPENAI_API_KEY` reached no container and no output; the ports are on 127.0.0.1 only.

Unit test and lint: `ruff check` clean, `17 passed` in `tests/spikes`.

## Dropped findings

- Code finding 1 as its own item ("row 7 prints PASS when the limit did nothing"): merged into the third finding. The ticket's check is "1 MB passes with both settings", and it does; the defect is what the note leaves out.
- Infra notes on S-K1.md:34 and :35 (no cap value; `preserve` wording): merged into the second and third findings.
- Security note, run.sh:52, network not `--internal`: no failure shown. Only a random demo value and test text could be sent, and only if the stub died in the middle of a run.

## Follow-ups (real, but outside this ticket)

- Re-plan after row 2: prove on 3.9.5 that the D4 chat route (plain service with `request-transformer`) keeps the body bytes, streams unbuffered and lets the plugin read `usage`. Chat through `route_type: preserve` is another option, because Kong does not call `set_body` there. Neither was run for chat.
- E2-T5: cap the body on `/llm/embeddings` itself. The research names `KONG_NGINX_HTTP_CLIENT_MAX_BODY_SIZE=1m`; not measured.
- E2-T15: test a `usage` event that is cut across two chunks in `body_filter`.
- Arch 10.1 also lists trace export and the unlicensed plugin set for S-K1; this ticket has no row for them.
