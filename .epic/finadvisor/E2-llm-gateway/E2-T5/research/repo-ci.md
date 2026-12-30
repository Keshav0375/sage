# E2-T5 What must E2-T5 add or change in CI?

Paths are relative to the worktree `context/.runtime/sde/worktrees/E2-T5` (HEAD b906a23, clean).

## Answer
- New `ci-kong.yml` with `changes` (shown name `kong-changes`), `kong-config`, `kong-integration`, `kong-gate`.
  Path skip through `changes` is allowed. No workflow uses `ci_gate.py changed` today; this is the first.
  `ci_gate.py` needs no change.
- `ci-backend.yml` has no `changes` job (E2-T3 shipped PR 1 only). The ticket's "same rule as
  ci-backend.yml" means the `BACKEND` rule inside `ci_gate.py`.
- `trivy` gets a kong build and image scan. **It will be red as written**: the pinned `kong:3.9.5` has
  HIGH CVE-2026-150246 (login, passwd) with a fix available. `trivy` is in today's required checks, so
  this blocks the merge. Add a `.trivyignore` entry (Decision 2).
- Also: compose teardown env, `branch_rules.py` list, 3 `tests/ci` files, `docs/ci.md`, `docs/repo-layout.md`.
- No `.github/dependabot.yml`.

## Evidence

### ci_gate.py (read in full)
- `changed(env)` (`.github/scripts/ci_gate.py:26-45`): inputs `GITHUB_EVENT_NAME`, `GITHUB_BASE_REF`,
  `GITHUB_OUTPUT`; appends `run=true|false`. Only a `pull_request` can give false; push is always true.
  On PR it runs `git diff --name-only --no-renames -z origin/<base>...HEAD`, so checkout needs `fetch-depth: 0`.
- Path lists are a hard-coded constant, no argument or env: `:15`
  `BACKEND = ("backend/", "docs/contracts/", "prompts/", "eval/", "warehouse/")`. `needs_run` (`:18-23`) is
  true if the list is empty, or any path is under BACKEND, or is not under `frontend/`, `docs/` and not `*.md`.
  So `kong/kong.yml.tmpl`, `tests/kong/*`, `docker-compose.yml`, `.env.example`, `.github/*` run; `kong/README.md` skips.
- `results(env)` (`:48-63`): input `NEEDS` (`toJSON(needs)`), exit 0/1. A `changes` job not `success` fails.
  `may_skip` = `changes` exists and `outputs.run == "false"`. `skipped` passes only then; otherwise it is
  an unexpected skip and fails. No jobs, `failure`, `cancelled` fail. So `changes` must declare `outputs.run`.
- `docs/ci.md:91-92`: "`changed` ... is not used by any workflow until the path skip lands."

### Path skip and test_move_has_no_path_skip
`tests/ci/test_ci_workflow.py:204-209`:
```
    def test_move_has_no_path_skip(self) -> None:
        """PR 1 of the split (E2-T3): every moved job always runs."""
        for name in MOVED_JOBS:
            self.assertNotRegex(job_block(name), r"(?m)^    (needs|if):", name)
        self.assertNotRegex(ALL, r"(?m)^  changes:")
        self.assertNotIn("needs.changes", ALL)
```
It covers the seven moved jobs and `ALL` = the text of ci-backend, ci-security, ci-compose (`:28-29`).
D1 is about T3's PR 1; D2 is about `backend-coverage` in ci-backend. The deferral reason is
"The path skip is safe only when the gates, not the old job names, are required"
(follow-up E2-T3-path-skip-pr2). No kong job is in the live required list, so skipping one blocks nothing.
Arch 14-delivery-workflows.md:53 requires the `changes` job in the other files ("kong = `kong/`"); the
ticket widens it to the `ci_gate.py` rule (ASSUMPTION).

