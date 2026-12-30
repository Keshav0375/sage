# E2-T3 plan

PR 1 only (D1). No `changes` job, no `needs: changes`, no path skip in any workflow. `ci_gate.py` still has `changed` and `results`, tested on samples.
Paths are relative to `context/.runtime/sde/worktrees/E2-T3/`. Base: `origin/master` = `dbd5246`.
**No step, test or command may run `branch_rules.py` against the real `gh`.**

## Criteria

All `tests/ci` tests are stdlib `unittest` methods inside a `TestCase` class (module-level functions are not found by `unittest discover`). "unit" below.

1. Three files, no `ci.yml`, present tests keep passing -> `tests/ci/test_ci_workflow.py::WorkflowPolicyTest::test_every_job_is_present`, `::test_top_level_permissions_are_read_only`, and the other 18 present names, unchanged (unit).
2. Gate needs and path filter -> `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`, `::test_no_workflow_path_filter` (unit).
3. Gate results and changed paths -> `tests/ci/test_workflow_rules.py::test_gate_results`, `::test_changed_paths` (unit; on the script, no workflow calls `changed` in PR 1).
4. Basics and deploy rule -> `tests/ci/test_workflow_rules.py::test_workflow_basics`, `::test_deploy_files_call_no_ingest_or_eval` (unit).
5. `tests/ci/test_workflow_rules.py::test_changes_job_name` (unit; text samples, no real `changes` job yet).
6. `tests/ci/test_workflow_rules.py::test_job_names_unique` (unit).
7. `backend/tests/unit/test_import_rules.py::test_import_rules`, `::test_bad_import_fails` (unit). "`backend-static` runs the file" -> `test_ci_workflow.py::test_static_job_runs_model_check_and_tooling`.
8. `tests/ci/test_ci_workflow.py::test_move_has_no_path_skip` (unit). The PR 2 half (`::test_work_jobs_need_changes`): after merge: D1, PR 2 opens only once the gates are required.
9. `tests/ci/test_branch_rules.py::test_payload_master`, `::test_payload_main_has_no_ticket_title`, `::test_required_checks_are_job_ids` with a stubbed `gh` (unit). Output of the real script run and both GETs: after merge: it changes a GitHub setting with the owner's `gh` login (D1).
10. `tests/ci/test_check_pg_major.py::RepoFilesTest::test_expected_major_file_holds_17`, `backend/tests/test_check_no_litellm.py::test_real_repo_is_clean` (unit), and `bash scripts/check_pg_major.sh` with the default workflow path against a real PG17 server (commands below; the CI step in `backend-integration` repeats it on the PR).

## Edits (in order)

Land the whole move in one commit, so no commit has red tests.

### Tests

