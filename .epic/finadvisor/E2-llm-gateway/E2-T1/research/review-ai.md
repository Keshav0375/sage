verdict: FAIL schema-key-order-lost
sha: 0146b0906d671eca65e95e4cc17ed55f041143db

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| blocker | backend/scripts/spikes/s_k1/run.sh:150-155 (`canon`/`same`, used by row_02 at :303); docs/spikes/S-K1.md row 2 and addendum | Rows compare the body with `sort_keys=True`, so they cannot see that Kong's `ai-proxy` chat route re-encodes it (`normalize-request.lua:189-190`, `set_body`) and reorders the keys of `response_format.json_schema.schema.properties`. The order also changes between requests of one run. | Input: the arch 12.4 body. At the stub, `properties` arrived as `"sentences"` before `"sufficient"`, while the note says "`response_format` and the whole body equal". With the sent order reversed, three calls in one run got `sufficient_first` = False, True, True. Arch 12.4: "`sufficient` is first in the schema, so it is known before any sentence". Strict mode writes keys in schema order (OpenAI's documented behaviour; a stub cannot show it: UNVERIFIED here), so `sentences` can be written before `sufficient`, and the gateway would release sentences before a `sufficient=false` refusal. A schema that changes bytes per call can also miss the prompt cache (UNVERIFIED). | Row 2 must also compare key order (`json.loads(raw, object_pairs_hook=list)`, or raw schema bytes) and print FAIL. Record it in the note and addendum, then apply D4 (plain service + request-transformer) and re-plan. The `preserve` route does not call `set_body` (`normalize-request.lua:189`), and row 6 shows its bytes arrive unchanged. Neither alternative was run for chat. |

Command that shows it (on a copy of `s_k1`): in `row_02` add `print(reply.got_raw.decode(), file=sys.stderr)`, then `env -u OPENAI_API_KEY bash <copy>/run.sh`. Output (excerpt): `"schema":{"type":"object","properties":{"sentences":{...},"sufficient":{"type":"boolean"}},...,"required":["sufficient","sentences"]}`. Copies used: `/private/tmp/claude-501/s/498598513722/scratchpad/rev-ai/m4` and `m6` (logs `m4.log`, `m6.log`).

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | run.sh:421 (`row_08`) | Row 8 never sends `X-Stub-Split`, so it does not exercise the handler's `tail` carry-over. | Stub always splitting the usage event, plus the handler with `tail` removed: row 8 still PASS, one log line (`m4.log`). Either Kong hands the plugin whole events or the path is untested. No false answer to row 8's question, but do not take it as proof of split handling for E2-T15. | Optional: send the split header in row 8, or say so in the note. |
| note | run.sh, rows 6, 12, 14 (embeddings) | No row checks the embeddings reply at the caller (`data`, `usage.prompt_tokens`), only status and what the stub got. | The embeddings and ledger tickets rely on it. A changed or missing `usage` on `preserve` would still PASS. The row 14 output shows `data` and `usage` returned today. | One assert in row 6 or 12. |

## Rows 8-12 and 14: false-PASS proof

Unmodified run: all 14 PASS, exit 0 (`base.log`). Mutated copies are in `/private/tmp/claude-501/s/498598513722/scratchpad/rev-ai/`. No false PASS found on these rows.

| row | what the check asserts | mutation | line printed |
|---|---|---|---|
| 8 | status 200, stub reached, exactly 1 new usage log line with 7351/2467/5813, row 1 PASS with plugin on | (a) plugin removed from kong.yml; (b) logs twice; (c) body_filter holds the stream | (a) FAIL, "Kong log lines for this one stream: 0 (none)"; (b) FAIL, "...: 2 (...)"; (c) FAIL, "...: 1 (...)", "row 1 on the same route with the plugin on: FAIL" |
| 9 | six headers equal the constants, streamed and non-streamed | one header changed and one dropped at the stub | FAIL, "streamed: status=200 4 of 6 headers as sent; x-ratelimit-limit-requests=missing, x-ratelimit-reset-tokens=8s" (same non-streamed) |
| 10 | `prompt_cache_options` and the last system part's breakpoint are explicit, at least 2 parts | (a) breakpoint on the first part; (b) `prompt_cache_options` removed before the stub records | (a) FAIL, "prompt_cache_breakpoint on the last of 2 system content parts=missing"; (b) FAIL, "status=200 prompt_cache_options=missing" |
| 11 | streamed 5813, non-streamed 6199, `X-Kong-LLM-Model` present | field dropped from only the streamed, then only the plain reply | FAIL, "streamed: status=200 cache_write_tokens=missing (stub 5813)"; FAIL, "non-streamed: status=200 cache_write_tokens=missing (stub 6199)" |
| 12 | 200 and the right path at the stub, both routes | `upstream_url` removed from one route in the main start (embeddings, then chat) | FAIL, "/llm/embeddings: status=502 stub got nothing"; FAIL, "/llm/answer: status=502 stub got nothing" |
| 14 | absent: 200 and expected model; different: 400, stub not called, message | `preserve` route configured with another model name, so the "different" request is accepted | FAIL, "preserve, model different: status=200 stub model=\"text-embedding-3-large\"" |

## Sent answer body against arch 12.4

| field | arch | sent (run.sh `answer_body`) | can change a result |
|---|---|---|---|
| model, reasoning_effort, max_completion_tokens, stream, stream_options, store | terra, none, 1200, true, include_usage, false | same | no |
| prompt_cache_options | explicit (bullet) | same | no |
| system content | string placeholder; bullet puts the breakpoint on its last content part | 2 short text parts, breakpoint on the last | no (the parts form is what the bullet needs) |
| history turns | up to 4 | none | no |
| user content | passages + question string | short string | size only; row 7 covers size |
| response_format | name, strict, schema, `sufficient` first | same as sent; reordered at the upstream | YES, see blocker |

## OpenAI claims in the note

The note says the upstream is a stub and each result shows what Kong does. No result claims OpenAI behaviour. The one missing point is the key order above.

## Checked and fine
- Upstream errors reach the caller: a stub 429, 500 and 503 kept status, body, `retry-after` and `x-ratelimit-reset-tokens` through `/llm/answer` (`m7.log`). Not one of the 14 rows.
- One way out: the diff adds no file under `backend/src`; the only `api.openai.com` use is the stub's network alias.
- Containers: `docker ps -a --filter label=fa.spike=s-k1` was empty after the runs.

## Not checked
- OpenAI behaviour (key order in output, cache hit rate, gzip replies) -> no key; stub only.
- Chat through `preserve` or a plain service as a fix -> not run.
- Retries, ledger, verifiers, cache -> no such code in this diff.
- Rows 1-7 and 13 for false PASS -> owned by other reviewers.
- ruff, mypy, pytest -> not run in this lens.
