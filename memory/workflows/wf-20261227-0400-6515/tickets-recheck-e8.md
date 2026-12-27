# Tickets recheck: E8 side and arch side (skeptic, 2026-12-27)

**Verdict: FAIL.** 0 BLOCKER, 4 MAJOR (N1 to N4), 9 MINOR. All listed findings are fixed in the text; four defects remain in or beside the new text.

`P` = /Users/keshav/Projects/sage/context/finadvisor ; `T8/` = P/epic/E8-observability/tickets ; `A/` = P/arch/deep-dive. `T13` = T8/E8-T13-... and so on.

## 1. E8 ticket findings

| id | status | evidence (file:line, quote) |
|---|---|---|
| O1 | FIXED (new defect N3) | T23:22 input `switch`; T23:27 "In `drill` mode with `switch=false` delete the instance"; T23:47 "with `switch=true` and the switch PR" |
| O2 | FIXED | T19:24 "Find images through the `jobs` definitions too"; T19:40 "after the `scope=data` run of E8-T18" |
| O3 | FIXED (M1) | T13:23 "Both get every environment value and secret of the prod `worker` service" |
| O4 | FIXED | T5:22 "add a migration that grants ... to `fa_worker`"; T5:42 criterion; A/05:49,67 |
| O5 | FIXED (N4, M6) | T25:23 stub from `fa-api`, roles/SG/log group in `terraform/core/`; T25:46 "no stub resource, no extra rule" |
| O7 | FIXED | T13:22 "a log group `/fa/<env_id>/<family>`"; T13:33 criterion |
| O8 | FIXED (new defect N2) | T20:28 "also has `COGNITO_USER_POOL_ID`, ... `SMOKE_USER_PASSWORD`"; T20:40 |
| O9 | FIXED | T22:26 "commit `cutover = true`"; T22:38 criterion |
| O10 | FIXED (N3) | T23:28 "delete `fa-drill-*` instances"; T23:29 "new resource address"; T9:27 |
| O11 | FIXED | T3:22 "`ENV_PROFILE` ... add no second setting"; T15:33; T16:44; grep finds no `APP_PROFILE` in any ticket |
| O12 | FIXED | T25:28 "run `api` with 2 vCPU (`load_step=L2` ...)" |
| I5 (E8-T13) | FIXED (new defect N1) | T13:21 salt in SSM from a GitHub `prod` secret; T13:22 execution roles; T13:35 |
| C1 (E8-T25) | FIXED | T25:30 "the `compose` job runs `tests/load/test_stub_openai.py`"; T25:47 |
| C9 | FIXED | T12:46 `test_demo_parts_in_prod` |
| S5 | FIXED | T10:8 has "E7-T16" |
| S6 | FIXED | T10:6 size "S" |
| S7 | FIXED | T12:29 "Remove the precondition of E7-T6 on `profile=prod`" |

## 2. Arch and prose

| id | status | evidence |
|---|---|---|
| S10=O6 | FIXED | P/epic/plan.md:38 adds E7-T22; :40 "14 alarms", rollback drill (E8-T26); :228 adds E7-T7, T9 |
| S11=C7, C4, C6 | FIXED (M2) | A/16:49 "E1-T8, E5-T10"; A/16:56 `backend/src/ops/cognito_user.py`; A/16:16 `.dockerignore` |
| S12=C5 | FIXED | A/13:54 "does not run; trigger: the first DE or FR document" |
| C10 | FIXED | A/14:38 one `kong-config` row; A/16:23; no `kong-plugin` left in arch |
| I1 | FIXED | A/05:65, A/06:125 "only when `fa_owner` does not exist" |
| I2 | FIXED | A/08:89-91 |
| I3 | FIXED (M3) | A/05:11-12 one env data bucket `BRONZE_BUCKET` |
| I4 | FIXED | A/06:135 `secret_versions`, `secret_current`; A/08:106-109 agree |
| I5 | FIXED (M4) | A/05-1:89, A/06:125 `ERASURE_HASH_SALT` |
| I6 | FIXED | A/08:96 `cognito-idp:AdminInitiateAuth` |
| I7 | FIXED | A/05-1:83 "`jobs schema-check` leaves out these per-generation HNSW indexes" |
| O1 | FIXED | A/14:210 `switch=true` for the launch drill |
| O4 | FIXED | A/05:49,67 |
| O5 | FIXED | A/07:90, A/08:58 |

