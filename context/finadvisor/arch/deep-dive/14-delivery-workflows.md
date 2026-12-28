> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 14. Delivery workflows (v3, AWS)

Sources: `library/research/r5/decision-v3.md` (D17, D18, D19, D20, D22, D23, D24, D25, D26; ADR-040, ADR-050, ADR-052, ADR-053), [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29, D33, D34, D36, D39, D40; ADR-054 to ADR-057), [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-077), [decision-v3.4](../../library/research/r6/decision-v3.4-build-first-demo-last.md) ([ADR-078](../decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems), [ADR-079](../decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules)), proposal B section 5 (`memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`), `r5b/synthesis.md` (r5b-A1, A8). There are two profiles from one codebase (D42, ADR-059). **Demo:** a personal learning project on the AWS free plan in us-east-1, $0 extra; no always-on environment and no continuous deploy, every environment is built from nothing by manual-dispatch workflows and destroyed after use. Images and rollback: [15](15-images-and-rollback.md). Everything as code and the manual steps: [16](16-everything-as-code.md). **Prod:** always on, in its own AWS account, changed by an approved deploy (14.4.1, 14.8).

### 14.1 Principles

| Rule | Source |
|---|---|
| PR CI runs on GitHub-hosted runners and calls no paid service | D17 |
| Demo environments exist only between `env-up` and `env-down`; default TTL 10 h | D25 |
| Every deploy after `env-up` goes through one reusable workflow, `_deploy` (14.8); its callers are `deploy-backend` and `deploy-frontend`, which `env-up`, `deploy-demo` and `deploy-prod` call | ADR-074, ADR-077, ADR-079 |
| Everything on AWS is Terraform; no console changes | ADR-040 |
| GitHub-to-AWS auth is OIDC; the demo account has three roles (`plan-ro`, `env-admin`, `eval-rw`), the prod account has `plan-ro` and `prod-deploy`; no long-lived keys | B section 5 |
| Destroy is part of the walking skeleton, not a later chore | D26, ADR-053 |
| Build <= 60 min (bootstrap excluded); destroy <= 25 min; sweep finds 0 env-tagged and 0 untagged billable resources | frame, ADR-052 |
| Demo: the free option wins every tie; no plan upgrade | R5 |

### 14.2 Pipeline overview

![14.2 Pipeline overview](../diagrams/14-142-pipeline-overview.png)

[Diagram source](../diagrams/14-142-pipeline-overview.mmd)

Deep dives for the nodes: PR CI 14.3, env-up 14.5, evals 14.8 ([13](13-evaluation-and-llmops.md)), env-down and sweep 14.6, TTL reaper 14.7.

### 14.3 PR CI (D17)

Seven PR workflows on GitHub-hosted runners, one for one job ([ADR-079](../decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules)). A pull request cannot merge unless all gates pass (14.3.1). No PR workflow calls a paid service.

