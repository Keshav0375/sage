# E2-T3 and E2-T4 CI check (origin/master, read-only)

Base: `git show origin/master:<path>`, `git grep ... origin/master`, `git ls-tree origin/master`, and GET `gh api` / `gh issue view` only.

## (1) Files on origin/master under .github/workflows/, .github/scripts/, tests/ci/
answer: Only `ci.yml`, `epic-flow.yml`, `pr-ticket.yml`, `epic_flow.py`, and `tests/ci/` with `test_check_no_skips.py`, `test_check_pg_major.py`, `test_ci_workflow.py`, `test_epic_flow.py`. None of the files E2-T3 marks new exist (ci-backend.yml, ci-security.yml, ci-compose.yml, ci_gate.py, branch_rules.py, test_workflow_rules.py, test_branch_rules.py).
evidence: `git ls-tree -r --name-only origin/master .github/ tests/ci/` lists the files above; `git cat-file -e origin/master:<path>` returns missing for each new file.

## (2) ci.yml (origin/master)
answer: Triggers are `pull_request` and `push`, both on branches `[main, master]` (no paths filter). Jobs: `backend-static`, `backend-unit`, `backend-integration`, `compose`, `pip-audit`, `gitleaks`, `trivy`. No job has a `name:`, so the shown name is the job id. No `needs:` anywhere and no `if:`. Top-level `permissions: contents: read` and a concurrency group. Job env keys (names only):
- backend-static: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL
- backend-unit: ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL
- backend-integration: DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, FA_OWNER_PASSWORD, FA_APP_PASSWORD, FA_WORKER_PASSWORD, FA_EVAL_PASSWORD, DB_POOL_SIZE, DB_STATEMENT_TIMEOUT_MS, ANTHROPIC_API_KEY, ANTHROPIC_BASE_URL, KAFKA_BOOTSTRAP, REQUIRE_SERVICES
- compose: COMPOSE_PROJECT_NAME, COMPOSE_FILE (teardown step env: DB_USER, DB_PASSWORD, FA_OWNER_PASSWORD, FA_APP_PASSWORD, FA_WORKER_PASSWORD, FA_EVAL_PASSWORD, ANTHROPIC_API_KEY)
- pip-audit, gitleaks, trivy: no job env
- Top-level env: PYTHON_VERSION, POETRY_VERSION, POETRY_PLUGIN_EXPORT_VERSION, PIP_AUDIT_VERSION, GITLEAKS_VERSION, GITLEAKS_SHA256, TRIVY_VERSION, TRIVY_SHA256

Pinning: every `actions/checkout` and `actions/setup-python` in ci.yml is pinned to a full SHA with a tag comment.
evidence: `.github/workflows/ci.yml:3-7` "on: pull_request: branches: [main, master] push: branches: [main, master]"; `ci.yml:10-11` "permissions: contents: read"; `ci.yml:52` "uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2"; `ci.yml:55` "uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0"; `ci.yml:177-181` FA_*_PASSWORD env lines.

