# E2-T3 What must move when ci.yml is split into ci-backend.yml, ci-security.yml and ci-compose.yml

All paths are relative to `context/.runtime/sde/worktrees/E2-T3/` unless absolute. PR 1 only (decision D1): no `changes` job, no `needs: changes`.

## Answer

- 7 jobs: 3 go to `ci-backend.yml`, 3 to `ci-security.yml`, `compose` to `ci-compose.yml`. `ci-compose.yml` needs no top-level `env`.
- `ci.yml` is named 11 times in 7 files. The workflow name `CI` appears at `ci.yml:1` and `docs/ci.md:3,80,114`. No "one workflow" or "single workflow" text.
- Rules broken today: `epic-flow.yml:25` (unpinned action); `pr-ticket.yml` (no concurrency group; also write permissions if the test demands read-only). `ci.yml` passes all. Job names are unique.

### (a) Jobs

| Job id (= shown name) | `ci.yml` lines | Services | Working dir | Top-level env used | Destination |
|---|---|---|---|---|---|
| `backend-static` | 32-95 | none | `backend` (steps at 89, 93 use `.`) | `PYTHON_VERSION`, `POETRY_VERSION` | ci-backend.yml |
| `backend-unit` | 97-126 | none | `backend` | `PYTHON_VERSION`, `POETRY_VERSION` | ci-backend.yml |
| `backend-integration` | 128-238 | `postgres` (pgvector/pgvector:0.8.5-pg17), `kafka` (apache/kafka:4.4.0) | `backend` (steps at 224, 237 use `.`) | `PYTHON_VERSION`, `POETRY_VERSION` | ci-backend.yml |
| `compose` | 240-270 | none (own compose stack) | repo root | none | ci-compose.yml |
| `pip-audit` | 272-302 | none | `backend` | `PYTHON_VERSION`, `POETRY_VERSION`, `POETRY_PLUGIN_EXPORT_VERSION`, `PIP_AUDIT_VERSION` | ci-security.yml |
| `gitleaks` | 304-323 | none | repo root (`fetch-depth: 0`) | `GITLEAKS_VERSION`, `GITLEAKS_SHA256` | ci-security.yml |
| `trivy` | 325-346 | none | repo root | `TRIVY_VERSION`, `TRIVY_SHA256` | ci-security.yml |

Job-level `env` blocks move with their jobs unchanged (static 37-46, unit 100-102, integration 172-188, compose 245-248, teardown step 263-270).

`ci-backend.yml`:

```yaml
env:
  # One place for the tool versions. Poetry matches the poetry-core pin in backend/pyproject.toml.
  PYTHON_VERSION: "3.12"
  POETRY_VERSION: "2.1.2"
```

`ci-security.yml` (keep the comment from `ci.yml:22-23`):

```yaml
env:
  PYTHON_VERSION: "3.12"
  POETRY_VERSION: "2.1.2"
  # Security scanners (E0-T14). The two binaries are downloaded from the vendor release and checked
  # against the SHA-256 below; to bump, change version and checksum together (from the release's checksums file).
  POETRY_PLUGIN_EXPORT_VERSION: "1.10.2"
  PIP_AUDIT_VERSION: "2.10.1"
  GITLEAKS_VERSION: "8.30.1"
  GITLEAKS_SHA256: 551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
  TRIVY_VERSION: "0.77.0"
  TRIVY_SHA256: c9504e6ff8184b91e8e7266c84ad8538f76347f1e5488e07cb083855883cd9a6
```

`ci-compose.yml`: no top-level `env`.

### (b) References

Grep: `ci\.yml` over the whole worktree (ripgrep via the Grep tool; it searches hidden files, as `.env.example` and `.github/scripts` hits from the same tool show). Count output:

```
backend/tests/test_check_no_litellm.py:1
docs/ci.md:1
docs/repo-layout.md:1
scripts/check_no_litellm.sh:2
scripts/check_pg_major.sh:2
tests/ci/test_check_pg_major.py:1
tests/ci/test_ci_workflow.py:3
Found 11 total occurrences across 7 files.
```