| File | Jobs | Gate | Ticket |
|---|---|---|---|
| `ci-backend.yml` | `backend-static` (ruff, mypy, model ids, gate thresholds, import borders), `backend-unit`, `backend-integration` (PG17 with pgvector 0.8.1, Valkey, stub Kong; Alembic upgrade; the L0 leak matrix of [05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security)), `backend-contract` ([17.4](17-frontend.md); from E3-T2), `backend-coverage` (80% of lines, unit and integration together; 90% of changed lines; ASSUMPTION; the limits never go down) | `backend-gate` | E2-T3, E2-T4, E3-T2 |
| `ci-frontend.yml` | the jobs of [17.14](17-frontend.md#1714-tests-and-coverage) | `frontend-gate` | E3-T1, E3-T13 |
| `ci-kong.yml` | `kong-config` (render both variants of `KONG_OFFLINE_ROUTE_ENABLED`, `kong config parse` with Kong 3.9.5, build the image), `kong-plugin` (plugin tests, stub Langfuse), `kong-integration` (stub OpenAI) | `kong-gate` | E2-T5, E2-T15 |
| `ci-infra.yml` | `iac` (`terraform fmt -check`, validate, tflint, checkov, plan JSON tests; no AWS credentials), `workflows` (actionlint, `tests/ci`, `tests/infra` script tests and the header compare test of [17.9](17-frontend.md#179-security-headers-csp-sanitizing)) | `infra-gate` | E7-T3, E7-T5 |
| `ci-security.yml` (also weekly) | `pip-audit`, `npm-audit` (from E3-T1), `gitleaks`, `trivy` (repo, `fa-api`, `fa-kong`, frontend image) | `security-gate` | E2-T3 |
| `ci-compose.yml` | `compose` (the compose checks, and from E8-T24 the `tests/load` tests on the same stack) | `compose-gate` | E2-T3 |
| `eval-smoke.yml` | `eval-smoke`: `eval run --suite smoke --target local --llm-mode replay`, 40 fixtures, 0 live calls, <= 5 min | `eval-smoke-gate` | E5-T1 |

- A `model_retirement_days` check fails if a configured model id is within the retirement window (also run by the evals workflow).
- The Kafka service container of the v2 plan is gone (ADR-046).
- A cassette hash mismatch fails `eval-smoke` ([13.9](13-evaluation-and-llmops.md#139-failure-modes)); no Kong is needed, cassettes replay in `llm_gateway`.
- `terraform plan` runs only with the plan-ro role on dispatch.

`pr-ticket.yml` (`ticket-title`) and `epic-flow.yml` stay. The `kind` job runs the kustomize base `deploy/k8s/` in its own file `k8s-kind.yml` (ASSUMPTION for the name; E8-T25). It is the last ticket of E8 and blocks nothing. It is not a required check; if it is red for 30 days, fix it or delete it ([ADR-069](../decision-logs.md)).

Rules: the PR gate stays deterministic until the judge passes calibration (R2). A PR that changes a prompt must carry refreshed cassettes (record mode is a manual dispatch input). Files without `_` have `workflow_dispatch` (except `pr-ticket.yml`) and, where called, `workflow_call`; `_` files cannot be started by hand.

#### 14.3.1 Merge rules (ADR-079)

1. No direct push to `master` or `main`. A pull request and all gates that exist are required, with no bypass, for administrators too: rulesets with empty `bypass_actors`. With classic protection, administrators can bypass by default ([docs](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)).
2. Each PR workflow always starts, with no `paths` filter on the workflow: GitHub keeps the check of a skipped workflow "Pending" and blocks the merge ([docs](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)). `ci-security.yml` and `ci-compose.yml` always run all their jobs and have no `changes` job. In the other files the first job has the job id `changes`; its shown name is `<part>-changes`, for example `backend-changes`. It lists the changed paths (`git diff`) and decides which jobs are needed. On a push to `master` all jobs run. Paths: backend = `backend/`, `docs/contracts/`, `prompts/`, `eval/`, `warehouse/`; eval-smoke = `backend/`, `prompts/`, `eval/`, `docs/contracts/`; frontend = `frontend/`, `docs/contracts/`; kong = `kong/`; infra = `terraform/`, `scripts/`, `infra/`, `tests/`, `.github/`, `frontend/deploy/`. A change of a workflow file starts all jobs of that workflow.
3. Gate job: `if: always()`, `needs` = all jobs of the file. It passes only when `changes` is `success`, and each other job is `success`, or is `skipped` and `changes` said that it is not needed. `failure`, `cancelled` or an unexpected `skipped` fails it. Reason: a job skipped because of a failed `needs` "may not block merging" ([docs](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks)). `always()` alone checks nothing.
4. Required checks: `ticket-title` and the gates only. A gate becomes required after its workflow is on `master`; until E7-T4 this is manual step 15 of [16.4](16-everything-as-code.md#164-manual-steps). Job names are unique over all files.
5. Move without a gap (E2-T3): PR 1 moves the jobs of `ci.yml` to the new files with the same job names and adds the gates, so the present required checks still report. In PR 1 the moved jobs have no `needs: changes` and always run. After the merge, make the gates required, then remove the old names from the required list. PR 2, after the gates are required, adds the path skip. Open pull requests update from `master` first.
6. "Delete branch on merge" and auto-merge are on. An open pull request that used the deleted branch as base moves to the base of the merged one. E7-T4 keeps both settings and the rulesets of `master` and `main` as code; `drift` reports a change by hand. Rulesets on a private repository need a paid GitHub plan ([docs](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets)). The FinAdvisor repository is public (checked 2026-12-27), so rulesets work. If it becomes private: classic branch protection with "do not allow bypassing".
7. All workflows have read-only `permissions` by default, `timeout-minutes` on each job, a concurrency group (PR checks cancel the older run; deploy, infra and indexing never cancel a running one) and actions pinned by SHA. A shared file has a name that starts with `_` and only `workflow_call`. `index.yml`, `eval-run.yml`, `deploy-backend.yml`, `deploy-frontend.yml` and `infra.yml` also have `workflow_call`, so that `env-up` and the environment callers can start them; they stay complete workflows of their own.
8. `tests/ci` proves: each gate needs all jobs of its file; no `paths` filter on a PR workflow; shown job names are unique; no file named `deploy-*` or `_deploy` calls `index.yml` or `eval-run.yml`, and these two call no deploy file.

### 14.4 Environments and IaC

| Item | Value | Source |
|---|---|---|
| Account / region | demo: AWS free plan, us-east-1 (prod: 14.4.1) | frame |
| Stacks | `bootstrap` (from a laptop, kept), then per env `core`, `edge`, `jobs`, `app`, in that order (prod has `dns-prod` before `core`). Destroy runs in reverse (14.6) | B section 5, ADR-074 |
| State | S3 in the bootstrap bucket, keys `envs/<env_id>/{core,edge,jobs,app}.tfstate`, `use_lockfile` (Terraform >= 1.11), no DynamoDB | D24, D25 |
| Env registry | `registry/<env_id>.json` (created_at, ttl_hours, status) in the bootstrap bucket | B section 5 |
| Tags | every resource `project=finadvisor, env=<env_id>, stack=env`; bootstrap `stack=bootstrap` | B section 5 |
| Bootstrap contents | S3 bucket (state, evals, ledger, persist caches; versioned, encrypted), OIDC provider + 3 roles (demo account; prod has `plan-ro` and `prod-deploy`), 2 Budgets, ECR repos (retention: [15](15-images-and-rollback.md)), Lambda reaper (conditional, 14.7) | B section 5; D12, D25 |
| `core` | demo: VPC (2 public subnets for tasks with public IPs, 2 private for RDS only, no NAT, S3 gateway endpoint), RDS PG17 db.t4g.micro single-AZ `backup_retention_period=0`, env S3 buckets (incl. the CloudFront log bucket), Cognito pool (no app client), SSM SecureString parameters, ECS cluster, Glue database, Athena workgroup; public and internal ALB with listeners, target groups and listener rules (path allowlist, secret header, default fixed 404); the secret header value (`edge` reads it); every task and execution role (a deploy role needs only `iam:PassRole`), security group and log group. No task definition | D19, D20, D21, D23, D14, D22 |
| `edge` | CloudFront (+ WAF flag, default on; the prod WAF rate rule is on from the first apply), SPA bucket with OAC, Cognito app client (callback URLs need the CloudFront domain). Two behaviors (default = SPA bucket, `/v1/*` = ALB), the response headers policy ([17.9](17-frontend.md#179-security-headers-csp-sanitizing)), a CloudFront function for deep links, no custom error responses. The api reads the client id, so `edge` comes before `app` | D22, ADR-070 |
| `jobs` | job task definitions only: `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger export and import, `smoke-ledger-check`, `erase` and (prod) `erasure-replay`, the `ops-prod` jobs. Ingest and eval-probe have two containers, `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY). Inputs: the `fa-api` and `fa-kong` digests and the schema image ([16.3](16-everything-as-code.md#163-who-owns-the-image-digest)). Applied after the images exist and before `migrate` | ADR-074 |
| `app` | services, autoscaling, alarms, service and drill task definitions; one image variable each for `kong`, `api`, `worker`. Demo: two services, one task [`api`, `worker`, `valkey`] (Fargate ARM, 1 vCPU / 2 GB) behind the public ALB, and `kong` (1 x 0.5 vCPU / 1 GB) behind the internal ALB on HTTP :80, so the demo tests the real Kong path. `stopTimeout` 120 s; deregistration api 120 s, Kong 90 s. It does not test private subnets, NAT, TLS to the internal ALB or separate api and worker roles; prod covers these with the smoke check ([15.6](15-images-and-rollback.md#156-deploy-order-and-limits)) and the load test | ADR-071, ADR-075 |
| Images | `fa-api` (also the worker and `ecs run-task` jobs) and `fa-kong`, arm64, built once per git sha; rules in [15](15-images-and-rollback.md) | ADR-073 |
| Secrets | GitHub environment secrets are written to SSM at env-up and removed with the env. `kong`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. `api`, `worker` and jobs: `KONG_LLM_API_KEY` (same value), Langfuse keys for the SDK, never the OpenAI key. Ingest and eval tasks get the key of their own OpenAI project (D50). The GitHub runner's Kong (`eval-run`, `golden-gen`) gets `OPENAI_API_KEY` from GitHub environment secrets; PR CI jobs do not get it | D23, D33, D34 |

Fallback (D22, demo only): if CloudFront is blocked on the free plan (spike S-A1), `core` gives the public ALB an HTTPS listener with an imported self-signed certificate, the api serves the SPA, and the Cognito app client callback URL uses the ALB DNS name. Port 443 accepts the source ranges in the variable `demo_allowed_cidrs` (empty by default); there is no secret-header rule.

Second demo fallback ([ADR-075](../decision-logs.md)): if the 25 min destroy cap fails in the first skeleton, `kong` becomes a sidecar in the one task and there is no internal ALB (about $22.3 per 160 h, ESTIMATE). The demo then does not test the internal ALB path.

#### 14.4.1 Prod environment (D42, ADR-059)

| Item | Value |
|---|---|
| Account | a separate AWS account on the Paid plan (a Free plan account closes and loses its data). `env-down`, `sweep` and the reapers refuse to run when the account id is the prod account |
| Terraform | variable `profile`; demo values unchanged |
| Compute | three services `api`, `kong`, `worker`, each with its own roles, security group and deploy; spread over 2 zones; autoscaling ([07](07-scaling-failure-modes-and-recovery.md)) with a scheduled floor on working days; no Valkey container ([ADR-072](../decision-logs.md)) |
| Data | RDS PostgreSQL Multi-AZ with backups (14.8.2); ElastiCache for Valkey, primary + replica ([04 4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058)) |
| Edge and network | own domain and ACM certificate, HTTPS only from CloudFront to the public ALB (self-signed is not allowed), WAF rules; user path CloudFront, public ALB, api, then internal ALB, Kong. Public subnets: public ALB and one NAT gateway per zone. Private app subnets: services, jobs, internal ALB. Private data subnets: RDS and Valkey. No task has a public IP ([08](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)) |
| Apply | `infra-prod` (`dns-prod`, `core`, `edge`; takes no digest; E8-T14) and `deploy-prod` (`jobs`, migrate, `app`) |
| DNS | `dns-prod` (`terraform/dns-prod/`; E8-T11): zone and ACM certificates for `origin.`, `app.` and the internal Kong name. `core`: alias records for `origin.` and the internal Kong name. `edge` holds the `app.` record |

**First prod deploy**, in this order:

1. `infra-prod`.
2. `deploy-prod` with scope `data` (`jobs`, migrate, schema-check).
3. `ops-prod`: `tenant-create` and `user-create` (they include the smoke tenant and its user), then `ingest` (public corpus). Tickets E8-T20 (workflow) and E9-T7 (first run).
4. `deploy-prod` with scope `all`: the first `app` apply makes all three services, and the smoke check runs once, after it (ASSUMPTION). It writes the baseline manifest. No older manifest exists, so a failure only stops the job; DNS does not point to prod yet.
5. Cutover (E8-T21): CloudFront alias, `app.` record, Cognito callback. The WAF rate rule is not part of it. ASSUMPTION: a second `infra-prod` run with the input `cutover`.

Sizes per load step: [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery). Monthly cost: [02 2.5](02-quality-attributes.md#25-cost-monthly-us-east-1). Tickets E8-T9 to E8-T15, E8-T21.

### 14.5 Dispatch workflows (D25, ADR-052)

Demo order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep.

| # | Workflow | Inputs | Does |
|---|---|---|---|
| 0 | `bootstrap` | none | verifies drift with `plan` only; every apply (first and later) is from a laptop, with the plan in the PR |
| 1 | `env-up` (umbrella, calls the others in order; only `register`, `report-env` and `write-manifest` have own steps) | env_id, ttl_hours (10), corpus (`skeleton`/`full`), eval_suite (`none`/`smoke`), llm_mode (`live`/`replay`), keep_on_fail, fail_at (tests and drills only: the named job fails) | preflight; build and infra in parallel; migrate-seed; index; `deploy-backend`; `deploy-frontend`; smoke; then the first demo manifest, and last `eval-run` if `eval_suite` is `smoke`. The env is ready without it. `deploy-backend` calls `_deploy` here too, so the demo uses the same path as prod; the second run of `jobs`, migrate and schema-check changes nothing (ASSUMPTION: about 3 min more, inside the 60 min limit; measure in E9-T2). Registers the env, arms the TTL; on any job failure runs `env-down` unless `keep_on_fail` |
| 1a | `_preflight.yml` | env_id | fails if env_id exists, if month-to-date AWS spend > $28 (Budgets API), if the LLM ledger read from bootstrap S3 is >= $20, or if the account is within 14 days of its 6-month end |
| 1b | `_build.yml` (parallel with 1c) | git sha | `fa-api` and `fa-kong` images to ECR, and the frontend zip; both once per git sha |
| 1c | `infra.yml` (`core`, `edge`) | env_id | the `core` and `edge` stacks (14.4) |
| 1d | `_migrate-seed.yml` | env_id, digests | needs `jobs`, which needs the images of 1b: applies `jobs` (ASSUMPTION: in this workflow), then `ecs run-task` of the api image: `migrate` (Alembic, roles, RLS), then `seed` (3 firms, users, honeytokens); then `ledger_export import` of this month's file, so the tenant budgets continue after a rebuild |
| 1e | `index.yml` (by hand, or called) | env_id, corpus, fail_at | `ecs run-task`: bronze/silver/quarantine, chunks, embeddings through the Kong sidecar with the ingest OpenAI project key (cache hits skip the `/llm/embeddings` call, D12), HNSW, dbt run; publishes a new index generation. `index-flip` is a separate action (prod: `ops-prod`). No deploy, no evaluation |
| 1f | `deploy-backend.yml` then `deploy-frontend.yml` | `manifest`, `scope`; `frontend_sha` (frontend side) | the backend side (`app` stack), then the frontend side ([17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone)); both through `_deploy` |
| 1g | `_smoke.yml` | env_id | health, Cognito login, 5 golden questions through CloudFront (they pass through the `kong` service), SSE event order, trace in Langfuse with the plugin generation, cross-tenant honeytoken probe = 0; plan test: the public ALB has no Kong target and its default action is a fixed 404; forged identity and `X-FA-*` headers have no effect; the model path goes through the internal ALB; SSE works end to end (14.5a) |
| 2 | `eval-run.yml` (by hand, or called; the `evals` job) | env_id, suite (`smoke`/`ladder`/`full`/`judge-calib`), arms, budget_usd, llm_mode | target `env` against the live URL; an `eval-probe` run-task makes only retrieval, rerank and answer calls through its Kong sidecar; judge calls go through the runner's Kong (14.5a); both use the eval project key; a live env then runs `ledger_export import` ([9.5](09-observability.md#95-spend-control)) ([13.7](13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17)); writes the release gate report; no deploy |
| 3 | `golden-gen` (env-less) | n_candidates, budget_usd | `gpt-6.2-sol` through `/llm/offline` on the runner's Kong (standard rate, no Batch, D33): candidates artifact for human labelling |
| 4 | `reindex-drill`, `erasure-drill` | env_id | blue/green flip and rollback; erase + probe + proof row (phase 4). The erasure drill always erases one synthetic firm document, set apart for it in the seed corpus; its tenant id and `doc_key` are constants in the repo (ASSUMPTION) |
| 5 | `report` | env_id | writes the env report and the eval report to git summary and bootstrap S3 |
| 6 | `env-down` | env_id, force | see 14.6; also callable and scheduled |
| 7 | `sweep` | env_id | see 14.6; red job on any finding; plus next-day `cost-check` |
| 8 | `deploy-prod` (prod account only; approval, role `prod-deploy`) | `manifest`, `scope`, `frontend_sha` | environment caller: calls `deploy-backend.yml` or `deploy-frontend.yml`; scope `all` calls the backend, then the frontend (14.8) |
| 8a | `infra-prod` (approval, role `prod-deploy`) | `cutover` | applies `dns-prod`, `core`, `edge`; no digest |
| 8b | `_deploy` (reusable) | `env`, `manifest`, `scope`, `frontend_sha` | the one deploy path (14.8) |
| 8c | `deploy-demo` (role `env-admin`) | env_id, `manifest`, `scope`, `frontend_sha` | environment caller as `deploy-prod`; by hand only for the rollback test and the launch drill |
| 8d | `ops-prod` (approval, role `prod-deploy`) | action | run-tasks: `tenant-create`, `user-create` (Cognito user and `users` row together), `ingest` (public corpus), `index-flip` (E7-T25), `restore` (E8-T22); DB roles: [05 5.4](05-data-model-and-storage.md#54-roles-d13) |
| 9 | `drift` (scheduled; E7-T4) | none | `terraform plan` on `bootstrap`, `github` and the prod stacks (no `jobs` and `app` before the first prod manifest), with the read-only role `plan-ro`, one per account (daily is an ASSUMPTION); a difference is reported |

**Old name -> new name**

| Old | New |
|---|---|
| `10-preflight` | `_preflight.yml` |
| `20-build-images` | `_build.yml` (images and the frontend zip, both one time per git sha) |
| `30-infra` | `infra.yml` |
| `40-migrate-seed` | `_migrate-seed.yml` |
| `50-ingest-index` | `index.yml` |
| `60-backend` | `deploy-backend.yml` |
| `70-frontend` | `deploy-frontend.yml` |
| `80-smoke` | `_smoke.yml` |

`eval-run` stays (`eval-run.yml`). `reindex-drill` and `erasure-drill` stay by-hand workflows. `deploy-demo`, `deploy-prod`, `infra-prod`, `ops-prod`, `env-up`, `env-down`, `sweep`, `drift`, `report`, `golden-gen` and `bootstrap` keep their names. Other files and tickets can still use the old step labels `10-preflight`, `40-migrate-seed`, `80-smoke`; they mean these files.

### 14.5a Per-workflow contract

Order and dependency: each job needs the one before it unless noted. "Fail" = what a failed job does; "Done" = the check that closes it. All run on GitHub-hosted runners with OIDC (role in brackets).

| Workflow | Needs | Creates on AWS | Destroys | Outputs / artifacts | Fail | Done |
|---|---|---|---|---|---|---|
| `bootstrap` (plan-ro, drift check only; applies by Keshav locally) | none | S3 bucket (state, evals, ledger, persist caches; versioned, encrypted), OIDC provider + 3 roles, 2 Budgets + LLM alarm topic, ECR repos, Lambda reaper (conditional) | nothing | `bootstrap-outputs.json` | red job on drift; no auto-fix | plan shows 0 changes; no long-lived key in GitHub |
| infra = `_preflight.yml`, `_build.yml`, `infra.yml` (env-admin; the build may run beside `infra.yml`) | `bootstrap` outputs | preflight none; images in ECR, frontend zip; `core` then `edge` stacks (14.4) | nothing | image digests, `core` and `edge` outputs, public URL, registry entry (status `building`) | umbrella auto-runs `env-down` unless `keep_on_fail`; preflight failure creates nothing | RDS available, Cognito pool, app client and SSM params exist, tags present; S-A1 failure selects the ALB self-signed fallback |
| ingest + index = `_migrate-seed.yml`, `index.yml` (env-admin, `ecs run-task` of the api image) | `core`, images (for `jobs`) | `jobs` stack; Alembic schema, roles, RLS, 3 firms, users, honeytokens; bronze/silver/quarantine objects, chunks, embeddings gen 1, HNSW, gold tables via dbt | nothing | `seed-report`, `corpus_stats`, quarantine count | auto `env-down`; re-run is idempotent (bronze sha256, outbox keys) | `corpus_stats` rows match corpus input; chunk count > 0 for tenant `public`; cache hits make no embedding call |
| backend = `deploy-backend.yml`, the `app` stack (env-admin) | images, `core`, `edge` (app client), ingest done | the app task service and the `kong` service, autoscaling, alarms, service and drill task definitions | nothing | task digests | auto `env-down`; ECS circuit breaker rolls back a bad task | ECS services stable; the `api` and `kong` target groups are healthy (target health API) |
| frontend = `deploy-frontend.yml` + `_smoke.yml` (env-admin) | backend | frontend files, `config.json`, manifest part `spa` | nothing | `env-report.json` (URLs, timings), first demo manifest | auto `env-down` | the five smoke points of [17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone), headers checked; `_smoke.yml` green: login, 5 golden questions, SSE order, Langfuse trace, honeytoken probe = 0; registry status `up`, TTL armed |
| evals = `eval-run` (eval-rw) | env `up` | Langfuse dataset run, `evals/<run_id>/report.json` in bootstrap S3, report as a GitHub artifact | nothing | eval report with the image digests and git sha, gate verdict ([13](13-evaluation-and-llmops.md)) | red job on gate failure; env stays up until TTL; `budget_usd` cap stops live calls | report written; verdict recorded; spend added to the ledger |
| report = `report` (eval-rw) | evals | nothing | nothing | env report + eval report in git job summary and bootstrap S3 | red job only | both files in S3 and linked in the summary |
| `env-down` + `sweep` (env-admin) | env registered, any status | nothing | `app`, `jobs`, `edge`, then `core` stacks, task definition revisions (deregistered), env S3 versions and buckets, RDS (no final snapshot), log groups | `down-report.json`, `sweep-report.json` | re-run safe; reaper retries every 30 min; sweep red job names leftovers | sweep: 0 env-tagged and 0 untagged billable resources; registry `destroyed`; <= 25 min |
| `infra-prod` (prod-deploy, approval) | prod `bootstrap` | `dns-prod`, `core`, `edge` | nothing | stack outputs | red job; fix and re-run | apply succeeds |
| `deploy-prod` (prod-deploy, approval) | demo release gate green, `infra-prod` | what `_deploy` creates | nothing | what `_deploy` writes | as `_deploy` | as `_deploy` |
| `_deploy` (role of the caller) | `core`, `edge`; for `new`: in prod the run id of a green gate report, in the demo the run id of an image build | `jobs` definitions, promoted images, new task definition revisions, expand-only migration, SPA | nothing | release manifest, schema image file ([16.3](16-everything-as-code.md#163-who-owns-the-image-digest)) | rolls back every service it changed (14.8) | each PRIMARY deployment COMPLETED with the revision of this apply |
| `deploy-demo` (env-admin) | env `up` | as `_deploy`, in the demo | nothing | demo manifest in the bootstrap bucket | as `_deploy` | as `_deploy` |
| `ops-prod` (prod-deploy, approval) | `jobs` | tenants, users, corpus, index pointer flip or restore | nothing | run-task logs | red job; re-run | task exit code 0 |
| `drift` (plan-ro) | schedule | nothing | nothing | plan result | red job on any difference | plan shows 0 changes |
| PR CI: the seven workflows of 14.3 (no AWS role; `terraform plan` only by dispatch with plan-ro) | none | nothing (service containers only) | nothing | job results, SARIF from checkov and trivy | blocks merge | all gates green |

`/llm/*` exposure test (plan test): the public ALB has no Kong target and its default action is a fixed 404; the Kong ALB is internal, and `key-auth` applies.

ASSUMPTION: in `eval-run` and `golden-gen`, sol calls (judge calibration, golden-gen) and all other judge calls go through the Kong container that the GitHub runner starts, with `KONG_OFFLINE_ROUTE_ENABLED=true`, because `/llm/*` of the env is not reachable from outside (D29, D33). The `eval-probe` run-task sidecar serves only retrieval, rerank and answer calls and keeps the flag `false`, so `/llm/offline` never exists inside AWS. The runner's Kong gets `OPENAI_API_KEY` from GitHub environment secrets; PR CI jobs do not get it.

Build budget: <= 60 min end to end. The image build may run beside `core` and `edge`; ingest is bounded by embedding cache hits (D12). Per-step timings are measured by the skeleton and written to `env-report.json`; the `kong` service and the internal ALB add about 3-5 min (ESTIMATE).

### 14.6 env-down and sweep (D25)

`env-down` is for demo envs only and refuses the prod account (14.4.1). It is idempotent, safe to re-run, and runs even when `env-up` failed:

1. Export what must survive to the bootstrap bucket: Postgres spend ledger rows (export rules: [9.5](09-observability.md#95-spend-control)), eval reports, env report (D24).
2. Set the desired count of every ECS service of the env to 0 and wait.
3. Destroy `app` and `jobs`; destroy `edge` (CloudFront disable + delete, WAF) in parallel, because `app` takes the client id as a value that destroy does not need (ASSUMPTION, measure). Then deregister the task definition revisions of the env by family name (`skip_destroy = true` leaves them ACTIVE; ASSUMPTION, E9-T5 proves it live).
4. Delete S3 object versions and delete markers with a CLI loop; do not rely on `force_destroy` alone (versioned-object coverage UNCONFIRMED, B section 5).
5. Destroy `core` last (both ALBs; RDS with `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`; Cognito; SSM; log groups; Glue/Athena; VPC).
6. Mark the registry entry destroyed; call `sweep`.

Timing (ESTIMATE, B section 5): edge 10-15 min in parallel with app ~4 min, then core 8-10 min, about 20-25 min against the 25 min cap (not re-estimated with the ALBs in `core`); a strict sequence would pass the cap. If over, RDS delete moves into the parallel group. The margin is thin with two ALBs: measure in the first skeleton (fallback: 14.4).

`sweep` fails on any hit: (a) Resource Groups Tagging `GetResources` for `env=<env_id>` returns empty (INACTIVE task definitions are ignored); (b) Resource Explorer search for resources without a `project` tag, minus an allowlist (default VPC pieces, service-linked roles, AWS-managed keys, bootstrap ARNs), is empty; (c) direct API checks per billable type (RDS instances, snapshots and automated backups; EC2 addresses, NAT gateways, volumes, snapshots, network interfaces, non-S3 VPC endpoints; ELBv2; ECS clusters; CloudFront; WAF; log groups; KMS pending deletion; Secrets Manager; Route 53; Cognito; Glue; Athena; S3 buckets other than bootstrap); (d) `aws-nuke` dry-run as an informational report (dry-run default and tag filters UNCONFIRMED, so not blocking); (e) next-day `cost-check` through Cost Explorer grouped by tag `env` (Budgets refresh 3 times a day, so they are not a detector, r5b-A8). Success = 0 env-tagged and 0 untagged billable resources.

### 14.7 TTL and spend guard (D24, D25)

TTL and destroy are for demo only; both reapers refuse the prod account (14.4.1).

| Layer | Mechanism | Condition |
|---|---|---|
| 1 | GitHub `schedule` cron every 30 min reads `registry/` and dispatches `env-down` for any env past TTL | always |
| 2 | Bootstrap Lambda on an EventBridge schedule sets every ECS service of the env to 0, and deletes all its ALBs (by the `env` tag) and RDS at TTL + 2 h, so a down GitHub still stops billing | only if Lambda and EventBridge pass the free-plan spike (dev 5); otherwise layer 1 + the two Budgets only |

Spend: 2 AWS Budgets (free) and the LLM budget per tenant ([9.5](09-observability.md#95-spend-control)). The `env-up` preflight stops at $28 of month-to-date AWS spend: $30 less one 10 h session at about $1.9 (ASSUMPTION). The stop at $20 of total LLM ledger spend stays on purpose. Demo cost envelope (ESTIMATE, [ADR-075](../decision-logs.md)): about $30 per demo-month of 160 h (30.08, so $28 is reached after about 149 h); < $1 after destroy. The stack costs about $0.19 an hour and must never be left up.

### 14.8 Release and rollback

| Change | Release path | Rollback |
|---|---|---|
| Code (api, worker, SPA, Kong config and plugin) | demo: merge to main, then a fresh `env-up` builds the sha; the only in-place deploy is `deploy-demo`. Prod: `deploy-prod` (below) | per object: [15](15-images-and-rollback.md) |
| Prompt, model, retrieval or index | release gate of [13.6](13-evaluation-and-llmops.md#136-release-gate) must pass in an `eval-run` on a built env | revert the commit; prompts are Git-canonical, so a revert restores them |
| Embedding model or chunking | `reindex-drill`: generation 2 built beside generation 1, ladder reruns, active pointer flips | flip the pointer back; generation 1 is deleted only after verify ([05-1](05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations)) |
| Schema | demo: Alembic forward migration, run by `_migrate-seed.yml`; in a destroyed-after-use env, rollback = rebuild from the previous sha. Prod: expand-only migration run by `_deploy`, so the previous image still runs | |
| Gate thresholds | refit and committed after a rerank-model change (D7); the committed file is invalid for the luna reranker (D36) | |

A demo env is "certified" only when `_smoke.yml` and the release gate are green; the verdict is in the report.

**`_deploy`** (D49, ADR-066, [ADR-073](../decision-logs.md), [ADR-074](../decision-logs.md); E7-T21, E7-T22; prod use E8-T18) is the one reusable workflow for every deploy. Callers: `deploy-backend.yml` and `deploy-frontend.yml`; `env-up`, `deploy-prod` and `deploy-demo` call these two. Each run deploys one side only and changes only its part of the manifest. The contract check of [17.4](17-frontend.md) runs first. When a gate report counts for the frontend: [17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone).

- **Concurrency:** group `deploy-<env>` with `queue: max` inside `_deploy` only, because the caller and the called file must not share a group name ([docs](https://docs.github.com/en/actions/reference/workflows-and-actions/reusing-workflow-configurations); ASSUMPTION without `cancel-in-progress`). Runs for one environment go one after the other.
- **Approval:** a job that calls a reusable workflow cannot have `environment` ([docs](https://docs.github.com/en/actions/how-tos/reuse-automations/reuse-workflows)), so `environment: <env>` is on the job inside `_deploy`. So scope `all` can ask for approval two times (ASSUMPTION; seen in E9-T7).
- **Limits:** 10 levels of nested workflows and 50 reusable workflows per file; the design uses 3 levels (`env-up` or `deploy-prod` -> `deploy-backend` -> `_deploy`; `_deploy` calls no other workflow).

| Input | Values |
|---|---|
| `env` | the target environment |
| `manifest` | `new`: the run id of a green gate report; the job reads the image digests and git sha from its artifact. The gate check is for prod. In `env-up` and `deploy-demo` there is no prod gate, and the rollback test needs a bad image that no gate passed, so there `new` takes the run id of an image build (ASSUMPTION). `current`: new revisions with the same images, for a key rotation. A version id: rollback by hand, only to a manifest that passed before |
| `scope` | `backend` (`jobs`, migrate, schema-check, `kong`, `api`, `worker`), `data` (`jobs`, migrate, schema-check), one service, or `spa`. `all` exists only in `deploy-prod` and `deploy-demo`. One service or `spa` changes only that object (ASSUMPTION: no `jobs`, no migrate). A `data` run writes no manifest |
| `frontend_sha` | scopes `spa` and `all`: the git sha of the frontend zip; default = the sha of the report ([17.11](17-frontend.md#1711-deploy-and-rollback-of-each-side-alone)) |

In prod, `new` copies, compares, signs and verifies the digests first ([15](15-images-and-rollback.md)). Deregistration api 120 s, Kong 90 s; `stopTimeout` 120 s (longest turn about 30 s, ESTIMATE). No blue/green. A service passes only when its PRIMARY deployment is COMPLETED with the revision of this apply. Deploy order, smoke check and rollback: [15.6](15-images-and-rollback.md#156-deploy-order-and-limits).

#### 14.8.1 Load test before each load step

| Part | Rule |
|---|---|
| Stub test | 1.5x the step's peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Valkey failover |
| Live check | then 10 min at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE) |

Ticket E8-T24.

#### 14.8.2 Recovery and restore drill (D48)

| Failure | RPO | RTO (targets, not measured) | How |
|---|---|---|---|
| Task or Valkey node lost | 0 for saved data | seconds to 1 min | replacement; replica takes over |
| Zone lost | 0 | 1 to 2 min | RDS standby |
| Bad delete or migration | about 5 min | 2 h | point-in-time restore to a new instance, erasure replay, switch (`ops-prod` `restore`; E8-T22 defines the switch as code: import, apply) |
| Region lost | not covered | not covered | open question ([10](10-open-questions.md)) |

Prod backups: 14 days, deletion protection, final snapshot. Erasure writes a tombstone to S3 before erasing ([5.15](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047)); after a restore the newer tombstones are replayed and `/readyz` stays red until done (E8-T8). Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months (E8-T22). The launch drill runs `restore_drill.py` with `switch=true` and keeps the instance; later drills run with `switch=false` (ASSUMPTION).

**Jobs.** Retention runs once a day in the `worker`, under the same kind of advisory lock as the outbox relay. Erasure replay is a run-task that the operator starts after a restore. In prod an EventBridge schedule in `jobs`, with its own run role in `core`, runs `jobs schema-check` daily (ASSUMPTION); a failure goes to SNS. It stays on the image of the last migration.

### 14.9 Failure modes

| Failure | Handling |
|---|---|
| `env-up` job fails (demo) | auto `env-down` + sweep unless `keep_on_fail`; TTL still applies |
| `env-down` fails midway | re-run (idempotent); layer-1 reaper retries every 30 min; sweep names the leftovers |
| GitHub unavailable | layer-2 Lambda reaper if enabled; else Budgets alarms and the 6-month account end |
| Terraform state lock stuck | `use_lockfile` object in the bootstrap bucket; manual unlock by dispatch input `force` |
| Free-plan limit hit (CloudFront, Lambda, Fargate) | the spike result selects the fallback (D22, D25); recorded as ADR addenda |
| Account within 14 days of its 6-month end | preflight refuses `env-up` |
| Over-budget month (demo) | preflight refuses at $28 AWS or $20 LLM ledger |
| Prod deploy is unhealthy or raises alarms | circuit breaker and alarm rollback (14.8, [15](15-images-and-rollback.md)) |
| Prod task, zone or data loss | 14.8.2 |
| A gate check never reports | cause: a `paths` filter skipped the workflow, or the job was renamed. Fix: remove the filter; change the job name in the ruleset at the same time (14.3.1) |
| The frontend needs an api addition that is not live | the contract check ([17.4](17-frontend.md)) stops the deploy; deploy the backend first |

### 14.10 Done-checks

- A clean clone: PR CI green with lockfile installs only; `eval-smoke` offline, 0 live calls, <= 5 min.
- `env-up` from nothing to green `_smoke.yml` in <= 60 min (bootstrap excluded), measured and in `env-report.json`.
- `env-down` + `sweep` in <= 25 min with 0 env-tagged and 0 untagged billable resources; next-day `cost-check` shows only session-hour items.
- A PR that changes only `frontend/` still gets all gates green, with the backend jobs skipped.
- A direct push to `master` by an administrator is refused; a merged branch is gone.
- Each side deploys and rolls back alone (E9-T5).
- A forced failure in `index.yml` triggers auto `env-down`.
- A forgotten env is removed by the layer-1 reaper after TTL (test with ttl_hours=1).
- No long-lived AWS key exists in GitHub secrets (OIDC only).
- Prod: `env-down`, `sweep` and the reapers refuse the prod account id; `deploy-prod` needs approval; a forced bad image rolls back (tested with `deploy-demo`); the rollback drill (objects and pass rule: E9-T11), the load test (14.8.1) and the restore drill (14.8.2) pass before launch.

### 14.11 Open (UNCONFIRMED, for architecture section 6)

CloudFront on the free plan (S-A1); Lambda/EventBridge on the free plan (dev 5 spike); `force_destroy` coverage of versioned objects; CloudFront disable time; `aws-nuke` dry-run behaviour; ECS and Fargate on the free plan (one 1 vCPU / 2 GB task and one 0.5 vCPU / 1 GB task). S-K1 (Kong 3.9.5 `ai-proxy`, plugin load and export, D39) gates the `/llm/*` layout. S-C2 (Cognito same email in two tenants and the custom claim) does not gate delivery. dev 3 (CloudFront edge) stays conditional on S-A1 and dev 5 (Lambda layer-2 reaper) on its spike.

### 14.12 Superseded (v2, GCP)

The v2 deploy pipeline, `demo-up` / `demo-down`, Workload Identity Federation and the Cloud Run, Cloud SQL, Cloud Armor and BigQuery log sink steps (ADR-020, ADR-021) are replaced by ADR-052 and ADR-040.