1. `tests/ci/test_ci_workflow.py` (criteria 1, 7, 8). Keep all 20 test names and assertions.
   - Docstring line 1 names the three files.
   - Replace `CI` with `BACKEND`, `SECURITY`, `COMPOSE` (texts of `ci-backend.yml`, `ci-security.yml`, `ci-compose.yml`), `FILES = (BACKEND, SECURITY, COMPOSE)`, `ALL = "\n".join(FILES)`.
   - `MOVED_JOBS` = the present 7 ids; `GATES = ("backend-gate", "security-gate", "compose-gate")`; `JOBS = MOVED_JOBS + GATES`.
   - `job_block(name)`: search each text of `FILES` separately with the present regex, return the first hit, else `AssertionError` naming the three files. Never search `ALL` (the last job of a file would run into the next file's header).
   - Triggers, permissions, concurrency tests: loop over `FILES` with `subTest`. In the triggers test also `assertRegex(SECURITY, r'(?m)^  schedule:\n    - cron: "\d+ \d+ \* \* \d"')`.
   - `test_every_job_is_present`: also `assertFalse((WORKFLOWS / "ci.yml").exists())`.
   - `test_removed_v2_jobs_stay_out`, `test_every_uses_...`, `test_installs_come_from_lock_files` (negatives), `test_postgres_image_...`, `test_no_secrets_context_...`: use `ALL` (never `.github/workflows/*`, since `pr-ticket.yml` and `epic-flow.yml` use `secrets.`).
   - `test_security_jobs_...` lines 149-150: use `SECURITY`.
   - `test_static_job_...`: add `"tests/unit/test_import_rules.py"` to the command tuple.
   - New `test_move_has_no_path_skip`: for each of `MOVED_JOBS`, `assertNotRegex(job_block(name), r"(?m)^    (needs|if):")`; `assertNotRegex(ALL, r"(?m)^  changes:")`; `assertNotIn("needs.changes", ALL)`.

2. `tests/ci/test_workflow_rules.py` (new, criteria 2-6), class `WorkflowRulesTest`. Text checks only; each rule is a small function returning a list of problems, so it runs on real files and on bad samples.
   - `BASE_ENV = {k: os.environ[k] for k in ("PATH", "LD_LIBRARY_PATH") if k in os.environ}` is the base of every subprocess env (never the whole `os.environ`: CI has a real `GITHUB_OUTPUT`; `LD_LIBRARY_PATH` is what setup-python's interpreter may need).
   - `jobs(text) -> dict[str, str]`: take the text after `^jobs:\n`, split on `(?m)^  ([A-Za-z0-9_-]+):[ \t]*\n`.
   - `shown_name(job_id, block)`: `^    name:[ \t]*(.+?)[ \t]*$` with quotes stripped, else `job_id` (4 spaces exactly, so step names do not count).
   - Gated files = names matching `ci-*.yml` or `eval-smoke.yml`. Each real-file loop over them first asserts `{"ci-backend.yml", "ci-security.yml", "ci-compose.yml"} <= set(gated)`.
   - `test_gate_needs_all_jobs` / `gate_problems(text)`: exactly one job id ending `-gate`; its block has `^    if: always()$`, `^    needs: [..]$` (inline list) listing every other job of the file, `NEEDS: ${{ toJSON(needs) }}` and `ci_gate.py results`. Bad samples: one job left out of `needs`; no `if: always()`.
   - `test_no_workflow_path_filter` / `path_filter_problems(text)`: cut the `on:` block with `(?m)^on:.*(?:\n(?:[ \t#].*)?)*`; flag `^[ \t]+paths(-ignore)?:` in it. Gated real files pass. Bad samples: `paths:` and `paths-ignore:`.
   - `test_gate_results`: run `[sys.executable, ci_gate.py, "results"]` with `BASE_ENV | {"NEEDS": ...}`. Exit 0: all success (with and without `changes`); `changes` success `run=false` and the others `skipped`; a mix of success and skipped with `run=false`. Exit 1: `failure`; `cancelled`; `changes` failure; `skipped` with `run=true`; `skipped` with no `changes` job; `skipped` with `changes` success and no `run` output; `{}`; empty string; `NEEDS` unset; invalid JSON. Sample shape: `{"job": {"result": "success", "outputs": {}}}`.
   - `test_changed_paths`: temp repo (git with `-c user.email=t@t.invalid -c user.name=t -c commit.gpgsign=false`, env `BASE_ENV`); base commit holds `backend/moved.py`; `git update-ref refs/remotes/origin/master HEAD`. Per case: fresh branch from `origin/master`, change, commit, run `ci_gate.py changed` with `GITHUB_EVENT_NAME=pull_request`, `GITHUB_BASE_REF=master`, `GITHUB_OUTPUT=<temp file>`, `cwd=repo`.
     - `run=false`: `frontend/src/a.ts`; `docs/ci.md`; `docs/img.png`; `README.md`; `kong/README.md`; one case with `frontend/a.ts`, `docs/a.md`, `x.md` together.
     - `run=true`: `backend/a.py`; `backend/README.md`; `docs/contracts/api.json`; `docs/contracts/a.md`; `prompts/a.md`; `eval/a.jsonl`; `warehouse/a.sql`; `warehouse/a.md`; `.github/workflows/ci-backend.yml`; `docker-compose.yml`; `tools/x` (unknown); `docs/a.md` plus `backend/a.py`; `git mv backend/moved.py docs/moved.py`; an empty commit (`--allow-empty`).
     - `GITHUB_EVENT_NAME=push` and `=schedule` give `run=true`.
     - `GITHUB_BASE_REF=missing`: non-zero exit and no `run=` written.
   - `test_workflow_basics` / `basics_problems(filename, text)`, on every `*.yml`/`*.yaml` in `.github/workflows/` (assert the glob holds the three new files):
     - a top-level `permissions:` block exists; except for `pr-ticket.yml` (named exception) that block has no `write` value; `write-all` nowhere;
     - `(?m)^concurrency:\n  group: \S`;
     - every job block has `^    timeout-minutes:`;
     - every `uses:` value matches `^[\w./-]+@[0-9a-f]{40} # v\d+(\.\d+){1,2}$`.
     - Add `# shortcut: reusable-workflow call jobs (no timeout-minutes, local ./ uses) are not exempt; exempt them when E7 adds the first one`.
     - Bad samples, each from one good sample: no permissions; `contents: write`; no concurrency; a job with no timeout; `uses: actions/checkout@v4`.
   - `test_deploy_files_call_no_ingest_or_eval` / `deploy_problems(filename, text)`: strip comments (`(?m)(^|\s)#.*$`). A file named `deploy-*` or `_deploy*` must not name `(?<![\w-])(index|eval-run)\.yml`. `index.yml` and `eval-run.yml` must not name `(?<![\w-])(deploy-|_deploy)[\w-]*\.yml`. Add `# shortcut: matches file names only; a dispatch by workflow name is not seen`.
     - Bad: `deploy-x.yml` with `uses: ./.github/workflows/index.yml`; `_deploy.yml` with `gh workflow run eval-run.yml`; `index.yml` with `uses: ./.github/workflows/_deploy.yml`; `eval-run.yml` with `gh workflow run deploy-demo.yml`.
     - Good: `deploy-x.yml` calling `_deploy.yml`; `index.yml` naming a deploy file only in a comment. Real files: no problem.
   - `test_changes_job_name` / `changes_name_problems(filename, text)`: if a `changes` job exists, `shown_name` must equal `filename` stem without `ci-`, plus `-changes`. Good: `ci-backend.yml` + `backend-changes`; `eval-smoke.yml` + `eval-smoke-changes`. Bad: no `name:`; `name: changes`. Real gated files pass.
   - `test_job_names_unique` / `duplicate_names(texts)` over all workflow files. Bad: two samples with the same shown name (one by job id, one by `name:`).

3. `tests/ci/test_branch_rules.py` (new, criterion 9), class `BranchRulesTest`.
   - Stub `gh` in a temp dir, `chmod +x`, shebang `#!{sys.executable}`. It appends `{"argv", "stdin"}` as a JSON line to `$GH_LOG` (stdin only when `--input` is in argv). A `PUT` echoes stdin and exits 0. A GET reads `$GH_REPLIES[<branch>]` (`{"body", "error"?}`; branch = `argv[2].split("/")[-2]`), prints the body, and with `error` prints it to stderr and exits 1.
   - Run `[sys.executable, ".github/scripts/branch_rules.py"]` with `BASE_ENV | {"PATH": <stub dir only>, "GH_LOG", "GH_REPLIES"}`, so the real `gh` cannot be found.
   - Default `master` reply: the GET JSON of 2026-12-30 (no URL fields needed) with `strict: true` and `required_conversation_resolution.enabled: true`, to prove both are kept. Default `main` reply: error `gh: Branch not protected (HTTP 404)`.
   - `test_payload_master`: the PUT argv is `["api", "--method", "PUT", "repos/Keshav0375/FinAdvisor/branches/master/protection", "--input", "-"]` and the body equals exactly:
     `{"required_status_checks": {"strict": True, "contexts": ["ticket-title","backend-gate","security-gate","compose-gate"]}, "enforce_admins": True, "required_pull_request_reviews": {"required_approving_review_count": 0}, "restrictions": None, "allow_force_pushes": False, "allow_deletions": False, "required_linear_history": False, "block_creations": False, "required_conversation_resolution": True, "lock_branch": False, "allow_fork_syncing": False}`
   - `test_payload_main_has_no_ticket_title`: contexts are the three gates, `strict` False, `enforce_admins` True, approvals 0.
   - `test_unexpected_get_stops_before_any_put` (safety, extra): `main` GET answers `gh: Server Error (HTTP 500)`, and separately `master` GET holds `restrictions: {...}`: non-zero exit and no PUT in the log.
   - `test_required_checks_are_job_ids`: import the script as `test_epic_flow.py:7-12` does (with `sys.dont_write_bytecode = True` around `exec_module`); each `REQUIRED_CHECKS` entry is a job id in some `.github/workflows/*.yml` and that job has no `^    name:`.

4. `backend/tests/unit/test_import_rules.py` (new, criterion 7). Style of `unit/test_retrieval_static.py`; `from __future__ import annotations`; stdlib only; `BACKEND = Path(__file__).parents[2]`; ruff line length 100.
   - `_imports(root) -> Iterator[tuple[str, int, str]]`: `ast.walk` of every `root/"src"` `*.py`, yielding (posix path relative to root, line, target). `import a.b` -> `a.b`; `from M import n` -> `M.n` per alias; relative: `pkg = rel.with_suffix("").parts[:-1]`, `base = pkg[:len(pkg) - level + 1]`, `M = ".".join([*base, *([module] if module else [])])`.
   - `_within(target, package)`: equal, or starts with `package + "."`.
   - `_scan(root) -> list[str]`: sorted `path:line` breaking: R1 target in `src.api` and the file is neither `src/main.py` nor under `src/api/`; R2/R3 for `(llm_gateway, retrieval)` and `(retrieval, llm_gateway)`: a file under `src/<own>/` has a target in `src.chat_pipeline`, or in `src.<other>` but not within `src.<other>.interfaces` or `.types`.
   - `# shortcut: string imports are not followed; add them if src gains an importlib call`.
   - `test_import_rules`: first assert `("src/main.py", "src.api.probes.router")` is among the scanned pairs (the scan sees something), then `_scan(BACKEND) == []`.
   - `test_bad_import_fails(tmp_path)`: plant, then assert `_scan(tmp_path)` equals the exact sorted bad list.
     - Bad: `src/chat_pipeline/pipeline.py` `from src import api`; `src/llm_gateway/gateway.py` `from ..chat_pipeline import sse` under `if TYPE_CHECKING:`; `src/llm_gateway/parser.py` `from src.retrieval.gate import gate`; `src/retrieval/gate.py` `import src.chat_pipeline.pipeline` inside a function; `src/retrieval/rerank.py` `from src.llm_gateway.transport import KongTransport`.
     - Good: `src/main.py` `from src.api.probes import router`; `src/api/chat.py` `from . import probes`; `src/retrieval/embeddings.py` `from src.llm_gateway.types import GatewayRequest`; `src/llm_gateway/types.py` `from src.retrieval import interfaces`.

5. `backend/tests/test_check_no_litellm.py:70`: `".github/workflows/ci.yml"` -> `".github/workflows/ci-backend.yml"` (criterion 10).

### Scripts (stdlib only; they import nothing local; no `.pyc` may be left under `.github/`)

6. `.github/scripts/ci_gate.py` (new, criteria 2, 3).
   - `BACKEND = ("backend/", "docs/contracts/", "prompts/", "eval/", "warehouse/")`.
   - `needs_run(paths: list[str]) -> bool`: `not paths or any(p.startswith(BACKEND) or not (p.startswith(("frontend/", "docs/")) or p.endswith(".md")) for p in paths)`.
   - `changed(env) -> None`: `run = True`; only when `env.get("GITHUB_EVENT_NAME") == "pull_request"`, run `["git", "diff", "--name-only", "--no-renames", "-z", f"origin/{env['GITHUB_BASE_REF']}...HEAD"]` with `stdout=PIPE, text=True, check=True` (stderr stays visible), split on `"\0"`, drop empties, `needs_run`. Append `run=true|false\n` to `env["GITHUB_OUTPUT"]`.
   - `results(env) -> bool`: `needs = json.loads(env.get("NEEDS") or "{}")`; `changes = needs.get("changes")`; if present and `changes["result"] != "success"` -> False. `may_skip = bool(changes) and changes.get("outputs", {}).get("run") == "false"`. True only when there is at least one other job and each is `success`, or `skipped` while `may_skip`. Print `<job>: <result>` for each job that fails the gate.
   - `main(argv) -> int`: `["changed"]` -> 0; `["results"]` -> 0 or 1; anything else -> usage on stderr, 2. `sys.exit(main(sys.argv[1:]))` under `__main__`.

7. `.github/scripts/branch_rules.py` (new, criterion 9).
   - `REPO = "Keshav0375/FinAdvisor"`; `REQUIRED_CHECKS = ("ticket-title", "backend-gate", "security-gate", "compose-gate")`; comment: "later gates are added here; `main` leaves out ticket-title because pr-ticket.yml runs only for PRs into master".
   - `present(branch) -> dict`: `gh api repos/{REPO}/branches/{branch}/protection` (`subprocess.run`, argument list, captured). Exit 0 -> parsed JSON. `"Branch not protected (HTTP 404)" in stderr` -> `{}`. Anything else -> `sys.exit` with the stderr.
   - `payload(branch, current) -> dict`: `sys.exit` if `current.get("restrictions")`. Fields: `required_status_checks = {"strict": (current.get("required_status_checks") or {}).get("strict", False), "contexts": [REQUIRED_CHECKS, without "ticket-title" unless branch == "master"]}`; `enforce_admins: True`; `required_pull_request_reviews = {"required_approving_review_count": 0}` plus `dismiss_stale_reviews`, `require_code_owner_reviews`, `require_last_push_approval` copied when present; `restrictions: None`; `allow_force_pushes: False`; `allow_deletions: False`; `required_linear_history`, `block_creations`, `required_conversation_resolution`, `lock_branch`, `allow_fork_syncing` = `(current.get(k) or {}).get("enabled", False)`.
   - `main()`: build **both** payloads first (all GETs), then per branch `gh api --method PUT <path> --input -` with the JSON on stdin; non-zero -> `sys.exit` with stderr; print `"<branch>: <response>"`. Runs only under `if __name__ == "__main__":`. Docstring says: run by hand with the owner's `gh` login.

### Workflows

8. `.github/workflows/ci-backend.yml` (new, criteria 1, 7).
   - Header, in this order: `name: ci-backend`; the `on:` block of `ci.yml:3-7`; `permissions:` (`ci.yml:9-11`, comment without the deploy/WIF clause); `concurrency:` (`ci.yml:13-16`, unchanged); `env:` with the comment of line 19, `PYTHON_VERSION: "3.12"`, `POETRY_VERSION: "2.1.2"`.
   - Jobs: copy the blocks `ci.yml:32-238` byte for byte (`backend-static`, `backend-unit`, `backend-integration`).
   - Append as the last step of `backend-static` (after "CI scripts and workflow policy tests", one blank line):
     ```yaml
           - name: Import borders (arch 17.2)
             run: poetry run pytest tests/unit/test_import_rules.py -q
     ```
   - Then the gate (no comment above the `backend-gate:` key, no `name:`):
     ```yaml
       backend-gate:
         if: always()
         needs: [backend-static, backend-unit, backend-integration]
         runs-on: ubuntu-24.04
         timeout-minutes: 5
         steps:
           - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2

           - name: Gate
             env:
               NEEDS: ${{ toJSON(needs) }}
             run: python3 .github/scripts/ci_gate.py results
     ```

9. `.github/workflows/ci-security.yml` (new, criterion 1). `name: ci-security`; same `on:` plus directly after `push:`'s `branches` line `  schedule:` / `    - cron: "0 6 * * 1"`; same `permissions` and `concurrency`; `env:` = `PYTHON_VERSION`, `POETRY_VERSION` and `ci.yml:22-29` byte for byte (comment and six values). Jobs: `ci.yml:272-346` byte for byte (`pip-audit` with its comment and both `--ignore-vuln` ids, `gitleaks`, `trivy`), then `security-gate`, same shape as above, `needs: [pip-audit, gitleaks, trivy]`.

10. `.github/workflows/ci-compose.yml` (new, criterion 1). `name: ci-compose`; same `on:`, `permissions`, `concurrency`; no top-level `env`. Job: `ci.yml:240-270` byte for byte, then `compose-gate`, `needs: [compose]`.

11. Delete `.github/workflows/ci.yml` (`git rm`).

12. `.github/workflows/epic-flow.yml:25`: `- uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2`. Nothing else (criterion 4).

13. `.github/workflows/pr-ticket.yml`: after the `permissions:` block add, nothing else (criterion 4):
    ```yaml
    concurrency:
      group: pr-ticket-${{ github.event.pull_request.number }}
      cancel-in-progress: true
    ```

14. `scripts/check_pg_major.sh:11,20`: `.github/workflows/ci.yml` -> `.github/workflows/ci-backend.yml` (criterion 10).

15. `scripts/check_no_litellm.sh`: line 10 comment `ci.yml` -> `ci-backend.yml`; line 15 allowlist `'.github/workflows/ci-backend.yml'`. The other two new workflows, the scripts, tests and docs must not contain the word.

### Docs

16. `docs/ci.md`. Do not write the gateway product name or the string `ci.yml`.
    - Intro (lines 1-9): three workflows (`ci-backend`, `ci-security`, `ci-compose`), each on PR and push to `main`/`master`, `ci-security` also weekly; no path filter; each ends in one gate check. Keep the token, pin and no-secret sentences. Replace line 9 with a pointer to the new section.
    - Jobs table: add a Workflow column and rows `backend-gate`, `security-gate`, `compose-gate` (`ci_gate.py results`: passes only if every job of the file succeeded). `backend-static` row adds the import border test. `env` text (lines 23-25, 42): each workflow holds its own `env`.
    - Security jobs heading text: they live in `ci-security.yml`.
    - Scripts: add `.github/scripts/ci_gate.py` (`results` used by the gates; `changed` is not used by any workflow until the path skip lands) and `.github/scripts/branch_rules.py`; `tests/ci` also holds the workflow rule and branch rule tests.
    - Line 80 "`CI` run" -> "workflow run"; line 114: measure a green run of each of the three workflows, the gate time is the slowest. Keep the result tables (history).
    - New section `## Gates and branch rules`, with these facts:
      - Required checks: `ticket-title`, `backend-gate`, `security-gate`, `compose-gate`; `main` has no `ticket-title`. Pull request required with 0 approvals, administrators included, no force push, no deletion. Until the owner runs the script, the old job names stay required and still report.
      - Owner step, once, after the merge and a green run of the three gates:
        ```
        python3 .github/scripts/branch_rules.py
        gh api repos/Keshav0375/FinAdvisor/branches/master/protection
        gh api repos/Keshav0375/FinAdvisor/branches/main/protection
        ```
        Later gates are added to `REQUIRED_CHECKS` and the script is run again, until E7-T4 takes the rules over.
      - "Once the rules are on, a pull request into `main` can merge only if the three new workflow files are part of its merge result, because `main` still has the old workflow and administrators cannot bypass. A pull request from `master` brings them. Open pull requests update from `master` first. Direct pushes to `master` and `main` are rejected."
      - "GitHub runs `schedule` only on the default branch, `main`. The weekly security scan stays inactive until `ci-security.yml` is on `main`, and then scans `main`."

17. `docs/repo-layout.md`: line 20 -> the three workflow files, `.github/scripts/ci_gate.py`, `branch_rules.py`, `.gitleaks.toml`, `.trivyignore`, `ci/pg_major` | "PR gates, one workflow per job with one gate check each, and the branch rules script (E0-T13, E0-T14, E2-T3)."; line 23 "workflow" -> "workflows".

### Every `ci.yml` reference (research table)

| File | Verdict |
|---|---|
| `backend/tests/test_check_no_litellm.py:70` | change (edit 5) |
| `docs/ci.md:3` | change (edit 16; also workflow name `CI` at 80, 114) |
| `docs/repo-layout.md:20` | change (edit 17) |
| `scripts/check_no_litellm.sh:10,15` | change (edit 15) |
| `scripts/check_pg_major.sh:11,20` | change (edit 14) |
| `tests/ci/test_check_pg_major.py:41` | keep: temp file name passed by `CHECK_WORKFLOW_FILE` |
| `tests/ci/test_ci_workflow.py:1,17,34` | change (edit 1) |

`README.md`, `CLAUDE.md`, `Makefile`, `.github/scripts/epic_flow.py:5`: keep (generic "CI" or another workflow).

## Also touched

- Env files, compose, Dockerfiles, Kong, `Settings`, dependencies, `backend/src/**`: no change.
- Pinned test list: `JOBS` in `test_ci_workflow.py` (edit 1). `test_service_gate.py` counts integration tests only: no change.
- Callers of changed names: `job_block` and `CI` are used only inside `test_ci_workflow.py`; `check_pg_major.sh` default is used by the `backend-integration` step; `check_no_litellm.sh` by `backend-static` and its test.
- **PR text (for the executor).** `ship.py` writes a fixed PR body, so once it has opened the PR, append this with `gh pr edit <url> --body-file <file>` (keep the existing body; works after auto-merge too), and write the same as `follow-ups/E2-T3-branch-rules-and-path-skip.md` (human only for the script run; PR 2 is a story in E2):
  - Owner command and the three lines of edit 16, run only after the three gates ran green. Order: merge, run the script, save its output and both GETs, then PR 2 (`changes` job, path skip, `test_work_jobs_need_changes`).
  - Protection before the first run (read 2026-12-30). `master`: `{"required_status_checks":{"strict":false,"contexts":["compose","ticket-title","backend-static","backend-unit","backend-integration","pip-audit","gitleaks","trivy"]},"enforce_admins":false,"required_signatures":false,"required_linear_history":false,"allow_force_pushes":false,"allow_deletions":false,"block_creations":false,"required_conversation_resolution":false,"lock_branch":false,"allow_fork_syncing":false}` (booleans are the `.enabled` values; no review rule, no restrictions). `main`: not protected (404). Rulesets: none.
  - The `main` warning and the weekly-scan sentence of edit 16.

## Commands to prove it

`W="python3 /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T3"` (Bash `timeout: 600000`; exit 3 = run again). Run after `git add -A`.

```
$W -- python3 -m unittest discover -s tests/ci -p "test_*.py" -v
$W -- bash -c 'cd backend && poetry run pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py -q'
$W -- bash -c 'cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/'
$W -- make test-unit
$W --slot integration -- make test-integration
$W --slot integration -- bash -c 'make deps-up && set -a && . "$ENV_FILE" && set +a && bash scripts/check_pg_major.sh; rc=$?; make deps-down; exit $rc'
$W -- bash -c 'set -a && . ./.env.integration && set +a && cd backend && poetry run python -m src.model_lifecycle && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py'
$W -- bash scripts/check_no_litellm.sh
$W -- actionlint
$W -- git grep -n 'ci\.yml'
$W -- git status --porcelain --ignored .github
```

Expected: `git grep` shows only `tests/ci/test_check_pg_major.py:41` and the `ci.yml`-is-gone assertion in `test_ci_workflow.py`; no `__pycache__` under `.github`. `actionlint` may report only findings that it also reports for the old `ci.yml` on `origin/master`.

**Moved jobs are unchanged** (steps, env, services, pins). Save as `<scratchpad>/compare_jobs.py` (not committed) and run `$W -- python3 <scratchpad>/compare_jobs.py`; exit 0 required. Its output goes into the test report.

```python
import re, subprocess, sys

def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout

def jobs(text):
    parts = re.split(r"(?m)^  ([a-z][a-z0-9-]*):\n", text.split("\njobs:\n", 1)[1])
    return {k: v.rstrip() for k, v in zip(parts[1::2], parts[2::2])}

def env(text):
    return dict(re.findall(r"(?m)^  ([A-Z0-9_]+): (.+)$", text.split("\njobs:\n", 1)[0]))

base = git("merge-base", "origin/master", "HEAD").strip()
old = git("show", f"{base}:.github/workflows/ci.yml")
new = [open(f".github/workflows/ci-{n}.yml").read() for n in ("backend", "security", "compose")]
got = {k: v for text in new for k, v in jobs(text).items()}
step = ("\n\n      - name: Import borders (arch 17.2)\n"
        "        run: poetry run pytest tests/unit/test_import_rules.py -q")
got["backend-static"] = got["backend-static"].replace(step, "", 1)
bad = [job for job, block in jobs(old).items() if got.get(job) != block]
seen = {}
for text in new:
    for key, value in env(text).items():
        bad += [] if env(old).get(key) == value else [f"env {key}"]
        seen[key] = value
bad += [] if seen == env(old) else ["env set"]
sys.exit(f"changed: {bad}" if bad else print(f"unchanged: {len(jobs(old))} jobs, {len(seen)} env values"))
```

Proven only by the PR's own CI run (before merge): the check names `backend-gate`, `security-gate`, `compose-gate` appear and are green; the `compose`, `pip-audit`, `gitleaks`, `trivy` jobs run (not repeated locally: no compose, Dockerfile, lockfile or `backend/src` change).

## Out of scope

`changes` job, path skip, `test_work_jobs_need_changes` (PR 2); coverage gate (E2-T4); `ci-kong.yml`, `ci-frontend.yml`, `eval-smoke.yml`, `ci-infra.yml`, deploy/index/eval workflows; `terraform/github`, rulesets (E7-T4); any change to `pr-ticket.yml` permissions; running `branch_rules.py`.

## Decisions

- Research decisions 1-9 (research.md) stand: classic protection by PUT, `contexts` only, `main` `strict: false`, `pr-ticket.yml` keeps write permissions, base `origin/$GITHUB_BASE_REF`, `--no-renames -z` and empty diff = run, weekly cron is an ASSUMPTION, no string-import check, `retrieval` uses a `Protocol` later.
- Read-only rule checks the top-level `permissions` only: later deploy jobs need job-level `id-token: write`.
- The `paths` rule applies to the gated files only (`ci-*.yml`, `eval-smoke.yml`): a later push-only workflow may filter paths.
- `results` with a missing `run` output passes when every job succeeded and fails on any `skipped` (ticket wording).
- `branch_rules.py` does both GETs before the first PUT, so a failed read changes nothing. One extra test covers this.
- The import step is last in `backend-static`, so the moved block stays a prefix of the new one.
- The deploy rule also covers the reverse direction (arch 14.3.1 point 8).
