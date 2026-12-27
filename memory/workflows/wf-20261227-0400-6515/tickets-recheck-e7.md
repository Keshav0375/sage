# Tickets recheck, E7 side (independent checker, 2026-12-27)

**Verdict: FAIL.** All listed findings are FIXED. 2 new MAJOR (both in the key runbook, E7-T21), 0 BLOCKER, 11 MINOR.

`T7` = context/finadvisor/epic/E7-infra-and-delivery/tickets/ ; `A` = context/finadvisor/arch/deep-dive/.

## 1. Findings

| id | verdict | evidence |
|---|---|---|
| I1 | FIXED | T7 E7-T6:26 "master user name is `fa_admin`"; E7-T9:47 "`DB_ADMIN_USER` ... `DB_ADMIN_PASSWORD`"; E7-T9:69 two-run test (see N4) |
| I2 | FIXED | E7-T7:44-47 "ledger import: get and put on `ledger/*`"; E7-T3:28 "`s3:ListBucket` on the bootstrap bucket" |
| I3 | FIXED | E7-T6:27 "One env data bucket with the prefixes"; E7-T7:40; E4-T9:26 "`athena-results/` of the env data bucket" |
| I4 | FIXED (wiring) | E7-T6:33 "`secret_current` ... `core` outputs"; E7-T9:40; E7-T11:37; E7-T13:25. The runbook text has new defects N1, N2 |
| I5 (E7) | FIXED | E7-T23:22 "adds the SSM SecureString to `terraform/core/`"; E7-T24:26 "also has the secret `ERASURE_HASH_SALT`" |
| I6 | FIXED | E7-T3:29, :42 "`cognito-idp:AdminInitiateAuth` only on env-tagged pools"; A/08:96 agrees |
| I7 | FIXED | E7-T15:22 "without the per-generation HNSW indexes"; E7-T24:40 schema-check after owner steps |
| I8 | FIXED | E7-T12:23 "`force_destroy = true`", :39; E4-T9:26, :41 |
| I9 | FIXED | E7-T7:59 destroy criterion; E7-T11:54 "pgvector 0.8.1 or higher"; E7-T9:54 logs `pgvector_version` |
| I10 | FIXED | E7-T7:57 "writes S3 only under the worker prefixes of item 2" |
| I11 | FIXED | E7-T11:24 "family `fa-<env_id>-<name>`"; E7-T9:24; E7-T24:26 |
| I12 | FIXED | E7-T9:35 "`command` `[\"jobs\",\"smoke-ledger-check\"]`"; E7-T22:22 |
| I14 | FIXED | E7-T3:32 "`plan -lock=false`"; E7-T3:21 |
| I16 | FIXED | E7-T9:19 "E8-T13 adds `erase` and `erasure-replay`" |
| I17 | FIXED | E7-T13:36 "destroy each real env by hand" (incomplete, N8) |
| C1 (E7-T3, E4-T9) | FIXED | E7-T3:34, :49; E4-T9:29, :44 (but see N9) |
| C2 | FIXED | E7-T14:23 "`COPY backend/scripts/ ./scripts/`", :34 |
| C3 | FIXED | E7-T21:26 "Demo: there is no `worker` service", :41, :48 |
| C8 | FIXED | E5-T13:36 revert test; E7-T21:49 runbook rows |
| S2 | FIXED | E7-T18:8 lists `E7-T14` once |
| S3 | FIXED | E7-T12:8 has `E7-T11` |
| S4 | FIXED | E7-T19:8 has `E7-T14` |
| S8 | FIXED | E7-T13:31 "E8-T10 fills it" |
| S9 | FIXED | E7-T8:38 "the ALB (E7-T10)"; epic/v2-ticket-map.md:57 "E7-T10" |
| O5 (E2-T2) | FIXED | E2-T2:24 "except in the load test (E8-T25)" |

## 2. Env, secret, role and bucket lists
They agree across E7-T3, T6, T7, T9, T11, T13, T19, T21-T24 and with `backend/src/config.py` for the DB, FA_*, Cognito, Langfuse and persist names. Names not in config.py today come from earlier tickets (KONG_LLM_* E2-T4, VALKEY_URL E2-T8, API_WORKERS E2-T14, BRONZE_BUCKET E4-T3, ATHENA_WORKGROUP E4-T9); `ENV_ID` is added by the later E7-T17, harmless (`extra="ignore"`). 0003 matches the tickets: it needs a superuser or the database owner with CREATEROLE, hands all public tables to `fa_owner`, and keeps the admin a member. 0004 and 0005 create no table. Gaps: N5, N6, N7.

## 3. Walk (env-up, rotation, failed deploy, env-down)
Every login and grant on the path has an earlier builder, and no criterion needs a higher-numbered ticket. The forward key rotation is safe. Gaps: the rollback of the consumer key (N1), the 7-day wait (N2), and N3, N5, N8, N10, N11.

## 4. Additions beyond the fix texts
- `migrate` keeps `fa_owner` as owner, logs pgvector: right (N4 is wording on how to detect the role).
- `ListBucketVersions` on the data bucket: right. Erasure must list versions to delete them; A/08:90 agrees.
- Rotation order: forward right, no moment where api or worker uses a refused key. Rollback and removal wrong (N1, N2).
- E7-T24 env rows: right; one test is not extended (N7).

## 5. `eval-probe`
It needs neither get/put on `embeddings/*` nor, for that purpose, `PERSIST_BUCKET`. Only document vectors are cached (`backend/src/retrieval/embeddings.py:155` "Only document vectors are cached"; E2-T6:61 "the query path is never cached"), and eval-probe serves retrieval, rerank, answer and `budget_left` (E7-T19:21, :26). The grant is an over-grant, not a failure (N6).

