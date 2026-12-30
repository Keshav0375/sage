# E2-T3 Which tests and guards this ticket changes, breaks or must imitate

Paths are relative to `context/.runtime/sde/worktrees/E2-T3/`. Scope: PR 1 only (D1: no `changes` job in workflow files; `ci_gate.py` still implements and tests `changed`). Read only; no test was run.

## Answer

- `test_ci_workflow.py` has 20 tests. All names stay. Replace the constant `CI` with per-file texts plus a joined text, and make `job_block` search one file at a time.
- There is no `gh` stub in the repo today. `test_epic_flow.py` imports the script and tests only a pure function. The stub pattern is the fake executable in `test_check_pg_major.py`.
- LiteLLM is named in `ci.yml` only at line 90 (backend-static). Change two allowlist sites; no other new file may name it.
- No other guard fails from the split or from a new unit test file.
- Two traps that would turn CI red: `__pycache__` under `.github/scripts`, and a basics test that demands `contents: read` on `pr-ticket.yml`.

## (a) tests/ci/test_ci_workflow.py

Suggested module shape: `BACKEND`, `SECURITY`, `COMPOSE` texts; `FILES = (BACKEND, SECURITY, COMPOSE)`; `ALL = "".join(FILES)`. Add the three gate ids to `JOBS`, so present/timeout checks cover them. Change docstring line 1 and the message at line 34.

| Test (line) | Reads today | Needs after the split |
|---|---|---|
| test_triggers_are_pull_request_and_push_to_main_and_master (39) | `CI` | per file (`subTest`). Regex wants `on:`, `pull_request`, branches `[main, master]`, `push`, branches, adjacent and in this order; `schedule:` in security goes after `push` |
| test_top_level_permissions_are_read_only (43) | `CI` | positive regex per file; the two negatives on each file or `ALL` |
| test_concurrency_cancels_superseded_pull_request_runs (48) | `CI` | per file; `group:` and `cancel-in-progress:` on consecutive lines |
| test_every_job_is_present (51) | `job_block` | `job_block` finds the job in its file |
| test_removed_v2_jobs_stay_out (55) | `CI` | `ALL` (or per file) |
| test_every_job_has_a_timeout (58) | `job_block` | as is, with gates in `JOBS` |
| test_every_uses_is_pinned_to_a_full_sha_with_a_tag_comment (62) | `CI` | `ALL`. `assertGreaterEqual(len(uses), 6)` fails per file (compose has about 2), so count over the sum |
| test_installs_come_from_lock_files (68) | `CI`, `job_block` | negatives (`pip install -e`, `--no-root`, `npm`) on `ALL`; block checks as is |
| test_no_dev_extra_anywhere_under_github (77) | every file under `.github/` | keep as is (see pycache trap) |
| test_eval_gate_workflow_is_gone (82) | filesystem | keep as is |
| test_static_job_runs_model_check_and_tooling (85) | `job_block("backend-static")` | keep as is |
| test_unit_job_excludes_integration (99) | `job_block` | keep as is |
| test_integration_job_requires_services_and_checks_skips_and_major (102) | `job_block` | keep as is |
| test_postgres_image_matches_compose_and_major_file (119) | `CI`, `docker-compose.yml`, `ci/pg_major` | `ALL` or `BACKEND`. NOT per file: security and compose name no pgvector image, so their set is empty and differs from compose |
| test_integration_password_expression_is_the_same_in_service_and_env (127) | `job_block` | keep as is |
| test_no_secrets_context_and_no_gitleaks_ignore (141) | `CI`, `.gitleaksignore` | `ALL` |
| test_security_jobs_fail_on_a_finding_and_scan_what_the_ticket_names (145) | `job_block`, `CI` (149-150) | lines 149-150 read `SECURITY` (or `ALL`); rest as is |
| test_gitleaks_config_extends_the_defaults (161) | `.gitleaks.toml` | keep as is |
| test_trivy_ignore_entries_have_an_expiry_and_a_reason (164) | `.trivyignore` | keep as is |
| test_compose_teardown_names_the_compose_file (173) | `job_block("compose")` | keep as is; the `compose` block must hold exactly 2 occurrences |

