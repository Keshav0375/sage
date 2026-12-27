# Tickets fix A (E7 side), 2026-12-27

## Findings

| id | files:lines | status |
|---|---|---|
| I1 | E7-T6:26,35; E7-T7:48; E7-T9:29,47,54,56,64,69; E7-T24:25 | FIXED |
| I2 | E7-T3:24,28; E7-T7:37,41,44,45,46,56 | FIXED (also removed the `persist/` prefix from E7-T3 (keys are `embeddings/`); added `ListBucketVersions` on the data bucket for the erasure drill (ASSUMPTION)) |
| I3 | E7-T6:27,34,44; E7-T7:40,43; E4-T9:26; E7-T23:25 | FIXED |
| I4 | E7-T6:33,35,45; E7-T7:38; E7-T9:23,39,40,67; E7-T11:24,37,52; E7-T13:25; E7-T21:32; E7-T22:23,34 | FIXED (runbook order for the consumer key written out; NEXT = old key in step 2 (ASSUMPTION)) |
| I5 (E7) | E7-T23:22,45; E7-T24:26,34 | FIXED |
| I6 | E7-T3:29,42 | FIXED |
| I7 | E7-T15:22; E7-T24:40 | FIXED |
| I8 | E7-T12:23,39; E4-T9:26,41 | FIXED |
| I9 | E7-T7:58; E7-T11:54; E7-T9:54,69 | FIXED (`jobs migrate` now logs the pgvector version, else the E7-T11 check cannot pass) |
| I10 | E7-T7:37,56 | FIXED |
| I11 | E7-T11:24,47; E7-T24:26 | FIXED |
| I12 | E7-T9:35,67; E7-T22:22 | FIXED |
| I14 | E7-T3:21,32; E4-T9:26 | FIXED |
| I16 | E7-T9:19 | FIXED |
| I17 | E7-T13:36 | FIXED |
| C1 (E7-T3, E4-T9) | E7-T3:34,49; E4-T9:29,44 | FIXED (E8-T25 part belongs to the E8 writer) |
| C2 | E7-T14:23,34 | FIXED |
| C3 | E7-T21:26,27,41,48 | FIXED |
| C8 | E5-T13:36; E7-T21:49 | FIXED |
| S2 | E7-T18:8 | FIXED |
| S3 | E7-T12:8 | FIXED |
| S4 | E7-T19:8 | FIXED |
| S8 | E7-T13:31 | FIXED |
| S9 (E7-T8) | E7-T8:38 | FIXED (`epic/v2-ticket-map.md:57` is outside my write list) |
| O5 (E2-T2 note) | E2-T2:24 | FIXED |

Files are under `context/finadvisor/epic/`; `E7-Tn` = `E7-infra-and-delivery/tickets/E7-Tn-*.md`.

## Final lists (as the tickets now say)

Common job row ("J"): env `ENV_PROFILE`, `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`; secrets `DB_PASSWORD`, `KONG_LLM_API_KEY`, `VALKEY_URL` (if E2-T8 made it required).

| Container / definition | Stack | DB user | Environment | Secrets |
|---|---|---|---|---|
| `migrate` | jobs | `fa_owner` (admin when `fa_owner` is missing) | J + `DB_ADMIN_USER` | J + `FA_OWNER_PASSWORD`, `FA_APP_PASSWORD`, `FA_WORKER_PASSWORD`, `FA_EVAL_PASSWORD`, `DB_ADMIN_PASSWORD` |
| `jobs reindex-owner-steps` (override on `migrate`) | jobs | `fa_owner` with `FA_OWNER_PASSWORD` | as `migrate` | as `migrate`; never uses `DB_ADMIN_*` |
| `seed` | jobs | `fa_owner` | J + `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION` | J + `SMOKE_USER_PASSWORD` |
| `ingest` job | jobs | `fa_worker` | J + `BRONZE_BUCKET`, `PERSIST_BUCKET`, `ATHENA_WORKGROUP`, `LANGFUSE_ENABLED`, `LANGFUSE_HOST`, `KONG_LLM_BASE_URL` (localhost) | J + `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`; from E7-T23 `ERASURE_HASH_SALT` |
| `eval-probe` job | jobs | `fa_eval` | J + `PERSIST_BUCKET`, `LANGFUSE_ENABLED`, `LANGFUSE_HOST`, `KONG_LLM_BASE_URL` (localhost) | J + Langfuse keys |
| `kong` sidecar (ingest, eval-probe) | jobs | none | `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=600` | `OPENAI_API_KEY` (ingest or eval project), `KONG_LLM_API_KEY`, Langfuse keys, `KONG_LLM_API_KEY_NEXT` if it exists |
| `schema-check` | jobs | `fa_app` | J | J |
| `ledger-import` (export and import) | jobs | `fa_app` | J + `PERSIST_BUCKET` | J |
| `smoke-ledger-check` | jobs | `fa_app` | J + `PERSIST_BUCKET` | J |
| `index-flip` | jobs (E7-T24) | `fa_worker` | J | J |
| `api` | app | `fa_app` | `ENV_PROFILE`, `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`, `KONG_LLM_BASE_URL` (internal ALB), `PERSIST_BUCKET`, `LANGFUSE_ENABLED`, `LANGFUSE_HOST`, `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `API_WORKERS`; from E7-T19 `RATE_LIMIT_USER_PER_MIN` | `DB_PASSWORD`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `VALKEY_URL` |
| `worker` | app | `fa_worker` | the `api` row without `COGNITO_*`, `API_WORKERS`, rate limit; plus `BRONZE_BUCKET`, `ATHENA_WORKGROUP` | as `api` |
| `valkey` | app | none | none | none |
| `kong` service | app | none | `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `KONG_STATUS_LISTEN`, `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT`, `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` | `OPENAI_API_KEY` (chat), `KONG_LLM_API_KEY`, Langfuse keys, `KONG_LLM_API_KEY_NEXT` if it exists |
| `reindex-drill` | app (E7-T24) | `fa_worker` | `api`+`worker` common row and `worker` row (ASSUMPTION) | as `worker` |
| `erasure-drill` | app (E7-T24) | `fa_worker` | same as `reindex-drill` | as `worker` + `ERASURE_HASH_SALT` |

