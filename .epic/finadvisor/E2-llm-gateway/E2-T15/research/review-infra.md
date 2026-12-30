verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

No blocker or fix. State: `git rev-parse HEAD` = f6c317df0ac66a408715e28b76e52e28067548d7; `git status --porcelain` = empty (before and after); `git merge-base --is-ancestor origin/master HEAD` = exit 0 after `git fetch` (origin/master f9f5fc3 = merge-base, it has not moved).

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note (new) | tests/kong/check_langfuse_tracer.sh:106 (cleanup removes the containers on exit) | A failed `up --wait` or case leaves no Kong log | A red `kong-plugin` job in CI shows compose or assertion output only; the cause must be reproduced locally. check_kong.sh has the same pattern | Optional: in `cleanup`, print `compose logs kong` when the exit code is not 0 (after the demo-key check) |
| note (new) | docker-compose.yml:151-153 | The `kong` export does not follow `LANGFUSE_ENABLED` | A local `.env` with real keys, an https host and `LANGFUSE_ENABLED=false` still exports generations (metadata, no text). This is what the ticket orders ("Keys or host unset or placeholder: no export") | None for this ticket |
| note (reused, attempt-3 N2) | backend/tests/integration/test_rerank_stub_kong.py:45-55 | E2-T9's "Kong" test uses a fake server | No committed test sends the rerank client through real Kong with the tracer | None for this ticket |
| note (reused) | kong/plugins/langfuse-tracer/handler.lua:188, :51-64, :194 | Full-queue log volume; gzip replies buffered when export is off; Kong stop waits with a hanging Langfuse | As in attempt-2 notes; lines unchanged | E7 stop timeout |

## Checked and fine
Run now:
- `python3 -m unittest discover -s tests/ci -p 'test_*.py'` -> `Ran 72 tests ... OK`
- `python3 -m unittest discover -s tests/kong -p 'test_*.py'` (macOS) -> `Ran 16 tests ... OK`
- Same tests/kong on Linux (pinned python:3.12-slim, `/bin/sh` = dash, awk = mawk, GNU sed, `--network none`) -> `Ran 16 tests ... OK`. So the render and the entrypoint refusals behave the same as on macOS.
- `actionlint` -> rc 0
- `shellcheck kong/entrypoint.sh tests/kong/*.sh tests/compose/check_compose.sh` -> rc 1, one info only: SC2016 at tests/kong/check_kong.sh:109, a line outside this diff (quoting is intended). New script and entrypoint are clean.
- `docker compose --env-file .env.integration config -q` -> rc 0; with the stub and langfuse files -> rc 0

Areas:
- Paths filter: no `paths:` in ci-kong.yml; `.github/scripts/ci_gate.py` `needs_run` skips only `frontend/`, `docs/`, `*.md`, so `.lua`, `.tmpl`, `.sh`, `.py` and compose changes run `kong-plugin`.
- Gate and timeout: `kong-gate` needs `[changes, kong-config, kong-integration, kong-plugin]`; `kong-plugin` has `needs: changes`, `timeout-minutes: 20`. Job waits in the script are bounded (poll 15, hang 30 s); `up --wait` is bounded by the job timeout. Gate name unchanged, so no ruleset change.
- Pins: kong base by digest; stub `python:3.12-slim@sha256:d348349...` (same digest as the other stub and check_kong.sh); `actions/checkout@11bd719...` SHA. The plugin adds no package.
- Clean-up on failure: `trap cleanup EXIT` (check_langfuse_tracer.sh), removes only the three services and a network this run created, and the flat logs; refuses a project that already has containers.
- Ports: default 28110, check_kong.sh 28100, `.env.integration` 18100; no other user in `git grep`. Stub ports 8090/8091/8080 are not published.
- macOS vs ubuntu: the host side of the script uses no `stat`, `sed`, `date` or host networking; `base64` output is 56 characters, below the GNU wrap at 76; `"${MARKERS[@]}"` is non-empty, so bash 3.2 and 5 agree. `sed`, `awk`, `sh` of the entrypoint run in the Linux image, and in the Linux unit run above.
- File modes in an image built now: entrypoint.sh 0755, kong.yml.tmpl 0644, plugin folder and both .lua 0755, all owned by root; the process is uid 1001 `kong`, so it reads them and cannot change them. The image and tag were removed.
- Closed-port poll: still holds. Lines 131-140: stack B points at port 9, `run langfuse_failure closed`, then up to 15 polls for `export failed: no response` (handler.lua `post`); `--force-recreate` and a fresh b.log rule out an old line; failure calls `fail`.
- Cost, destroy, prod guard, IAM, network, drift: no Terraform or AWS resource in the diff; kong still publishes on 127.0.0.1 only. Secrets: Langfuse keys are vault references in the rendered config. Rollback: previous image digest.

Reused from history/attempt-3 at this sha, not repeated:
- check_langfuse_tracer.sh rc 0 (7 `ok:` lines) and its mutation run (rc 1 at the poll)
- check_kong.sh rc 0
- check_compose.sh rc 0

## Not checked
- The `kong-plugin` job on a real GitHub ubuntu (amd64) runner, and its duration there: UNVERIFIED; the PR checks show it (D14).
- Real Langfuse and OpenAI (E9-T3), more than one Kong worker, load and Kong stop (run at b4b1bbc, `kong/` unchanged).

Cleanup: no container, image tag or file of this review is left; worktree unchanged; no AWS call.
