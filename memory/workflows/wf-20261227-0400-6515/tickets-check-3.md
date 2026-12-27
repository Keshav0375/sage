# tickets-check 3: can E8 be built in number order T1 to T27? (researcher:skeptic)

**Verdict: no, not as written.** 2 BLOCKER, 3 MAJOR, 7 MINOR. The order itself holds: every `depends_on` points to a lower number.
E8-T27 blocks nothing (holds).

Short paths below: `E8/` = `/Users/keshav/Projects/sage/context/finadvisor/epic/E8-observability/tickets/`, `A/` = `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/`.

## 1. Walk of the production path

| # | Step | Built by | Used by | Builder first? |
|---|---|---|---|---|
| 0 | Prod account, state bucket, OIDC `plan-ro` and `prod-deploy`, ECR, SNS, Budget | E8-T9 (bootstrap ticket E7-T3) | all later | yes |
| 0a | GitHub environment `prod` with reviewer | E7-T4 | T9 trust, T14, T18, T20 | yes |
| 0b | `prod_account_id`, guard, drift | E7-T13 (file), E8-T10 | T14, T18, T20 | yes |
| 1a | `dns-prod`: zone, 3 certificates, outputs | E8-T11 | T14 (ALBs), T15 (`kong_internal_name`), T22 | yes |
| 1b | prod `core`: network, SGs, RDS, Valkey | E7-T6/T7/T10 (demo), E8-T12 | T13, T15 | yes |
| 1c | prod SSM secrets, task roles, schedule role | E8-T13 (names from E7-T6) | T15, T18, T20, T23 | yes. Log groups of the new families: O7 |
| 1d | `infra-prod` applies `dns-prod`, `core`, `edge`; HTTPS; WAF | E8-T14 (`edge` E7-T12) | T18, T21 | yes |
| 2a | `_deploy`, manifest, schema file | E7-T14, E7-T21, E7-T22 | T17, T18 | yes |
| 2b | gate report with digests | E7-T19 | T17, T18 | yes |
| 2c | image copy, sign, verify | E8-T9 (repos), E8-T17 | T18 | yes |
| 2d | `jobs` (migrate, schema-check, daily schedule, `erase`, `erasure-replay`) | E7-T9, E7-T15, E8-T13 | T18 real run with `scope=data` | yes |
| 2e | prod `app`, autoscaling, 14 alarms, alarm rollback | E8-T3, T15, T16, T18 | T21 | yes |
| 3 | `tenant-create`, `user-create`, public corpus | E8-T20 (`ingest` job E7-T9, E4) | T21 | yes. Cognito env of `user-create`: O8 |
| 4 | `deploy-prod` `scope=all`, smoke, baseline manifest | E8-T18 (workflow, login grant), E7-T22 (check), E8-T21 (run) | T22 to T26 | yes |
| 4a | `weekly-digest` | E8-T19 | - | **no: its criterion needs T21 (O2)** |
| 5 | cutover `app.<domain>` | E8-T22 | T25 | yes. Persisting the flag: O9 |
| 6 | restore drill | E8-T8, T13 (jobs), T20 (fixture), T23 | launch gate | builder first, but **the switch drill cannot run (O1)** and the job env is short (O3) |
| 7 | load test | E8-T25 (stub, variables) | launch gate | yes, stub wiring missing (O5) |
| 8 | rollback drill | E7-T21/T22 (`deploy-demo`), E8-T26 | launch gate | yes |

