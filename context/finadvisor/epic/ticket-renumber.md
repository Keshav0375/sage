# Ticket numbers, old to new (2026-12-27)

In E2 to E8 the ticket number is now the build order. Before, a new ticket got the next free number, so E2 started with T9.
E0 and E1 keep their numbers, because their pull requests are merged. Tickets that are not in the table keep their number.
Files written before this date use the old numbers: `library/research/`, `memory/workflows/` and FinAdvisor commits and code comments.
Old E2-T7 (#377, the local Ollama route) was removed on 2026-12-25; E2-T7 is now the rerank ticket.
Six tickets changed epic, because they need work from the later epic: old E4-T10, E4-T12, E5-T11 and E8-T8 are in E7; old E7-T20 and E7-T22 are in E8.

| Old | New | Issue | Title |
|---|---|---|---|
| E2-T1 | E2-T3 | #374 | Spikes S-L1 and S-E1: answer, embed and rerank through Kong |
| E2-T2 | E2-T4 | #375 | llm_gateway v0: frozen types and OpenAI adapter through Kong |
| E2-T3 | E2-T5 | #382 | Cost meter, llm_ledger appends and OpenAI replay cassettes |
| E2-T4 | E2-T9 | #390 | Build the answer workflow and SSE mapper with the eight events |
| E2-T5 | E2-T10 | #376 | Circuit breaker, terra to luna to retrieval-only, concurrency slot |
| E2-T6 | E2-T11 | #383 | Per-tenant monthly budgets and ledger export |
| E2-T8 | E2-T13 | #378 | Add the langfuse-tracer Kong plugin for one generation per model call |
| E2-T9 | E2-T1 | #473 | Spike S-K1: Kong 3.9.5 model egress without a licence |
| E2-T10 | E2-T2 | #474 | Add Kong model egress routes /llm/* to the compose stack |
| E2-T11 | E2-T6 | #475 | Replace Voyage embeddings with OpenAI embeddings through Kong |
| E2-T12 | E2-T7 | #476 | Replace Voyage rerank with luna scoring through Kong |
| E2-T13 | E2-T8 | none yet | Add Valkey to compose and CI, and move the answer cache to it |
| E2-T14 | E2-T12 | none yet | Limit requests per user and tenant in the api |
| E3-T1 | E3-T2 | #433 | Cognito managed login with PKCE, tokens in memory |
| E3-T2 | E3-T3 | #434 | fetch-based SSE client with sentence-gated rendering |
| E3-T3 | E3-T4 | #435 | Cited answer UI: sanitized markdown, citation panels |
| E3-T4 | E3-T5 | #437 | Degraded and refusal UI, disclaimer and licence footers |
| E3-T5 | E3-T6 | #438 | Playwright specs: login, streamed cited answer, refusal, 401 |
| E3-T6 | E3-T1 | #190 | Scaffold Vite + React 19 + TS frontend |
| E4-T10 | E7-T17 | #403 | Erasure ledger, erase_subject, proof and drill |
| E4-T11 | E4-T10 | #394 | Three synthetic firms overlay: tier, jurisdiction, honeytokens |
| E4-T12 | E7-T19 | none yet | Replay erasures from S3 after a database restore |
| E4-T13 | E4-T11 | none yet | Delete old messages and published outbox rows in batches |
| E5-T11 | E7-T14 | #417 | Add release gate, eval-run workflow and deterministic CI gate |
| E5-T12 | E5-T11 | #418 | Add online sampling and judge scoring on messages |
| E5-T13 | E5-T12 | #406 | Make prompts Git-canonical with best-effort Langfuse mirror |
| E7-T6 | E7-T8 | #368 | Terraform app: one ECS service, kong/api/worker task, ALB |
| E7-T7 | E7-T9 | #369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client |
| E7-T8 | E7-T10 | #370 | env-up workflows 1a-1g: preflight to frontend and smoke hook |
| E7-T9 | E7-T11 | #372 | env-down and sweep: destroy in order, prove zero leftovers |
| E7-T10 | E7-T6 | #363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka |
| E7-T11 | E7-T13 | #436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) |
| E7-T12 | E7-T15 | #373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E7-T13 | E7-T18 | #404 | reindex-drill and erasure-drill workflows |
| E7-T14 | E7-T16 | #371 | Release and rollback: tagged release, task-definition rollback |
| E7-T15 | E7-T7 | #43 | Kong edge routes and plugins in the DB-less kong.yml |
| E7-T16 | E7-T20 | none yet | Create the prod AWS account stack and block destroy tools |
| E7-T17 | E7-T21 | none yet | Terraform prod data: RDS Multi-AZ with backups and ElastiCache Valkey |
| E7-T18 | E7-T22 | none yet | Terraform prod app: tasks in 2 zones, autoscaling, scheduled floor |
| E7-T19 | E7-T23 | none yet | Prod edge: own domain, HTTPS to the origin and a WAF rate rule |
| E7-T20 | E8-T9 | none yet | Add the deploy-prod workflow with approval and alarm rollback |
| E7-T21 | E7-T24 | none yet | Add the restore drill: point-in-time restore and erasure replay |
| E7-T22 | E8-T10 | none yet | Load test prod with a stub OpenAI, a task kill and a Valkey failover |
| E8-T8 | E7-T12 | #207 | Structured JSON logging with redaction processor |
| E8-T9 | E8-T8 | none yet | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling |

## 2026-12-27 v3.3

Before = key at commit 7449ce2 (the key on GitHub). Keys not listed did not change.

| Before | After | Issue | Title |
|---|---|---|---|
| E5-T11 | E5-T12 | #418 | Add online sampling and judge scoring on messages |
| E5-T12 | E5-T13 | #406 | Make prompts Git-canonical with best-effort Langfuse mirror |
| E7-T2 | removed | #364 | Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins |
| E7-T3 | E7-T2 | #365 | Spike: Lambda and EventBridge inside the AWS free plan |
| E7-T4 | E7-T3 | #366 | Terraform bootstrap stack: state, ECR, OIDC roles, budgets |
| E7-T5 | E7-T6 | #367 | Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM |
| E7-T6 | E7-T5 | #363 | PR CI v3 deltas: PG17 service, IaC checks, no Kafka |
| E7-T7 | E7-T8 | #43 | Make fa-kong a service image: status 8100 and graceful stop |
| E7-T8 | E7-T11 | #368 | Add both ALBs to core and the app stack with api and kong services |
| E7-T9 | E7-T12 | #369 | Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client |
| E7-T10 | E7-T13 | #370 | env-up workflows 1a-1g: preflight to frontend and smoke hook |
| E7-T11 | E7-T16 | #372 | env-down and sweep: destroy in order, prove zero leftovers |
| E7-T12 | E7-T17 | #207 | Structured JSON logging with redaction processor |
| E7-T13 | E7-T18 | #436 | Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) |
| E7-T14 | E7-T19 | #417 | Add release gate, eval-run workflow and deterministic CI gate |
| E7-T15 | E7-T20 | #373 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E7-T16 | E7-T21 | #371 | Add _deploy and deploy-demo with per-object rollback |
| E7-T17 | E7-T23 | #403 | Erasure ledger, erase_subject, proof and drill |
| E7-T18 | E7-T24 | #404 | reindex-drill and erasure-drill workflows |
| E7-T19 | E8-T8 | none yet | Replay erasures from S3 after a database restore |
| E7-T20 | E8-T9 | none yet | Create the prod AWS account stack and block destroy tools |
| E7-T21 | E8-T12 | none yet | Terraform prod core: network, RDS Multi-AZ, Valkey, secrets and roles |
| E7-T22 | E8-T15 | none yet | Terraform prod app: three services in 2 zones with autoscaling |
| E7-T23 | E8-T22 | none yet | Prod cutover: app domain and Cognito callback, test the edge |
| E7-T24 | E8-T23 | none yet | Add the prod restore action and drill: restore, replay, switch |
| E8-T8 | E8-T16 | none yet | Prod alarms, OpenAI tier-cap alarm, Langfuse Core sampling |
| E8-T9 | E8-T18 | none yet | Add deploy-prod: approval, gate check, alarm rollback, smoke |
| E8-T10 | E8-T25 | none yet | Load test prod and run the rollback drill (launch gate) |
| new | E2-T14 | none yet | Add the api edge middleware: header strip, body limit, fuse, request id |
| new | E5-T11 | none yet | Add the per-tenant exact-scan check, the C3 run and the C5 arm |
| new | E7-T4 | none yet | Add terraform/github and the scheduled drift workflow |
| new | E7-T7 | none yet | Terraform core: IAM roles, security groups and log groups |
| new | E7-T9 | none yet | Terraform jobs: task definitions for run-task jobs |
| new | E7-T10 | none yet | Terraform core: both ALBs, listeners and rules |
| new | E7-T14 | none yet | Add the Cognito demo users and the release manifest |
| new | E7-T15 | none yet | Add jobs schema-check with a committed schema fingerprint |
| new | E7-T22 | none yet | Add the smoke check step and the live rollback drill |
| new | E8-T10 | none yet | Add the prod destroy guard and drift check |
| new | E8-T11 | none yet | Terraform dns-prod: zone and certificates |
| new | E8-T13 | none yet | Terraform prod core: secrets, roles, jobs and the schema-check schedule |
| new | E8-T14 | none yet | Add the infra-prod workflow with approval |
| new | E8-T17 | none yet | Promote images to prod: copy by digest, compare, sign, verify |
| new | E8-T19 | none yet | Add the weekly-digest job: rescan images, check that digests exist |
| new | E8-T20 | none yet | Add ops-prod: first prod tenants, users and corpus |
| new | E8-T21 | none yet | Run the first prod deploy from a runbook |
| new | E8-T24 | none yet | Sync Langfuse datasets, score configs and model prices from git |
| new | E8-T26 | none yet | Run the rollback drill (launch gate) |
| new | E8-T27 | none yet | Add the kustomize base and the kind CI job |

E7-T2 (#364) is removed.