### tests/ci, test by test
`tests/ci/test_workflow_rules.py` picks up `ci-kong.yml` by itself (`gated()` `:159-166`, every `ci-*.yml`).

| test (line) | ci-kong.yml passes if |
|---|---|
| `test_gate_needs_all_jobs` (168; rules 75-97) | exactly one `*-gate` job; `needs: [...]` on one line listing all other jobs incl. `changes`; `    if: always()`; no other `if:` or `\|\|` in the gate block; no `continue-on-error` anywhere; `NEEDS: ${{ toJSON(needs) }}`; `ci_gate.py results` |
| `test_no_workflow_path_filter` (192; 100-104) | no indented `paths:`/`paths-ignore:` under `on:` |
| `test_gate_results` (211) | tests the script only; unchanged, already covers both skip cases (218-231) |
| `test_workflow_basics` (331; 109-129) | top-level `permissions` with no `write`; `concurrency:` then `  group:`; `timeout-minutes` on every job; each `uses:` = `owner/repo@<40 hex> # vX.Y[.Z]` |
| `test_changes_job_name` (371; 144-150) | `changes` has `name: kong-changes` (the ticket does not say this) |
| `test_job_names_unique` (384) | no shown name repeats across files |
| `test_changed_paths` (242) | script only; unchanged |
| `test_deploy_files_call_no_ingest_or_eval` (350) | not affected |

`NEW_FILES` (`:21`) is a minimum set; add `"ci-kong.yml"` so a deleted file fails.

`tests/ci/test_ci_workflow.py`:
- `:25-29` add `KONG = _read("ci-kong.yml")` to `FILES`/`ALL`, so `job_block` and the policy tests see it
  (triggers 55-60, permissions 62-67, concurrency 69-74 needs `cancel-in-progress: ...pull_request` on the
  line after `group:`, pins 88-92, secrets 168-170, postgres 146-152 unchanged).
- `:204-209` then fails on `^  changes:` and `needs.changes` in `ALL`. Change its last two asserts to
  `"\n".join((BACKEND, SECURITY, COMPOSE))`.
- `:40-41` `GATES` add `"kong-gate"`; `JOBS` add `"kong-config"`, `"kong-integration"`. Do NOT add them to
  `MOVED_JOBS` (`:31-39`). Update the message at `:51` and the docstring at `:1`.
- `:184` `count("--severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed"), 2` -> `3`.
- New `test_trivy_scans_kong_image` (name fixed by the criterion): assert the kong `docker build` line and
  the `image ... finadvisor-kong:scan` line in `job_block("trivy")`.
- New asserts for the commands: `python -m unittest discover -s tests/kong -p "test_*.py"` and
  `bash tests/kong/check_kong.sh config` in `kong-config`; `bash tests/kong/check_kong.sh http` in `kong-integration`.
- `:200-202` teardown count of `docker compose -f docker-compose.yml` == 2: unchanged.
- `:191-198` `.trivyignore` format: comment as first line of the block, then `^[A-Z][A-Za-z0-9-]+ exp:20YY-MM-DD$`.
- `:46` `job_block` does not stop at a job key with a trailing comment: put no comment on job key lines.

`tests/ci/test_branch_rules.py`:
- `:24` `GATES` add `"kong-gate"` (else `test_payload_master` `:113` and `test_payload_main_has_no_ticket_title` `:131` fail).
- `test_required_checks_are_job_ids` (`:150-168`): passes once a job key `kong-gate` exists with no `name:`.

`test_check_no_skips.py`, `test_check_pg_major.py`, `test_epic_flow.py`: not affected (names only, not opened).

