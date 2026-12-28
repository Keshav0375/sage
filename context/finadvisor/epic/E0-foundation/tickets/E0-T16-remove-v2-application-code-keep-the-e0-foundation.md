---
key: "E0-T16"
title: "Remove v2 application code from master; keep the E0 foundation"
type: "story"
epic: "E0"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E0-T3","E0-T5","E0-T8","E0-T9","E0-T11","E0-T13","E0-T14","E0-T15"]
arch_refs: ["deep-dive/00-as-built-baseline.md#3-containers-and-components","deep-dive/00-as-built-baseline.md#13-gap-register","deep-dive/11-tech-stack.md#111-runtime-and-application","deep-dive/11-tech-stack.md#115-compute-network-iac-delivery","deep-dive/11-tech-stack.md#117-rejected-or-retired-history-not-current","deep-dive/14-delivery-workflows.md#143-pr-ci-d17","deep-dive/14-delivery-workflows.md#1412-superseded-v2-gcp","decision-logs.md#adr-053"]
issue: {"repo":"Keshav0375/FinAdvisor","number":458,"id":7145957525,"node_id":"I_kwDOSfd6OM8AAAABqe6olQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/458"}
branch: null
pr: "https://github.com/Keshav0375/FinAdvisor/pull/459"
updated: "2026-12-21"
---

## Summary
Delete the v2 application code, frontend, gateway, GCP terraform, spikes and data from `master` so E1 starts from the E0 foundation only (CI, config, probes, migrations, tracing wrapper, test helpers, compose, image), with CI still green.

## Description
Keshav decided (2026-12-20) to clean `master` and restart real work at E1. v2 code is superseded by v3 (`11-tech-stack.md` section 11.7 "Rejected or retired", `14-delivery-workflows.md` section 14.12 "Superseded (v2, GCP)", ADR-053). The v2 files stay in git history; nothing is archived on a branch. This is a deletion plus the minimum edits so kept code no longer imports or configures deleted parts. No new features.

Work in the local clone `/Users/keshav/Projects/FinAdvisor` on a feature branch off `master`. Do not use git worktrees.

### KEEP (paths on `master` today unless noted)
| Path / glob | Why |
|---|---|
| `.github/**` (`ci.yml`, `epic-flow.yml`, `pr-ticket.yml`, `scripts/epic_flow.py`) | CI, board flow, scanners (E0-T13, T14); 14.3 |
| `tests/ci/**`, `tests/compose/check_compose.sh` | CI self-tests and compose acceptance (E0-T11, T13) |
| `scripts/check_no_litellm.sh`, `scripts/check_no_skips.sh`, `scripts/check_pg_major.sh`, `ci/pg_major` | guards run by `backend-static` / `backend-integration` |
| `backend/src/{__init__,config,errors,main,entrypoint,model_lifecycle}.py` | typed config (T3), model check (T4), app factory |
| `backend/src/api/{__init__,probes}.py` | `/healthz` and `/readyz` (T5) |
| `backend/src/db/{__init__,session,migration_guard}.py` | engine and migration guard (T9) |
| `backend/src/observability/**` | logging and Langfuse SDK 5.x wrapper (T8) |
| `backend/src/pii/**` | `observability/tracing.py` imports `pii.fallback.RegexRedactor` (redaction before export); E1/E4 own PII later |
| `backend/migrations/**`, `backend/alembic.ini`, `backend/db/schema.sql` | Alembic + 0001 baseline (T9) |
| `backend/tests/{__init__,conftest}.py`, `backend/tests/helpers/**`, `backend/tests/integration/**`, `backend/tests/stubs/**`, `backend/tests/docker/**`, `backend/tests/fixtures/cassettes/**` | test helpers (T15) |
| `backend/tests/test_{check_no_litellm,entrypoint,langfuse_stub,lifespan,logging,migration_guard,migrations,model_lifecycle,no_hardcoded_models,probes,probes_integration,service_gate,settings,tracing}.py` | tests of kept code (edit only where they import deleted code) |
| `backend/{Dockerfile,.dockerignore,pyproject.toml,poetry.lock,ruff.toml}`, `pyproject.toml`, `poetry.lock` | image and lockfile installs (T2, T13). Dependencies are not pruned here. |
| `docker-compose.yml`, `docker-compose.override.yml`, `Makefile`, `.env.example`, `.env.integration` | compose with healthchecks (T11), test targets (T12) |
| `.gitleaks.toml`, `.trivyignore`, `.gitignore`, `LICENSE`, `CLAUDE.md`, `.claude/settings.json` | scanners (T14), repo hygiene |
| `docs/ci.md`, `docs/testing.md` | CI and test docs (edit to remove dead references) |
| `README.md` | rewritten to the v3 foundation (short) |
| `docs/repo-layout.md` (new) | what stays and why |