Checked and holding: 15 metric names (10 demo + 5 prod, T3); 14 alarm names, the two Kong alarms included (T16 vs 09 9.4); alarm rollback names exist in T16 before T18; state keys and `releases/prod.json` / `prod-schema.json` agree; sizes, min/max and RDS/Valkey classes of T12/T15 match 07 7.0; `passwords_wo` exists on `aws_elasticache_user`, so the "no secret in state" criterion of T14 is possible ([provider docs](https://raw.githubusercontent.com/hashicorp/terraform-provider-aws/main/website/docs/r/elasticache_user.html.markdown)).

## 2. Findings

### O1 BLOCKER: the launch restore drill with the switch cannot be run (E8-T23)
File: `E8/E8-T23-restore-drill.md:23,27,32,46`
Ticket: "Name `fa-drill-<date>` in `drill` mode and `fa-restore-<date>` in `real` mode"; "In `drill` mode delete the instance (no final snapshot), also after a failed step. In `real` mode keep it."; "In `drill` mode `restore_drill.py` first runs the `erase` job ... Do the switch for real in the drill before launch."
Arch: `A/14-delivery-workflows.md` 14.8.2: "Restore drill (PITR, erasure replay, measured RTO) before launch, then every 3 months (E8-T23)."; "point-in-time restore to a new instance, erasure replay, switch".
Why it fails: `drill` mode deletes the instance in the same run, so the later switch PR has nothing to import. `real` mode keeps it but never runs `erase`, so the drill proves no replay. No mode does both, so criterion line 46 cannot be met. There is no `erase` action in `ops-prod` to do it by hand.
Fix (add to item 1 and replace the last two sentences of the Drill paragraph): "Input `switch` (boolean, default false, `drill` mode only). With `switch=true` the script runs `erase` and all steps, names the instance `fa-restore-<date>` and keeps it. The launch drill runs with `switch=true`, then does the switch PR. Later drills run with `switch=false` (ASSUMPTION)." Add to line 40: "given `drill` with `switch=true`, `erase` runs, the name starts with `fa-restore-` and nothing is deleted".

### O2 BLOCKER: E8-T19 has a criterion that needs E8-T21
File: `E8/E8-T19-weekly-digest-job.md:40` (`depends_on: ["E8-T9", "E8-T18"]`)
Ticket: "Given a real dispatch after the first prod deploy, then the job reads the findings of both images".
Arch: `A/14-delivery-workflows.md` 14.4.1: the first prod deploy is steps 1 to 5; step 3 and 4 are "Tickets E8-T20 (workflow) and E8-T21 (first run)".
Why it fails: T19 cannot close until T20 and T21 are done. T18's real run (`scope=data`) already puts both images in prod ECR and registers `jobs` definitions that use both (`fa-kong` as the ingest sidecar), so the test can use that.
Fix: replace "after the first prod deploy" with "after the `scope=data` run of E8-T18 (only the `jobs` definitions exist then; they use both images)".

### O3 MAJOR: the `erase` and `erasure-replay` definitions lack settings their code needs (E8-T13, used by E8-T23)
File: `E8/E8-T13-terraform-prod-secrets-roles-jobs.md:23`
Ticket: "api image, job container only, ... DB login `fa_worker`, the DB settings of `migrate`, `PERSIST_BUCKET` = the E8-T9 bucket, secrets `KONG_LLM_API_KEY` and `VALKEY_URL`, the erasure run-task role (E8-T23 also runs a one-off worker from `erasure-replay`)."
Arch: `A/05-1-rls-indexes-versioning-and-deletion.md` 5.15 step 3: "delete `bronze/`, `silver/`, `quarantine/` objects ... rewrite the `events/` Parquet partitions ... and rebuild gold"; step 4: "Athena `corpus_stats` shows 0".
Why: `BRONZE_BUCKET`, `ATHENA_WORKGROUP` (E7-T9 adds them to `ingest`), the Langfuse keys and `KONG_LLM_BASE_URL` are not listed. E7-T24 gives the demo drills the full lists ("follow the lists of E7-T11 item 2 and E7-T9 item 5 (`ENV_ID` included)"). E5-T12 says "the worker has `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`", and T23 starts a worker from this definition. The T13 plan test passes, and the job fails at the restore drill.
Fix: replace "the DB settings of `migrate`, `PERSIST_BUCKET` ..., secrets `KONG_LLM_API_KEY` and `VALKEY_URL`" with "every environment value and secret of the prod `worker` service (E7-T11 item 2 with `ENV_PROFILE=prod`: `ENV_ID`, DB settings, bucket names, `PERSIST_BUCKET` = the E8-T9 bucket, Athena workgroup, Langfuse, `VALKEY_URL`, `KONG_LLM_API_KEY`, `KONG_LLM_BASE_URL=https://<kong_internal_name>/llm`)". Add these names to the criterion on line 33. Also check where E7-T23's hash salt comes from (ASSUMPTION there: "a secret that survives a database restore"); no SSM name for it is in E7-T6 or E8-T13.

### O4 MAJOR: the Langfuse unit counter has no grant for the worker (E8-T5)
File: `E8/E8-T5-langfuse-unit-counter-and-sampler.md:22`
Ticket: "0003 already grants `SELECT, INSERT, UPDATE` to `fa_app`, which the api and the `ledger-import` task use; arch 05), so no migration is needed."
Arch: `A/09-observability.md` 9.3: "Client-side unit counter and sampler in the wrapper: counts units per trace, generation and score". `A/13-evaluation-and-llmops.md` 13.5: the worker "scores with the calibrated judge ..., writes Langfuse scores". `A/05-data-model-and-storage.md` 5.4: `langfuse_usage` is in the `fa_app` row, not in the `fa_worker` row.
Why: the online judge (E5-T12) and ingest run as `fa_worker`. Their scores, traces and model calls go through the wrapper and the gateway. The counter cannot read or write the month row there, so units are not counted and "drop online judge scoring first" cannot work in the one process that does that scoring.
Fix: replace "so no migration is needed" with "add a migration that grants `SELECT, INSERT, UPDATE` on `langfuse_usage` to `fa_worker` (arch 05 5.4, `fa_worker` row, needs the same line)". Add criterion: "Given a migrated DB, when connected as `fa_worker`, then one flush and `export_state()` succeed and `DELETE` is refused".

### O5 MAJOR: E8-T25 does not say how the stub runs or how Kong reaches it
File: `E8/E8-T25-load-test.md:23,25`; contradiction with `/Users/keshav/Projects/sage/context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-kong-model-egress-service.md:24`
Ticket: "the stub runs as its own Fargate task in the VPC and Kong's upstream (`OPENAI_UPSTREAM_URL`, E2-T2) points to it". E2-T2: "(ASSUMPTION: test stub only, never set in AWS)".
Arch: `A/08-security-and-privacy.md:58`: "| kong | 8000, 8100 from the internal ALB | 443 |". `A/07-scaling-failure-modes-and-recovery.md:90`: "1.5x the peak for 30 min against a stub OpenAI".
Why: no image (prod ECR has only `fa-api` and `fa-kong`, and `tests/load/` is not said to be in either), no stable address for Kong, no inbound rule for the stub, and Kong may only send to port 443. E2-T2 says the setting is never used in AWS.
Fix (add to item 2): "The stub runs from the `fa-api` image (add `tests/load/stub_openai.py` to it; ASSUMPTION). With `load_test=true`, `terraform/app/` makes its task definition, a one-task service, a log group, roles and a stable name (ECS service discovery, ASSUMPTION), and `terraform/core/` makes its security group (inbound from `kong`) and the `kong` outbound rule for its port. `OPENAI_UPSTREAM_URL` is set only with `load_test=true`; this is the one AWS use (change the note in E2-T2 if E2-T2 is still open)." Add criterion: "Given the prod plan with `load_test=false`, then there is no stub resource, no extra rule and no `OPENAI_UPSTREAM_URL`; with `true`, all are there."

### O6 MINOR: plan.md disagrees on the alarm count and the launch gate
`/Users/keshav/Projects/sage/context/finadvisor/epic/plan.md:40`: "12 alarms" and "restore drill (E8-T23) and load test (E8-T25) pass before launch". Arch 09 9.4: "Prod: 14 alarms"; 15.6 and the E8 exit criteria also gate on the rollback drill (E8-T26).
Fix: "14 alarms"; "restore drill (E8-T23), load test (E8-T25) and rollback drill (E8-T26) pass before launch".

### O7 MINOR: no ticket makes log groups for four prod job families
`E8/E8-T13-terraform-prod-secrets-roles-jobs.md:22-23`. E7-T7 makes log groups for its family list, which has no `erase`, `erasure-replay`, `tenant-create` or `user-create`; E7-T9 sends every definition "to the `core` log group"; E8-T13 adds roles only.
Fix (item 2): "and a log group `/fa/<env_id>/<family>` with 30 days retention for `erase`, `erasure-replay`, `tenant-create` and `user-create`".

### O8 MINOR: `user-create` has no pool id setting
`E8/E8-T20-ops-prod-tenants-users-corpus.md:24,28`. E7-T9 gives `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION` to `seed` only.
Fix (item 7): "The `user-create` definition also has the three `COGNITO_*` values." Add them to the criterion on line 40.

### O9 MINOR: E8-T22 does not say how the cutover stays
`E8/E8-T22-prod-edge-https.md:24,26`: input "`cutover` (boolean, default false), passed to `terraform/edge/`" and "A later `infra-prod` run must keep the cutover, also when the operator does not set the input. The drift plan ... must then show no change." The drift plan has no input, so the value must be stored.
Fix: "After the first cutover run, commit `cutover = true` in the prod variables of `terraform/edge/`; the input only forces it for that first run."

### O10 MINOR: restore grant and switch detail (E8-T23)
`E8/E8-T23-restore-drill.md:28-29`. The grant list has no allow for `rds:DeleteDBInstance` on `fa-drill-*` (E8-T9 only excepts it from the Deny). Also, a `removed` block works only when the old resource address is gone from the configuration, so the imported instance needs a new address (Terraform language rule; not fetched in this check).
Fix: add "delete `fa-drill-*` instances" to item 2; add to item 3 "the imported instance gets a new resource address and identifier; every reference moves to it".

### O11 MINOR: two settings for the profile
`E8/E8-T3-emf-metrics-and-dashboard.md:22` adds `APP_PROFILE=demo|prod`. `ENV_PROFILE` (`dev|demo|prod`) exists (E0-T3), and E7-T9/T11 set it. E8-T15 says "Other settings as the demo", where it is `ENV_PROFILE=demo`; no E8 ticket sets `prod`. I did not check what the code does with it.
Fix: E8-T3 uses `ENV_PROFILE` (drop `APP_PROFILE`, also in E8-T16), and E8-T15 item 4 adds "`ENV_PROFILE=prod`".

### O12 MINOR: the `API_WORKERS=2` check cannot happen at L1
`E8/E8-T25-load-test.md` item 7 and line 42; "Run it before launch (L1)". In E8-T15 the L1 `api` is 1 vCPU, so `API_WORKERS` is 1.
Fix: "For this check run `api` with 2 vCPU (app `load_step=L2`) in the same revert PR pair."

## 3. Checks that found nothing
- E8-T27: no ticket `depends_on`, exit criterion or gate names it; E7-T5 names it only as out of scope; 14.3 and plan.md say it blocks nothing.
- No other E8 criterion needs a later ticket. T12, T13, T15, T16 name later real checks outside their criteria.
- E8-T12, T13, T16 (moved by script): their E8 cross-references point to the right tickets.

## 4. Not checked
FinAdvisor repo, GitHub, AWS. E0 to E6 tickets only by search; E7 tickets in part (full descriptions of T6, T7, T9, T21, T22, T23; lines of others). Arch 05, 07 by section and search; decision-logs.md not opened (ADR text taken from deep-dives 14 to 16). Terraform `removed` rule and Fargate low-port behavior not fetched.
