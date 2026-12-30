verdict: FAIL good-run-reads-fail
sha: b9d8964474381cb2d19e691c58bf1533e2387a87

Findings 4 and 5 of the first review are both FIXED. The fix for 5 brought one new fix-level defect.
Paths are under `backend/scripts/spikes/` in the worktree. Mock = `httpx.MockTransport` calling `main()` of the scripts, run through `worktree.py run E2-T2`. Probe: `/private/tmp/claude-501/s/498598513722/scratchpad/r2/probe.py`.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | s_l1.py:470, used at :495 and :516 (:502) | New in b9d8964: one first-sentence sample per call is required for the first content delta row and the full answer row too. plan.md rows 188 and 191 say `ok == calls`. The test at tests/spikes/test_s_l1_script.py:384 locks this in | Mock `--live`, 44 calls, one of the 20 terra replies is `{"sufficient":false,"sentences":[]}`: `terra first content delta`, `first sentence` and `terra full answer` print `p50`/`p95` inside the limits, `ok=20/20, sentences=19/20`, `Verdict: FAIL`. The first delta row has 20 of 20 first-delta samples. The live note would start "shorter quotes, or Keshav sets a new target" with the latency met. One refusal does the same and also fails output rate (`speed samples=19/20`). The 20 calls cycle 6 answerable questions, so one question that terra judges insufficient means 3 or 4 misses. Arch 12.4 itself cites 2-10% sufficient-context failures (one source); how often terra does it here is UNVERIFIED | Gate each row on its own sample with a floor, not on every call: first delta on a new `ttft_samples`, sentence and full answer on `sentence_samples`, rate on `speed_samples`; `ok == calls` stays, floor `> calls / 2` (ASSUMPTION), counts stay printed. 19 of 20 insufficient still fails. Change the test to match and add the one-insufficient case as PASS |

## Finding 4: FIXED
`main()` without `--live`, mock answering as OpenAI would. Every case sends exactly one request, writes no note, and logs `check, send, charge`.

| input | s_l1 (`/llm/answer`) exit | s_e1 (`/llm/aux`) exit |
|---|---|---|
| 200, id `chatcmpl-abc` | "no --live, but the reply is not from the stub" | same |
| 200, no id | same | same |
| 200, cut stream or cut body | warm-up failed: status 0 | warm-up failed: status 0 |
| 200, not JSON (HTML; bad `data:` line) | warm-up failed: status 0 | warm-up failed: status 0 |
| 200, JSON list | n/a | "not from the stub" |
| 429 | warm-up failed: status 429 | warm-up failed: status 429 |
| 500 | warm-up failed: status 500 | warm-up failed: status 500 |
| timeout | warm-up failed: status 0 | warm-up failed: status 0 |

All exits are `SystemExit` with a message (non-zero). A true stub reply (built with `stub_openai.py`) completes without `--live`: s_l1 44 requests, s_e1 32 with `--rerank-n 5`, exit 0, no `Verdict: PASS`. `--live` against the stub stops after 1 request in both, no note.

## Finding 5: FIXED
The 19-of-20 case can no longer pass a latency row, and a missing `completion_tokens` can no longer pass the rate row. Live reply shapes, mock `--live --n 20` (mock times are about 0, so every limit is met):

| shape (terra) | first delta | first sentence | output rate | full answer | strict-schema | honest, and reason printed? |
|---|---|---|---|---|---|---|
| 20 good | PASS | PASS | PASS | PASS | PASS 21/21 | yes |
| one refusal | FAIL 19/20 | FAIL 19/20 | FAIL speed 19/20 | FAIL 19/20 | FAIL 20/21 | latency and rate: no, see the finding. Schema: yes under "every output valid"; the row does not say refusal |
| one `sufficient:false`, no sentences | FAIL 19/20 | FAIL 19/20 | PASS | FAIL 19/20 | PASS | first delta and full answer: no. Sentence row: stricter than the ticket. Count printed, cause not |
| one `length` after a first sentence | PASS | PASS | PASS | PASS | FAIL 20/21 | yes under the thresholds; the row does not say `length` |
| whole content in one delta | PASS (p50 0 ms sentence) | PASS | PASS | PASS | PASS | yes: the sample is 0 s, not missing |
| one reply without `completion_tokens` | PASS | PASS | FAIL speed 19/20 | PASS | PASS | strict but printed; OpenAI is not known to omit it when `include_usage` is set (note) |
| 19 of 20 insufficient | FAIL 1/20 | FAIL 1/20 | PASS | FAIL 1/20 | PASS | sentence and full: yes, printed. First delta: no (20 first-delta samples) |

## Checked and fine
- Spend bound on the new exits -> `charge` runs before the non-stub raise (s_l1.py `call`), `_post` charges before S-E1 raises; log order `check, send, charge` in all 16 cases above. `_out_path` and the port check send nothing.
- Sentence sample on `sufficient:false` is absent, not 0 -> shown by the 19/20 counts.
- `trust_env=False` -> no effect on bodies or metrics; `tests/spikes`: 77 passed.
- Stub id through Kong -> chat routes are plain services that change headers only (D11), so the body id should arrive unchanged. Read from D11, not run.
- Worktree clean after the run (`git status --short` empty). No OpenAI call, no docker, no port 8100.

## Not checked
- Real reply shapes, latency, how often terra refuses or says insufficient, whether OpenAI takes the request fields: UNVERIFIED, only a live run shows them.
- A stub run through the real Kong after the fix, `up.sh`, `kong-live.yml`: need docker and 8100, owned by another reviewer.
- ruff and mypy: not this lens, not run.
