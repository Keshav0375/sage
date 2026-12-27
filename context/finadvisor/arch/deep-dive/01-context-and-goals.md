> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 1. Context and goals (v3, AWS)


Source: [decision-v3](../../library/research/r5/decision-v3.md) (intro, D1-D28, R1-R5), amended by [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29-D40) and [decision-v3.2](../../library/research/r5/decision-v3.2.md) (D41-D50), and [decision-v3.3](../../library/research/r6/decision-v3.3.md) (ADR-068 to ADR-077), and the frame `memory/workflows/wf-20261213-1421-3a8e/design-frame.md`. v2 (GCP) goals text is superseded by ADR-040 to ADR-057 and kept in git history.

### 1.1 Goal

FinAdvisor v3 is a personal learning project: how a big production AI system is built end to end. It is a compliance-aware RAG assistant for wealth advisors over a real public corpus, with three synthetic demo firms. Every claim is cited. Tier (1-3) and jurisdiction (US/EU/UK) access control is enforced in the database (RLS). PII is redacted before embedding, before LLM calls, in traces and on output (D6, D10, D13). Backend Python FastAPI, frontend React + TypeScript; the demo deployment is built from scratch by manual-dispatch GitHub Actions and destroyed afterwards, leaving no billable resource (D25). The prod profile ([1.5](#15-two-profiles-demo-and-prod-d42)) stays on.

### 1.2 Intent and decisions (binding)

| Topic | Decision | Source |
|---|---|---|
| Nature | Personal learning project; no real clients; not an authorised firm; demo compliance floor: informational only, standing disclaimer, no personalised advice | decision-v3 intro; r5-Q3 |
| Money | Demo: AWS free plan us-east-1, $0 extra, Langfuse Hobby; the free option wins every tie; no plan upgrade. One exception: a prepaid OpenAI balance, split into tenant budgets that add up to $25/month. Prod: paid ([2.5](02-quality-attributes.md#25-cost-monthly-us-east-1)) | R5, ADR-040, D24, D31, D42, D45 |
| Corpus | Real public sources S2 eCFR Part 275 (skeleton), S3, S4, S1 (phase 2), S5 eval seed only; three synthetic firms overlay public docs (tier 1/2/3, US/EU/UK, public docs under tenant `public`, honeytokens per firm) | D10 |
| Tenancy | RLS FORCE on every table, four roles; one cell `use1-a`, cell-ready keys, 421 on mismatch; no tenant-move runtime, no multi-login | D13, D27, ADR-049 |
| Gateway | Kong OSS DB-less (3.9.5): internal only (`/llm/*`), the only path for every model call, with the custom `langfuse-tracer` plugin; the api is the edge; the only provider is OpenAI; PII and prompt guard in-app | D22, R4, D29-D34, D40, ADR-054, ADR-055, [ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only), [ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb) |
| Data | Postgres outbox now, Kafka a later lane (D28 contract); Dagster dropped; dbt + bronze/silver/gold kept | D11, D14, ADR-046 |
| Eval | Synthetic golden set 400 items, 150 judge labels, judge gate TPR/TNR >= 0.8, four-arm ladder, cross-vendor judge on public + synthetic items only (vendor open, [10](10-open-questions.md)) | D15, D16, R1-R3 |
| Delivery | PR CI on GitHub-hosted runners; dispatch workflows bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep | D17, D25, ADR-052 |

### 1.3 Non-goals

- Tickets and the GitHub board, edits to the product repo, creating AWS accounts as part of arch work (the prod account is a ticket), Kafka runtime, cells runtime, paid services or plan upgrades for the demo, Kong Enterprise plugins, real client data, legal advice (frame scope line).
- No cross-provider LLM fallback (D2). No semantic answer cache (D8). No LLM guard classifier on the hot path (D6).
- No Redshift, Aurora, Secrets Manager, RDS Proxy, LIST partitions, Iceberg, in both profiles (decision-v3 D14, D19, D23). No NAT in demo; prod has one NAT gateway per zone ([08](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22)). Valkey is used for three things only (D41): a container in demo, ElastiCache in prod.
- Private publisher items (497K private bucket, KIDs, ADV) are dropped (R3).
- No always-on demo: the demo stack costs about $0.19 an hour (ESTIMATE, [02 2.5](02-quality-attributes.md#25-cost-monthly-us-east-1)), so it is built for demos and destroyed. Only prod is always on.
- No second region, Kafka, Kubernetes in the release path or microservices: no number justifies them yet (decision-v3.2 section 8, [ADR-068](../decision-logs.md#adr-068-platform-is-ecs-fargate-arm-not-eks)).

### 1.4 MVP critical gaps and where v3 fixes them

Gap IDs refer to [00-as-built-baseline.md](00-as-built-baseline.md) §13.

| Gap | MVP defect | v3 fix | Where | Decision |
|---|---|---|---|---|
| G-01 | Identity is an `X-User-Id` header over 4 hard-coded users | Cognito ID tokens verified in api (iss, aud, token_use, exp; cached JWKS); `custom:tenant_id` claim; entitlements from DB | 08, 12.1 | D21, ADR-042 |
| G-02 | `allUsers` invoker on backend and frontend | No public invoker: CloudFront + WAF -> public ALB (prefix list + secret header) -> api; a security group per service; RDS private; prod tasks have no public IP | 08, 04 | D20, D22, ADR-070 |
| G-03 | `documents.raw_content` unredacted, returned to LLM and client | Raw bytes only in S3 `bronze/`; chunks are redacted before indexing | 05, 04-1 | D11, D6 |
| G-04 | `tool` / `tool_result` SSE events carry raw tool JSON | SSE has 8 typed events; no tool events on the default path | 12.8 | D1, D5 |
| G-05 | CI installs a non-existent `dev` extra | Lockfile installs; lint, mypy, unit, terraform fmt/validate, tflint, checkov, replay smoke | 14 | D17 |
| G-06 | Eval gate cannot run | `local` target on the runner with a pgvector service container; replay smoke 40 fixtures, 0 live calls | 13, 14 | D17, ADR-050 |
| G-07 | `suitability_rules` has no ingest path | TBD (not in decision-v3); see ADR-046 for the ingest path | 04-1 | ADR-046 |
| G-08 | LiteLLM shuffles traffic across providers under one name | LiteLLM removed; in-process `llm_gateway` picks the Kong route by role, and each route has one model; OpenAI only | 12.1 | D2, D4, D30, D33, D40 |
| G-09 | LiteLLM `fallbacks` key matches nothing | Tier degrade `gpt-6.1-terra` -> `gpt-6-luna` -> retrieval-only, tested | 12.3 | D2, D31 |
| G-10 | Backend `KONG_URL` points at itself | api, worker and jobs call Kong at `KONG_LLM_BASE_URL` (internal ALB, routes `/llm/*`; ingest and eval-probe use a sidecar); Kong calls OpenAI | 04, 06 | R4, D22, D29, D33, ADR-071 |
| G-11 | No service-to-service wiring | ECS services `api`, `kong`, `worker` (demo: one task plus a `kong` service); Terraform wires the public and internal ALBs | 04, 14 | D18, ADR-072, ADR-075 |
| G-12 | `schema.sql` never applied; superuser + `SET ROLE` | Alembic via `ecs run-task` as `fa_owner`; non-superuser NOBYPASSRLS roles; startup asserts role flags and FORCE RLS | 05 | D13, D18 |
| G-13 | No frontend Dockerfile; `/api/*` rewrite to localhost | Vite SPA on S3 via CloudFront OAC; API on `/v1/*` | 04 | D18, D22 |

### 1.5 Two profiles: demo and prod (D42)

One codebase, two profiles ([decision-v3.2](../../library/research/r5/decision-v3.2.md), ADR-059).

| Topic | Demo | Prod |
|---|---|---|
| Life | built on demand, destroyed after use | always on |
| AWS account | free plan | separate paid account, no destroy tools |
| Compute and data | 1 task `[api, worker, valkey]` plus a `kong` service behind an internal ALB ([ADR-075](../decision-logs.md#adr-075-demo-runs-the-real-kong-path)); single-AZ RDS | three services `api`, `kong`, `worker` in 2 zones ([ADR-072](../decision-logs.md#adr-072-three-services-and-scaling-on-open-streams)), Multi-AZ RDS, ElastiCache Valkey |
| Goal | show the system works | run with real money |

Prod targets (ASSUMPTION): availability and recovery in [2.2](02-quality-attributes.md#22-availability), load steps L1-L3 in [2.3](02-quality-attributes.md#23-scale-envelope), cost in [2.5](02-quality-attributes.md#25-cost-monthly-us-east-1). Prod is designed, not built; nothing is measured.