New in this file: `test_move_has_no_path_skip`. For each of the 7 moved jobs assert no `needs:` and no `needs.changes` in its block, and no `changes` job in `ALL`.

Traps:
- `job_block` (line 32) ends at `(?=^  [a-z][a-z0-9-]*:\n|\Z)`. On joined text the last job of a file runs on into the next file's header (`name:`, `on:`, `  pull_request:` does not match because of `_`) up to `  push:`. Search each file and return the first hit; never search `ALL`.
- A block includes the comments that sit above the next job. A comment above a gate that repeats `docker compose -f docker-compose.yml` or `--severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed` changes the counts at lines 157 and 175. `LLM_MODEL` in a comment after `backend-static` fails line 97.
- `pip-audit` comments must stay inside the job (lines 149-151).
- `env` per file: backend needs `PYTHON_VERSION`, `POETRY_VERSION`; security needs those plus `POETRY_PLUGIN_EXPORT_VERSION`, `PIP_AUDIT_VERSION`, `GITLEAKS_*`, `TRIVY_*`; compose uses no workflow env (ci.yml:18-29).

## (b) House pattern for script tests

Import, `tests/ci/test_epic_flow.py:7-12`:
```python
SCRIPT = pathlib.Path(__file__).resolve().parents[2] / ".github/scripts/epic_flow.py"
spec = importlib.util.spec_from_file_location("epic_flow", SCRIPT)
epic_flow = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode, _old = True, sys.dont_write_bytecode  # test_ci_workflow reads every file in .github as text
spec.loader.exec_module(epic_flow)
sys.dont_write_bytecode = _old
```
It tests only `ticket_moves` (line 13). `gql` (epic_flow.py:23-31, `subprocess.run(["gh", ...])`) is never called or stubbed.

Stub executable and explicit env, `tests/ci/test_check_pg_major.py:24-27, 35-37, 49-60`:
```python
self.psql.write_text(STUB_PSQL)
self.psql.chmod(self.psql.stat().st_mode | stat.S_IXUSR)
env = {"PATH": os.environ["PATH"], "PSQL": str(self.psql), ...}
return subprocess.run(["bash", str(SCRIPT)], env=env, capture_output=True, text=True, check=False)
```
`test_check_no_skips.py:14-25` is the same idea with a temp log file.

Pattern to use (unittest, stdlib, `TemporaryDirectory` + `addCleanup`):
- `test_branch_rules.py`: a stub `gh` script in a temp dir, prepended to `PATH`; it records argv and stdin to a file and prints a canned protection JSON for GET. Run `[sys.executable, str(SCRIPT)]` with an explicit env. A subprocess run of a main script writes no bytecode. For direct access to the required-checks constant or a payload function, import with the `test_epic_flow.py` block above.
- `test_workflow_rules.py`: run `ci_gate.py results|changed` as a subprocess with an explicit env (`NEEDS`, `GITHUB_EVENT_NAME`, `GITHUB_OUTPUT` as a temp file). Do not inherit `os.environ`: `tests/ci` runs inside a GitHub job (ci.yml:95), where the real `GITHUB_OUTPUT` and `GITHUB_EVENT_NAME` are set.
- `changed` needs a real temp git repo. Copy `backend/tests/test_check_no_litellm.py:18-38` (`git -c user.email=... -c user.name=t`, init, add, commit).
- Pycache trap: any import of a `.github/scripts` file without `dont_write_bytecode` leaves a `.pyc` that `test_no_dev_extra...` (`rglob` + `read_text`) reads; `test_branch_rules` and `test_ci_workflow` run in one discover process, branch_rules first. `.gitignore` does not protect against `rglob`. Keep `ci_gate.py` and `branch_rules.py` from importing each other or a sibling.

## (c) check_no_litellm

Change:
- `scripts/check_no_litellm.sh:15` `'.github/workflows/ci.yml'` -> `'.github/workflows/ci-backend.yml'`; comment line 10 too.
- `backend/tests/test_check_no_litellm.py:70` `".github/workflows/ci.yml": "LiteLLM\n"` -> `ci-backend.yml`. Unchanged, `test_allowlisted_paths_pass` fails.