Secret ARNs use `secret_current`.

SSM (core): `OPENAI_API_KEY`, `OPENAI_API_KEY_INGEST`, `OPENAI_API_KEY_EVAL`, `KONG_LLM_API_KEY`, `KONG_LLM_API_KEY_NEXT` (only when set), `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, DB role passwords, RDS master password, `SMOKE_USER_PASSWORD`, `VALKEY_URL`, the origin header value, and from E7-T23 `ERASURE_HASH_SALT`.

### Buckets
- Env data bucket (`BRONZE_BUCKET`, core): `bronze/`, `silver/`, `quarantine/`, `events/`, `gold/`, `athena-results/`.
- Persist bucket = bootstrap bucket (`PERSIST_BUCKET`): `envs/`, `registry/`, `releases/`, `evals/`, `ledger/`, `embeddings/`, bronze-cache prefix of E4-T3, `erasure/tombstones/`.
- SPA bucket (edge, `force_destroy`). One CloudFront log bucket (core, 30 days).

### Roles (`fa-<env_id>-<family>-task` / `-exec`; demo api+worker: `fa-<env_id>-app-task` / `-app-exec`)
Every role that reads a possibly missing object also has `s3:ListBucket`. Every exec role: ECR pull, logs, its definition's SSM secrets (all live versions). `kong`, ingest and eval-probe exec roles also read `KONG_LLM_API_KEY_NEXT`.

| Task role | S3 and other grants |
|---|---|
| `kong` | none |
| api part of `app` | read `silver/`; `xray:PutTraceSegments`; no S3 write of its own |
| worker part of `app`, ingest | read/write `bronze/ silver/ quarantine/ events/ gold/ athena-results/`; write `erasure/tombstones/`; read/write persist caches; Athena and Glue; X-Ray (worker only) |
| ledger import | get/put `ledger/*` |
| reindex drill | get/put `embeddings/*` |
| erasure drill | worker grants + `DeleteObjectVersion`, `ListBucketVersions` on the data bucket + `DeleteObject`, `DeleteObjectVersion`, `ListBucketVersions` on the persist cache prefixes |
| `seed` | `cognito-idp:AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser` |
| `migrate`, `eval-probe`, `schema-check`, `smoke-ledger-check`, `index-flip` | no S3 grant listed |
| Secrets special | `fa_owner` password: `migrate`, `seed`; RDS master password: `migrate` only; `ERASURE_HASH_SALT`: ingest (E7-T23), erasure drill (E7-T24) |

OIDC: `plan-ro` (read, `plan -lock=false`); `env-admin` (+ `s3:ListBucket` on bootstrap); `eval-rw` (+ `cognito-idp:AdminInitiateAuth` on env pools, `ssm:GetParameter` on the smoke password).

## Open points (not fixed; outside the findings)
1. `eval-probe` gets `PERSIST_BUCKET` but E7-T7 lists no S3 grant for its task role. It runs retrieval, which likely reads and writes `embeddings/`.
2. E4-T3 does not name the bronze-cache prefix. E7-T3 and E7-T7 refer to "the bronze-cache prefix of E4-T3".
3. The "api part" says "no S3 write"; api query embeddings may write the cache in prod (E8 split roles).

## Script exit codes (no `--write`)
- `check_plan.py`: exit 1. Failures: plan tables differ for E7-T12, E7-T18, E7-T19 (my `depends_on` edits, expected) and E8-T10 (the E8 writer's edit); `publish-diff content current` is stale until `--write` (it follows the ticket text). All other checks OK.
- `links.py`: exit 0, 0 broken (170 files).
