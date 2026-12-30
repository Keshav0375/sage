# E2-T2 execution

## Attempt 1 (fix loop: review `good-run-reads-fail` at b9d8964)

sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750 (tree clean)

### Edits
- `s_l1.py`: `SAMPLE_FLOOR = 0.8` (ASSUMPTION); `summarize` adds `ttft_samples`. First content delta gates on its own samples (one per call); first sentence, full answer and output rate need at least 80% samples; every row still needs HTTP 200 on every call. The first-delta result prints `first delta samples=k/n`; a new note line states the floor.
- `docs/spikes/S-L1.md`: rendered by a default-size stub run (one added note line; all UNVERIFIED, no `Verdict: PASS`, rate limit TBD). No hand edit.
- `test_s_l1_script.py`: `test_terra_rows_need_a_sample_from_every_call` is replaced by the step 4 cases, because the review changes the rule it pinned (19 insufficient now passes first delta; 19/20 speed samples now pass). Added: a missing first-delta sample fails that row; a failed call fails all four.
- `test_s_e1_script.py`: 3 failures in 1,000 gives PASS on both rerank failures rows through `_rows`.

### Commands (through `worktree.py run E2-T2`)
| command | summary |
|---|---|
| `pytest` on the two script tests, new tests on b9d8964 code | `7 failed, 60 passed` |
| `pytest tests/spikes` | `85 passed` |
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `114 files already formatted` |
| `mypy src/` | `Success: no issues found in 32 source files` |
| `make test-unit` | `660 passed, 127 deselected` |
| `up.sh stub`, `s_l1.py --out ../docs/spikes/S-L1.md`, `up.sh down` (`--slot compose`) | `spend (estimate): $0.5116 of $1.00`; no `s-k1-live` container or network left |

### Decisions and limits
- The 80% floor is the one in decision.md. Nothing was sent with `--live`; the live behaviour stays UNVERIFIED.
- S-E1 note not rendered again: `s_e1.py` is unchanged. The `rc-e2t2-12153` objects were not touched.
