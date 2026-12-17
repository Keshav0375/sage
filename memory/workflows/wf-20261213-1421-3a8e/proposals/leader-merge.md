# Leading design = proposal B with these deviations (from A and C)

Base: proposals/B-production.md. Deviations the designer intends to apply:
1. Compute: ONE ECS service `app`, one Fargate ARM task (1 vCPU / 2 GB) with three containers on localhost: kong (edge only), api, worker (outbox relay, standing). Ingest/migrate/eval-probe/drills are `ecs run-task` of the api image (A, C). Not three services.
2. Kong is at the inbound edge only (ALB -> Kong -> api). LLM egress goes direct from the in-process `llm_gateway` to Anthropic/Voyage; Kong does not proxy /v1/messages (C reading of r5b A4; r5b wording said "plain reverse proxy for the Anthropic /v1/messages route").
3. Edge: CloudFront (HTTPS on *.cloudfront.net) -> ALB (HTTP, prefix list + secret header) -> Kong; SPA on S3 via CloudFront OAC; Cognito managed login + PKCE. Fallback if CloudFront is blocked on the free plan: ALB HTTPS with an imported self-signed cert, SPA served by api. WAF on CloudFront, flag default on.
4. Spend ledger: Postgres table in env, exported to the bootstrap S3 bucket at env-down; preflight reads S3. No DynamoDB.
5. TTL: GitHub cron reaper (layer 1) + bootstrap Lambda reaper deleting ECS service/ALB/RDS at TTL+2h (layer 2, C), only if Lambda/EventBridge pass the free-plan spike.
6. RDS backups off (`backup_retention_period=0`), no log exports, no enhanced monitoring (C).
7. Warehouse erasure probe: plain Parquet, erase = rewrite + rebuild gold, assert 0 rows and no S3 key holds the id; Iceberg deferred (C), not Iceberg VACUUM (B).
8. Eval harness has two targets: `local` (GitHub runner + pgvector service container, used for PR smoke, retrieval ladder, golden filters) and `env` (live API URL, used by env-up `evals` job for e2e). Golden set, labels, prompts, eval reports live in git (C) plus bootstrap S3.
9. Embedding cache (sha256(chunk)+model) and bronze cache in a bootstrap persist bucket so rebuilds re-embed only misses (C).
10. `env-up` failure auto-runs `env-down` unless keep_on_fail (both).
11. Workflow names follow Keshav's order: bootstrap -> infra -> ingest+index -> backend -> frontend -> evals -> report; then env-down + sweep.
12. Answer max_tokens 600, prompt asks <= 180 words (full-answer p95 8 s risk, C).
