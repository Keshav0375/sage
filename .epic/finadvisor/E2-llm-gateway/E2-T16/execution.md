# E2-T16 execution

## Attempt 1

sha: `a18dc194074ee58fa1ec8621b236003e5fd01fe9` (on `1e6ce2c`; the attempt before this one is in `history/attempt-2/execution.md`)

Fix for review `body-read-bound-untested`. Only `backend/tests/unit/test_edge.py` changed (+30 lines); nothing in `backend/src`.

### Edits
- New `test_endless_body` (bare `EdgeMiddleware`): `receive` always gives 4,096 bytes with `more_body=True` and raises from the 9th call, so a broken stop fails and does not hang. No headers: 5 reads, 413. `content-length: 16385`: 0 reads, 413. The inner app is not called.
- `test_fuse`: two asserts added at the end, the existing ones unchanged. `GET /v1/chat` is not 429, then `POST` on the events path is 429 (both count as "other", share 1).

### Commands (each through `worktree.py run E2-T16 --`)
| Command | Result |
|---|---|
| `sh -c 'cd backend && poetry run pytest tests/unit/test_edge.py -q'` | 10 passed |
| plan 3: `make test-unit` | exit 0: 991 passed, 155 deselected, 5 warnings |
| plan 4: `ruff check`, `ruff format --check`, `mypy src/` | exit 0: All checks passed; 176 files already formatted; no issues in 53 source files |
| `git status --short` after the commit | empty |
| `git diff --stat 1e6ce2c` | `backend/tests/unit/test_edge.py`, 30 insertions |

### Red results (scratch copy, not the worktree; `src` import checked to come from the copy)
Run: `python -m pytest tests/unit/test_edge.py -q` in the copy. Unmutated: 10 passed. One mutation of `src/api/edge.py` per run, restored after it.

| Mutation | Result |
|---|---|
| `and len(body) <= limit` removed | 1 failed, 9 passed: `test_endless_body[headers0-5]`, got 9 reads and 500 |
| `more = declared <= limit` -> `more = True` | 1 failed, 9 passed: `test_endless_body[headers1-0]`, got 5 reads |
| `method == "POST" and` removed | 1 failed, 9 passed: `test_fuse`, `405 == 429` |
| `method == "GET" and` removed | 1 failed, 9 passed: `test_fuse`, `405 == 429` |

### Not run
Integration, compose and the diff-cover gate (no source line changed). The other review notes are not findings to fix.
