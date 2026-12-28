> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 16. Everything as code (v3.3, AWS)

Sources: [decision-v3.3](../../library/research/r6/decision-v3.3.md) sections 11 and 12 (R13, K6), [ADR-077](../decision-logs.md#adr-077-everything-as-code). Images and rollback are in [15](15-images-and-rollback.md). Delivery workflows are in [14](14-delivery-workflows.md).

### 16.1 Rule and legend

No console or hand change in any environment, except the manual steps below. "exists" = in `/Users/keshav/Projects/FinAdvisor` on 2026-12-27; "new" = not there yet. "plan" = the scheduled `terraform plan` (E7-T4; daily is an ASSUMPTION) on `bootstrap`, `github` and the prod stacks (the prod part is added by E8-T10; no `jobs` and `app` before the first prod manifest); demo stacks are destroyed after use. `TF` = Terraform. `CI` = the PR check workflows of [14.3](14-delivery-workflows.md#143-pr-ci-d17). Every "new" path, check and drift check is a design, not built.

There is no console exception, also not for incidents. Keshav can grant one later ([decision section 12](../../library/research/r6/decision-v3.3.md)).

### 16.2 What is code

| Item | Repo path | exists or new | Tool | CI check | Apply | Drift check | Rollback | Ticket |
|---|---|---|---|---|---|---|---|---|
| `fa-api` Dockerfile and build | `backend/Dockerfile`, `.dockerignore` | exists | Docker buildx | CI `compose`, `trivy`, `pip-audit` | `env-up` build job | deployed digest = manifest | old digest | E4-T9, E7-T13, E7-T15 |
| `fa-kong` Dockerfile | `kong/Dockerfile`, `kong/entrypoint.sh` | new | Docker buildx | `kong-config`, image build | as above | as above | old digest | E2-T5, E7-T8 |
| Frontend | `frontend/` | new | Vite | `ci-frontend.yml` | `deploy-frontend.yml` | release in `config.json` = manifest | previous zip | E3-T1, E7-T13, E7-T22 |
| API contract | `docs/contracts/` | new | made by the api export | `backend-contract`, types check | merge | git is the source | git revert | E2-T11, E3-T2 |
| Frontend container | `frontend/Dockerfile`, `frontend/deploy/` | new | Docker, nginx | `ci-compose`, trivy | local only | none (not deployed) | git revert | E3-T12 |
| Security headers and deep-link function | `terraform/edge/` | new | TF | plan tests, header compare test (`tests/infra`) | `infra.yml`; `infra-prod.yml` | plan | revert, apply | E7-T12 |
| PR check workflows | `.github/workflows/` (the seven files of [14.3](14-delivery-workflows.md#143-pr-ci-d17)) | new (jobs move from `ci.yml`) | GitHub Actions | actionlint, `tests/ci/` | merge | git is the source | git revert | E2-T3, E3-T1, E2-T5, E7-T5, E5-T1 |
| Image promotion, signing | `.github/workflows/_deploy.yml`, `deploy-prod.yml` | new | crane or ECR copy (UNCONFIRMED), ECR signing | actionlint, gate tests | `deploy-prod` with approval | weekly digest job | previous manifest | E8-T17 |
| ECR repos, retention, repo policy | `terraform/bootstrap/` | new | TF | fmt, validate, tflint, checkov | from a laptop | plan | revert, apply | E7-T3, E8-T9 |
| Local compose | `docker-compose.yml`, `docker-compose.override.yml`, `Makefile` | exists | Compose | CI `compose` (`tests/compose/check_compose.sh`) | `docker compose up` | none (local) | git revert | E2-T5, E2-T10 |
| Kubernetes manifests | `deploy/k8s/` | new | kustomize | kind job | CI only | none (not deployed) | git revert | E8-T25 |
| Kong config and plugin | `kong/kong.yml.tmpl`, `kong/plugins/langfuse-tracer/` | new | DB-less file in the image | `kong config parse`, plugin tests in `kong-config` | new digest, rolling deploy | none needed: admin API off, no push | previous task definition | E2-T5, E2-T15, E7-T8 |
| Backend code, api edge jobs | `backend/src/` (`main.py`) | exists (middleware new) | Python | CI `backend-static`, `backend-unit`, `backend-integration` | image deploy | manifest | old digest | E2-T16 |
| Task definitions, services, autoscaling | `terraform/app/` (services, drills), `terraform/jobs/` (job definitions) | new | TF | plan JSON tests in `tests/infra/` | `_migrate-seed.yml` (`jobs`), `deploy-backend.yml` (`app`); `_deploy` | plan | manifest of last good release | E7-T9, E7-T11, E8-T15 |
| Network, security groups, NAT, endpoints, log groups | `terraform/core/` | new | TF | checkov, plan tests | `infra.yml` (demo); `infra-prod` (prod) | plan | revert, apply | E7-T6, E7-T7, E8-T12, E8-T13 |
| IAM roles, GitHub OIDC | `terraform/bootstrap/`, `terraform/core/` | new | TF | plan tests (no access keys) | `bootstrap` from a laptop; `core` by `infra.yml` (demo), `infra-prod` (prod) | plan | revert, apply | E7-T3, E7-T7, E8-T9, E8-T13 |
| RDS, Valkey, S3 (incl. CloudFront log bucket), Cognito pool, SSM names | `terraform/core/` | new | TF | plan tests | `infra.yml` (demo); `infra-prod` (prod) | plan | revert; data by restore only | E7-T6, E8-T12, E8-T13 |
| Public and internal ALB, listeners, rules, alias records `origin.` and internal Kong name (prod) | `terraform/core/` | new | TF | plan tests | `infra.yml` (demo); `infra-prod` (prod) | plan | revert, apply | E7-T10, E8-T14, E8-T21 |
| CloudFront, WAF rules, CloudFront standard logs (30 days, ASSUMPTION; no query strings if the log format permits), SPA bucket, Cognito app client, `app.` record (prod) | `terraform/edge/` | new | TF | plan tests | `infra.yml` (demo); `infra-prod` (prod) | plan | revert, apply | E7-T12, E8-T21 |
| Domain zone, certificates for `origin.`, `app.` and the internal Kong name | `terraform/dns-prod/` | new | TF | validate | `infra-prod` | plan | revert, apply | E8-T11 |
| Budgets, alarm SNS topic | `terraform/bootstrap/` | new | TF | plan tests | from a laptop | plan | revert, apply | E7-T3 |
| Bootstrap bucket, ECR signing setup, Resource Explorer index, cost tag `env`, X-Ray Transaction Search (both accounts) | `terraform/bootstrap/` | new | TF | plan tests | from a laptop | plan | revert, apply | E7-T3, E8-T9 |
| Weekly digest job | `.github/workflows/weekly-digest.yml` (ASSUMPTION) | new | GitHub Actions, ECR scan | actionlint | schedule | git is the source | git revert | E8-T19 |
| Deploy and operate workflows | `.github/workflows/_deploy.yml`, `deploy-backend.yml`, `deploy-frontend.yml`, `deploy-prod.yml`, `deploy-demo.yml`, `ops-prod.yml` | new | GitHub Actions, run-task | actionlint, `tests/ci/` | dispatch (approval in prod) | git is the source | git revert | E8-T18, E7-T14, E7-T21, E7-T22, E7-T23, E8-T20, E8-T22, E7-T25 |
| GitHub rulesets, environments | `terraform/github/` | new | TF GitHub provider (also auto-merge, delete branch on merge, required gates) | validate, tflint | from a laptop, plan in the PR | plan (needs a read token) | revert, apply | E7-T4 |
| CI/CD workflows | `.github/workflows/` (`epic-flow.yml`, `pr-ticket.yml`; `ci.yml` goes away, E2-T3) | exists (PR check and deploy workflows: see their rows; `infra-prod.yml` new) | GitHub Actions | `tests/ci/`, actionlint (new) | merge | git is the source | git revert | E7-T5, E7-T13, E7-T14, E8-T14 |
| OpenTelemetry, X-Ray | `backend/src/observability/otel.py`, ADOT in `terraform/app/` | new | SDK, TF | span tests | image and TF | plan | old digest | E8-T2 |
| Langfuse wrapper and masking | `backend/src/observability/tracing.py` | exists | Langfuse SDK | `backend/tests/test_tracing.py` | image deploy | manifest | old digest | E2-T15, E8-T5 |
| Logging and redaction | `backend/src/observability/logging.py` | exists (processor changes new) | structlog | `backend/tests/test_logging.py` | image deploy | manifest | old digest | E7-T18 |
| EMF metrics | `backend/src/observability/metrics.py` | new | EMF | name-set test | image deploy | manifest | old digest | E8-T3 |
| Dashboards | `terraform/app/dashboard.tf` | new | TF | plan tests | `deploy-backend.yml`, `deploy-prod` | plan | revert, apply | E8-T3 |
| Alarms | `terraform/app/alarms.tf`, `alarms_prod.tf` | new | TF | `terraform test` | as above | plan | revert, apply | E8-T4, E8-T16 |
| Database schema, indexes | `backend/migrations/versions/` | exists | Alembic | `backend-integration` upgrade, `backend/tests/test_migrations.py`, fingerprint regenerate and diff (new) | `_migrate-seed.yml`; `_deploy` runs the migrate task first in prod | `jobs schema-check` after migrate and daily in prod (EventBridge schedule in `jobs`, its run role in `core`, ASSUMPTION; failure to SNS), on the image of the last migration (new) | expand-only: keep schema; damage: point-in-time restore | E1 (done), later per feature; E7-T16 |
| DB roles, grants, RLS | `backend/migrations/versions/` (`0003`-`0005`) | exists | Alembic | `backend/tests/integration/test_leak_matrix.py`, `test_rls_roles.py` | as above | `jobs schema-check` (policies, role flags, grants); `/readyz` `rls_forced` and `roles` checks, new (E8-T7) | new forward migration | E1-T3, E8-T7, E7-T16 |
| Seed data (embedding generation; demo firms) | `backend/migrations/versions/0002_v3_schema.py`; firms seed under `backend/src/` | exists; firms seed new | Alembic, seed command | integration tests | `_migrate-seed.yml` | seed report | rebuild the demo; forward fix in prod | E4-T10, E7-T13, E7-T15 |
| Prompts | `prompts/<name>/<hash>.md` | new | git, loader | hash-name check | image deploy; mirror to Langfuse is best effort | Git is canonical; the mirror is not checked | git revert, new image | E5-T13 |
| Model ids | `backend/src/config.py`, `.env.example` | exists (OpenAI ids new) | settings | model lifecycle and no-hardcoded-model tests | task definition env | plan | git revert | E2-T6 |
| Retrieval gate thresholds | `backend/src/retrieval/gate_thresholds.json`, `backend/scripts/check_gate_committed.py` | exists | fit script, git | check script | image deploy | manifest | git revert | E1-T8, E5-T10 |
| Eval sets | `eval/golden/`, `eval/replay/`, `eval/guards/` | new | git, validator | `eval-smoke`, golden validator | used by CI and `eval-run` | git is the source | git revert | E5-T1, E5-T3, E6-T6 |
| Release gate | `backend/src/eval/gate.py` | new | Python | gate tests | `eval-run`, `_deploy` | git is the source | git revert | E7-T19 |
| Secrets: definitions and access | `terraform/core/`, `.env.example` | exists (`.env.example`), TF new | TF, SSM | `gitleaks`, plan tests | values: see manual steps | plan sees names, not rotated values | previous parameter name (R7; kept 7 days, [08](08-security-and-privacy.md)) | E7-T6, E7-T7, E8-T13, E7-T23 |
| Warehouse models, Athena workgroup, Glue | `warehouse/dbt/`, `terraform/core/` (ASSUMPTION) | new | dbt, TF | dbt tests (`warehouse/dbt/tests/`), plan tests | dbt run job; TF as `core` | plan; dbt tests | git revert, rerun models | E4-T9 |
| TTL reaper Lambda and schedule (if ADR-052 enables it) | `scripts/infra/reaper.py`, `terraform/bootstrap/` | new | Python, TF | `tests/infra/test_reaper.py` | from a laptop | plan | revert, apply | E7-T20 |
| Infra scripts and account lists (`env-down` deregisters task definition revisions; `sweep` ignores INACTIVE ones) | `scripts/infra/`, `infra/accounts.json`, `infra/sweep-allowlist.json` | new | Python, JSON | `tests/infra/` | run by the workflows | git is the source | git revert | E7-T13, E7-T14, E7-T15, E7-T17 |
| Cognito users | demo seed code under `scripts/` (ASSUMPTION); prod `backend/src/ops/cognito_user.py` (in the `fa-api` image) and the `users` row, run by `ops-prod` `user-create` (DB role: [05 5.4](05-data-model-and-storage.md#54-roles-d13)); the email is an input and is never committed | new | seed command, AWS SDK | seed test, script test | `_migrate-seed.yml` (demo); `ops-prod` (prod) | the script lists users without a tenant claim | disable the user | E7-T15, E8-T20 |
| Langfuse datasets, score configs, model prices | `observability/langfuse/*.json`, `scripts/ops/langfuse_sync.py` | new | Langfuse public API (confirm each endpoint in E8-T23) | schema test, dry run | workflow after merge | the same script with `--check`, weekly | git revert, sync | E8-T23 |
| Load test and OpenAI stub | `tests/load/` | new | Python | `tests/load/test_run.py`, `test_stub_openai.py` | run by hand | git is the source | git revert | E8-T24 |
| Runbooks | `docs/runbooks/` | new | Markdown | none | - | drills | git revert | E7-T21, E8-T18, E9-T7, E8-T22, E8-T24, E9-T11 |

### 16.3 Who owns the image digest

**Terraform owns the task definition and the service. The deploy workflow supplies the digest.** No `ignore_changes` on either, and no registration by hand or by another tool. All task definitions set `skip_destroy = true` (ASSUMPTION; E9-T5 proves it live).

- After a deploy passes, the workflow writes a release manifest (one digest each for `kong`, `api` and `worker`, `api.git_sha` and the SPA sha) to `releases/<env>.json` in the versioned persist bucket (ASSUMPTION); the demo writes it in the bootstrap bucket under its env id. A `data` run writes no manifest. On a first deploy, prod writes each side's part after its green smoke check ([17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone)). `env-up` writes the first demo manifest after a green `_smoke.yml`. The manifest has two parts that change apart: images (`kong`, `api`, `worker`, with `api.git_sha`, written by the backend deploy; `api.git_sha` changes only when `api` is applied) and `spa` (`git_sha`, `sha256`) with `spa_previous`; a partial deploy changes only its part. Every apply and the scheduled plan read the digests from it, so a plan with no code change shows no change. Before the first prod manifest, `_deploy` takes the digests from the gate report, and the drift plan covers no `jobs` and `app`.
- `app` has one image variable each for `kong`, `api` and `worker`. A deploy overrides only the variable of the service it applies; services already done in the run keep the new value; the others keep the manifest value. `jobs` takes the `fa-api` digest, the `fa-kong` digest (sidecars) and the schema image.
- **Schema image:** `migrate` and `schema-check` stay on the image of the last migration, also in a rollback. After `migrate` passes, the job writes that digest to `releases/<env>-schema.json` beside the manifest (ASSUMPTION); `jobs` reads it. In a `new` run, and when the file does not exist (`env-up` too), the schema image is the new `fa-api` digest. `current` and a version id read the file. If `migrate` fails, the rollback also reads the file. All other job definitions go back with the services.
- Rollback by hand is `_deploy` with a version id ([14.8](14-delivery-workflows.md#148-release-and-rollback)), one service per apply, in [rollback order](15-images-and-rollback.md#156-deploy-order-and-limits). No old revision is redeployed by hand. A manifest holds digests, `api.git_sha` and the SPA sha and checksum only; a secret rollback reverts the parameter name in git and applies.
- A service passes only when its PRIMARY deployment is COMPLETED with the revision of this apply. After an automatic ECS rollback, the service points to an older revision than Terraform state. The deploy job fails and applies the last good manifest to every service it changed, in [rollback order](15-images-and-rollback.md#156-deploy-order-and-limits), one per apply, so both agree. If that step fails, the scheduled plan reports the difference. The behaviour of the AWS provider here is UNCONFIRMED; E9-T5 records it live (AC4).
- Secret values are not in git. In the demo, `env-up` writes them to SSM from GitHub environment secrets (E7-T6), so they are also in Terraform state (encrypted bucket). In prod, E8-T13 writes them to SSM from GitHub `prod` environment secrets (E8-T13 item 1), as write-only arguments, so the value is not in state and the `plan-ro` drift plan needs none (ASSUMPTION; E8-T13 proves it).

### 16.4 Manual steps

| # | Step | When | Why it cannot be code |
|---|---|---|---|
| 1 | Create the AWS accounts (demo; prod on a paid plan), set MFA on root | once | an account and its payment data must exist before any API call |
| 2 | `terraform apply` of `bootstrap` from a laptop, per account, with the plan in the PR | first and each later change | it creates the state bucket and the OIDC roles that CI needs; the drift job finds differences |
| 3 | Create a GitHub token or App for `terraform/github/`, apply it from a laptop with the plan in the PR, set environment reviewers' accounts | first and each later change; token at expiry | the first credential cannot create itself; the drift job finds differences |
| 4 | Put secrets in GitHub environment secrets (demo and `prod`); the workflows write SSM | setup, each rotation | a value is never in git |
| 5 | Create the OpenAI projects (chat, ingest, eval), keys and project limits; revoke old keys | setup, each rotation | the design has no API or provider step for it (UNCONFIRMED) |
| 6 | Add prepaid OpenAI credit; raise the tier or cap | as needed | payment |
| 7 | Create the Langfuse projects and keys, choose the plan | setup | console signup; no Terraform in the design (UNCONFIRMED) |
| 8 | Confirm the SNS email subscription | once per topic | AWS sends a confirmation link |
| 9 | Buy the domain and delegate its name servers (delegate after the zone exists, before validation ends) | once | registrar and payment |
| 10 | Approve each prod deploy | each release | the approval is the control |
| 11 | Start a rollback (`deploy-prod` with a version id), a restore (`ops-prod` `restore`) or an erasure replay | on an incident | a person decides; the steps themselves are workflows and tasks |
| 12 | Human labels for the eval set (E5-T5, E5-T7) | once | human judgement; the labels are then committed |
| 13 | Set the fields and views of the GitHub Project board | once | the design manages rulesets and environments only |
| 14 | Start `ops-prod` `user-create` for a prod user | per user | a person decides who gets access; the step itself is code |
| 15 | Until E7-T4, add each new gate to the branch rules of `master` and `main` by `gh api` (command in the PR); E7-T4 takes over the rules | each new gate | `terraform/github/` does not exist before E7-T4 |
