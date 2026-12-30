# E2-T6 execution

## Attempt 1

sha: 22ef7edae6b25eacda476b88410e7bdd590b06e7 (merge commit; parents 621d918 and origin/master 105f27f; worktree clean; not pushed). Fixes the ship `conflict`.

### Edits
- `git merge origin/master` (PR 540): one conflict, `README.md`, technology table. No rebase, no force.
- `README.md`: master's text, except the bullet in "What runs today": the gateway code is in `backend/src/llm_gateway/`, no api route calls it yet, E2-T11 builds it at runtime.
- `docs/architecture.svg`: master's file, unchanged.

No code or test change.

### Commands

| What | Exit | Summary line |
|---|---|---|
| `git merge-base --is-ancestor origin/master HEAD` | 0 | (ancestor) |
| `git diff 621d918 HEAD --stat` | 0 | `README.md`, `docs/architecture.svg`; `2 files changed, 349 insertions(+), 25 deletions(-)` |
| `make test-unit` (worktree.py run) | 0 | `815 passed, 127 deselected, 4 warnings in 24.54s` |
| `python3 -m unittest discover -s tests/ci` | 0 | `Ran 71 tests`, `OK` |
| `ruff check`, `ruff format --check`, `mypy src/` | 0 | `All checks passed!`, `132 files already formatted`, `Success: no issues found in 39 source files` |
| ticket's `git grep -niE` for the removed vendor | 1 (no match) | (prints nothing) |
| `grep -niE 'anthropic\|claude' README.md docs/architecture.svg` | 1 (no match) | (prints nothing) |

### Findings fixed
- ship `conflict`: README.md resolved.

### Decisions
- "Model egress" row left as master has it: the bullet already names the api side.
- The "Voyage" bullet and the "Kafka" lines stay: still true until E2-T8/E2-T9.

### Not run
- Integration tests and `check_compose.sh`: the merge changes no file they read.