Trigger: line 28 is `git grep -il litellm` over all tracked files minus the allowlist. The only hit in `ci.yml` is line 90 (`bash scripts/check_no_litellm.sh`, job backend-static), so it moves to `ci-backend.yml`. `ci-security.yml` and `ci-compose.yml` would not name it. `docs/ci.md` and `docs/repo-layout.md` do not name it now and are NOT allowlisted: document the step without the script name. Same for `ci_gate.py`, `branch_rules.py` and the two new tests. `git grep` sees tracked files only, so run the check after `git add`.

## (d) Other guards

| Guard | Verdict |
|---|---|
| `backend/tests/test_service_gate.py:32-56, 286-299` | cannot fail: counts `-m integration` ids only; `tests/unit/test_import_rules.py` is unit |
| `test_service_gate.py:220-227` | cannot fail unless a new file under `backend/tests` contains the string `localdev` |
| `test_service_gate.py:275-283` | cannot fail: only forbids `tests/integration/` in the unit selection |
| `test_service_gate.py:336-374` (Makefile dry runs) | cannot fail: the Makefile needs no change and has no `tests/ci` target |
| `backend/tests/test_settings.py:70, 254, 307` | cannot fail: reads `.env.example` only; add no key there (`NEEDS`, base SHA are not Settings) |
| `scripts/check_pg_major.sh:20` (comment line 11) | the CI step FAILS with exit 2 if the default stays `ci.yml`; set `.github/workflows/ci-backend.yml`. No test covers the default: `test_check_pg_major.py:54` always sets `CHECK_WORKFLOW_FILE`; its `ci.yml` at line 41 is a temp name and can stay |
| `test_no_hardcoded_models.py:15`, `unit/test_retrieval_static.py:10` | cannot fail: scan `backend/src` |
| `tests/helpers/test_http_replay.py:180-184` | cannot fail: cassette dir only |
| `tests/spikes/test_spike_result_files.py:11` | cannot fail: `docs/spikes` not touched |
| `tests/compose/check_compose.sh` | cannot fail: no grep hit for pytest, `.github` or `tests/ci`; compose unchanged |
| `test_ci_workflow.py:77-80` | can fail on a `.pyc` or the text `.[dev]` in a new `.github/scripts` file |

Import rules pass today: the only `src.api` import in `backend/src` is `main.py:117`; `retrieval` imports only itself (grep over `from src import|import src.|from src.api`). `llm_gateway` and `chat_pipeline` do not exist yet. `rerank.py:12` imports `retrieval.embeddings`, which is inside the package and must stay allowed. `backend-static` needs a new step such as `poetry run pytest tests/unit/test_import_rules.py`; its env lacks the `FA_*` passwords, which `conftest.py:31-39` defaults.

## (e) epic-flow.yml and epic_flow.py

`epic_flow.py` moves Project #7 items (epic and ticket status, view filter) through `gh api graphql` (lines 23-31), reading `GITHUB_EVENT_NAME`/`GITHUB_EVENT_PATH` (60-63) and `GH_TOKEN` = `secrets.PROJECT_TOKEN` (yml:29). It needs the checkout only for the script file; no git command. Pinning `actions/checkout@v4` (yml:25) to the SHA already used (`11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2`) is safe. `epic-flow.yml` ALREADY has a concurrency group (lines 13-15, `cancel-in-progress: false`): change only the pin. The group to add is in `pr-ticket.yml`. No test reads either yml today.

## Ticket test names -> file and samples

