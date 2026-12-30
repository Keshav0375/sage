# E2-T4 What must the `backend-coverage` job fit into, and what pins ci-backend.yml, the dev dependencies and backend/scripts?

Paths are relative to `context/.runtime/sde/worktrees/E2-T4/` (master 38894fe). Nothing there or on GitHub was changed. Test verdicts come from reading the tests; none was run.

## Answer

A job `backend-coverage` with `needs: [backend-unit, backend-integration]` passes every test in `tests/ci` if:

1. Its key is bare (`  backend-coverage:`, no trailing comment or space).
2. `backend-gate` lists it on one line: `needs: [backend-static, backend-unit, backend-integration, backend-coverage]`.
3. It has `timeout-minutes`, and each `uses:` is `@<40-hex> # vX.Y.Z`.
4. No `needs: changes` and no path skip (D2). The file has no `continue-on-error`, not even in a comment.
5. `pytest -m "not integration"` and `pytest -m integration` stay contiguous strings.

No existing test needs an edit. Only `test_gate_needs_all_jobs` fails if point 2 is missed.

## Evidence

### tests/ci/test_ci_workflow.py with the new job

| Test (line) | Verdict |
|---|---|
| `test_triggers_are_pull_request_and_push_to_main_and_master` (55) | pass |
| `test_top_level_permissions_are_read_only` (62) | pass; no line may end `: write` (67) |
| `test_concurrency_cancels_superseded_pull_request_runs` (69) | pass |
| `test_every_job_is_present` (76) | pass. It only iterates `JOBS` (31-41), so it does not require the new job |
| `test_removed_v2_jobs_stay_out` (81) | pass |
| `test_every_job_has_a_timeout` (84) | pass (JOBS only; the new job is covered by `test_workflow_basics`) |
| `test_every_uses_is_pinned_to_a_full_sha_with_a_tag_comment` (88) | pass with `# v7.0.2` / `# v8.0.2`; `# v7` fails (regex at 92) |
| `test_installs_come_from_lock_files` (94) | pass. `poetry install --no-root` is banned in all three workflows (96). The job is not in the tuple at 97 |
| `test_no_dev_extra_anywhere_under_github` (103) | pass |
| `test_eval_gate_workflow_is_gone` (108), `test_static_job_runs_model_check_and_tooling` (111) | pass |
| `test_unit_job_excludes_integration` (126) | pass only if `pytest -m "not integration"` stays literal (127). Put `--cov` after it, not between `pytest` and `-m` |
| `test_integration_job_requires_services_and_checks_skips_and_major` (129) | pass if the needles (131-141) stay, including `pytest -m integration` and `set -o pipefail`. Lines 143-144 use the FIRST occurrence of `pytest -m integration`: no comment with that text above `jobs migrate` / `check_pg_major.sh` |
| `test_postgres_image_matches_compose_and_major_file` (146), `test_integration_password_expression_...` (154) | pass |
| `test_no_secrets_context_and_no_gitleaks_ignore` (168) | pass |
| security, gitleaks, trivy, compose-teardown tests (172-202) | not affected |
| `test_move_has_no_path_skip` (204) | pass. `backend-coverage` is not in `MOVED_JOBS` (31-39), so its `needs:` is allowed. Do NOT add it there (207 would fail) |
| `test_valkey_image_is_digest_pinned_and_matches_compose` (211) | pass |

Trailing-comment trap: `job_block` ends a block only at `^  [a-z][a-z0-9-]*:\n` (46). With `backend-coverage: # E2-T4` the `backend-integration` block swallows the new job and line 207 fails on its `needs:` (also `.epic/finadvisor/E2-llm-gateway/E2-T3/review.md:9,49`).

The ticket's `if: needs.changes.outputs.run == 'true'` would fail 207-209. D2 removes it.

### tests/ci/test_workflow_rules.py

| Test (line) | Verdict |
|---|---|
| `test_gate_needs_all_jobs` (168) | fails until the gate lists the job: line 90 wants a single-line `^    needs: \[...\]$` whose set equals all non-gate jobs (92). Passes after |
| `test_no_workflow_path_filter` (192), `test_gate_results` (211), `test_changed_paths` (242) | pass (`ci_gate.py` unchanged) |
| `test_workflow_basics` (331) | pass with `timeout-minutes` (123-125) and pinned `uses` (126-128) |
| `test_deploy_files_call_no_ingest_or_eval` (350), `test_changes_job_name` (371), `test_job_names_unique` (384) | pass |

