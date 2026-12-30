---
name: ci-fix
description: "How the SDE editor fixes a red FinAdvisor CI check or a merge conflict found by ship.py: read ship.md, reproduce the job locally, fix, commit."
---

# CI fix

`<KEY>/ship.md` holds the failed job and its log tail. More:
`gh run view <run-id> --repo Keshav0375/FinAdvisor --log-failed`. Reproduce locally first, fix,
reproduce green, commit. You never push: ship.py does it on the next ship.

Run each command through `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/worktree.py run <KEY> -- <cmd>`
(`--slot integration` for integration tests, `--slot compose` for compose and Kong checks).
Give every test and ship call `timeout: 600000` on the Bash tool. `worktree.py run` and `ship.py` return
within 9 minutes: exit 3 with `PENDING: run the same command again` means not finished, so call the
same command again, as often as needed. Never end your turn to wait; never run them in the background.

## Checks and how to run them

Check names follow the workflows on master; E2-T3 splits `ci.yml` into `ci-*.yml` with one `*-gate`
job each. A red gate means: read the red job it needs.

| Job | Locally (in the worktree) | Usual cause |
|---|---|---|
| `ticket-title` | title is `[Fin-E2T05] ...` (ship.py writes it) | a reused PR with an old title |
| `backend-static` | `cd backend && poetry check --lock && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/`; `python3 -m unittest discover -s tests/ci`; the CI-only checks below | format, types, stale lock, a pinned CI list |
| `backend-unit` | `make test-unit` | env the laptop has and CI does not |
| `backend-integration` | `make test-integration` (slot) | a skip counts as red; missing env in the job `env:` |
| `backend-coverage` | `cd backend && poetry run pytest --cov=src` with services up | under 80% of lines or 90% of changed lines |
| `compose` | `tests/compose/check_compose.sh` | new required env key, unhealthy service |
| `kong-config`, `kong-integration` | `bash tests/kong/check_kong.sh config` or `http` | render, route or plugin |
| `pip-audit` | export the lock, `pip-audit --strict` (docs/ci.md) | a CVE in a dependency |
| `gitleaks` | `gitleaks git --log-opts=HEAD --config .gitleaks.toml` | a key-shaped test value in any commit |
| `trivy` | `trivy fs ...`, image scan (docs/ci.md) | base image or lock |

CI-only checks of `backend-static`, from the worktree root:

```
sh -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
bash scripts/check_no_litellm.sh
```

## Merge conflict (`conflict`)

`git -C <worktree> fetch origin && git -C <worktree> merge origin/master`. Keep both intentions; read
the other ticket's commit (`git log origin/master -p -- <file>`).

- `poetry.lock`: take master's (`git checkout --theirs backend/poetry.lock`), then `poetry lock`.
- Alembic: two heads: set your new revision's `down_revision` to master's head and rename its number.
- `test_service_gate.py`: add both counts. `.env*`, compose: keep both keys.

Run the full test commands after the merge, then commit the merge.

## Rules

- Never turn a check green by weakening it: no skip, no `continue-on-error`, no lower limit, no
  removed job. A security exception needs "no fix exists", a reason and an expiry date, as
  `docs/ci.md` describes, and a follow-up.
- A secret found by gitleaks in an old commit of the branch: a fake test value gets an exact
  allowlist entry (value and path). ship.py never force-pushes, so do not rewrite history.
- Runner or network flake (image pull, download 5xx): `gh run rerun <run-id> --failed` once, say so
  in execution.md. A second time it is not a flake.
- Red also on master: not yours. Fix only if small; else report `FAIL ci-master-red: <job>`; the
  executor then blocks the ticket (below).
- No checks finished in 90 minutes, or auto-merge never turned on (a repo secret or setting): not a
  code change. Report `FAIL env-ci-<what>: <reason>`. The executor runs
  `python3 -I ${CLAUDE_PLUGIN_ROOT}/scripts/engine.py block E2 <KEY> --reason "<why>"` and writes a follow-up for
  the user.