| path:line | Text | Verdict |
|---|---|---|
| `backend/tests/test_check_no_litellm.py:70` | `".github/workflows/ci.yml": "LiteLLM\n",` | change to `ci-backend.yml`; else `test_allowlisted_paths_pass` fails once the allowlist changes |
| `docs/ci.md:3` | ``Workflow: `.github/workflows/ci.yml` (name `CI`).`` | change (file is deleted) |
| `docs/repo-layout.md:20` | `.github/workflows/ci.yml`, ... CI gate | change to the three files |
| `scripts/check_no_litellm.sh:10` | `# ci.yml runs this script and tests/ci/...` | change to `ci-backend.yml` |
| `scripts/check_no_litellm.sh:15` | `'.github/workflows/ci.yml'` | change to `ci-backend.yml`; the step running the script (`ci.yml:88-90`) contains the word, so without it the check goes red. The other two new files need no entry |
| `scripts/check_pg_major.sh:11` | `(.github/workflows/ci.yml)` | change to `ci-backend.yml` (ticket section 4) |
| `scripts/check_pg_major.sh:20` | `CHECK_WORKFLOW_FILE:-.github/workflows/ci.yml` | change to `ci-backend.yml`; else exit 2 "cannot read workflow file" in `backend-integration` |
| `tests/ci/test_check_pg_major.py:41` | `self.workflow = self.dir / "ci.yml"` | keep: temp fixture passed through `CHECK_WORKFLOW_FILE` (line 54). Renaming is optional |
| `tests/ci/test_ci_workflow.py:1` | `"""Policy tests for .github/workflows/ci.yml (E0-T13).` | change |
| `tests/ci/test_ci_workflow.py:17` | `CI = (WORKFLOWS / "ci.yml").read_text()` | change to read the three files |
| `tests/ci/test_ci_workflow.py:34` | `job {name} not found in ci.yml` | change message |

Workflow name `CI` and workflow wording (second grep: `\bCI\b|[Ww]orkflows?\b|\.github`):

| path:line | Text | Verdict |
|---|---|---|
| `.github/workflows/ci.yml:1` | `name: CI` | deleted with the file; new names e.g. `ci-backend`, `ci-security`, `ci-compose` |
| `.github/workflows/ci.yml:15` | `group: ci-${{ github.workflow }}-...` | copy as is; `github.workflow` keeps the groups distinct when the names differ |
| `docs/ci.md:80` | ``look at the `CI` run`` | change |
| `docs/ci.md:114` | ``Measure a green `CI` run`` | change (three runs) |
| `docs/ci.md:24,42` | "workflow-level `env`", "workflow `env`" | change (per file) |
| `docs/ci.md:75`, `docs/repo-layout.md:23` | "the workflow policy", "CI scripts and workflow" | change to plural |
| `README.md:87`, `CLAUDE.md:104` | "tests of the CI scripts and workflow" | keep: generic; ticket section 4 names only the two docs |
| `README.md:7,26,94`, `CLAUDE.md:11,31,77,78` | "CI" as the system, job list | keep: still true (`CLAUDE.md` is old in other ways, not this ticket) |
| `scripts/check_pg_major.sh:3`, `tests/ci/test_check_pg_major.py:3-6` | "CI workflow", "CI service container" | keep: generic |
| `.github/scripts/epic_flow.py:5` | "auto-close workflow" | keep: GitHub Project workflow, not this one |
| `.env.example:137,139`, `backend/tests/helpers/http_replay.py:*`, `test_http_replay.py:*`, `docs/testing.md:36-37` | `CI=true` env var | keep: runner variable, not the workflow name |
| `backend/src/api/probes.py:31`, `model_lifecycle.py:3,27`, `tests/conftest.py:46`, `test_migrations.py:3`, `unit/test_retrieval_static.py:1`, `docs/testing.md:86-87`, `tests/compose/check_compose.sh:7`, `docs/repo-layout.md:14,20,25` | "CI" as the system | keep (20 is rewritten anyway) |

No hit in `Makefile`, `.trivyignore`, `.gitleaks.toml`, compose files or Dockerfiles. A grep for `org\.opencontainers|^LABEL|actions/workflows|badge\.svg|workflow_run|workflows:` found nothing: no image labels, badges or `workflow_run` triggers.

### (c) Present files against `test_workflow_basics` and `test_job_names_unique`

| Rule | ci.yml | epic-flow.yml | pr-ticket.yml |
|---|---|---|---|
| Top-level permissions | pass, `contents: read` (10-11) | pass, `contents: read` (17-18) | **break if the rule is read-only**: `contents: write`, `pull-requests: write` (11-13). Pass if the rule is only "block present" |
| Concurrency group | pass, `ci-<workflow>-<pr or ref>`, cancel on PR only (14-16) | pass, `epic-flow`, no cancel (13-15) | **break**: none |
| `timeout-minutes` per job | pass: 10 (35), 10 (99), 15 (130), 30 (244), 10 (276), 10 (308), 20 (329) | pass: 5 (23) | pass: 2 (18) |
| Pinned actions | pass: checkout `11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2` (52, 108, 194, 250, 281, 310, 331); setup-python `a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0` (55, 111, 197, 284) | **break**: `actions/checkout@v4` (25) | pass: no `uses` |
| Shown job names | the 7 ids (no job `name:`) | `flow` | `ticket-title` |
| Names unique | pass | pass | pass |

