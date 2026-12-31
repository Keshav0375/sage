verdict: PASS
sha: ab5322886fa3a802ed4e5e37038774130a53914c

F6 is closed: each half of the level guard (backend/src/llm_gateway/shed.py:75-76) now has a test that goes red when it is removed. Only 47cabb8..HEAD was reviewed.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| (none) | | | | |

## Diff
`git diff --stat 47cabb8..HEAD`:
```
 backend/tests/llm_gateway/test_shed.py | 31 +++++++++++++++++++++++++++++++
 1 file changed, 31 insertions(+)
```
`git diff 47cabb8..HEAD -- backend/src` is empty. No other file changed.

## Checked and fine
Scratch copies made with `git archive HEAD`, one fresh copy each for clean, (a) and (b), under
/private/tmp/claude-501/s/498598513722/scratchpad/rv3.DVYwQH/{clean,a,b}. They ran with the worktree's
.venv python and `PYTHONPATH` set to the copy. In each, `src.llm_gateway.shed.__file__` printed the path
inside that copy (`.../rv3.DVYwQH/<clean|a|b>/backend/src/llm_gateway/shed.py`), not the worktree.

| check | evidence |
|---|---|
| clean | test_shed.py 25 passed; tests/llm_gateway 285 passed |
| lint and types (clean copy) | `ruff check .` passed; `ruff format --check .` 194 files formatted; `mypy src/` (as ci-backend.yml:66 runs it) no issues in 59 files |
| mutant (a): `level.limited and not limited` -> `level.limited` | test_shed.py 1 failed, 24 passed; folder 1 failed, 284 passed. Only `test_newer_429_moves_the_end_later`, test_shed.py:313, `assert shed.allows("answer", "gpt-6.1-terra") is False` (t=63.9), actual `True` |
| mutant (b): `level.until is not None or ` removed | test_shed.py 1 failed, 24 passed; folder 1 failed, 284 passed. Only `test_late_reply_after_10s_keeps_a_429_end_time`, test_shed.py:300, `assert shed.allows("answer", "gpt-6.1-terra") is False` (t=59.9), actual `True` |
| newer 429 moves the end later | test_shed.py:305-315: retry-after 5 at t=0, retry-after 60 at t=4 (level still live); blocked at 63.9, allowed at 64.0, so the end is exactly 64 |
| late 200 does not cut a 60 s level | test_shed.py:291-302: retry-after 60 at t=0, low 200 with reset 120ms at t=30 (past TEST_AFTER_S); blocked at 59.9, allowed at 60.0 |
| nothing removed or weakened | the diff is 31 added lines, 0 deleted; no skip, xfail, noqa or type ignore in them |
| worktree at the very end | `git rev-parse HEAD` ab5322886fa3a802ed4e5e37038774130a53914c; `git status --porcelain` empty |

## Not checked
- The code reviewed at 47cabb8 (out of scope), and the notes already known from attempt 5.
- Integration tests, check_compose.sh, the rest of the unit suite: the diff is two unit tests in one file.
- mypy on the test file is not a repo gate. Run anyway, it reports 3 errors at lines 109, 228 and 341, all on lines this diff did not change.
