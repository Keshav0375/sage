verdict: PASS
sha: 037c40356f6295c173d5a9f2dd13f0cc8d119d22

No blocker and no fix-level defect. All rows below are notes. `tests/kong/check_kong.sh` could not be made to pass without testing on the script as committed; the one path that can (row 1) needs a future script bug and macOS bash 3.2.

| severity | file:line | defect | how it fails | fix (source rule) |
|---|---|---|---|---|
| note | tests/kong/check_kong.sh:8,57 (same shape tests/compose/check_compose.sh:11,34) | With `set -u` and an EXIT trap, macOS `/bin/bash` 3.2 exits 0 on an unbound variable | Run: a copy with `echo "$TYPO_VAR"` in `check_config` printed `unbound variable`, ran no docker test and gave `rc=0`. `trap 'exit $?'` does not help ($? is 0 there). CI (bash 5) is not affected by this (not run on bash 5) | Set `DONE=1` before the last `echo`; in cleanup `[ "$DONE" = 1 ] \|\| exit 1`, keeping the exit 0 and 2 paths correct (gate must not pass red) |
| note | tests/ci/test_ci_workflow.py:228-229 | The job-command asserts are substring matches | Run on a copy: `check_kong.sh http \|\| true`, and `run: echo skipped # bash tests/kong/check_kong.sh http`, both give `Ran 71 tests ... OK`. The workflow today has neither | Anchor: `(?m)^      - run: bash tests/kong/check_kong\.sh http$`, same for `config` and the unittest line (review-infra "Gate jobs") |
| note | tests/kong/check_kong.sh:50 | Cleanup removes `$TLS-kong` and `$TLS-stub` even when this run created neither | Shim run: `docker rm -f -v fa-kong-tls-<pid>-kong fa-kong-tls-<pid>-stub` is issued after a failed build and after the "already has containers" refusal. Harm needs a same-PID leftover. Likewise `docker volume create` at :153 succeeds on an existing `$TLS-vol`, which :52 then removes | Guard with a flag as for network and volume, or add `-$RANDOM` to `TLS` |
| note | tests/kong/check_kong.sh:28 | The image tag `fa-kong-check:local` is fixed, not per project | Two worktrees running at once outside the compose slot: run B retags between run A's build and its parse or TLS cases, so A tests B's image | `IMAGE="${PROJECT}-check:local"` |
| note | tests/kong/check_kong.sh:44-56 | No image is removed | `fa-kong-check:local` and `<project>-kong` (about 550 MB each) stay after the run; `up --build` in a caller's project also retags that project's kong image | Accept and state it in the header, or `compose rm` plus an image removal of the tags this run made |
| note | tests/compose/check_compose.sh:30-31 (line not changed by this diff) | `down -v` on `$COMPOSE_PROJECT_NAME` with no "already exists" check | A caller whose variable names their dev project loses that project's volumes. check_kong.sh:95-96 has the guard | Copy the guard; a follow-up, not this ticket |
| note | tests/compose/check_compose.sh:84 | The key check looks at environment variable names only | `X: ${OPENAI_API_KEY}` in the api service passes (read from the code, not run) | Also compare values after setting a unique dummy OpenAI value in the check env. The ticket asks only for the name |
| note | kong/Dockerfile:11-23 | No `KONG_PREFIX` on a writable path, so the image does not start with a read-only root (arch 15.1: writable `/tmp` and `/var/run/kong` volumes) | Run: `--read-only --tmpfs /tmp --tmpfs /var/run/kong` gives `mkdir failed for '/usr/local/kong/sockets': Read-only file system`. With `-e KONG_PREFIX=/var/run/kong/p` it starts and `kong health -p ...` is healthy | Set the prefix in the image or in E7-T8 (Kong on AWS, out of scope here) |
| note | kong/Dockerfile:5-6 | `apt-get --only-upgrade login passwd` is unpinned | The image is not reproducible from the pinned base; a repo outage fails the build; a no-op upgrade passes the build and only trivy catches it | Decided in decision.md "E2-T5 plan"; drop when a fixed base exists |
| note | .github/workflows/ci-security.yml:110-113 | Trivy builds and scans the amd64 `kong/` image; deploy is arm64 | A finding only in the arm64 packages is not seen | E7/E8: scan the image that is deployed (arch 15.2 "Build once") |
| note | .github/workflows/ci-kong.yml:37 and tests/kong/test_render.py:163 | `test_rate_limit` reads `docs/spikes/S-L1.md`, but a docs-only PR skips both kong jobs | A PR that changes the S-L1 value merges green; the next non-docs PR goes red. Arch 14.3.1 rule 2 names `kong/` only; the wider rule used here is the ticket's ASSUMPTION | Read the value from a non-docs file, or accept |