## (3) tests/ci/test_ci_workflow.py
answer: Classes and tests are `WorkflowPolicyTest` (plus the module's helpers). Yes, both `WorkflowPolicyTest::test_every_job_is_present` and `WorkflowPolicyTest::test_top_level_permissions_are_read_only` exist. The file reads `ci.yml` by name.
evidence: `tests/ci/test_ci_workflow.py:17` "CI = (WORKFLOWS / "ci.yml").read_text()"; `:38` "class WorkflowPolicyTest(unittest.TestCase):"; `:43` "def test_top_level_permissions_are_read_only(self) -> None:"; `:51` "def test_every_job_is_present(self) -> None:". Other tests in the class: triggers, concurrency, timeout, pin, lock files, no dev extra, eval gate gone, static/unit/integration jobs, postgres image, password expression, no secrets context, security jobs, gitleaks config, trivy ignore expiry, compose teardown (lines 39-173).

## (4) ci.yml references
answer: `check_pg_major.sh` default workflow is `.github/workflows/ci.yml`. `check_no_litellm.sh` allowlists `.github/workflows/ci.yml` and `backend/tests/test_check_no_litellm.py` names `.github/workflows/ci.yml` in a fixture. Every other `ci.yml` mention: `docs/ci.md:3` and `docs/repo-layout.md:20`, `tests/ci/test_ci_workflow.py:1,17,34`, `tests/ci/test_check_pg_major.py:41` (fixture name `ci.yml`), `scripts/check_no_litellm.sh:10` (comment).
evidence: `scripts/check_pg_major.sh:20` "CHECK_WORKFLOW_FILE="${CHECK_WORKFLOW_FILE:-.github/workflows/ci.yml}""; `scripts/check_no_litellm.sh:15` "'.github/workflows/ci.yml'"; `backend/tests/test_check_no_litellm.py:70` "".github/workflows/ci.yml": "LiteLLM\n","; `docs/ci.md:3` "Workflow: `.github/workflows/ci.yml` (name `CI`)."; `docs/repo-layout.md:20` ".github/workflows/ci.yml, .gitleaks.toml, ..."

## (5) .github/scripts/epic_flow.py
answer: `ORDER` has 9 entries, not 10: `[1, 356, 355, 361, 357, 358, 359, 354, 360]`. The last entry is 360 (E8). E9 (525) is not in it. There is no `Ticket type` and no label code (`git grep -nE 'Ticket type|label'` over `.github/scripts` and `tests/ci` gives no match). Merging one PR does not close the ticket issue by keyword: `pr_targets` says PRs into master "neither link nor close issues, so the script moves them", and for a merged PR it sets the ticket status to "Dev complete". `tests/ci/test_epic_flow.py` exists; its only class is `TicketMoves` with 8 tests and no E9-order or ticket-type test.
evidence: `.github/scripts/epic_flow.py:5-6` "# Epic issue numbers in work order." / "ORDER = [1, 356, 355, 361, 357, 358, 359, 354, 360]  # E0 to E8"; `epic_flow.py:19-20` "PRs into a non-default branch (master) neither link nor close issues, so the" / "script moves them: PR opened -> In progress, PR merged -> Dev complete."; `epic_flow.py:49` ISSUE_REF regex (close/fix/resolve/refs #n); `tests/ci/test_epic_flow.py:18` "class TicketMoves(unittest.TestCase):" with tests `test_first_ready_ticket_in_queue_order_starts` through `test_ready_ticket_of_another_epic_does_not_start` (lines 19-40).

## (6) pr-ticket.yml
answer: Title rule: the title must match `^\[Fin-E[0-9]+T[0-9]{2}\] .+`. A second PR titled `[Fin-E2T03] ...` would pass, since `E2` is one digit and `T03` matches `T[0-9]{2}`. The file has no `concurrency:` group.
evidence: `.github/workflows/pr-ticket.yml:3` "# PRs into master: the title must start with the ticket key, e.g. "[Fin-E16T03] Add RLS policies"."; `pr-ticket.yml:24` "if ! printf '%s' "$TITLE" | grep -Eq '^\[Fin-E[0-9]+T[0-9]{2}\] .+'; then"; no `concurrency` key in the file (lines 1-34 read). Also `epic-flow.yml:25` "uses: actions/checkout@v4" (not SHA-pinned).

## (7) backend/pyproject.toml and locks
answer: `pytest-cov = "7.1.0"` is in the dev group. `diff-cover` is absent. No `[tool.coverage]` table. Markers are `unit`, `integration`, `live`. A root `poetry.lock` exists beside `backend/poetry.lock`.
evidence: `backend/pyproject.toml:35` "pytest-cov = "7.1.0""; `pyproject.toml:64-70` "[tool.pytest.ini_options]" with markers "unit: ...", "integration: needs running services (Postgres, Kafka); ...", "live: calls a real external API (Anthropic); ..."; `git ls-tree --name-only origin/master` shows `poetry.lock`; `git cat-file -e origin/master:backend/poetry.lock` exists.

## (8) Imports
answer: Only `backend/src/main.py` imports `src.api` (`src.api.probes`). The test `backend/tests/test_probes.py` also imports it. No `src` file imports `src.cache`. Inside `src/retrieval/`, the imports are only of `src.retrieval.*` (`embeddings.py`, `gate.py`, `rerank.py`, `retriever.py`). `rerank.py` imports `VoyageClient` from `embeddings`, so the Voyage code that E2 removes is present. No `llm_gateway` or `chat_pipeline` package exists yet, so the E2-T3 rule has nothing to break on the import check.
evidence: `backend/src/main.py:117` "from src.api.probes import router as probes_router"; `backend/tests/test_probes.py:15` "from src.api import probes"; `backend/src/retrieval/rerank.py:12` "from src.retrieval.embeddings import RerankUnavailable, VoyageClient".

## (9) GitHub settings (GET)
answer: `master` protection: required checks are `compose`, `ticket-title`, `backend-static`, `backend-unit`, `backend-integration`, `pip-audit`, `gitleaks`, `trivy`; `strict: false`; `enforce_admins.enabled: false`; no `required_pull_request_reviews` key in the response. `main` is not protected (404). Repo: `allow_auto_merge: true`, `delete_branch_on_merge: true`, `private: false`, permissions admin/maintain/push/triage/pull true.
evidence: `gh api repos/Keshav0375/FinAdvisor/branches/master/protection` output "required_status_checks":{"strict":false,"contexts":["compose","ticket-title","backend-static","backend-unit","backend-integration","pip-audit","gitleaks","trivy"]} and "enforce_admins":{"enabled":false}; `gh api repos/Keshav0375/FinAdvisor/branches/main/protection` output "{"message":"Branch not protected","status":"404"}"; `gh api repos/Keshav0375/FinAdvisor --jq ...` output `{"allow_auto_merge":true,"delete_branch_on_merge":true,"permissions":{"admin":true,"maintain":true,"pull":true,"push":true,"triage":true},"private":false}`.

## (10) Issue 525
answer: Issue 525 is the E9 epic by title: `[E9] End-to-end demo`, state OPEN.
evidence: `gh issue view 525 --repo Keshav0375/FinAdvisor --json number,title,state` output `{"number":525,"state":"OPEN","title":"[E9] End-to-end demo"}`.

## Files changed per ticket
E2-T3 (ticket says new or changed):
- .github/workflows/ci-backend.yml: MISSING on origin/master (new)
- .github/workflows/ci-security.yml: MISSING (new)
- .github/workflows/ci-compose.yml: MISSING (new)
- .github/workflows/ci.yml: EXISTS (deleted by ticket)
- .github/scripts/ci_gate.py: MISSING (new)
- .github/scripts/branch_rules.py: MISSING (new)
- backend/tests/unit/test_import_rules.py: MISSING (new)
- tests/ci/test_workflow_rules.py: MISSING (new)
- tests/ci/test_branch_rules.py: MISSING (new)
- tests/ci/test_ci_workflow.py: EXISTS (changed)
- tests/ci/test_check_pg_major.py: EXISTS (checked)
- scripts/check_pg_major.sh: EXISTS (changed, default line 20)
- scripts/check_no_litellm.sh: EXISTS (changed, allowlist line 15)
- backend/tests/test_check_no_litellm.py: EXISTS (changed)
- docs/ci.md: EXISTS (changed)
- docs/repo-layout.md: EXISTS (changed)
- .github/workflows/pr-ticket.yml: EXISTS (changed, concurrency group)
- .github/workflows/epic-flow.yml: EXISTS (changed, pin checkout)

E2-T4:
- backend/scripts/coverage_gate.sh: MISSING (new)
- backend/tests/unit/test_coverage_gate.py: MISSING (new)
- backend/pyproject.toml: EXISTS (changed: diff-cover, [tool.coverage] absent today)
- backend/poetry.lock: EXISTS (changed)
- .github/workflows/ci-backend.yml: MISSING (depends on E2-T3)
- .github/scripts/epic_flow.py: EXISTS (changed, ORDER has 9 entries, E9 not present)
- tests/ci/test_epic_flow.py: EXISTS (changed, no order or ticket-type test)
- docs/ci.md: EXISTS (changed)
- docs/repo-layout.md: EXISTS (changed)

## Not found
- `Ticket type` or a `label` code in `.github/scripts` or `tests/ci` on origin/master: `git grep -nE 'Ticket type|label' origin/master -- .github/scripts tests/ci` gave no match.
- `diff-cover` and `[tool.coverage]` in `backend/pyproject.toml`: searched with `git show origin/master:backend/pyproject.toml`, no match.
- Protection of `main`: 404 "Branch not protected".
- Local checkout was not used, per the brief.
