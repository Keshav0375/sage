> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 1. Context and goals (v3, AWS)


Source: [decision-v3](../../library/research/r5/decision-v3.md) (intro, D1-D28, R1-R5), amended by [decision-v3.1](../../library/research/r5/decision-v3.1.md) (D29-D39), and the frame `memory/workflows/wf-20261213-1421-3a8e/design-frame.md`. v2 (GCP) goals text is superseded by ADR-040 to ADR-057 and kept in git history.

### 1.1 Goal

FinAdvisor v3 is a personal learning project: how a big production AI system is built end to end. It is a compliance-aware RAG assistant for wealth advisors over a real public corpus, with three synthetic demo firms. Every claim is cited. Tier (1-3) and jurisdiction (US/EU/UK) access control is enforced in the database (RLS). PII is redacted before embedding, before LLM calls, in traces and on output (D6, D10, D13). Backend Python FastAPI, frontend React + TypeScript; the cloud deployment is built from scratch by manual-dispatch GitHub Actions and destroyed afterwards, leaving no billable resource (D25).

### 1.2 Intent and decisions (binding)

| Topic | Decision | Source |
|---|---|---|
| Nature | Personal learning project; no real clients; not an authorised firm; demo compliance floor: informational only, standing disclaimer, no personalised advice | decision-v3 intro; r5-Q3 |
| Money | AWS free plan us-east-1, $0 extra, Langfuse Hobby; the free option wins every tie; no plan upgrade. One exception: a prepaid OpenAI balance is needed, under the $25/month hard stop | R5, ADR-040, D24, D31 |
| Corpus | Real public sources S2 eCFR Part 275 (skeleton), S3, S4, S1 (phase 2), S5 eval seed only; three synthetic firms overlay public docs (tier 1/2/3, US/EU/UK, public docs under tenant `public`, honeytokens per firm) | D10 |
| Tenancy | RLS FORCE on every table, four roles; one cell `use1-a`, cell-ready keys, 421 on mismatch; no tenant-move runtime, no multi-login | D13, D27, ADR-049 |
| Gateway | Kong OSS DB-less (3.9.5): the inbound edge and the only path for every model call (`/llm/*`), with the custom `langfuse-tracer` plugin; providers are OpenAI, and Ollama for local use; PII and prompt guard in-app | D22, R4, D29-D34, ADR-041, ADR-054, ADR-055 |
| Data | Postgres outbox now, Kafka a later lane (D28 contract); Dagster dropped; dbt + bronze/silver/gold kept | D11, D14, ADR-046 |
| Eval | Synthetic golden set 400 items, 150 judge labels, judge gate TPR/TNR >= 0.8, four-arm ladder, cross-vendor judge on public + synthetic items only (vendor open, [10](10-open-questions.md)) | D15, D16, R1-R3 |
| Delivery | PR CI on GitHub-hosted runners; dispatch workflows bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report, then env-down + sweep | D17, D25, ADR-052 |

### 1.3 Non-goals

- Tickets and the GitHub board, edits to the product repo, AWS account creation, Kafka runtime, cells runtime, paid services or plan upgrades, Kong Enterprise plugins, real client data, legal advice (frame scope line).
- No cross-provider LLM fallback (D2); Ollama is not a production fallback (D32). No semantic answer cache (D8). No LLM guard classifier on the hot path (D6).
- No Redshift, Aurora, ElastiCache/Valkey, Secrets Manager, NAT, RDS Proxy, LIST partitions, Iceberg (decision-v3 D8, D14, D19, D20, D23).
- Private publisher items (497K private bucket, KIDs, ADV) are dropped (R3).
- No always-on environment: at 730 h/month the stack is ~$90 (ESTIMATE, [architecture](../architecture.md) 13.1), so it is built for demos and destroyed.

### 1.4 MVP critical gaps and where v3 fixes them

Gap IDs refer to [00-as-built-baseline.md](00-as-built-baseline.md) §13.

| Gap | MVP defect | v3 fix | Where | Decision |
|---|---|---|---|---|
| G-01 | Identity is an `X-User-Id` header over 4 hard-coded users | Cognito ID tokens verified in api (iss, aud, token_use, exp; cached JWKS); `custom:tenant_id` claim; entitlements from DB | 08, 12.1 | D21, ADR-042 |
| G-02 | `allUsers` invoker on backend and frontend | No public invoker: CloudFront -> ALB (prefix list + secret header) -> Kong -> api; task SG inbound from ALB only; RDS private | 08, 04 | D20, D22 |
| G-03 | `documents.raw_content` unredacted, returned to LLM and client | Raw bytes only in S3 `bronze/`; chunks are redacted before indexing | 05, 04-1 | D11, D6 |
| G-04 | `tool` / `tool_result` SSE events carry raw tool JSON | SSE has 8 typed events; no tool events on the default path | 12.8 | D1, D5 |
| G-05 | CI installs a non-existent `dev` extra | Lockfile installs; lint, mypy, unit, terraform fmt/validate, tflint, checkov, replay smoke | 14 | D17 |
| G-06 | Eval gate cannot run | `local` target on the runner with a pgvector service container; replay smoke 40 fixtures, 0 live calls | 13, 14 | D17, ADR-050 |
| G-07 | `suitability_rules` has no ingest path | TBD (not in decision-v3); see ADR-046 for the ingest path | 04-1 | ADR-046 |
| G-08 | LiteLLM shuffles traffic across providers under one name | LiteLLM removed; in-process `llm_gateway` picks the Kong route by role, and each route has one model; OpenAI live, Ollama local only | 12.1 | D2, D4, D30, D33 |
| G-09 | LiteLLM `fallbacks` key matches nothing | Tier degrade `gpt-6.1-terra` -> `gpt-6-luna` -> retrieval-only, tested | 12.3 | D2, D31 |
| G-10 | Backend `KONG_URL` points at itself | api calls Kong on localhost (`KONG_LLM_BASE_URL`, routes `/llm/*`); Kong calls OpenAI (Ollama in local compose only) | 04, 06 | R4, D22, D29, D33 |
| G-11 | No service-to-service wiring | One ECS service `app`, containers on localhost, Terraform wires ALB listener rules | 04, 14 | D18 |
| G-12 | `schema.sql` never applied; superuser + `SET ROLE` | Alembic via `ecs run-task` as `fa_owner`; non-superuser NOBYPASSRLS roles; startup asserts role flags and FORCE RLS | 05 | D13, D18 |
| G-13 | No frontend Dockerfile; `/api/*` rewrite to localhost | Vite SPA on S3 via CloudFront OAC; API on `/v1/*` | 04 | D18, D22 |