## False-pass paths
| path | answer | evidence |
|---|---|---|
| Stub missing or dead | cannot pass | :84 `cases` runs `compose exec` under `set -e` (shim `stub-dead` rc=1); TLS :141-144 `\|\| fail` |
| Stub records empty | cannot pass | http_cases.py:91-96 needs exactly 1 record; the 0-record checks have a positive control on the same stub (:110-113, :194; TLS `200 5` at check_kong.sh:173) |
| Empty or uncaptured kong log | cannot pass | :89 needs `[notice]` (shim `logs-empty` rc=1); untrusted and wrong-name need their error lines (:171, :176). The trusted case's negative grep :174 relies on those two |
| Log command or grep errors | cannot pass | :88 (shim `logs-error` rc=1), :145 under `set -e` (`tls-logs-fail` rc=1). `if grep` at :61/:112 reads a file written just before |
| Demo key or query string in log | cannot pass | shim `logs-key` and `logs-query` rc=1; real mutant with access log on: `FAIL: a query string is in the kong log` |
| Admin port open | cannot pass (ports 8001, 8444, 8002, 8445 on loopback) | real mutant `KONG_ADMIN_LISTEN=127.0.0.1:8001`: `FAIL: admin port check` |
| Wrong or stale container at alias `kong` | cannot pass | :95-96 refuses a project with containers (shim `existing` rc=1); TLS names are per PID and each Kong is removed at :146 before the next |
| Stale image from an earlier build | cannot pass when serial; row 4 when parallel | :67 and :183 build in every mode, :102 `up --build`; shim `build-fail` rc=1 |
| Case name typo | cannot pass | `http_cases.py case_typo` gives usage and rc=1; all 14 `case_*` functions are called by the script |
| Failure in a pipe, `if` or function with `set -e` off | cannot pass | `pipefail` at :8; no function is called in an `if` or `\|\|` context; shim `up-fail`, `parse-empty` rc=1. Unbound variable is row 1 |

The shim is a fake `docker` on PATH; it proves the script's control flow only.

## Cleanup, line by line
| line | removes | judgement |
|---|---|---|
| :46-47 | containers of services `kong`, `openai-stub` in `$PROJECT`, with anonymous volumes | only after the empty-project check :95-96; a caller's `COMPOSE_PROJECT_NAME` with any container, stopped too, is refused. No `down -v`, no named volume |
| :48 | `${PROJECT}_default` | only if absent before (:97); shim `up-fail-net-exists` issues no `network rm` |
| :50 | `$TLS-kong`, `$TLS-stub` | row 3 |
| :51-52 | `$TLS-net`, `$TLS-vol` | flag set after a successful create; volume caveat in row 3 |
| :54-55 | `*.log` in its own `mktemp -d`, then `rmdir` | only its own files |
| death before setup | STACK=0: only :50 and the temp folder | shim `build-fail` |

Errors in cleanup are swallowed (`\|\| true`), so a failed removal stays silent; the next run then refuses with a message.

## Checked and fine
- `python3 -I factory/sde/scripts/worktree.py run E2-T5 --slot compose -- bash tests/kong/check_kong.sh`: rc=0. Lines: `ok: kong config parse, offline=false`, `ok: kong config parse, offline=true`, `ok: case_ready`, `ok: case_auth`, `ok: case_next_key`, `ok: case_retries`, `ok: case_headers`, `ok: case_sse`, `ok: case_size_cap`, `ok: case_batch`, `ok: case_gzip`, `ok: case_probe`, `ok: kong log has no query string and no key`, `ok: case_offline_off`, `ok: case_no_next_key`, `ok: case_rate_limit`, `ok: case_tls 502 0`, `ok: case_tls 200 5`, `ok: case_tls 502 0`, `ok: the upstream certificate is verified on all routes`, `ok: check_kong.sh all`.
- `... run E2-T5 --slot compose -- tests/compose/check_compose.sh`: rc=0. `ok: missing DB_PASSWORD fails with a message`, `ok: images pinned, no redis/langfuse/litellm`, `ok: host ports bound to 127.0.0.1`, `ok: OpenAI key only in kong`, `ok: stray listeners on 5432, 6379, 8000, 9092`, `ok: postgres, kafka, valkey, kong, api healthy; migrate exited 0 (stack up beside stray listeners)`, `ok: stray listeners untouched`, `ok: alembic 0006, /healthz and /readyz 200`, `ok: second project ran side by side`, `ok: down -v left no containers or volumes`.
- `tests/ci` unittest: `Ran 71 tests ... OK`. `tests/kong` unittest: `Ran 9 tests ... OK`. `actionlint`: rc=0.
- Docker before and after the two checks: `ps -a`, `volume ls` and `network ls` names identical, nothing left over or missing. Images: `fa-kong-check:local` and `sde-e2-t5-kong:latest` have new ids; `fa-e2t5-sec-kong:local` appeared, a tag neither check script names (likely another agent running then; not verified).
- ci-kong.yml: `kong-gate` needs all three jobs with `if: always()`; no `paths` filter; no `|| true` or `continue-on-error`; actions pinned by SHA; `contents: read`; concurrency; timeout on every job; `kong-config` on `ubuntu-24.04-arm` (arm64 build), `kong-integration` on amd64.
- Trivy step scans the tag it builds (`finadvisor-kong:scan`) with the api image's flags; adding `|| true` there turns `test_trivy_scans_kong_image` red.
- Pins: `kong:3.9.5` and `python:3.12-slim` by digest. `USER kong` restored after the `RUN`. The base image does carry `HEALTHCHECK kong health` and `SIGQUIT`.
- Compose: port on 127.0.0.1, both keys `:?` required, not in `x-backend-env`, no admin or `KONG_NGINX_*` override.
- `ci-compose.yml` teardown env has both new required keys; `kong-gate` is in `branch_rules.py`.
- Reviewer's own objects: `--rm` containers, shim runs, and two mutant compose projects (`rev-infra-admin`, `rev-infra-access`) cleaned by the script; their three image tags removed. No prune, no other object removed, worktree clean.

## Not checked
- trivy: not run: trivy (not installed).
- The workflows on GitHub runners (arm64 label, bash 5, timeouts): no PR run from here. After merge.
- `kong-gate` as a required check: owner step after merge (arch 16.4 step 15, D3).
- Real OpenAI, Fargate, ECR: UNVERIFIED (E9).