### DELETE
| Path / glob | Why |
|---|---|
| `backend/src/agent/**`, `backend/src/retrieval/**`, `backend/src/auth/**`, `backend/src/lifecycle/**` | v2 orchestrator, tools, retrieval, mock-JWT auth, BigQuery probe. E1 rebuilds retrieval, JWT and principal; E2 the gateway |
| `backend/src/api/{chat,schemas,health,router}.py`, `backend/src/cli.py`, `backend/src/dependencies.py` | v2 chat SSE, `/api/me` (imports auth), v2 DI wiring, ingest CLI |
| `backend/src/db/{models,rls}.py` | v2 ORM and mock-claims RLS; E1 rebuilds schema and RLS (05, 05-1) |
| `backend/scripts/**` | ingest, corpus generator, eval runner and spikes for v2 / GCP |
| `backend/tests/test_{agent,armor_cost,auth,bigquery_time_travel_live,bq_probe,cellar_samples,chat_stream,cli,ecfr_samples,embeddings,escalate,eval_runner,fca_api_spike,integration,lookup_factsheet,lookup_suitability,pii,rls,rls_context,rls_e2e,search_kb,spike_bigquery_time_travel,spike_cloud_sql_backups,spike_langfuse_delete,spike_langfuse_v5,tool_registry}.py` | tests of deleted code |
| `backend/tests/fixtures/{bigquery,cellar,cloud_sql,ecfr,fca_api}/**` | v2 spike fixtures |
| `frontend/**` | Next.js/Vite v2 UI; E3 rebuilds the SPA |
| `tools/**` (`tools/stub-chat-api`) | v2 gateway stub |
| `terraform/**`, `tests/terraform/**`, `scripts/check_no_nat.sh` | GCP IaC; v3 is AWS (E7) |
| `spikes/**`, `docs/spikes/**` | v2 spikes |
| `data/**` (`data/corpus`, `data/eval`, `data/seed`) | v2 synthetic corpus, eval set and mock users; v3 uses a real public corpus and E5 builds evals |
| `.claude/agents/**`, `.claude/commands/**`, `.claude/settings.local.json`, `CLAUDE.local.md` | v2 project agents and commands; local files must not be tracked |
| `docs/adr/**`, `docs/demo_script.md`, `docs/threat_model.md` | v2 copies; the binding ADRs live in sage `decision-logs.md` |
| `architecture.md`, `mvp.md`, `TODO.md`, `Story-Reports/**` | v2 plans and reports |

Counts on `origin/master` at 2026-12-20: 399 tracked files; 309 deleted, 90 kept (plus the new `docs/repo-layout.md`). Check with `git ls-tree -r --name-only origin/master`.

