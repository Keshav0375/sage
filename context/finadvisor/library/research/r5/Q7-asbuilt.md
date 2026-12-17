# Q7: as-built gap (FinAdvisor origin/main f3a4ede, 2026-11-27; research run 2026-12-13)

Read-only. Source: `git fetch origin`, `git show origin/main:<path>`, `gh pr list`, builder run state under `context/.runtime/builder/finadvisor/`. No open PRs exist; origin has no branch for E0-T8, E0-T13, E2-T5, E9-T1.

## 1. Merged PRs (24 merged, #330-#353; all since 2026-11-20; ticket files: 24 done, 3 in_progress, 1 blocked, 287 todo)

| PR | Ticket | Title | Merged | Delivered |
|---|---|---|---|---|
| 330 | E0-T3 | Typed config fails boot on missing secrets | 11-20 | `backend/src/config.py` Settings, no secret defaults, placeholder rejection, `LIFECYCLE_TABLE`, LLM_MODEL_* keys |
| 331 | E0-T2 | Backend image from poetry.lock | 11-20 | `backend/Dockerfile` multi-stage, digest-pinned, `poetry check --lock`, dev/runtime stages |
| 332 | E0-T6 | Remove LiteLLM/Kong wiring, call Anthropic direct | 11-20 | `kong/` and `litellm/` deleted; `ANTHROPIC_BASE_URL`; `scripts/check_no_litellm.sh` |
| 333 | E0-T4 | Retired-model check | 11-20 | `backend/src/model_lifecycle.py`, CLI `python -m src.model_lifecycle`, CI step |
| 334 | E0-T10 | vitest + frontend dev image | 11-20 | `frontend/vitest.config.ts`, typecheck script, `frontend/Dockerfile` |
| 335 | E0-T7 | Remove LiteLLM/Kong from Terraform | 11-21 | LiteLLM/Kong Cloud Run resources removed from `terraform/` (`scripts/check_no_nat.sh` came with the edge network, #342, inferred) |
| 336 | E0-T9 | Alembic baseline + migrate entrypoint | 11-21 | `backend/migrations/versions/0001_baseline.py`, `src/db/migration_guard.py`, `src/entrypoint.py` (`api`, `jobs migrate`) |
| 337 | E0-T5 | /healthz and /readyz | 11-21 | `backend/src/api/probes.py` (db + model checks) |
| 338 | E0-T11 | Compose rewrite with healthchecks | 11-21 | `docker-compose.yml` postgres pgvector 0.8.5-pg16, kafka 4.4.0, migrate, api, frontend; `tests/compose/check_compose.sh` |
| 339 | E2-T3 | Stub chat-api for gateway tests | 11-22 | `tools/stub-chat-api/` (app, tokens, tests, image check) |
| 340 | E11-T3 | Spike eCFR terms/limits | 11-22 | `backend/scripts/spike_ecfr_api.py`, `docs/spikes/ecfr-api.md`, fixtures |
| 341 | E8-T1 | Vite React 19 TS scaffold | 11-22 | Next.js 14 replaced; `frontend/vite.config.ts`, `src/main.tsx`, `App.tsx` |
| 342 | E2-T4 | Terraform gateway network | 11-22 | `terraform/edge/` VPC, subnet, PGA, private `run.app` DNS zone, tftest |
| 343 | E2-T1 | Spike X-RL-Key keying | 11-22 | `spikes/e2/xrlkey/`, `docs/adr/xrl-key-keying.md` (PASS) |
| 344 | E0-T1 | Spike Langfuse SDK 5.x masking | 11-22 | `backend/scripts/spike_langfuse_v5.py`, `docs/spikes/langfuse-sdk5.md`, demo-mode verification; `langfuse = "5.1.0"` pinned |
| 345 | E0-T12 | Split unit/integration tests | 11-23 | pytest markers, dependency start script, `docs/testing.md` |
| 346 | E12-T1 | Spike Cloud SQL backup expiry | 11-23 | spike script + `docs/adr/cloud-sql-backup-expiry.md` (UNVERIFIED-pending-K1, demo fixtures) |
| 347 | E11-T2 | Spike CELLAR rate/format | 11-23 | `spike_cellar_api.py`, `docs/spikes/cellar-api.md`, fixtures |
| 348 | E11-T1 | Spike FCA Handbook API | 11-23 | `spike_fca_api.py`, `docs/spikes/fca-handbook-api.md` (demo mode) |
| 349 | E2-T10 | Spike Cloud Armor cost | 11-23 | `spikes/e2/armor-cost/` (synthetic fixture, PASS) |
| 350 | E2-T2 | Spike ai-proxy egress | 11-23 | `spikes/e2/egress/`, `docs/adr/anthropic-egress-ai-proxy.md` (provisional, mock) |
| 351 | E12-T2 | Spike BigQuery time travel | 11-27 | `src/lifecycle/bq_probe.py`, `spike_bigquery_time_travel.py`, `docs/adr/bigquery-erasure-probe.md`, fixtures |
| 352 | E12-T3 | Spike Langfuse trace delete | 11-27 | `tests/stubs/langfuse_stub.py`, `spike_langfuse_delete.py`, `docs/adr/langfuse-delete-behaviour.md` (UNVERIFIED-pending-K2) |
| 353 | E0-T15 | Test helpers: VCR replay, race harness, Kafka-off | 11-27 | `backend/tests/helpers/` (http_replay, race_harness, kafka_control, env) |

Counts: 24 merged PRs = 24 done tickets; 10 are spikes (E0-T1, E2-T1, E2-T2, E2-T10, E11-T1..T3, E12-T1..T3); 3 of the spikes are mock/demo only (UNVERIFIED pending K1/K2 or mock). CI conclusion on #330-#332 included FAILURE (merged anyway; the pre-existing CI install bug G-05 was fixed in #333 "fix CI dev-tool install"); #333-#353 show SUCCESS/SKIPPED only.

## 2. What works today on origin/main (present / partial / absent)

| Component | Status | Evidence |
|---|---|---|
| API | partial | FastAPI app `backend/src/main.py:117` `create_app`; routes `/api/chat` SSE, `/api/health`, `/healthz`, `/readyz` (`backend/src/api/probes.py:101`); no `/v1/*`, no admin, no principal module |
| Auth | absent (still MVP) | `X-User-Id` header against 4 hard-coded users: `backend/src/auth/jwt.py:10`; `python-jose` still a dependency (`backend/pyproject.toml:20`) |
| Tenancy / RLS | partial | RLS only on `chunks`: `backend/db/schema.sql:61-64`, `0001_baseline.py:59-61`; `SET ROLE finadvisor_app` `backend/src/db/rls.py:11`; no tenant_id, no partitions |
| Retrieval | absent (MVP) | `backend/src/retrieval/vector_store.py:22-31` cosine only, no filter, no hybrid, no rerank; ivfflat lists=10 `schema.sql:52`; embeddings `voyage-3`, `input_type="document"` `retrieval/embeddings.py:11,46` |
| LLM client | partial | `anthropic.AsyncAnthropic` direct, `base_url` from config `main.py` lifespan; non-streaming `messages.create` `agent/orchestrator.py:71`; model ids and fallback id exist in config `config.py:84-87` but no LLMClient, breaker, timeouts, fallback use |
| Agent | partial (MVP) | tool loop `orchestrator.py:55-160`; no retrieve-first, no citation events, no conversation memory |
| Ingest | absent (MVP script) | `backend/scripts/ingest.py`, not idempotent, no connectors, bronze/silver, Kafka topics or indexer; only spike scripts for FCA/CELLAR/eCFR |
| Guardrails / PII | partial (MVP) | regex redactor `backend/src/pii/fallback.py`, DLP wrapper `pii/redactor.py`; no Presidio, no Model Armor, no ingest scan; SSE redacts only `text` events `api/chat.py:47-48` (tool/tool_result at :54-70 unredacted) |
| Eval | partial (MVP) | `backend/scripts/run_eval.py`, `data/eval/golden_qa.json`, `.github/workflows/eval-gate.yml` (now has service containers); no 200-item golden set, no L0 leak matrix, no ablations |
| Tracing | broken | `backend/src/observability/tracing.py:24,41,55` still calls v2 `trace()/generation()/span()` while `pyproject.toml:17` pins `langfuse = "5.1.0"`; fails with keys set (E0-T8 not merged) |
| Logging | partial | structlog JSON (`observability/logging.py`) without redaction processor (E9-T1 blocked) |
| CI | partial | `.github/workflows/ci.yml`: poetry lockfile install, ruff, format, mypy, unit tests, integration with Postgres+Kafka services (`REQUIRE_SERVICES=1`), frontend lint/typecheck/test/build, compose acceptance job, stub-chat-api job, terraform-edge job; no trivy/gitleaks/pip-audit (E0-T14 todo), no WIF deploy, no import-linter |
| Infra / IaC | partial | `terraform/*.tf` still MVP: backend/frontend/langfuse Cloud Run, 2 Cloud SQL, `allUsers` invoker; new `terraform/edge/main.tf` network+DNS only; no ALB, Cloud Armor, Kong service, VPC egress, Valkey, Kafka, BigQuery |
| Frontend | partial | Vite React 19 scaffold replaced Next.js (`frontend/src/main.tsx`); MVP chat components kept (ChatWindow, CitationPanel, UserSwitcher); no Identity Platform login, no firm switcher |
| Gateway (Kong) | absent as service | Kong only in spikes (`spikes/e2/*`) and stub; no `fa-gateway`, no `terraform` Kong resource (E2-T5 not built) |
| Kafka | partial | compose broker `docker-compose.yml:61` and test helpers; no topics, outbox, schema registry, sink |
| Migrations | present | Alembic baseline `backend/migrations/versions/0001_baseline.py`, `migrate` job, migration guard |
| Config | present | typed Settings, fail-boot, model lifecycle check in CI and `/readyz` |

## 3. Arch claims vs code (conflicts)

| # | Arch/deep-dive says | Code says |
|---|---|---|
| 1 | architecture.md s13: "203 tickets across E0-E10 all `todo`... Nothing is built" | 316 ticket files (state.md says 315); 24 done, 3 in_progress, 1 blocked; 24 PRs merged (see s1) |
| 2 | architecture.md s7: "No `allUsers`; Cloud Run ingress internal" | `terraform/iam.tf:40,48` `allUsers` run.invoker on backend and frontend; `cloud_sql.tf:21,65` `ipv4_enabled = true` |
| 3 | architecture.md s7 / ADR-010: identity only from verified Identity Platform token | `backend/src/auth/jwt.py:10` plain `X-User-Id` header, 4 mock users (baseline G-01 unchanged) |
| 4 | architecture.md s6 / ADR-003, ADR-008: chunks LIST-partitioned by tenant, hybrid FTS+dense RRF, HNSW | `schema.sql:52` ivfflat on unpartitioned `chunks`; `vector_store.py:22-31` dense only; `embeddings.py:11` voyage-3 (ADR-008 says voyage-4 halfvec) |
| 5 | architecture.md s4 modules `auth, principal, retrieval, guardrails, agent, llm, events, admin`; image entrypoints `api | worker | jobs` | `backend/src` has `agent, api, auth, db, lifecycle, observability, pii, retrieval`; no principal/guardrails/llm/events/admin; `entrypoint.py:34-38` has only `api` and `jobs migrate` |
| 6 | architecture.md s10 / ADR-009: Presidio PII, Model Armor flag, citation verifier, numeric gate | only regex/DLP redactor (`pii/fallback.py`); no citation events from server (`orchestrator.py` never yields `citation`; `api/chat.py:72` forwards one if it appears) |
| 7 | architecture.md s12 / ADR-018: Langfuse SDK 5.x wrapper with masked spans | `tracing.py:24,41,55` v2 calls vs pinned 5.1.0; wrapper exists only on unmerged branch `refactor/E0-T8-...` (local commit 14077a9) |
| 8 | ADR-005 / architecture.md s4: in-process `LLMClient` with streaming, retries, breaker, same-provider fallback | plain `AsyncAnthropic` + one `messages.create` non-streaming (`orchestrator.py:71`); only config/lifecycle half of ADR-005/006 is built |
| 9 | architecture.md s11: contextual retrieval flag, rerank, confidence gate, answer cache | none of these exist in `backend/src` (no `answer_cache` table in `schema.sql`) |
| 10 | architecture.md s12: Cloud Trace, SLOs, alerts, budget alert | none in `terraform/`; `/readyz` and model-retirement check only |
| 11 | ADR-024: Direct VPC egress, no Cloud NAT | `scripts/check_no_nat.sh` + `terraform/edge` network exist, but `cloud_run.tf` services have no VPC egress block |
| 12 | ADR-019: Cloud Run `chat-api`, `fa-gateway`, worker pool, SPA bucket | `cloud_run.tf` has `backend`, `frontend`, `langfuse` services only (names differ, no gateway/worker/bucket) |
| 13 | deep-dive/00 baseline gaps G-05, G-10, G-11, G-13, G-28, G-44, G-49 | now fixed/outdated: CI install (#333), KONG_URL/LiteLLM wiring removed (#332, #335), `frontend/Dockerfile` exists (#334), image uses lockfile (#331), `/readyz` exists (#337), compose healthchecks (#338). Baseline is a d6c2bd3 snapshot (ADR-001) and is not updated. |
| 14 | deep-dive/00 G-03/G-04/G-07/G-16/G-17/G-18/G-19..G-23/G-25/G-27/G-29/G-32/G-33..G-35 | still true on origin/main (checked: allUsers, ipv4_enabled, SET ROLE, input_type document, ivfflat, tracing v2, tool events unredacted, PII_MODE in `cloud_run.tf:95`, NEXTAUTH_SECRET `cloud_run.tf:206`) |

## 4. In-flight (as of builder state files; origin has none of these branches)

| Ticket | Branch (local worktree) | State | CI | Blocker / next |
|---|---|---|---|---|
| E0-T8 Langfuse SDK 5.x wrapper | `refactor/E0-T8-replace-langfuse-v2-tracing-with-an-sdk` commit 14077a9 (edit DONE, 37 tests per edit.md); ticket `in_progress`, branch/pr null | built, security review started 11-27 06:56; no review verdicts yet | none (not pushed) | needs check/review rounds then ship |
| E0-T13 CI rewrite | `chore/E0-T13-rewrite-ci-lockfile-installs-service-con` 91558da (merge of main into 08570a1) | all three reviews, arch-check PASS (round 2); runner 5/6 PASS per orchestrator note | none (not pushed) | finish remaining check; hot file `ci.yml` serialised vs E0-T15; E0-T14 depends on it |
| E2-T5 fa-gateway Kong image | `feat/E2-T5-fa-gateway-cloud-run-service-with-kong` at 9714457 (no commits above main) | branched; editor started 11-27 06:47 | none | edit not committed yet |
| E9-T1 JSON logging + redaction | `feat/E9-T1-structured-json-logging-with-redaction` cc639d1 (3 commits, 22 files, +1434/-80) | ticket `blocked`, fix loop 4; reviews compat/design/standards PASS, arch-check ARCH-GAP (code right, arch silent), security round 3 FINDINGS | none (not pushed; test run 3 failed to launch: poetry not found in scratch venv) | warning: quoted keys not redacted in `backend/src/pii/log_scrub.py:55-76` (e.g. `{"api_key": "..."}`); 3 info items; then re-run tests and arch-gap note on 09 |
| E12-T2 BigQuery time-travel spike | merged #351 (11-27 06:41) | done | SUCCESS | none (r2 delta wave for ADR text is a doc task, not a code blocker) |
| E12-T3 Langfuse delete spike | merged #352 (11-27 06:45) | done | SUCCESS | UNVERIFIED-pending-K2 (needs real Langfuse keys) |
| E0-T15 test helpers | merged #353 (11-27 06:50) | done | SUCCESS | none |
| Other open PRs | none (`gh pr list` returns `[]`) | | | |
| Other local branches without PR | `backup/mvp-main` (remote) | | | |

Gates still open per state.md: K1 GCP project (gates E1-T1 and all cloud tickets and the Cloud SQL/BigQuery spikes' real verification), K2 Langfuse keys (E0-T1, E12-T3 real verification), K3 domain (E2-T8, E10).