## New items

| id | grade | file:line | quote |
|---|---|---|---|
| N1 | MAJOR | T7 E7-T21:32 | "secret rollback (set `secret_current` back in git, apply `core`, then `_deploy` with `current`" |
| N2 | MAJOR | T7 E7-T21:32 | "then remove `v1` and revoke the old key"; "(3) unset `KONG_LLM_API_KEY_NEXT`, remove `v1` and deploy" |
| N3 | MINOR | T7 E7-T21:32; E2-T2:24 | "set `KONG_LLM_API_KEY_NEXT` to the old key (the two values must differ)" |
| N4 | MINOR | T7 E7-T9:54 | "When the role `fa_owner` does not exist, `migrate` connects as this admin" |
| N5 | MINOR | T7 E7-T6:26, :35 | no ticket creates or outputs the database that `DB_NAME` names |
| N6 | MINOR | T7 E7-T7:46 | "`eval-probe`: get and put on `embeddings/*`" |
| N7 | MINOR | T7 E7-T24:26; E7-T23:8; E7-T24:8 | "Extend `...::test_job_set`" only; depends_on gaps |
| N8 | MINOR | T7 E7-T13:36; E7-T16:31 | "destroy each real env by hand, in the order `app`, `jobs`, `edge`, `core`" |
| N9 | MINOR | T7 E7-T3:34 | no CI job runs `tests/smoke/` (E7-T18, E7-T22) |
| N10 | MINOR | T7 E7-T22:31 | "`manifest=new:<run id of a bad api image>`" |
| N11 | MINOR | E4-T3:23; T7 E7-T21:26 | a value that can be unset |

## Exact fixes

**N1.** With one `secret_current`, Kong and the callers move together. After rotation step 2, `KONG_LLM_API_KEY_NEXT` holds the old key, so setting `secret_current` back gives Kong the old key twice. Kong deploys first and then refuses the new key that api still sends. (That Kong may also refuse to load two equal credentials is an inference, not tested.) A/06:135 "revert the callers only; Kong keeps both" cannot be done as written. In E7-T21 item 8, add after the three rotation steps: "To roll back the consumer key: set `KONG_LLM_API_KEY_NEXT` to the new key and set `secret_current` back to `v1` in the same change, then `30-infra` and `_deploy` with `current`. Kong then accepts both keys while the callers go back."

**N2.** A/06:135 and A/08:108 remove the old key only after the 7-day window; the ticket has no wait, and removing it ends the rollback that the same runbook offers. Replace "then remove `v1` and revoke the old key; a leaked key is revoked at once" with "after the 7-day rollback window remove `v1` and revoke the old key; a leaked key is revoked at once". Replace "(3) unset ..." with "(3) after the 7-day window, unset `KONG_LLM_API_KEY_NEXT`, remove `v1` and deploy."

**N3.** `KONG_LLM_API_KEY_NEXT` is overwritten in place, so between `30-infra` and `_deploy` a restarted old Kong task reads the same key twice. E2-T2 `entrypoint.sh` bullet, add: "When `KONG_LLM_API_KEY_NEXT` equals `KONG_LLM_API_KEY`, render no second credential (`test_render.py`)."

**N4.** A login cannot tell a missing role from a wrong password. Replace the quoted sentence with: "When `DB_ADMIN_USER` is set and the login as `DB_USER` fails authentication, `migrate` connects as this admin and reads `pg_roles`; it goes on only when `fa_owner` is missing. With `DB_ADMIN_USER` unset (compose, CI), `migrate` works as before."

**N5.** E7-T6 item 2, add: "The instance has the database `finadvisor` (`db_name`, ASSUMPTION), owned by `fa_admin`; its name is a `core` output and is the value of `DB_NAME`." (0003 needs the admin to own the database.) E7-T6 item 7: add the database name and the Athena workgroup name to the outputs.

**N6.** Smallest text, E7-T7:46: "`eval-probe`: no S3 grant (it embeds queries only, and query vectors are not cached);". Change A/08:91 and E8-T13:32 with it, else leave all as it is. `PERSIST_BUCKET` in E7-T9:50 may stay.

**N7.** E7-T24 item 3, end: "and `test_container_env` with the environment and secrets of `index-flip`." Add `E7-T9` to E7-T23 `depends_on`; add `E7-T15` to E7-T24 `depends_on`.

**N8.** E7-T13:36, add: "Before `core`, delete all object versions of the data bucket and the log bucket." E7-T16:31, add: "`terraform destroy` of `core` and `edge` also gets every required variable; secret `TF_VAR`s get dummy values."

**N9.** E7-T3 item 8: "`python -m pytest tests/infra`" becomes "`python -m pytest tests/infra` (E7-T18 adds `tests/smoke`)". E7-T18 build, add: "The `iac` job also runs `pytest tests/smoke`."

**N10.** In a `new` run the bad `fa-api` also runs `migrate` (E7-T21:28), so a broken image stops before any service changes. E7-T22:31: "a bad api image (`jobs migrate` and `schema-check` pass, the `api` health check fails)".

**N11.** E4-T3 item 2, add: "With `PERSIST_BUCKET` unset, skip the cache (compose, CI)." E7-T21 item 2, add: "`_deploy` passes `TF_VAR_rate_limit_user_per_min` to every `app` apply, as `60-backend` does (E7-T19)", else a deploy resets the limit to 6.

## Not checked
Scripts `check_plan.py` and `links.py` were not rerun. E8 tickets, plan.md tables, GitHub and AWS are out of scope. E7-T1, T2, T4 were not read. No Kong or Terraform behaviour was run.
