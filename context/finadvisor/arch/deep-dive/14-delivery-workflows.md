> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 14. Delivery workflows (v3, AWS)

Sources: `library/research/r5/decision-v3.md` (D17, D18, D19, D20, D22, D23, D24, D25, D26; ADR-040, ADR-050, ADR-052, ADR-053), [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29, D33, D34, D36, D39, D40; ADR-054 to ADR-057), [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-077), proposal B section 5 (`memory/workflows/wf-20261213-1421-3a8e/proposals/B-production.md`), `r5b/synthesis.md` (r5b-A1, A8). There are two profiles from one codebase (D42, ADR-059). **Demo:** a personal learning project on the AWS free plan in us-east-1, $0 extra; no always-on environment and no continuous deploy, every environment is built from nothing by manual-dispatch workflows and destroyed after use. Images and rollback: [15](15-images-and-rollback.md). Everything as code and the manual steps: [16](16-everything-as-code.md). **Prod:** always on, in its own AWS account, changed by an approved deploy (14.4.1, 14.8).

### 14.1 Principles

| Rule | Source |
|---|---|
| PR CI runs on GitHub-hosted runners and calls no paid service | D17 |
| Demo environments exist only between `env-up` and `env-down`; default TTL 10 h | D25 |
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

One workflow, GitHub-hosted runners, jobs in parallel. A pull request cannot merge unless all pass.