File length: every arch file except the exempt 00-as-built-baseline.md is 250 lines or less (max 244, A/14).

## 3. Env, secret, role and bucket lists (E8-T9, T12-T16, T18, T20)
They agree on variable names, buckets and DB users. Against FinAdvisor master 2f68949 `backend/src/config.py`: today `ANTHROPIC_API_KEY` is required and is in no list; E2-T2 removes it and E2-T4 makes `KONG_LLM_API_KEY` required, both before E7, so the lists hold. Migration 0003 header matches I1. Disagreements: N1 (criterion against E7-T7/T24 roles), N2 (secret without grant), M1.

## 4. First prod deploy, then restore drill with `switch=true`
- Order holds: no criterion needs a higher-numbered ticket. E8-T19 is now closable after E8-T18.
- First `migrate`: admin `fa_admin` (core output, T12:30), `DB_ADMIN_PASSWORD` from SSM (T13:21), grant on the `migrate` execution role. OK.
- `deploy-prod` data, `scope=all`, smoke, cutover: logins, values and builders exist, except the `user-create` execution role in `ops-prod` (N2).
- Restore drill: builder, grants and job env exist. `replay` needs `--since`, which no step passes (M5).
- Switch PR: `removed` + `import` do not destroy the old or new instance in prod; the new resource keeps no stated `prevent_destroy`, and the `import` block sits in a stack the demo also applies (N3).

## 5. Load test
- Roles, security group, log group are in `terraform/core/` (T25:23): yes.
- Off by default: implied by the `load_test=false` criterion (T25:46), the default is not stated; no egress 443 for the stub (M6).
- Start order (`infra-prod`, then `deploy-prod`) changes no traffic in the first step. The ticket does not say that real traffic goes to the stub, or to a removed stub during revert (N4).

## Open items

### N1 MAJOR: the E8-T13 role test cannot pass with the drill roles of E7
T13:32 "only the execution roles named in item 2 read `ERASURE_HASH_SALT`" and "each role has the grants of item 2 and no more for S3". `core` is shared, so the prod plan also has the reindex drill and erasure drill roles (E7-T7:45,47), and E7-T24 item 3 lets the erasure drill execution role read the salt. Item 2 (T13:22) lists neither.
Fix, T13:22: after "Ledger import (export and import): get and put on `ledger/*`." add "Reindex drill: get and put on `embeddings/*`. The erasure drill role keeps the grants of E7-T7 item 2." Replace "The `ingest`, `erase` and `erasure-replay` execution roles read `ERASURE_HASH_SALT`." with "The `ingest`, `erase`, `erasure-replay` and erasure drill (E7-T24) execution roles read `ERASURE_HASH_SALT`."

### N2 MAJOR: `user-create` takes a secret that no role is told to read
T20:28 "and the secret `SMOKE_USER_PASSWORD`". The execution role exists since E8-T13 and reads "the SSM secrets of its definition" at that time, without this one; item 6 adds roles only "if E7-T9 and E8-T13 did not"; `test_roles` (T20:40) does not check the read. The task fails at start in E8-T21. A `core` change also needs a new `infra-prod` run.
Fix, T20:28, append: "Add the read of that parameter to the `user-create` execution role in `core`; run `infra-prod` before the job (E8-T21 step 3)." T20:40, before the test name add: "and the `user-create` execution role can read the `SMOKE_USER_PASSWORD` parameter". T8/E8-T21 step 3, start: "`infra-prod` again (E8-T20 changed `core`), then `tenant-create` ...".