`continue-on-error` is searched in the whole file (84). `||` (86) and any `if` besides `if: always()` (88) are searched only in the gate job block. So `||` in the coverage job is not caught by a test. A step-level `if:` in other jobs is also allowed (207 only looks at 4-space indent).

### Other tests/ci

- `test_branch_rules.py`: all pass. `REQUIRED_CHECKS` (`.github/scripts/branch_rules.py:17`) does not change; the job names at 48-49 are a fixture of the old protection.
- `test_check_pg_major.py`, `test_check_no_skips.py`: pass; they test `scripts/*.sh` in temp dirs. `check_pg_major.sh` reads pgvector images from the workflow; the new job has none.
- `test_epic_flow.py`: reads only `epic_flow.py` (line 7); owned by the other part.

### When `backend-unit` fails

GitHub docs (workflow syntax, `jobs.<job_id>.needs`): "If a job fails or is skipped, all jobs that need it are skipped unless the jobs use a conditional expression". So `backend-coverage` is `skipped`. `backend-gate` still runs (`ci-backend.yml:246` `if: always()`). With no `changes` job, `may_skip` is False (`.github/scripts/ci_gate.py:54`), so both are bad (56-60). It prints `backend-unit: failure` and `backend-coverage: skipped`, `results` returns False (63) and the exit code is 1 (71).

### Actions (read by sde:reader; `action.yml` read by me)

| Action | Tag | SHA |
|---|---|---|
| actions/upload-artifact | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |
| actions/download-artifact | v8.0.2 | `9000827ccba6bdab643e8b6fd33ac0654aef8333` |

- Evidence: `git ls-remote --tags` on 2026-12-30, both lightweight tags (no `^{}` line), majors `v7` / `v8` on the same SHA; "Latest" badge on each releases page. Files: `research/upload-artifact.md`, `research/download-artifact.md`. Both match `# v\d+(\.\d+){1,2}`. Both `action.yml`: `runs.using: node24`.
- upload `include-hidden-files`, default `'false'`: "If true, hidden files will be included in the artifact." README: "Hidden files are defined as any file beginning with `.` or files within folders beginning with `.`." So it is needed for `.coverage.*`.
- upload `if-no-files-found`, default `'warn'`: set `error`.
- upload names: "Artifact names must be unique since each created artifact is idempotent so multiple jobs cannot modify the same artifact." Forbidden characters: not stated in the README.
- upload `overwrite`, default `'false'`: "If true, an artifact with a matching name will be deleted before a new one is uploaded."
- upload `path`: README "Relative paths are rooted against the current working directory." `defaults.run` covers only `run` steps (workflow syntax docs: "default `shell` and `working-directory` options for all `run` steps"), so from the workspace root write `path: backend/.coverage.unit`.
- download `pattern`: "A glob pattern matching the artifacts that should be downloaded. Ignored if name is specified."
- download `merge-multiple`, default `'false'`: "When multiple artifacts are matched, this changes the behavior of the destination directories." README: without it "a directory denoted by the artifacts name will be created for each individual artifact" (quote via small-model summary); with it the contents go straight into `path`.
- download `path`: "Destination path. Supports basic tilde expansion. Defaults to $GITHUB_WORKSPACE". So set `path: backend`.
- Re-runs (GitHub docs, re-run workflows): "When you re-run failed jobs or a specific job, GitHub also re-runs the jobs that depend on them." and "Jobs that aren't included keep their outputs from the previous attempt". Neither the docs nor the READMEs say how artifact names behave across attempts.

### Base ref and checkout

- `github.base_ref` is "The `base_ref` or target branch of the pull request in a workflow run", set only for `pull_request` / `pull_request_target` (contexts docs). On a push it is empty.
- On `pull_request`, `GITHUB_REF` is `refs/pull/N/merge` and checkout uses it by default (events docs), so HEAD is the merge of the PR into the base.
- checkout v4.2.2 README: "Set `fetch-depth: 0` to fetch all history for all branches and tags." Its `src/ref-helper.ts` `getRefSpecForAllHistory` fetches `+refs/heads/*:refs/remotes/origin/*`, so `origin/<base>` exists.
- Precedent: `.github/scripts/ci_gate.py:37` diffs `origin/{GITHUB_BASE_REF}...HEAD`.

