verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

The standing finding of b9d8964 (good-run-reads-fail) is FIXED. Paths are under `backend/scripts/spikes/` in the worktree.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | s_l1.py:495-496 | A row that fails only for too few samples still names a latency or speed fallback | 15 of 20 sentences with every limit met: "first sentence" FAIL "shorter quotes, or Keshav sets a new target", "full answer" FAIL "cut output tokens". The `sentences=15/20` in Result shows the cause; the Fallback does not | optional: fallback "run again" when the samples are under the floor |
| note | s_l1.py:625 (rule at :477, :292) | The floor note gives "a `sufficient=false` reply holds no sentence" as the reason for the output rate row too, but such a reply carries `completion_tokens` and is a speed sample | 1 of 20 sentences: output rate PASS with `speed samples=20/20`, 19 of them `sufficient=false` replies of about 10 tokens in a real run, against a threshold set "for 800 tokens". The run still reads FAIL on two rows. Older than this diff (b9d8964 did the same) | optional: rate samples from replies with a sentence only |
| note | s_l1.py:397, :473 | The floor is a share of `--n` with no absolute minimum | `--live --n 1`, one good reply: all six rows PASS. The note records n, and the ticket's default 20 is itself ASSUMPTION with no minimum. Older than this diff | none needed for the documented `--n 20` command |

## Own runs
`s_l1.main(["--live","--n",N,"--out",tmp], httpx.MockTransport)`, reply id `chatcmpl-real`, two-part SSE, token limit 600,000, run through `worktree.py run E2-T2`. Probe: `/private/tmp/claude-501/s/498598513722/scratchpad/r3/probe.py`. Expected strings were written in the probe before the first run, from the ticket, arch 12.4 and the decision line. 14 of 14 runs matched.

Columns: D = terra first content delta, S = first sentence after first delta, R = terra output rate, A = terra full answer, T = rate tier, V = strict-schema streaming. Each cell is Verdict; the printed count is that of the Result.

### Sentence samples (the other replies are `{"sufficient":false,"sentences":[]}`), N=20
| with sentence | D | S | R | A | T | V |
|---|---|---|---|---|---|---|
| 20 | PASS 20/20 | PASS 20/20 | PASS 20/20 | PASS 20/20 | PASS | PASS 21/21 |
| 19 | PASS 20/20 | PASS 19/20 | PASS 20/20 | PASS 19/20 | PASS | PASS 21/21 |
| 16 | PASS 20/20 | PASS 16/20 | PASS 20/20 | PASS 16/20 | PASS | PASS 21/21 |
| 15 | PASS 20/20 | FAIL 15/20 | PASS 20/20 | FAIL 15/20 | PASS | PASS 21/21 |
| 1 | PASS 20/20 | FAIL 1/20 | PASS 20/20 | FAIL 1/20 | PASS | PASS 21/21 |

Printed Result in all five: D `p50 0 ms, p95 0 ms, ok=20/20, first delta samples=20/20`; S `p50 0 ms, p95 0 ms, ok=20/20, sentences=k/20`; R `p50 about 4e7 tok/s, ok=20/20, speed samples=20/20`; A `0.50 s (0.5 s + full call p95), ok=20/20, sentences=k/20`; T `terra 600,000 tokens/min, luna 600,000 tokens/min, n=40`; V `terra 21/21 valid, luna 21/21 valid`.

### Speed samples (replies with `completion_tokens`), all with a sentence
| with tokens | D | S | R | A | T | V |
|---|---|---|---|---|---|---|
| 20 | PASS | PASS | PASS 20/20 | PASS | PASS | PASS |
| 16 | PASS | PASS | PASS 16/20 | PASS | PASS | PASS |
| 15 | PASS | PASS | FAIL 15/20 | PASS | PASS | PASS |

### Failed or empty calls
| run | D | S | R | A | T | V | right? |
|---|---|---|---|---|---|---|---|
| one 500 among 20 | FAIL ok=19/20 | FAIL | FAIL | FAIL | PASS | FAIL 20/21 | yes. T reads only the limit header of the other calls, not a latency |
| one 200 with no content delta | FAIL 19/20 | PASS 19/20 | PASS 19/20 | PASS 19/20 | PASS | FAIL 20/21 | yes under the rule: D needs every delta, S/R/A have 19 >= 16, V catches the empty output, so the run cannot read as all PASS |
| five such replies | FAIL 15/20 | FAIL 15/20 | FAIL 15/20 | FAIL 15/20 | PASS | FAIL 16/21 | yes |
| 16 sentences and one 500 | FAIL | FAIL 15/20 | FAIL | FAIL 15/20 | PASS | FAIL | yes |
| n=1 | PASS | PASS | PASS | PASS | PASS | PASS | by the code; third note |
| n=0 | FAIL | FAIL | FAIL | FAIL | FAIL | PASS 1/1 | yes: no row passes on no sample, V rests on the unanswerable call |

## Text against the code
- Result text: agrees. Each row prints the count it gates on (D first delta samples, S and A sentences, R speed samples) and `ok=`.
- Sample floor note: the rule agrees (all calls succeed; 80% for S, A, R; every call for D). Its reason clause does not fit R (second note). `0.8 * n` equals the exact 4n/5 boundary for every n up to 5000.
- Addendum: agrees. Its PASS and FAIL lists matched the row verdicts in the printed runs.
- Fallback: matches the ticket's fallback per row; `none needed` on PASS. Wrong advice on a sample shortfall (first note).
- Threshold lines: unchanged ticket limits; the floor is stated in Notes only.
- Committed `docs/spikes/S-L1.md`: equals a mock-stub render at HEAD (diff empty, dates and command line ignored).

## Checked and fine
- Standing finding -> 19/20 sentences reads PASS on D, S and A.
- Too few samples (share) and failed call cannot read PASS -> 15/20, 1/20, 500 rows above.
- Tests and lint -> `pytest tests/spikes`: 85 passed; ruff check and format clean.
- One way out, model ids, prompt version, cache key, money ledger, verifier bypass -> the diff against origin/master touches no file under `backend/src`; `api.openai.com` is only the spike's `up.sh live` upstream, which the ticket asks for.
- Eval honesty -> no ticket threshold moved; the floor is recorded as ASSUMPTION in the code, the note and decision.md.
- Worktree -> `git status --short` empty. No docker, no network, no `--live` outside the mock.

## Not checked
- Real terra behaviour (how often it says insufficient, latency, reply shapes): UNVERIFIED, needs the live run.
- A stub run through the real Kong, `up.sh`, `kong-live.yml`: need docker, out of this task.
- mypy and `make test-unit`: not run. execution.md not read.

Findings: 0 blocker, 0 fix, 3 note.