### Borderline decisions
- **Frontend image and vitest (E0-T10):** deleted with `frontend/**`. E3 rebuilds the SPA and re-adds its own test runner and image (`11-tech-stack.md#111-runtime-and-application`). The `trivy` job keeps scanning the backend image only.
- **`backend/src/pii/**`:** kept. `observability/tracing.py` imports `RegexRedactor`; removing it would break the E0-T8 wrapper.
- **`src/auth` and `/api/me`:** deleted. The `/api` router only held v2 chat and `/me`; mock JWT is replaced by E1 JWT + principal. `main.py` stops mounting `/api`; only `/healthz` and `/readyz` remain.
- **`main.py` edits:** drop `VoyageEmbeddings`, the `/api` router, and the `RetrievalError`/`ToolExecutionError` status map entries if those classes are removed from `errors.py` (keep `errors.py` base class and `AuthorizationError`). Keep the Anthropic client, tracer, redactor and DB engine.
- **Config keys removed from `Settings` and `.env.example`:** `VOYAGE_API_KEY`, `JWT_SECRET`, `CONNECTOR_RATE_RPS_ECFR`, `CONNECTOR_RATE_RPS_EURLEX`, `FCA_API_RATE_LIMIT_RPS`, `BQ_BIN`, `BQ_TIMEOUT_S`, `GCP_PROJECT_ID`, `LLM_MAX_ITERATIONS`, `FRONTEND_HOST_PORT`, `VITE_DEV_PROXY_TARGET`. Each belongs to deleted code (E1 re-adds the JWT and embedding keys with its own tickets). Keys kept: DB_*, PORT, ANTHROPIC_*, LLM_MODEL_*, LLM_FALLBACK_ENABLED, MODEL_RETIRE_WARN_DAYS, LANGFUSE_*, READINESS_*, PII_MODE, ENV_PROFILE and the compose-only host ports (POSTGRES_HOST_PORT, KAFKA_HOST_PORT, API_HOST_PORT). `.github/workflows/ci.yml` and `tests/compose/check_compose.sh` that export deleted keys are edited to match.
- **`docker-compose.yml`:** remove the `frontend` service; keep `postgres`, `kafka`, `migrate`, `api`. `docker-compose.override.yml` keeps only what still applies to those services.
- **`backend/Dockerfile`:** remove both `COPY ... scripts ./scripts` lines (the directory is deleted); nothing else changes.
- **`backend/pyproject.toml`:** remove the `finadvisor = "src.cli:main"` script entry. Do not edit dependencies or lockfiles; pruning unused packages is a later ticket (keeps `pip-audit` results stable).
- **`Makefile`:** keep `deps-up`, `deps-down`, `test-unit`, `test-integration`, `kafka-stop`, `kafka-start`; remove any target or variable that touches `frontend/`, terraform or `data/`.
- **`scripts/check_no_litellm.sh` and its test:** kept (a guard against reintroducing the gateway, ADR-053 / `11-tech-stack.md#117-rejected-or-retired-history-not-current`); drop the `terraform` path from its scan list and from `test_check_no_litellm.py` since that directory is gone.
- **`scripts/check_no_nat.sh`:** deleted with terraform; the `terraform-edge` job is its only caller. AWS network policy checks come with E7.
- **`CLAUDE.md`:** kept; edit only lines that name deleted paths.
- **`docs/testing.md`:** kept; delete sections about frontend, mock-user RLS and eval runner.
- **`backend/tests/conftest.py`:** remove the `scripts.ingest` import, the corpus fixtures and the `src.auth` / `src.main`-dependent fixtures that need deleted code; keep the DB URL helper and settings fixtures that kept tests use.
- **Tests of kept code that import deleted modules** (`test_lifespan`, `test_logging`, `test_probes`, `test_tracing`, `test_settings`): edit imports and fixtures; delete only the individual tests that exercised deleted behaviour (SSE, auth, `/api/me`, embeddings). Note each deletion in the PR description.
- **`tests/ci/test_ci_workflow.py`:** update expectations to the new job list; do not weaken checks that still apply (pinned SHAs, read-only token, scanner jobs).
- **The `tests/ci` job:** it is a step of `backend-static` (`python -m unittest discover -s tests/ci`), so it stays green as part of that job.

### Out of scope
- Any new feature, v3 module or AWS terraform.
- Pruning dependencies or regenerating lockfiles.
- Rewriting `CLAUDE.md` or the arch docs.
- Changing branch protection (done by the coordinator after merge, see below).

### After merge (coordinator, not the builder)
Drop from `master` required checks: `frontend`, `stub-chat-api`, `terraform-edge`. Keep required: `backend-static`, `backend-unit`, `backend-integration`, `compose`, `pip-audit`, `gitleaks`, `trivy`.