### Tests that run repo shell scripts in a temp directory

- `tests/ci/test_check_no_skips.py:16-25`: `TemporaryDirectory`, `subprocess.run(["bash", str(SCRIPT), ...], capture_output=True, text=True, check=False)`; asserts exit code and stderr.
- `tests/ci/test_check_pg_major.py:36-60`: stub executable, explicit minimal `env` (`PATH` plus the knobs), never the whole `os.environ`.
- `tests/ci/test_workflow_rules.py:22-23`: "Never the whole os.environ: these tests run inside a GitHub job with a real GITHUB_OUTPUT." Lines 250-255 and 276-280: temp git repo with `-c user.email=t@t.invalid -c user.name=t -c commit.gpgsign=false`, and `update-ref refs/remotes/origin/master HEAD` as a local "origin" with no network.
- `backend/tests/test_check_no_litellm.py:12-48` (closest pytest pattern): `tmp_path`, `shutil.copy(SCRIPT, repo / ...)`, `git init/add/commit`, run with `cwd=repo`, module `skipif` when script, git or bash is missing.
- `backend/tests/unit/test_gate.py:155-164`: `sys.executable`, `timeout=60`, `skipif(not IN_CHECKOUT)`; `IN_CHECKOUT` is `backend/tests/spikes/__init__.py:5`, comment at 3: "The dev image and the api container hold `tests` but no `scripts/`".
- Rules: no rule against `subprocess` or local git in unit tests was found (grep `subprocess|\bgit\b|socket` over `backend/tests`; grep of `conftest.py`). No network blocker. The convention is no connection: `ci-backend.yml:120` "No service is running: the unit tests never open a connection." `conftest.py:163-174` (autouse) writes `TEST_ENV` into `os.environ`; `conftest.py:120-121` marks non-integration tests `unit`.

### Other pins found

| Pin | Effect |
|---|---|
| `backend/pyproject.toml:37` `pytest-cov = "7.1.0"`, dev group 32-40 | add `diff-cover` here, exact pin; `poetry.lock` with it (`ci-backend.yml:54-55`, `Dockerfile:26,39` run `poetry check --lock`) |
| `.github/workflows/ci-security.yml:54,63` `poetry export --with dev` then `pip-audit --strict` | diff-cover and its transitive deps are audited; a CVE fails `security-gate` |
| `ci-security.yml:103` `trivy fs ... .` | scans the lock files; no edit |
| `scripts/check_no_litellm.sh:38` | scans `backend/poetry.lock` and `pyproject.toml`; no edit expected |
| `backend/Dockerfile:27` `--only main`, `:40` `--with dev` | runtime unaffected; dev image gets diff-cover. Dev stage copies `src`, `migrations`, `tests`, not `scripts/` (50-54) |
| `backend/tests/docker/check_image.sh:39-40` runs all of `tests/` in the dev image | the new test must skip there (no `scripts/`). Not run in CI (decision.md, E2-T10 build) |
| `check_image.sh:24-28` lock versions | only fastapi, anthropic, langfuse; no edit |
| `backend/tests/test_service_gate.py:56,286-301` | pins integration counts only; a unit test file needs no edit. It must not be marked `integration`, and must import cleanly (`--collect-only` at 269-283) |
| `test_service_gate.py:203-206` | pins only `greenlet` and `confluent-kafka` in pyproject |
| `.gitignore:24,25,27` | `.coverage`, `.coverage.*`, `coverage.xml` already ignored; no edit |
| `backend/.dockerignore` | no coverage entry; no edit needed, the Dockerfile copies named paths only |
| `.gitleaks.toml`, `.trivyignore` | no edit |
| `backend/ruff.toml` + `ci-backend.yml:60-67` | `ruff check .` / `format --check .` run in `backend/`, so they cover the new test; `mypy src/` does not check tests |
| lists of `backend/scripts` or `backend/tests/unit` files | none found (grep `backend/scripts|tests/unit`; only `ci-backend.yml:90` and `test_ci_workflow.py:121` name `test_import_rules.py`) |
| `backend/tests` reading `ci-backend.yml` job names | none; `test_check_no_litellm.py:70` only uses the path as a fixture |

