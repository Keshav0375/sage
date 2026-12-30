verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

The old finding (good-run-reads-fail) is closed. The new diff brought in no blocker and no fix in the code lens.

Worktree: clean (`git status --porcelain` empty before and after). New diff `b9d8964..dff2f5f`, 4 files (+65/-22): `backend/scripts/spikes/s_l1.py`, `backend/tests/spikes/test_s_e1_script.py`, `backend/tests/spikes/test_s_l1_script.py`, `docs/spikes/S-L1.md`.

`W` = /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T2. `S` = /private/tmp/claude-501/s/498598513722/scratchpad/a3.KjOUrQ (copy of HEAD by `git archive`, scripts in `S/scripts`).

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/scripts/spikes/s_l1.py:475 | `all_ok and` in `all_deltas` is redundant. | No wrong verdict: `ttft_samples` counts only status-200 results (s_l1.py:273), so `ttft_samples == calls` already implies `ok == calls`. The mutant that drops it survives (85 passed) and is equivalent. | none needed |

## Old finding, "Smallest fix" steps 1 to 5
| step | state | evidence |
|---|---|---|
| 1 first delta on its own samples | done | s_l1.py:305, :475, :501-502; `test_sentence_floor[1,4,5,19]` passes first delta with `first delta samples=20/20` |
| 2 sentence and full answer at 80%, ASSUMPTION | done | s_l1.py:37-38, :476, :509, :523; 16/20 PASS, 15/20 and 1/20 FAIL |
| 3 output rate on the same floor | done | s_l1.py:477, :516; `test_speed_sample_floor`: 19/20 and 16/20 PASS, 15/20 FAIL |
| 4 tests | done | test_s_l1_script.py:384-423 |
| 5 note text and new stub render | done | s_l1.py:625-628; docs/spikes/S-L1.md:170; render below |

The survivor of the first review's notes (S-E1 failures `passed=False`) is now caught by `test_s_e1_script.py::test_rerank_failures_row_passes_at_the_limit` (mutant run: 1 failed, 84 passed).

## Stub render of S-L1 at HEAD
`s_l1.main(["--out", "../docs/render-S-L1.md"], httpx.MockTransport(...))`, valid `cited_answer`, id `chatcmpl-stub`, no `--live`, KONG env unset, run in the temp copy. Exit 0. `diff docs/spikes/S-L1.md render-S-L1.md`:
```
162c162
< `poetry run python scripts/spikes/s_l1.py --out ../docs/spikes/S-L1.md`
---
> `poetry run python scripts/spikes/s_l1.py --out ../docs/render-S-L1.md`
```
The date is the same (2026-12-30). docs/spikes/S-E1.md needs no new render: s_e1.py and S-E1.md are not in the new diff, and the s_l1.py hunks touch only the floor, `summarize`, S-L1 `_rows` and S-L1 `_note`, none of which s_e1 imports. Not rendered.

## Mutants (temp copy, `pytest tests/spikes`, baseline 85 passed)
| mutant | result | tests (test_s_l1_script.py) |
|---|---|---|
| floor 0.75 | caught | `test_sentence_floor[5-False]`, `test_speed_sample_floor[5-False]` |
| floor 0.85 | caught | `test_sentence_floor[4-True]`, `test_speed_sample_floor[4-True]` |
| sentences `>=` to `>` | caught | `test_sentence_floor[4-True]` |
| speeds `>=` to `>` | caught | `test_speed_sample_floor[4-True]` |
| `all_ok` dropped from deltas | survives, equivalent | see the table above |
| `all_ok` dropped from sentences | caught | `test_first_delta_needs_every_sample_and_no_row_allows_a_failed_call` |
| `all_ok` dropped from speeds | caught | same |
| first delta gated on the sentence floor again | caught | `test_sentence_floor[5-False]`, `[19-False]`, `test_first_delta_needs_...` |
| first delta needs `sentence_samples == calls` | caught | `test_sentence_floor[1,4,5,19]`, `test_first_delta_needs_...` |

## Checked and fine
- `cd backend && poetry run pytest tests/spikes` (worktree.py run, `-q -p no:cacheprovider`) -> exit 0, 85 passed
- `poetry run ruff check .` (`--no-cache`) -> exit 0, "All checks passed!"
- `poetry run ruff format --check .` (`--no-cache`) -> exit 0, "114 files already formatted"
- float error at the border: `k >= 0.8 * n` against `k >= Fraction(4, 5) * n` for n = 1..1000 and every k in 0..n -> 0 mismatches
- failed run: one status 500 in 20 fails all four terra latency and rate rows (test_s_l1_script.py:416-423)
- thin run: `--n 0` cannot pass these rows, because every value is None (by reading, s_l1.py:503-524); small n rounds the floor up (n=4 needs 4)
- one question judged insufficient at n=20: 6 answerable questions, so 3 or 4 misses, within the floor of 4
- replies without a sample for other reasons (refusal, no usage) are tolerated up to 20% on the sentence, full answer and rate rows, as the decision line sets; a refusal still fails first delta and strict-schema
- the floor and the new row text match the decision line "E2-T2 review" (decision.md:50)
- callers of `summarize` and the new `ttft_samples` key (grep): only s_l1.py and its tests

## Not checked
- anything against OpenAI: forbidden, UNVERIFIED until the live run
- docker, up.sh, Kong: excluded by the brief, not touched by the new diff
- mypy, make test-unit: not in the brief, not run

Count: 0 blocker, 0 fix, 1 note.