## Acceptance criteria
1. **Deleted paths are gone, kept paths exist.** Given the PR branch, when this runs, it exits 0 (it exits 1 on current master):
   ```
   for p in frontend tools terraform spikes data tests/terraform Story-Reports docs/adr docs/spikes \
     backend/scripts backend/src/agent backend/src/retrieval backend/src/auth backend/src/lifecycle \
     backend/src/cli.py backend/src/dependencies.py backend/src/api/chat.py backend/src/db/rls.py \
     backend/src/db/models.py backend/tests/fixtures/cellar .claude/commands .claude/agents \
     architecture.md mvp.md TODO.md CLAUDE.local.md scripts/check_no_nat.sh; do test ! -e "$p" || { echo "still present: $p"; exit 1; }; done
   for p in .github/workflows/ci.yml .github/workflows/epic-flow.yml .github/workflows/pr-ticket.yml \
     backend/src/main.py backend/src/config.py backend/src/api/probes.py backend/src/observability/tracing.py \
     backend/migrations/versions/0001_baseline.py backend/db/schema.sql backend/Dockerfile backend/poetry.lock \
     backend/tests/helpers/http_replay.py backend/tests/helpers/race_harness.py backend/tests/helpers/kafka_control.py \
     docker-compose.yml tests/ci/test_ci_workflow.py tests/compose/check_compose.sh docs/ci.md docs/repo-layout.md \
     .gitleaks.toml .trivyignore; do test -e "$p" || { echo "missing: $p"; exit 1; }; done
   ```
2. **CI stays green.** Given the PR, when CI finishes, the jobs `backend-static` (includes the `tests/ci` step), `backend-unit`, `backend-integration`, `compose`, `pip-audit`, `gitleaks` and `trivy` all pass. `gh pr checks <n>` shows no failed job.
3. **Dead jobs removed from ci.yml.** `! grep -nE '^  (frontend|stub-chat-api|terraform-edge):' .github/workflows/ci.yml` succeeds, and `! grep -nE 'frontend|stub-chat-api|terraform|check_no_nat|NODE_VERSION' .github/workflows/ci.yml` succeeds (on current master both greps match). The `trivy` job no longer builds `frontend/`.
4. **No dead imports or config keys.** All of these print nothing (on current master they print matches):
   ```
   git grep -nE 'src\.(agent|retrieval|auth|lifecycle|dependencies|cli)|src\.db\.(models|rls)|src\.api\.(chat|schemas|router|health)|scripts\.ingest|VoyageEmbeddings' -- backend .github tests scripts Makefile
   git grep -nEi 'voyage|JWT_SECRET|CONNECTOR_RATE_RPS|FCA_API_RATE|BQ_BIN|BQ_TIMEOUT|GCP_PROJECT_ID|LLM_MAX_ITERATIONS|FRONTEND_HOST_PORT|VITE_' -- backend/src .env.example .env.integration docker-compose.yml docker-compose.override.yml Makefile tests .github
   ```
   Also `cd backend && poetry run python -c "import src.main"` exits 0 with the test env from `.env.example`.
5. **`.env.example` matches the typed config.** Every key in `.env.example` is read by `backend/src/config.py` (`_env("KEY"` or alias) or is a compose-only host port. This exits 0 and exits 1 on current master:
   ```
   comm -23 <(grep -oE '^[A-Z][A-Z0-9_]+=' .env.example | tr -d = | sort -u) \
            <( (grep -oE '_env\("[A-Z0-9_]+"' backend/src/config.py | grep -oE '[A-Z0-9_]{2,}' ; printf 'POSTGRES_HOST_PORT\nKAFKA_HOST_PORT\nAPI_HOST_PORT\n') | sort -u) | grep . && exit 1 || exit 0
   ```
6. **Layout doc exists.** `docs/repo-layout.md` lists every KEEP row above (path and why) and links the v3 arch headings in `arch_refs`; `grep -c '^|' docs/repo-layout.md` is at least 15. Fails on master (file absent).
7. **The app still boots.** Given `.env` built from `.env.example`, when `docker compose up -d --wait` runs, then `curl -fsS localhost:${API_HOST_PORT:-8000}/healthz` and `/readyz` both return 200, `docker compose ps --services` lists no `frontend`, and `docker compose down -v` exits 0. `bash tests/compose/check_compose.sh` passes (CI job `compose`).
8. **Kept tests pass.** `cd backend && poetry run pytest -m "not integration"` passes with no test importing a deleted module (covered by check 4) and coverage no lower than the floor in `backend/pyproject.toml`.

## Deviations
- `voyageai` was removed from `backend/pyproject.toml` and both lock files (Keshav approved 2026-12-21). `pillow` 13.0.0, pulled in only by `voyageai`, has CVE-2026-137940 with no fixed version, so pip-audit failed the PR. E1-T5 re-adds `voyageai` and its `voyageai.*` mypy override and must handle that CVE.