### Docs

`docs/ci.md`:
- 14-20: jobs table. 19: `| `backend-unit` | `ci-backend` | same install, `pytest -m "not integration"` |`. 20 ends `... pytest -m integration with REQUIRE_SERVICES=1, then scripts/check_no_skips.sh`. Add the coverage flags and artifact upload to both, and a `backend-coverage` row after 20.
- Add the limits (80 total, 90 changed lines, ASSUMPTION, only go up), for example a section before `## Security jobs` (35).
- 25 ("passes only if every other job of the file succeeded"), 78-80, 84-87, 125: stay true.
- 148: "The whole gate must stay under 12 minutes (architecture 7.4, tier PR)." The new job runs after integration, so it adds to wall time; no text change.

`docs/repo-layout.md` (the ticket asks for the limits here):
- 18: `| `backend/Dockerfile`, `backend/pyproject.toml`, `backend/poetry.lock`, `backend/ruff.toml` | Image and tooling of the backend. |` Add `backend/scripts/coverage_gate.sh` and the limits (or a row of its own). `backend/scripts` is not listed today.
- 20: `... PR gates, one workflow per job with one gate check each, and the branch rules script (E0-T13, E0-T14, E2-T3).` Optional: add E2-T4.

`docs/testing.md`: no line becomes false. Lines 3-6 (`Test entry points are make test-unit and make test-integration ...`) are where a short coverage note would go; the ticket does not require it.

`README.md:27` (`GitHub Actions: lint, types, unit, integration, compose, ...`): optional, add "coverage".

## For the plan

Files: `.github/workflows/ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock`, new `backend/scripts/coverage_gate.sh`, new `backend/tests/unit/test_coverage_gate.py`, `docs/ci.md`, `docs/repo-layout.md`. Optional in `tests/ci/test_ci_workflow.py`: add `backend-coverage` to the tuple at 97 and pin its needles; not to `MOVED_JOBS`.

Sketch (names are suggestions):

```yaml
# in backend-unit, after the test step (run: COVERAGE_FILE=.coverage.unit poetry run pytest -m "not integration" --cov ...)
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: coverage-unit
          path: backend/.coverage.unit
          include-hidden-files: true
          if-no-files-found: error
          overwrite: true
# in backend-coverage
      - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
        with:
          pattern: coverage-*
          merge-multiple: true
          path: backend
      - env:
          BASE_REF: ${{ github.base_ref }}
        run: poetry run bash scripts/coverage_gate.sh ${BASE_REF:+"origin/$BASE_REF"}
```

Traps:
- Checkout in the new job needs `with: fetch-depth: 0`. The job needs `defaults.run.working-directory: backend`, Python, Poetry and `poetry install --with dev` like the others.
- Pass the base ref through `env`, never `${{ }}` inside `run`. On a push `BASE_REF` is empty and the script gets no argument.
- Script: call `coverage` and `diff-cover` bare (the job wraps it in `poetry run`), so the test can run it in a temp dir that has no Poetry project.
- Test: build an explicit env for the subprocess. Otherwise the unit job's `COVERAGE_FILE=.coverage.unit` and the autouse `TEST_ENV` are inherited. Prepend `Path(sys.executable).parent` to `PATH`. Add `skipif(not IN_CHECKOUT)` and a git/bash check.
- A second integration pipeline must keep `tee` and `set -o pipefail`.
- Without the upload step's `if:`, a job whose tests fail uploads nothing; that is fine, coverage is skipped then.

## Decisions

- Use `overwrite: true` on both uploads: "Re-run all jobs" uploads the same names again and the docs do not say whether that conflicts.
- Pin the latest stable tags above.

## Unverified

- Artifact name behaviour across run attempts.
- That a single-file upload puts `.coverage.unit` at the artifact root, so it lands at `backend/.coverage.unit`. The README states the least-common-ancestor rule for multiple paths. The first CI run proves it (a wrong path makes combine miss the files).
- README quotes for download-artifact layout came through a small-model summary.
- No test or workflow was run. Coverage, pytest-cov and diff-cover behaviour (including subprocess measurement and path mapping) belongs to the other part.