### N3 MAJOR: the switch PR breaks every later demo `env-up`
T23:29 "imports the new one into `terraform/core/` (`import` block)". `terraform/core/` serves demo and prod (`profile`). An `import` of `fa-restore-<date>` fails in the demo account, where it does not exist; the demo release gate then cannot run, so no new prod build can pass. "identifier ... every reference moves to it" would also rename the demo instance. The launch drill now really does this switch.
Fix, T23:29, replace "imports the new one ... (`import` block)" and the sentence "The imported instance gets ... moves to it." with: "imports the new one into `terraform/core/`. The new resource uses `for_each` over a one-element set, and the `import` block is `to = <address>[each.key]` with `for_each = var.profile == \"prod\" ? toset([\"main\"]) : toset([])`. Only the prod identifier becomes `fa-restore-<date>`; every reference moves to the new address, which keeps `prevent_destroy` and `deletion_protection`." T23:45, add: "and the demo plan of `terraform/core/` has no import". (Terraform `import` `for_each` needs 1.7+; the repo pins 1.17.)

### N4 MAJOR: the load test sends real users to the stub, and the ticket does not say so
T25:23 "Kong's upstream (`OPENAI_UPSTREAM_URL`, E2-T2) points to it". T25:36 runs it "before each later step", when real users are on prod. They get stub answers for the whole run. At revert, one apply removes the stub while old `kong` tasks still point to it.
Fix, T25:25, append: "While `load_test=true` the stub is the only upstream of prod Kong, so every user gets stub answers, and during the revert `/llm/*` calls fail until the new `kong` tasks run. Announce a maintenance window for both (ASSUMPTION); `docs/runbooks/launch-gate.md` says this first. At start the `kong` service `depends_on` the stub service, which has `wait_for_steady_state = true`."

### MINOR
- M1 T13:23 "every environment value ... of the prod `worker` service" against T13:34 "exactly the environment names of item 3": E8-T16 later adds `LANGFUSE_TRACE_SAMPLE_RATE` and `LANGFUSE_UNIT_CAP` to `worker`. Fix: replace "every environment value and secret of the prod `worker` service" with "the values below, which cover what the prod `worker` needs for these commands".
- M2 A/16:26 the fix removed E8-T13 from the network row, but E8-T13 makes log groups (T13:22). Fix: ticket cell "E7-T6, E7-T7, E8-T12, E8-T13".
- M3 A/04-components-and-responsibilities.md:72 "SPA bucket, env buckets". Fix: "- `bronze/` (immutable, sha256), `silver/`, `quarantine/` and the other prefixes of the one env data bucket ([05](05-data-model-and-storage.md)), SPA bucket; bootstrap bucket holds ... Versioned, encrypted." (keep the rest of the line).
- M4 A/08:103 the SSM list lacks two secrets. Fix: replace "and the smoke user password" with "the smoke user password, the RDS master password and `ERASURE_HASH_SALT`".
- M5 T23:25 "then run the replay of E8-T8 with the same `DB_HOST`": no `--since`. Fix: "with the command override `[\"src.erasure\",\"replay\",\"--since\",<restore time>]` and the same `DB_HOST`; `erasure_replay_since` in step 3 is the same string".
- M6 T25:23 "its security group (inbound from `kong`)": without egress the task cannot pull its image. Fix: "(inbound from `kong`, outbound 443)", and after "With `load_test=true`" add "(default `false`)".
- M7 T8/E8-T12:30 "The master password is a sensitive input": a plain `password` stays in state, which E8-T14 forbids. Fix: "a sensitive input passed as `password_wo` with `password_wo_version`". Same for T12:31 with `passwords_wo`.
- M8 T13:8 `depends_on` lacks tickets it uses: add "E7-T23", "E8-T8", "E8-T11" (then rewrite plan.md tables).
- M9 T13:31 "no marker is in the plan JSON": plan JSON lists root variable values unless they are `ephemeral`. UNVERIFIED here. Fix: add to item 1 "The prod secret variables are `ephemeral = true`", and check how E7-T6 shares them with the demo `value` arguments.

## Not checked
E7 tickets beyond the lines cited; GitHub; AWS; no Terraform was run (N3 `for_each` form and M9 rest on documented behaviour I did not fetch); check_plan.py was not run again.
