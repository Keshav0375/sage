verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

Paths: `S/` = `backend/scripts/spikes/` in the worktree.
The one standing finding of b9d8964 (`good-run-reads-fail`) is fixed. No blocker or fix stands.

## Result per skill

| skill | reviewer verdict | report |
|---|---|---|
| sde:review-code | PASS (1 note) | research/review-code.md |
| sde:review-security | PASS (0 findings) | research/review-security.md |
| sde:review-ai | PASS (3 notes) | research/review-ai.md |
| sde:review-infra | PASS (0 findings) | research/review-infra.md |

`sde:handoff` is on the skills line too; it is about writing briefs and has no review of its own.
The reviewer has no shell: the review parts ran every command below. The reviewer read S/s_l1.py:225-676, the S-L1 row tests and docs/spikes/S-L1.md itself, and the results fit that code.

## Standing findings

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| none | | | | |

## The old finding
S/s_l1.py:474-477 now gates first content delta on its own samples (all calls), and first sentence, full answer and output rate on 80% of the calls. Every row still needs `ok == calls`. This is the decision line "E2-T2 review" in decision.md.

Own runs of the ai part: `main(["--live","--n","20",...])` on an httpx.MockTransport, no network, replies inside every limit. Rows: D first content delta, S first sentence, R output rate, A full answer, T rate tier, V strict schema.

| terra replies with a sentence | D | S | R | A | T | V |
|---|---|---|---|---|---|---|
| 20, 19 or 16 of 20 | PASS | PASS | PASS | PASS | PASS | PASS |
| 15 or 1 of 20 | PASS | FAIL | PASS | FAIL | PASS | PASS |

| replies with `completion_tokens` | D | S | R | A | T | V |
|---|---|---|---|---|---|---|
| 20 or 16 of 20 | PASS | PASS | PASS | PASS | PASS | PASS |
| 15 of 20 | PASS | PASS | FAIL | PASS | PASS | PASS |

One status 500 among the 20 fails D, S, R, A and V. One 200 reply with no content fails D and V.

## Other checks
- `pytest tests/spikes` exit 0, 85 passed; `ruff check .` and `ruff format --check .` exit 0.
- docs/spikes/S-L1.md equals a mock-stub render at HEAD; only the `--out` path in the command line differs. S-E1.md needs no new render (neither s_e1.py nor the shared `render_note` changed); it was not rendered.
- Mutants: floor 0.75 and 0.85, `>=` to `>`, `all_ok` dropped, first delta back on sentence samples: all caught, except one that changes nothing (first note). No float error at the 80% border for n = 1 to 1000.
- The diff touches no request, budget, stub-check, Kong, up.sh, compose or workflow line. gitleaks: "no leaks found" (4 commits).
- Nobody sent `--live` to OpenAI. The 8 containers and 3 networks labelled `fa.spike=rc-e2t2-12153` are still there. The worktree is clean.

## Notes (do not fail)
- S/s_l1.py:475: `all_ok and` is redundant for first delta, because `ttft_samples` counts only status-200 calls. Harmless.
- S/s_l1.py:495-496: a row that fails only for too few samples still names a latency fallback such as "shorter quotes". The `sentences=15/20` in the Result shows the real cause; whoever reads the live run (E9) must look there first.
- S/s_l1.py:625-628: the note gives the `sufficient=false` reason for the output rate row too, but such a reply has `completion_tokens` and does count as a speed sample. Very short replies can thus enter the output rate. Older than this diff.
- S/s_l1.py:397: the floor is a share of `--n` with no minimum, so `--n 1` can read PASS. The documented command uses the default 20, and the note prints the counts. Older than this diff.
- Notes of the last review on lines this diff did not touch still apply (history/attempt-5/review.md), except the S-E1 rerank failures row, which now has its test.

## Dropped findings
None. The parts reported notes only, and all four are kept above as notes.

## Not checked
- Anything against OpenAI: latency, reply shapes, how often terra says insufficient. UNVERIFIED until the live run (E9).
- Docker, up.sh and Kong were not run again: their files did not change since b9d8964, where they were proven.
- mypy and `make test-unit`: not run in this stage. execution.md was not read, by the reviewer rules.

## Follow-ups (real, but outside this ticket)
- E2-T5: every `/llm` route must drop `apikey` before OpenAI, embeddings too, with a check in its Kong tests (arch 08 line 48).
- E9: read the sample counts before the fallback of a failed S-L1 row, and keep `--n` at 20 or more.
- Left on this machine by the E2-T2 research check: the containers and networks labelled `fa.spike=rc-e2t2-12153`.