| Test | File | Good sample | Bad sample(s) |
|---|---|---|---|
| test_gate_needs_all_jobs | tests/ci/test_workflow_rules.py | three real files; gate with full `needs`, `if: always()` | a job missing from `needs`; gate with no `if: always()` |
| test_no_workflow_path_filter | same | real PR workflows | `paths:` (and `paths-ignore:`) under `on:` |
| test_gate_results | same | all success; `skipped` with `changes` success and `run=false` | failure; cancelled; failed `changes`; skipped with `run=true`; skipped with no `changes` |
| test_changed_paths | same (temp git repo) | only `frontend/`, `docs/` (not contracts), `.md` outside backend paths -> false | `backend/`, `docs/contracts/`, `prompts/`, `eval/`, `warehouse/`, their `.md`, `.github/` (non-md file), `docker-compose.yml`, unknown, push -> true; git error -> non-zero |
| test_workflow_basics | same | every file in `.github/workflows/` | a text missing permissions, concurrency, a job timeout, or with a tag pin |
| test_deploy_files_call_no_ingest_or_eval | same | no deploy file exists, so a text sample | deploy text calling `index.yml` or `eval-run.yml`; per 14.3.1 p8 also index/eval text calling a deploy file |
| test_changes_job_name | same | text with `changes:` and `name: backend-changes` (no real file has one in PR 1, so a real-file loop is vacuous) | `changes` job with no name or a wrong name |
| test_job_names_unique | same | real files | two samples with the same shown name (`name:` at 4 spaces, else job id) |
| test_payload_master | tests/ci/test_branch_rules.py | stub `gh`: all 4 checks, enforce_admins, PR with 0 approvals, no force push/delete, `strict` kept | - |
| test_payload_main_has_no_ticket_title | same | 3 gates only | - |
| test_required_checks_are_job_ids | same | every constant entry is a job id (shown name) in `.github/workflows/` | - |
| test_import_rules | backend/tests/unit/test_import_rules.py | `backend/src` | - |
| test_bad_import_fails | same | - | temp tree: non-`main.py` importing `src.api`; `llm_gateway`/`retrieval` importing `chat_pipeline` or the other's internal module |
| test_move_has_no_path_skip | tests/ci/test_ci_workflow.py | real files | - |
| test_expected_major_file_holds_17 | tests/ci/test_check_pg_major.py | exists, unchanged | - |
| test_real_repo_is_clean | backend/tests/test_check_no_litellm.py | exists; needs the allowlist edit | - |

## Evidence

Cited inline above (path:line in the worktree). Arch: `context/finadvisor/arch/deep-dive/14-delivery-workflows.md` 14.3.1 points 2, 3, 7, 8 (lines 53-59). D1: `.epic/finadvisor/E2-llm-gateway/decision.md:7`.

## For the plan

- Files: the three workflows; delete `ci.yml`; `tests/ci/test_ci_workflow.py`, `test_workflow_rules.py`, `test_branch_rules.py`; `.github/scripts/ci_gate.py`, `branch_rules.py`; `scripts/check_pg_major.sh:11,20`; `scripts/check_no_litellm.sh:10,15`; `backend/tests/test_check_no_litellm.py:70`; `backend/tests/unit/test_import_rules.py`; `docs/ci.md` (from line 3), `docs/repo-layout.md:20`; `pr-ticket.yml`; `epic-flow.yml:25`.
- `test_workflow_basics` must not require `contents: read` on every file: `pr-ticket.yml:11-13` has `contents: write` and `pull-requests: write`, and the ticket allows only a concurrency group there. Require a top-level `permissions:` block (read-only check for `ci-*.yml` and `epic-flow.yml`).
- `test_workflow_basics` must accept `group: epic-flow` with `cancel-in-progress: false` (do not reuse the `pull_request` regex).
- A job splitter for the new test should start after `^jobs:` (otherwise `push:` under `on:` looks like a job).
- Gate jobs need a checkout step (to run `ci_gate.py`), pinned.
- Trap for `changed`: `git diff --name-only` with rename detection may list only the new name, so a move from `backend/` to `docs/` could give `run=false`. Add `--no-renames` and a sample for it.

## Decisions

- Proposed, for the planner: pass the base to `ci_gate.py changed` by an env var (for example `BASE_SHA`); the ticket says only `<base>` and no PR 1 workflow calls it.

## Unverified

- No test or script was run.
- The exact JSON of `toJSON(needs)` and git's rename default were not checked in current docs here.
- `docs/ci.md` was searched, not read in full.