Smallest fixes:
- `epic-flow.yml:25`: `- uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2` (from `ci.yml:52`; same major v4 as today, so verified from the worktree).
- `pr-ticket.yml`: add `concurrency:` / `group: pr-ticket-${{ github.event.pull_request.number }}` / `cancel-in-progress: true` (arch 14.3.1 point 7: PR checks cancel the older run).
- `pr-ticket.yml` permissions: see Decisions.

## Evidence

- Env use: `ci.yml:57` `${{ env.PYTHON_VERSION }}`, `:60` `${POETRY_VERSION}`, `:289` the four pip versions, `:316-317` `GITLEAKS_*`, `:335-336` `TRIVY_*`. A grep for `PYTHON_VERSION|POETRY|PIP_AUDIT|GITLEAKS_|TRIVY_` hits only `ci.yml` and `backend/Dockerfile` (own `ARG POETRY_VERSION=2.1.2`, line 11), so `check_compose.sh` and the scripts read none of them.
- Ticket section 1: "Each file needs only its own `env` values." Section 4: "`pr-ticket.yml`: add a concurrency group. `epic-flow.yml`: pin `actions/checkout` to a full SHA. No other change to them."
- Arch `deep-dive/14-delivery-workflows.md` 14.3.1 point 7: "All workflows have read-only `permissions` by default, `timeout-minutes` on each job, a concurrency group ... and actions pinned by SHA."

### (d) Docs

`docs/ci.md`:
- Intro, lines 1-9: three files and names, triggers (security also weekly), gates, required checks and the `branch_rules.py` command (arch 16.4 step 15). Line 9 ("a branch-protection setting on GitHub, not a file in the repo") is no longer true.
- `## Jobs`, 11-27: file column or one table per file; add the three gate rows, `ci_gate.py results`, the import-border test in `backend-static`; per-file `env` (23-25).
- `## Security jobs`, 29-49: jobs live in `ci-security.yml`; "workflow `env`" (42) means that file.
- `## Scripts`, 63-76: add `ci_gate.py`, `branch_rules.py`, and `test_workflow_rules.py`, `test_branch_rules.py` under `tests/ci` (74-76).
- `## Negative controls`, 80, and `## PR gate time`, 114: replace "`CI` run". Job ids in the tables stay. Result tables (51-61, 92-110, 123-125) are history: keep.
- New short section: Gates and branch rules.

`docs/repo-layout.md`: line 20 (three files), line 20 or 21 (add `.github/scripts/ci_gate.py`, `branch_rules.py`), line 23 ("workflows").

## For the plan

Files: create the three workflows, delete `ci.yml`; edit `epic-flow.yml`, `pr-ticket.yml`, `check_pg_major.sh`, `check_no_litellm.sh`, `test_check_no_litellm.py`, `test_ci_workflow.py`, `docs/ci.md`, `docs/repo-layout.md`.

Traps:
1. Do not just concatenate the three files in `test_ci_workflow.py`. `job_block` (line 32) ends a block at the next `^  [a-z][a-z0-9-]*:` or end of text, so the last job of one file would absorb the next file's header (up to `  push:`). Search each file separately, or join with a sentinel line matching that pattern.
2. Each new file must keep `on:` in the exact shape of `test_triggers...` (lines 40-41); `schedule:` goes after `push:`.
3. `test_no_dev_extra_anywhere_under_github` (lines 77-80) reads every file under `.github` as text. A `__pycache__` from importing `ci_gate.py` or `branch_rules.py` would break it: set `sys.dont_write_bytecode` as `tests/ci/test_epic_flow.py:10` does.
4. `test_no_secrets_context...` (line 142) must cover only the three new files; `pr-ticket.yml:32` and `epic-flow.yml:29` use `secrets.`.
5. Gate jobs run a repo script, so each needs the pinned checkout step and its own `timeout-minutes`.
6. A job-name check must read `name:` at 4-space indent only; step names (`- name:`) repeat across files.
7. New files under `.github` or `tests/ci` must not contain the word LiteLLM (the allowlist covers only the files listed).
8. No test runs `check_pg_major.sh` with its default workflow path (`test_check_pg_major.py:54` overrides it); only the CI step at `ci.yml:223-225` would catch a wrong default.

## Decisions

- `pr-ticket.yml` permissions. Recommend: `test_workflow_basics` requires a top-level `permissions:` block in every file and read-only values in all files except a named `pr-ticket.yml` exception (ticket says no other change to that file; arch says "by default"). Alternative: change it to `contents: read`; its only API call uses `secrets.PROJECT_TOKEN` (line 32), so the `GITHUB_TOKEN` write scopes look unused, but that was not run.

## Unverified

- No workflow was run; all verdicts come from reading the files.
- GitHub's concurrency and scheduled-run behaviour was not checked against its docs.