### trivy job today (`.github/workflows/ci-security.yml:101-108`)
```
          "${RUNNER_TEMP}/trivy" fs --scanners vuln,misconfig --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed .
...
          docker build --target runtime -t finadvisor-api:scan backend
          "${RUNNER_TEMP}/trivy" image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-api:scan
```
Trivy 0.77.0 (`:30-31`), job timeout 20 min. Add after `:108`:
```
      - name: Build and scan the Kong image
        run: |
          docker build -t finadvisor-kong:scan kong
          "${RUNNER_TEMP}/trivy" image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed finadvisor-kong:scan
```
- `.trivyignore` has only 3 comment lines, no entry. `--ignore-unfixed` is on all scans.
- Local scan (reader, `ci-facts.md`, aquasec/trivy:0.77.0 on the pinned base `kong@sha256:f39e2df1...4683`):
  `Total: 2 (HIGH: 2, CRITICAL: 0)`, CVE-2026-150246, login/passwd, installed `...ubuntu3.2`, fixed `...ubuntu3.4`.
- No newer image: Docker Hub tag 3.9.5 still has that digest, last_updated 2026-12-16T07:51Z
  (https://hub.docker.com/v2/repositories/library/kong/tags/3.9.5). USN-9867-1 was published 23:36Z the same
  day (https://osv.dev/vulnerability/USN-9867-1): exploit needs "a privileged process" passing
  attacker input to `--prefix`/`--root`, "such as ... AccountsService".
- The digest is a multi-arch index with linux/amd64 and linux/arm64/v8 (`ci-facts.md`).
- The built `kong/` image and the CI runner's scan: **to prove in build**.

### Compose env and docker compose steps
`.github/workflows/ci-compose.yml:35-49`:
```
      - name: Tear down
        if: always()
        run: |
          docker compose -f docker-compose.yml -p "$COMPOSE_PROJECT_NAME" --env-file .env.example down -v
          docker compose -f docker-compose.yml -p "${COMPOSE_PROJECT_NAME}-other" --env-file .env.example down -v
        env:
          DB_USER: ci_user
          ... DB_PASSWORD, FA_OWNER/APP/WORKER/EVAL_PASSWORD (ci-unused-*)
          ANTHROPIC_API_KEY: ci-unused-anthropic-key      # :49
```
Replace `:49` with `OPENAI_API_KEY: ci-unused-openai-key` and `KONG_LLM_API_KEY: ci-unused-kong-key`.

| step | needs the two keys | from |
|---|---|---|
| `ci-compose.yml:33` `tests/compose/check_compose.sh` | yes | its own env file from `.env.example`; `:41` sed turns `=REPLACE_ME` into `check-unused-value`. No workflow env |
| `ci-compose.yml:40-41` teardown | yes (`:?` interpolation) | the step env above |
| `ci-kong.yml` `check_kong.sh config` / `http` | yes where it runs the container or compose | dummy values inside the script; no workflow secret or env |

No other workflow step runs compose. `ci-backend.yml:37-38, 96-97, 197-198` still set `ANTHROPIC_*`; the
ticket does not ask to remove them and they are harmless once the key is optional (E2-T6).

## For the plan

### `.github/workflows/ci-kong.yml` skeleton
```
name: ci-kong

on:
  pull_request:
    branches: [main, master]
  push:
    branches: [main, master]

permissions:
  contents: read

concurrency:
  group: ci-${{ github.workflow }}-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}

env:
  PYTHON_VERSION: "3.12"

jobs:
  changes:
    name: kong-changes
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    outputs:
      run: ${{ steps.paths.outputs.run }}
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
        with:
          fetch-depth: 0
      - id: paths
        run: python3 .github/scripts/ci_gate.py changed

  kong-config:
    needs: changes
    if: needs.changes.outputs.run == 'true'
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0
        with:
          python-version: ${{ env.PYTHON_VERSION }}
      - run: python -m unittest discover -s tests/kong -p "test_*.py"
      - run: bash tests/kong/check_kong.sh config

  kong-integration:
    needs: changes
    if: needs.changes.outputs.run == 'true'
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - run: bash tests/kong/check_kong.sh http

  kong-gate:
    if: always()
    needs: [changes, kong-config, kong-integration]
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
      - name: Gate
        env:
          NEEDS: ${{ toJSON(needs) }}
        run: python3 .github/scripts/ci_gate.py results
```
- E2-T15 adds `kong-plugin` to the file and to the gate's `needs`.

### buildx / qemu
`docker buildx build --platform linux/arm64 kong/` (ticket line 85, run inside `check_kong.sh`) on amd64:
emulation is needed only to execute arm64 code, i.e. a `RUN` step
(https://docs.docker.com/build/building/multi-platform/, search summary). Keep `kong/Dockerfile` to
`FROM/COPY/ENV/USER/ENTRYPOINT`, no `RUN`; commit `entrypoint.sh` with mode 100755 (or `COPY --chmod=0755`).
Then no `setup-qemu-action` or `setup-buildx-action`. That the runner's default docker builder accepts
`--platform linux/arm64` here: **to prove in build**. The `FROM` digest must be the index digest above.

### Other files
- `.github/scripts/branch_rules.py:17` -> `REQUIRED_CHECKS = ("ticket-title", "backend-gate", "security-gate", "compose-gate", "kong-gate")`.
  Adding it before the owner step is safe: the script runs only by hand (`:3`), no workflow calls it.
- `.trivyignore`:
  ```
  # CVE-2026-150246 (shadow-utils, login/passwd in the kong base image): no rebuilt kong:3.9.5 image yet;
  # needs a privileged service passing user input to --prefix/--root, which the container does not have.
  CVE-2026-150246 exp:2027-01-29
  ```
  The comment and entry form one block with no blank line between.
- `docs/ci.md`: `:3-6` four workflows; rows after `:22` for `kong-changes`, `kong-config`, `kong-integration`,
  and after `:28` for `kong-gate`; `:25` trivy also scans the kong image; `:52-54` "no entries" is now wrong;
  `:64` add the kong scan command; `:91-92` `changed` is used by ci-kong; `:136` add `kong-gate`; `:140-148`
  owner step includes `kong-gate`; `:150` "three new workflow files" -> four; `:159-160` four workflows.
- `docs/repo-layout.md:20` add `ci-kong.yml`; `:23` or new rows for `kong/`, `tests/kong/`.

### Traps
- Owner step (D3, arch 16.4 step 15): ticket line 80, "kong-gate is a required check on master and main".
  The factory does not run the script; put the command in the PR text or `docs/ci.md`.
- Live protection (`ci-facts.md`): `master` still requires the 8 old names, including `trivy` and `compose`;
  `main` is unprotected. So the script has not been run. kong jobs are not required: per D14 the executor
  waits for `kong-gate` and all gates before calling the ticket green.
- Run the script only after `ci-kong.yml` is on `master`; open PRs then update from `master`.
- `tests/ci` runs inside `backend-static` (`ci-backend.yml:87`), stdlib only.

## Decisions
1. `ci-kong.yml` has the `changes` job and path skip: ticket and arch 14.3.1 ask for it, and D1/D2 do not reach it.
2. `.trivyignore` with a 30-day expiry, not an `apt-get` in the Dockerfile: no rebuilt image exists for the
   digest bump that `docs/ci.md:56` prefers, and `RUN` would need qemu for the arm64 build. Alternative if
   refused: `USER root`, `RUN apt-get update && apt-get install -y --no-install-recommends --only-upgrade login passwd`,
   `USER kong`, plus `docker/setup-qemu-action` pinned by SHA. Note: the ignore applies to all trivy scans in the repo.
3. `ci_gate.py` is used unchanged; no kong-only path list.

## Unverified
- Scan of the built kong image on the runner (only the base image was scanned, locally).
- `trivy fs` misconfig result for `kong/Dockerfile` (`USER kong` should satisfy the root-user rule).
- arm64 build on the runner without qemu.
- That the CVE's exploit path is absent in the Kong image (read from the USN text, not tested).
