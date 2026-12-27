# tickets-fix-b: E8 findings

Line numbers are all changed lines of the file (several findings can share a file). Paths: context/finadvisor/epic/E8-observability/tickets/.

| id | files:lines | status |
|---|---|---|
| O1 | E8-T23:22-23,27-30,32,39-40,46-47 | FIXED. `switch` input, both modes of name/delete, drill paragraph, criteria, runbook line |
| O2 | E8-T19:24,40 | FIXED. Item 2 says images are found through the `jobs` definitions |
| O4 | E8-T5:22,42 | FIXED. Migration and criterion. The arch 05 `fa_worker` row is not mine (arch/) |
| O5 | E8-T25:23,25,28,30,43,46-47 | FIXED. E2-T2 note "never set in AWS" belongs to the other writer |
| O7 | E8-T13:22,33 | FIXED |
| O8 | E8-T20:28,40 | FIXED |
| O9 | E8-T22:24,26,38 | FIXED. Workflow passes `cutover` only when true, so false input cannot override the committed value |
| O10 | E8-T23:22-23,27-30,32,39-40,46-47; E8-T9:27 | FIXED. Grant in E8-T23 with criterion; E8-T9 points to it |
| O11 | E8-T3:22,33; E8-T15:33,46; E8-T16:44,54 | FIXED. No APP_PROFILE left in E8 |
| O12 | E8-T25:23,25,28,30,43,46-47 | FIXED |
| C1 (E8-T25) | E8-T25:23,25,28,30,43,46-47 | FIXED |
| C9 | E8-T12:29-30,46 | FIXED |
| S5 | E8-T10:6,8 | FIXED. plan.md table differs until rewritten |
| S6 | E8-T10:6,8 | FIXED. plan.md table differs until rewritten |
| S7 | E8-T12:29-30,46 | FIXED |
| O3 | E8-T13:23,34 | FIXED (part 2) |
| I5 (E8) | E8-T13:21,22,23,31,32,35 | FIXED (part 2) |
| I1 (prod) | E8-T13:21,22,23,31,32,35; E8-T12:32 | FIXED (part 2) |
| I3/I4 (prod) | E8-T13:21,22,23,32; E8-T12:34,46; E8-T15:33,46; E8-T14:25 | FIXED (part 2). E8-T9, T16, T18, T21, T22, T23, T26: no change needed |

## Final lists (prod)
Same as the demo "Final lists" in tickets-fix-a.md, with these differences.

- Env: `ENV_PROFILE=prod`. `api`, `worker`: `KONG_LLM_BASE_URL=https://<kong_internal_name>/llm`, `PERSIST_BUCKET`; `worker` also `BRONZE_BUCKET`, `ATHENA_WORKGROUP`. No `valkey`. `kong` rate limit 6000.
- `erase`, `erasure-replay` (`fa_worker`, no `kong`): env `ENV_PROFILE`, `ENV_ID`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS`, `KONG_LLM_BASE_URL`, `BRONZE_BUCKET`, `PERSIST_BUCKET`, `ATHENA_WORKGROUP`, `LANGFUSE_ENABLED`, `LANGFUSE_HOST`; secrets `DB_PASSWORD`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `VALKEY_URL`, `ERASURE_HASH_SALT`.
- `ingest`: demo row + `ERASURE_HASH_SALT`. `migrate`: demo row (`DB_ADMIN_USER`, `DB_ADMIN_PASSWORD` only when `fa_owner` is missing).
- Secrets: GitHub `prod` environment, SSM write-only; `secret_current`/`secret_versions`; `KONG_LLM_API_KEY_NEXT` only when it exists. Includes RDS master password and `ERASURE_HASH_SALT`.
- Buckets: one data bucket (`BRONZE_BUCKET`), one CloudFront log bucket, the prod bootstrap bucket as `PERSIST_BUCKET`, the SPA bucket.
- Grants: `api` read `silver/` and `erasure/replay-done/*`, no S3 write. `worker`/ingest read/write the six data prefixes, tombstones, caches. Erasure role: worker + version delete/list (data and `embeddings/`, `bronze-cache/`), `erasure/` markers. Ledger import get/put `ledger/*`. `eval-probe` get/put `embeddings/*`. `s3:ListBucket` where an object may be missing. `fa_owner` password: `migrate`, `seed`, `tenant-create`, `user-create`. RDS master password: `migrate`. Salt: `ingest`, `erase`, `erasure-replay`.
- Not covered: the demo E7-T7 gives `eval-probe` no `embeddings/*` grant; prod E8-T13 does.

Scripts (no --write): check_plan.py exit 1; its two FAILs are E8-T10 plan.md row (S5, S6) and "publish-diff content current: stale" (needs --write after all writers finish). links.py exit 0, 0 broken.