| Job | Content | Notes |
|---|---|---|
| lint-type | ruff, mypy; eslint, tsc, vitest for the SPA | |
| unit | pytest unit tests | |
| integration | pytest with a `pgvector/pgvector` service container on PG17 with pgvector 0.8.1 (same major as RDS, D19); Alembic upgrade; a Valkey service container; the L0 leak matrix of [05-1](05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security) | the Kafka service container of the v2 plan is gone (ADR-046) |
| iac | `terraform fmt -check`, `terraform validate`, tflint, checkov | no AWS credentials needed; `plan` runs only with the plan-ro role on dispatch |
| supply-chain | lockfile installs, trivy (of `fa-api` and `fa-kong`), pip-audit, gitleaks (carried from E0-T14; OWASP LLM03 in [08](08-security-and-privacy.md)); `model_retirement_days` check: fails if a configured model id is within the retirement window (also run by the evals workflow) | |
| kong-config | render the `kong.yml` template for both variants (`KONG_OFFLINE_ROUTE_ENABLED`) and run `kong config parse` on each with Kong 3.9.5 | R4, D33 |
| kong-plugin | build the Kong image (3.9.5 + `langfuse-tracer`); unit tests of the plugin against a stub Langfuse | D34 |
| eval-smoke | `eval run --suite smoke --target local --llm-mode replay`: 40 fixtures, 0 live calls, <= 5 min | cassette hash mismatch fails ([13.9](13-evaluation-and-llmops.md#139-failure-modes)); no Kong needed, cassettes replay in `llm_gateway` |

A `kind` job also runs the kustomize base `deploy/k8s/` (new ticket: kustomize base and kind CI job). It is the last ticket of E8 and blocks nothing. It gates no merge of product code; if it is red for 30 days, fix it or delete it ([ADR-069](../decision-logs.md)).

Rules: the PR gate stays deterministic until the judge passes calibration (R2). A PR that changes a prompt must carry refreshed cassettes (record mode is a manual dispatch input). Reusable workflows are `workflow_call`, so each is also dispatchable alone.

### 14.4 Environments and IaC

| Item | Value | Source |
|---|---|---|
| Account / region | demo: AWS free plan, us-east-1 (prod: 14.4.1) | frame |
| Stacks | `bootstrap` (applied once by hand, kept), then per env `core`, `app`, `edge` | B section 5 |
| State | S3 in the bootstrap bucket, keys `envs/<env_id>/{core,app,edge}.tfstate`, `use_lockfile` (Terraform >= 1.11), no DynamoDB | D24, D25 |
| Env registry | `registry/<env_id>.json` (created_at, ttl_hours, status) in the bootstrap bucket | B section 5 |
| Tags | every resource `project=finadvisor, env=<env_id>, stack=env`; bootstrap `stack=bootstrap` | B section 5 |
| Bootstrap contents | S3 bucket (state, evals, ledger, persist caches; versioned, encrypted), OIDC provider + 3 roles (demo account; prod has `plan-ro` and `prod-deploy`), 2 Budgets, ECR repos (retention: [15](15-images-and-rollback.md)), Lambda reaper (conditional, 14.7) | B section 5; D12, D25 |
| `core` | demo: VPC (2 public subnets for tasks with public IPs, 2 private for RDS only, no NAT, S3 gateway endpoint), RDS PG17 db.t4g.micro single-AZ `backup_retention_period=0`, env S3 buckets, Cognito pool (no app client), SSM SecureString parameters, ECS cluster, task definitions (except the drills), security groups and log groups (so the `40`/`50` run-tasks can run before `app`); the ingest and eval-probe task definitions have two containers, `kong` (sidecar, `essential=false`) and the job (`essential=true`, `dependsOn` kong HEALTHY), Glue database, Athena workgroup | D19, D20, D21, D23, D14 |
| `app` | demo: two services on the `core` cluster: one task [`api`, `worker`, `valkey`] (Fargate ARM, 1 vCPU / 2 GB) behind the public ALB, and `kong` (1 x 0.5 vCPU / 1 GB) behind an internal ALB on HTTP :80, so the demo tests the real Kong path. The drill task definitions are here, because they need the internal ALB name (ASSUMPTION). `stopTimeout` 120 s; deregistration api 120 s, Kong 90 s; alarms. It does not test private subnets, NAT, TLS to the internal ALB or separate api and worker roles; prod covers these with the post-deploy smoke test and the load test | ADR-071, ADR-075 |
| `edge` | CloudFront (+ WAF flag, default on), SPA bucket with OAC, Cognito app client created or updated here (callback URLs need the CloudFront domain), public ALB listener rules: path allowlist, locked by CloudFront prefix list + secret header | D22, ADR-070 |
| Images | `fa-api` (also the worker and `ecs run-task` jobs) and `fa-kong`, arm64, built once per git sha; rules in [15](15-images-and-rollback.md) | ADR-073 |
| Secrets | GitHub environment secrets are written to SSM at env-up and removed with the env. `kong`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. `api`, `worker` and jobs: `KONG_LLM_API_KEY` (same value), Langfuse keys for the SDK, never the OpenAI key. Ingest and eval tasks get the key of their own OpenAI project (D50). The GitHub runner's Kong (`eval-run`, `golden-gen`) gets `OPENAI_API_KEY` from GitHub environment secrets; PR CI jobs do not get it | D23, D33, D34 |

Fallback (D22): if CloudFront is blocked on the free plan (spike S-A1), `edge` uses ALB HTTPS with an imported self-signed certificate and the api serves the SPA, and the Cognito app client callback URL uses the ALB DNS name instead of the CloudFront domain. This fallback is demo only.

Second demo fallback ([ADR-075](../decision-logs.md)): if the 25 min destroy cap fails in the first skeleton, `kong` becomes a sidecar in the one task and there is no internal ALB (about $22.3 per 160 h, ESTIMATE). The demo then does not test the internal ALB path.

#### 14.4.1 Prod environment (D42, ADR-059)

| Item | Value |
|---|---|
| Account | a separate AWS account on the Paid plan (a Free plan account closes and loses its data). `env-down`, `sweep` and the reapers refuse to run when the account id is the prod account |
| Terraform | variable `profile`; demo values unchanged |
| Compute | three services `api`, `kong`, `worker`, each with its own roles, security group and deploy; spread over 2 zones; autoscaling ([07](07-scaling-failure-modes-and-recovery.md)) with a scheduled floor on working days; no Valkey container ([ADR-072](../decision-logs.md)) |
| Data | RDS PostgreSQL Multi-AZ with backups (14.8.2); ElastiCache for Valkey, primary + replica ([04 4.13](04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058)) |
| Edge and network | own domain and ACM certificate, HTTPS only from CloudFront to the public ALB (self-signed is not allowed), WAF rules; user path CloudFront, public ALB, api, then internal ALB, Kong. Public subnets: public ALB and one NAT gateway per zone. Private app subnets: services, jobs, internal ALB. Private data subnets: RDS and Valkey. No task has a public IP ([08](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)) |
| Apply | `infra-prod` (`dns-prod`, `core`, `edge`; new ticket: infra-prod.yml workflow) and `deploy-prod` (`app`); domain and certificates live in `terraform/dns-prod/` (new ticket: terraform/dns-prod) |

Sizes per load step and monthly cost: [architecture](../architecture.md). Tickets E7-T20 to E7-T23.

### 14.5 Dispatch workflows (D25, ADR-052)

Demo order is Keshav's: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep.

| # | Workflow | Inputs | Does |
|---|---|---|---|
| 0 | `bootstrap` | none | verifies drift with `plan` only; the first apply is local |
| 1 | `env-up` (umbrella, calls 1a-1g) | env_id, ttl_hours (10), corpus (`skeleton`/`full`), eval_suite (`none`/`smoke`), llm_mode (`live`/`replay`), keep_on_fail | builds and registers the env, arms the TTL; on any job failure runs `env-down` unless `keep_on_fail` |
| 1a | `10-preflight` | env_id | fails if env_id exists, if month-to-date AWS spend > $28 (Budgets API), if the LLM ledger read from bootstrap S3 is >= $20, or if the account is within 14 days of its 6-month end |
| 1b | `20-build-images` (parallel with 1c) | git sha | `fa-api` and `fa-kong` images to ECR |
| 1c | `30-infra` (core) | env_id | VPC, RDS, Cognito pool, SSM, buckets, ECS cluster, task definitions, security groups, log groups, Glue/Athena |
| 1d | `40-migrate-seed` | env_id | `ecs run-task` of the api image: Alembic, roles, RLS, 3 firms, users, honeytokens; then `ledger_export import` of this month's file, so the tenant budgets continue after a rebuild |
| 1e | `50-ingest-index` | corpus | `ecs run-task`: bronze/silver/quarantine, chunks, embeddings through the Kong sidecar with the ingest OpenAI project key (cache hits skip the `/llm/embeddings` call, D12), HNSW, dbt run |
| 1f | `60-backend` then `70-frontend` | digests | `app` + `edge` stacks, then the SPA upload |
| 1g | `80-smoke` | env_id | health, Cognito login, 5 golden questions through CloudFront (they pass through the `kong` service), SSE event order, trace in Langfuse with the plugin generation, cross-tenant honeytoken probe = 0; `/llm/*` through the public ALB returns 404; forged identity and `X-FA-*` headers have no effect; the model path goes through the internal ALB; SSE works end to end (14.5a) |
| 2 | `eval-run` (the `evals` job) | env_id, suite (`smoke`/`ladder`/`full`/`judge-calib`), arms, budget_usd, llm_mode | target `env` against the live URL; an `eval-probe` run-task makes only retrieval, rerank and answer calls through its Kong sidecar; judge calls go through the runner's Kong (14.5a); both use the eval project key; a live env then runs `ledger_export import` ([9.5](09-observability.md#95-spend-control)) ([13.7](13-evaluation-and-llmops.md#137-prompt-and-model-versioning-report-format-d17)) |
| 3 | `golden-gen` (env-less) | n_candidates | `gpt-6.2-sol` through `/llm/offline` on the runner's Kong (standard rate, no Batch, D33): candidates artifact for human labelling |
| 4 | `reindex-drill`, `erasure-drill` | env_id | blue/green flip and rollback; erase + probe + proof row (phase 4) |
| 5 | `report` | env_id | writes the env report and the eval report to git summary and bootstrap S3 |
| 6 | `env-down` | env_id, force | see 14.6; also callable and scheduled |
| 7 | `sweep` | env_id | see 14.6; red job on any finding; plus next-day `cost-check` |
| 8 | `deploy-prod` (prod account only) | digests that passed the demo release gate | approved rolling deploy (14.8) |
| 9 | `drift` (scheduled; new ticket: terraform/github and scheduled drift workflow) | none | `terraform plan` on `bootstrap`, `github` and the prod stacks, with the read-only role `plan-ro`, one per account (daily is an ASSUMPTION); a difference is reported |

### 14.5a Per-workflow contract

Order and dependency: each job needs the one before it unless noted. "Fail" = what a failed job does; "Done" = the check that closes it. All run on GitHub-hosted runners with OIDC (role in brackets).

| Workflow | Needs | Creates on AWS | Destroys | Outputs / artifacts | Fail | Done |
|---|---|---|---|---|---|---|
| `bootstrap` (plan-ro, drift check only; first apply by Keshav locally) | none | once: S3 bucket (state, evals, ledger, persist caches; versioned, encrypted), OIDC provider + 3 roles, 2 Budgets + LLM alarm topic, ECR repos, Lambda reaper (conditional) | nothing | `bootstrap-outputs.json` | red job on drift; no auto-fix | plan shows 0 changes; no long-lived key in GitHub |
| infra = `10-preflight`, `20-build-images`, `30-infra` (env-admin) | `bootstrap` outputs | preflight none; images in ECR; `core` stack (VPC, RDS, Cognito pool, SSM, env S3, ECS cluster, task definitions, security groups, log groups, Glue/Athena) | nothing | image digests, `core` outputs, registry entry (status `building`) | umbrella auto-runs `env-down` unless `keep_on_fail`; preflight failure creates nothing | RDS available, Cognito pool and SSM params exist, tags present |
| ingest + index = `40-migrate-seed`, `50-ingest-index` (env-admin, `ecs run-task` of the api image) | `core` | Alembic schema, roles, RLS, 3 firms, users, honeytokens; bronze/silver/quarantine objects, chunks, embeddings gen 1, HNSW, gold tables via dbt | nothing | `seed-report`, `corpus_stats`, quarantine count | auto `env-down`; re-run is idempotent (bronze sha256, outbox keys) | `corpus_stats` rows match corpus input; chunk count > 0 for tenant `public`; cache hits make no embedding call |
| backend = `app` stack (env-admin) | images, `core`, ingest done | the app task service and the `kong` service, public and internal ALB, alarms | nothing | ALB DNS names, task digests | auto `env-down`; ECS circuit breaker rolls back a bad task | `/readyz` 200 through the public ALB; both tasks healthy |
| frontend = `edge` stack + `70-frontend` + `80-smoke` (env-admin) | backend | CloudFront (+ WAF flag), SPA bucket with OAC, public ALB listener rules, Cognito app client (callback URLs), SPA upload | nothing | public URL, `env-report.json` (URLs, timings) | auto `env-down`; S-A1 failure selects the ALB self-signed fallback | `80-smoke` green: login, 5 golden questions, SSE order, Langfuse trace, honeytoken probe = 0; registry status `up`, TTL armed |
| evals = `eval-run` (eval-rw) | env `up` | Langfuse dataset run, `evals/<run_id>/report.json` in bootstrap S3 | nothing | eval report, gate verdict ([13](13-evaluation-and-llmops.md)) | red job on gate failure; env stays up until TTL; `budget_usd` cap stops live calls | report written; verdict recorded; spend added to the ledger |
| report = `report` (eval-rw) | evals | nothing | nothing | env report + eval report in git job summary and bootstrap S3 | red job only | both files in S3 and linked in the summary |
| `env-down` + `sweep` (env-admin) | env registered, any status | nothing | `edge`, `app`, `core` stacks, env S3 versions and buckets, RDS (no final snapshot), log groups | `down-report.json`, `sweep-report.json` | re-run safe; reaper retries every 30 min; sweep red job names leftovers | sweep: 0 env-tagged and 0 untagged billable resources; registry `destroyed`; <= 25 min |
| `deploy-prod` (prod account) | demo release gate green, manual approval | promoted images, new task definition revisions (the `core` job definitions before `migrate`), expand-only migration, then `jobs schema-check` | nothing | release manifest ([16](16-everything-as-code.md)) | circuit breaker or alarm rolls back | rolling deploy stable |
| `drift` (plan-ro) | schedule | nothing | nothing | plan result | red job on any difference | plan shows 0 changes |
| PR CI (no AWS role; `terraform plan` only by dispatch with plan-ro) | none | nothing (service container only) | nothing | job results, SARIF from checkov and trivy | blocks merge | all jobs of 14.3 green |

`/llm/*` exposure test: the public ALB has no Kong target and defaults to 404, the Kong ALB is internal, and `key-auth` applies. TBD: the public ALB accepts only the CloudFront prefix list, so how the test reaches it is open ([10](10-open-questions.md)).

ASSUMPTION: in `eval-run` and `golden-gen`, sol calls (judge calibration, golden-gen) and all other judge calls go through the Kong container that the GitHub runner starts, with `KONG_OFFLINE_ROUTE_ENABLED=true`, because `/llm/*` of the env is not reachable from outside (D29, D33). The `eval-probe` run-task sidecar serves only retrieval, rerank and answer calls and keeps the flag `false`, so `/llm/offline` never exists inside AWS. The runner's Kong gets `OPENAI_API_KEY` from GitHub environment secrets; PR CI jobs do not get it.

Build budget: <= 60 min end to end. The 1b and 1c jobs run in parallel; ingest is bounded by embedding cache hits (D12). Per-step timings are measured by the skeleton and written to `env-report.json`; the `kong` service and the internal ALB add about 3-5 min (ESTIMATE).

### 14.6 env-down and sweep (D25)

`env-down` is for demo envs only and refuses the prod account (14.4.1). It is idempotent, safe to re-run, and runs even when `env-up` failed:

1. Export what must survive to the bootstrap bucket: Postgres spend ledger rows (export rules: [9.5](09-observability.md#95-spend-control)), eval reports, env report (D24).
2. Set the desired count of every ECS service of the env to 0 and wait.
3. In parallel: destroy `edge` (CloudFront disable + delete, WAF) and destroy `app` (both services, both ALBs).
4. Delete S3 object versions and delete markers with a CLI loop; do not rely on `force_destroy` alone (versioned-object coverage UNCONFIRMED, B section 5).
5. Destroy `core` (RDS with `skip_final_snapshot=true`, `delete_automated_backups=true`, `deletion_protection=false`; Cognito; SSM; log groups; Glue/Athena; VPC).
6. Mark the registry entry destroyed; call `sweep`.

Timing (ESTIMATE, B section 5): edge 10-15 min in parallel with app ~4 min, then core 8-10 min, about 20-25 min against the 25 min cap; if over, RDS delete moves into the parallel group. The margin is thin with two ALBs: measure in the first skeleton (fallback: 14.4).

`sweep` fails on any hit: (a) Resource Groups Tagging `GetResources` for `env=<env_id>` returns empty; (b) Resource Explorer search for resources without a `project` tag, minus an allowlist (default VPC pieces, service-linked roles, AWS-managed keys, bootstrap ARNs), is empty; (c) direct API checks per billable type (RDS instances, snapshots and automated backups; EC2 addresses, NAT gateways, volumes, snapshots, network interfaces, non-S3 VPC endpoints; ELBv2; ECS clusters; CloudFront; WAF; log groups; KMS pending deletion; Secrets Manager; Route 53; Cognito; Glue; Athena; S3 buckets other than bootstrap); (d) `aws-nuke` dry-run as an informational report (dry-run default and tag filters UNCONFIRMED, so not blocking); (e) next-day `cost-check` through Cost Explorer grouped by tag `env` (Budgets refresh 3 times a day, so they are not a detector, r5b-A8). Success = 0 env-tagged and 0 untagged billable resources.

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
| Code (api, worker, SPA, Kong config and plugin) | demo: merge to main, then a fresh `env-up` builds the sha, no in-place deploy. Prod: `deploy-prod` (below) | per object: [15](15-images-and-rollback.md) |
| Prompt, model, retrieval or index | release gate of [13.6](13-evaluation-and-llmops.md#136-release-gate) must pass in an `eval-run` on a built env | revert the commit; prompts are Git-canonical, so a revert restores them |
| Embedding model or chunking | `reindex-drill`: generation 2 built beside generation 1, ladder reruns, active pointer flips | flip the pointer back; generation 1 is deleted only after verify ([05-1](05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations)) |
| Schema | demo: Alembic forward migration, run by `40-migrate-seed`; in a destroyed-after-use env, rollback = rebuild from the previous sha. Prod: expand-only migration, so the previous image still runs | |
| Gate thresholds | refit and committed after a rerank-model change (D7); the committed file is invalid for the luna reranker (D36) | |

A demo env is "certified" only when `80-smoke` and the release gate are green; the verdict is in the report.

**`deploy-prod`** (D49, ADR-066, [ADR-073](../decision-logs.md), [ADR-074](../decision-logs.md); E8-T9): take the digests that passed the demo release gate; manual approval; copy, compare, sign and verify them ([15](15-images-and-rollback.md)); apply the `core` job definitions with the new digest before `migrate`, and run `jobs schema-check` after it; deregistration api 120 s, Kong 90 s; `stopTimeout` 120 s (longest turn about 30 s, ESTIMATE). No blue/green. Deploy order, circuit breaker, first-deploy baseline and rollback: [15.6](15-images-and-rollback.md#156-deploy-order-and-limits).

#### 14.8.1 Load test before each load step

| Part | Rule |
|---|---|
| Stub test | 1.5x the step's peak for 30 min against a stub OpenAI ($0 of tokens), with one task killed and one Valkey failover |
| Live check | then 10 min at 1 QPS: 600 x $0.00937 = $5.62 (ESTIMATE) |

Ticket E8-T10.

#### 14.8.2 Recovery and restore drill (D48)

| Failure | RPO | RTO (targets, not measured) | How |
|---|---|---|---|
| Task or Valkey node lost | 0 for saved data | seconds to 1 min | replacement; replica takes over |
| Zone lost | 0 | 1 to 2 min | RDS standby |
| Bad delete or migration | about 5 min | 2 h | point-in-time restore to a new instance, erasure replay, switch |
| Region lost | not covered | not covered | open question ([10](10-open-questions.md)) |

Prod backups: 14 days, deletion protection, final snapshot. Erasure writes a tombstone to S3 before erasing ([5.15](05-1-rls-indexes-versioning-and-deletion.md#515-erasure-lighter-variant-d13-d14-adr-047)); after a restore the newer tombstones are replayed and `/readyz` stays red until done (E7-T19). Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months (E7-T24).

**Jobs.** Retention runs once a day in the `worker`, under the same kind of advisory lock as the outbox relay. Erasure replay is a run-task that the operator starts after a restore.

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

### 14.10 Done-checks

- A clean clone: PR CI green with lockfile installs only; `eval-smoke` offline, 0 live calls, <= 5 min.
- `env-up` from nothing to green `80-smoke` in <= 60 min (bootstrap excluded), measured and in `env-report.json`.
- `env-down` + `sweep` in <= 25 min with 0 env-tagged and 0 untagged billable resources; next-day `cost-check` shows only session-hour items.
- A forced failure in `50-ingest-index` triggers auto `env-down`.
- A forgotten env is removed by the layer-1 reaper after TTL (test with ttl_hours=1).
- No long-lived AWS key exists in GitHub secrets (OIDC only).
- Prod: `env-down`, `sweep` and the reapers refuse the prod account id; `deploy-prod` needs approval and a forced bad image rolls back; the rollback drill, the load test (14.8.1) and the restore drill (14.8.2) pass before launch.

### 14.11 Open (UNCONFIRMED, for architecture section 6)

CloudFront on the free plan (S-A1); Lambda/EventBridge on the free plan (dev 5 spike); `force_destroy` coverage of versioned objects; CloudFront disable time; `aws-nuke` dry-run behaviour; ECS and Fargate on the free plan (one 1 vCPU / 2 GB task and one 0.5 vCPU / 1 GB task). S-K1 (Kong 3.9.5 `ai-proxy`, plugin load and export, D39) gates the `/llm/*` layout. S-C2 (Cognito same email in two tenants and the custom claim) does not gate delivery. dev 3 (CloudFront edge) stays conditional on S-A1 and dev 5 (Lambda layer-2 reaper) on its spike.

### 14.12 Superseded (v2, GCP)

The v2 deploy pipeline, `demo-up` / `demo-down`, Workload Identity Federation and the Cloud Run, Cloud SQL, Cloud Armor and BigQuery log sink steps (ADR-020, ADR-021) are replaced by ADR-052 and ADR-040.
