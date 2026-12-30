verdict: FAIL good-run-reads-fail
sha: b9d8964474381cb2d19e691c58bf1533e2387a87

Paths: `S/` = `backend/scripts/spikes/`, `K1/` = `backend/scripts/spikes/s_k1/` in the worktree.
All 8 findings of the first review are fixed. The fix for #5 goes too far and brought in one new defect.

## Result per skill

| skill | reviewer verdict | report |
|---|---|---|
| sde:review-code | PASS (3 notes) | research/review-code.md |
| sde:review-security | PASS (1 note) | research/review-security.md |
| sde:review-ai | FAIL (1 fix) | research/review-ai.md |
| sde:review-infra | PASS | research/review-infra.md |

`sde:handoff` is on the skills line too; it is about writing briefs and has no review of its own.

## Standing findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | S/s_l1.py:470, used at :495, :502, :516 | One missing first-sentence sample fails three terra rows, also the row that does not use that sample. | Mock `--live`, 20 terra replies inside every limit, one of them `{"sufficient":false,"sentences":[]}`: "first content delta", "first sentence" and "full answer" print `ok=20/20, sentences=19/20` and `Verdict: FAIL`. The first-delta row has 20 of 20 first-delta samples, so it meets the ticket threshold and plan row 188 (`ok == calls` and both limits), and still names the fallback "shorter quotes, or Keshav sets a new target". | ai (code saw the same and called it a note) |

### Why this is a fix and not a note
- The brief of this review sets the check: the sample rule must not turn a good live run into a FAIL. It can.
- It is not rare. Arch 12.4 cites 2-10% sufficient-context failures (one source). At that rate, 33% to 88% of runs with 20 independent calls have at least one (my ESTIMATE). The real rate for terra here is UNVERIFIED. The 20 calls cycle 6 questions, so one question that terra judges insufficient gives 3 or 4 misses, and running again does not help.
- Part of the cause is the first review: its smallest fix for #5 said "the terra latency rows". Its finding named only the first-sentence, full-answer and output-rate rows. The editor did what was asked.

### Smallest fix
1. First-delta row: count its own samples. Add `ttft_samples` in `summarize`, pass when `ok == calls == ttft_samples` and both limits hold, and print `ok=` and that count. Do not use `sentence_samples` here.
2. First-sentence and full-answer rows: keep `ok == calls`, and ask for a floor of sentence samples, not every call. Proposed floor: 80% of the calls (16 of 20), marked ASSUMPTION. That allows one of the 6 questions to be judged insufficient. Keep printing `sentences=k/n`.
3. Output-rate row: use the same floor on `speed_samples`, so all rows follow one rule.
4. Tests (`backend/tests/spikes/test_s_l1_script.py:384-399`): 1 of 20 insufficient is PASS on all three latency rows; 16 of 20 samples PASS and 15 of 20 FAIL on first sentence and full answer; 19 of 20 insufficient still FAILs those two and PASSes first delta. For the rate row, 19 of 20 speed samples now PASS and 15 of 20 FAIL.
5. The stub notes do not change, unless the floor is written into a threshold or note text. If it is, render them again with a stub run.

## The 8 findings of the first review

| # | state | evidence the reviewers produced |
|---|---|---|
| 1 port 8100 | fixed | Own listener on 127.0.0.1:8100: `up.sh stub` exits 1, never says ready, leaves no container or network, the listener gets no request. Port free: exit 0, then 8 more starts over its own stack, all exit 0. |
| 2 `apikey` on embeddings | fixed | Dummy `apikey` posted to all four routes: 200 each; the stub recorded `apikey=None` and `Bearer demo-stub` for every call. |
| 3 proxy | fixed | Local listener set as HTTP, HTTPS and ALL proxy: 0 connections from both scripts. Control: each script at a487aa9 connected to it once. |
| 4 no stub check | fixed | See "Paid calls without --live". |
| 5 PASS on few samples | fixed, with the new defect above | 19 of 20 insufficient no longer passes first sentence or full answer; a missing `completion_tokens` no longer passes the rate row. |
| 6 `--out` folder | fixed | Missing folder, a folder, an empty value, a file as parent: exit 2 with 0 requests, both scripts. Bare and relative paths work. |
| 7 row verdicts untested | fixed | All 6 S-L1 rows forced to True and to False: 12 of 12 mutants caught. S-E1 embedding and latency: 4 of 4. Every limit moved by one step: caught. One survivor, see Notes. |
| 8 `up.sh down` | fixed | Last live step in both docstrings, the render code and both notes; the path is right from `backend/`. |

## Paid calls without --live
At most one per script. Each of these sends exactly 1 request, writes no note and exits non-zero in both scripts: id `chatcmpl-abc`, no id, cut stream, not JSON, 429, 500, timeout. The budget check comes before and the charge after, on the new exits too. I read both paths myself (S/s_l1.py:432-447, S/s_e1.py:264-280): nothing is sent after a warm-up that is not a stub reply. A real stub run through Kong still completes: exit 0, all UNVERIFIED, no `Verdict: PASS`. `--live` still refuses the stub.

## Other checks
`pytest tests/spikes` 77 passed; ruff check and format clean; gitleaks "no leaks found" (3 commits); shellcheck and `bash -n` clean. Both notes equal a mock-stub render at HEAD. `up.sh live` with no key or a blank key exits 2 with nothing started; `down` leaves nothing. `docker ps -a` is the same before and after; the `rc-e2t2-12153` objects were not touched. Nobody sent `--live` to OpenAI.

## Notes (do not fail)
- S/s_l1.py:386: `--out` checks that the folder exists, not that it can be written. A read-only folder still loses the note after the paid calls. The documented path is writable.
- S/s_e1.py:353: no test asserts a PASS of a rerank failures row through `_rows`. The mutant `passed=False` survives, but it can only err to FAIL. One case with 1,000 calls and 3 failures closes it.
- K1/kong-live.yml:68-71 and K1/up.sh:81-85: no automatic test holds the `apikey` removal or the port check. Proven by hand here.
- The notes of the first review on lines the fixes did not touch still apply: history/attempt-3/review.md.

## Dropped findings
- ai: "one refusal also fails the output-rate row" as its own finding. It is the same rule and is covered by step 3 of the fix; a refusal also fails the strict-schema row, and that is right.
- ai: the floor `> calls / 2`. Not a finding but a proposed value; 11 of 20 samples is thin for a p95, so I propose 80%.

## Not checked
- Anything against OpenAI: reply shapes, latency, how often terra says insufficient, acceptance of the fields. UNVERIFIED until the live run (E9).
- `up.sh live` with a non-blank key, and the "not from the stub" refusal against a Kong in live mode (proven with a mock only).
- The port check on Docker Desktop or Linux: only OrbStack was used.
- mypy and `make test-unit`: not run in this stage. execution.md was not read, by the reviewer rules.

## Follow-ups (real, but outside this ticket)
- E2-T5: every `/llm` route must drop `apikey` before OpenAI, embeddings too, with a check in its Kong tests (arch 08 line 48).
- Left on this machine by the E2-T2 research check: the containers and networks labelled `fa.spike=rc-e2t2-12153`.
