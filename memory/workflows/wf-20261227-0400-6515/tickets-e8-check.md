# Check of the E8 tickets (23 tickets + epic.md), 2026-12-27. Verdict: FAIL (3 BLOCKER, 12 MAJOR, 12 MINOR)
Paths: T<n> = context/finadvisor/epic/E8-observability/tickets/E8-T<n>-*.md. NN:line = context/finadvisor/arch/deep-dive/NN-*.md.

## Findings
| id | sev | ticket | arch | problem | exact fix text |
|---|---|---|---|---|---|
| B1 | BLOCKER | T16:19-27 (T15:35) | 15:14, 15:56, 16:18 | No ticket builds the prod SPA. 15.1: built per environment from the certified sha, kept as `releases/spa/<sha>.zip` in the prod persist bucket. E7-T11 builds it for the demo only; E7-T18 only copies an existing zip; T15 excludes the SPA. The first deploy passes its API-only smoke with an empty SPA bucket, and SPA rollback has no zip. | Add to T16 Build: "Prod SPA step in `_deploy` (`env=prod`, `manifest=new`, scope `all` or `spa`): build `frontend/` from the git sha of the gate report with the prod `VITE_COGNITO_*` values from the `edge` outputs, store `releases/spa/<sha>.zip` in the prod bootstrap bucket (do not overwrite on rollback), sync, invalidate `index.html`. A version id copies the stored zip." Criteria: "test_deploy_prod.py::test_prod_spa_zip: zip stored before sync; a version id builds nothing and copies the old zip"; "after the first deploy `aws s3api head-object` on the zip succeeds and `GET https://<CloudFront domain>/` is 200". |
| B2 | BLOCKER | T19:25,28,38 | 15:14, 14:85 | Cutover changes the Cognito callback and logout URLs to `app.<domain>`, but the SPA has `VITE_COGNITO_REDIRECT_URI`/`LOGOUT_URI` built in (E3-T2) with the CloudFront domain. Login fails after cutover; T19:38 cannot pass. | Add to T19: "6. After the `infra-prod` cutover run, run `deploy-prod` `manifest=current` `scope=spa`; it rebuilds the SPA with `https://app.<domain>` (B1 step; `current` rebuilds the SPA when the `edge` outputs changed) and replaces the zip of that sha." Criterion: "the built bundle holds `https://app.<domain>/callback` and not the CloudFront domain (test_deploy_prod.py::test_spa_redirect_uri)". |
| B3 | BLOCKER | T11:35 (nowhere else) | 14:213, 16:44 | The daily prod `jobs schema-check` EventBridge schedule and its SNS alert are built by no ticket. E7-T8:47 and E7-T12:35 hand it to E8; T11 builds only the run role. | Add to T11 item 7: "Schedule of `schema-check` in `terraform/jobs/` (prod only): EventBridge daily, run role from `core`, the schema image; an EventBridge rule on ECS task STOPPED with a non-zero exit code of that family sends to the `bootstrap` SNS topic (ASSUMPTION on the mechanism)." Criterion: "test_jobs_prod_plan.py::test_schema_check_schedule: one daily schedule, its target and role, the failure rule with the SNS target; none in demo". |
| M1 | MAJOR | T15:42 (T9:26) | 15:36-38 (15.3) | ECR managed signing signs every push to a repo that matches the signing rule, so an "unsigned image pushed to a prod test tag" cannot exist in `fa-api`. https://docs.aws.amazon.com/AmazonECR/latest/userguide/managed-signing.html | "Given an image in a prod repository outside the signing filter (throwaway `fa-unsigned-test`, deleted after), when the verify command runs, then it fails." |
| M2 | MAJOR | T13:33,45 | 14:77, 08:40 | `https://<internal ALB name>` reads as the ALB DNS name (E7-T9 uses `<internal ALB DNS>`). The certificate is for the own-domain name, so TLS fails on the first deploy. The criterion checks only `https://` and `/llm`. | "`KONG_LLM_BASE_URL=https://<kong_internal_name (E8-T10 output)>/llm`"; criterion: "the host equals `kong_internal_name`". |
| M3 | MAJOR | T14:44,54 | 09 9.2 | No criterion tests `APP_PROFILE=prod` or `LANGFUSE_UNIT_CAP=5000000`. Without `APP_PROFILE=prod`, T3 drops the 5 prod metrics, so `api` never scales on `open_streams`. | Extend T14:54: "... and `api` and `worker` have `APP_PROFILE=prod` and `LANGFUSE_UNIT_CAP=5000000`". |
| M4 | MAJOR | T11:32,47-48 | 08:103 (8.4), 16.3 | "as E7-T6" means random Terraform passwords (E7-T6:43, DB and smoke user), which land in state; the same item says GitHub `prod` secrets, write-only; T11:48 allows only the header in state. | "DB passwords, RDS master password, `SMOKE_USER_PASSWORD` and the Valkey password come from GitHub `prod` environment secrets as write-only values; no `random_password` with `profile=prod`." |
| M5 | MAJOR | T18:24,45; T11:34 | 08:93, 16:56 | Listing pool users needs `cognito-idp:ListUsers`, and reading the `sub` on a rerun needs `AdminGetUser` (E7-T6:53 grants it for seed). T11/T18 grant exactly two actions, so the list and the rerun get AccessDenied. 08:93 names only the two: arch gap, report it. | T11 item 6 and T18:45: "`AdminCreateUser`, `AdminSetUserPassword`, `AdminGetUser`, `ListUsers` on the prod pool (the last two ASSUMPTION, needed by 16.2)". |
| M6 | MAJOR | T11:48,51; T13:50-51; T14:57 | 14:81-85 | These criteria need a later ticket: the real `core` apply needs `infra-prod` (T12); a deployed or "built prod env" needs T16/T18. The ticket cannot close in order. | Move T11:48,51 to T12, T13:50-51 and T14:57 to T18; leave in place "The real apply checks run in E8-T12 / E8-T18." |
| M7 | MAJOR | T20:25 | 14:208 | The data check `run-task` has no job definition and no command in the image. | "c. `python -m erasure check --tenant T --user U` (new, `backend/src/erasure/check.py`), run as a command override of `erasure-replay` with the same `DB_HOST`; it prints counts of `messages` and `llm_ledger` and exits 1 if the user's rows exist." Add criterion `test_erasure_check.py`. |
| M8 | MAJOR | T20:32,44 | 16.4, 14:114 | The drill says "erase it through the normal erasure path", but no prod workflow runs `erase` (not an `ops-prod` action). It would be a hand run-task in prod. Arch names no action: gap. | "In `drill` mode `restore_drill.py` first runs the `erase` job for the synthetic user (command override), after it notes the restore time; add `ecs:RunTask`/`PassRole` for `erase` to item 2." |
| M9 | MAJOR | T22:24 | 15:68 | `run.py` needs test users, but `user-create` takes no password and only the smoke user has one in SSM. The load test cannot log in. | "`run.py` sets a random password per test user with `admin-set-user-password` (operator credentials, ASSUMPTION), uses it in memory only, and disables the users after the run." Criterion in `test_run.py`. |
| M10 | MAJOR | T22:23,25,45 | 16:25, 14:76 | No mechanism applies the stub, `OPENAI_UPSTREAM_URL`, WAF and rate limits in prod: `infra-prod` and `deploy-prod` have no input for them, and hand changes are banned (16.1). | "The values are committed variables (`load_test=true`) merged by PR, applied with `infra-prod` and `deploy-prod manifest=current`; a second PR reverts them and the same two runs restore, also after a failed test." Change the "restores" test to check the runbook step, not `run.py`. |
| M11 | MAJOR | T22:30,47 | 15:53-61, 15:71 | The builder chooses the drill objects and pass rule, so T22:47 passes with any list, also an empty one. | Add to T22:47: "the list holds at least `api`, `worker`, `kong`, SPA; pass = each runs the previous digest or zip within the 15.5 time (10, 10, 12, 5 min); each other 15.5 row names the ticket test that covers it." |
| M12 | MAJOR | T3:38 | 09 9.4 | A CI count check "no `aws_cloudwatch_metric_alarm`" on the `app` plan goes red as soon as T4 adds 4 alarms. | "...then the plan creates exactly one `aws_cloudwatch_dashboard` and `dashboard.tf` holds no alarm resource." |
| m1 | MINOR | T20:44 | 09 9.6 | `/readyz` of prod cannot be read from outside (public ALB admits CloudFront only; CloudFront forwards `/v1/*`). | "the ECS container health check of every `api` task is HEALTHY" |
| m2 | MINOR | T4:24,27,38-42 | 09 9.4 | No criterion checks `fa-api-5xx` (both parts, no rate threshold given) or `fa-outbox-lag` (300, 10 min). | Add: "`fa-outbox-lag` threshold 300 over 10 min; `fa-api-5xx` alarms on unhealthy hosts > 0 or target 5xx rate > 1% over 5 min (1% ASSUMPTION, as T14)". |
| m3 | MINOR | T15:26,33 | 15.3 | Immutable tags: a second run that puts `prod-<sha>` again fails in ECR, against "A rerun is safe". | Add criterion: "when the tag already points to the same digest, the step succeeds (test_promote.py::test_rerun)". |
| m4 | MINOR | T18:24 | 16:56 | `scripts/ops/cognito_user.py` at repo root is outside the backend image build context. | "`backend/scripts/ops/cognito_user.py`" |
| m5 | MINOR | T18:28,45 | 15:68 | Nothing tests that `user-create` gets the smoke password secret; the smoke user's jurisdiction is not set (the question needs the US corpus). | "the `user-create` definition has the secret `SMOKE_USER_PASSWORD`; the smoke user has tier 1, jurisdictions US". |
| m6 | MINOR | T18:22,26 | 15:59 | `index-flip` has no `--rollback` input, so the index rollback of 15.5 cannot run in prod. | "`index-flip` takes `gen` or `rollback`"; extend test_actions. |
| m7 | MINOR | T13:50 | 16.3 | The ticket does not say how an apply keeps autoscaled task counts with no `ignore_changes`. ESTIMATE, not tested. | "Set no `desired_count` change on apply: the build states the method, and a plan test proves that a second apply at a higher running count does not lower it." |
| m8 | MINOR | T6:24-25 | 09 9.5 | `scripts/preflight.sh` repeats the checks that E7-T11 item 2 already builds; `ledger-import` is from E7-T8, not E7-T11. | "Extend the `10-preflight` checks of E7-T11 (no second script)"; "(E7-T8)". |
| m9 | MINOR | T22:25 | - | "make it a Terraform variable if `edge` has none": T12:24 has `waf_rate_limit`. | "raise `waf_rate_limit` (E8-T12)" |
| m10 | MINOR | T5:45,55 | 09 9.3 | Only the 0.81 step is tested; 0.9 and 0.95 are not. | Add: "at 0.91 cache-hit detail is refused, at 0.96 non-error traces too". |
| m11 | MINOR | epic.md:8 | 14.4.1 | `depends_on` lacks E3 (prod SPA, login), E5 (gate report, SLO report), E6 (`verifier` readyz flag). | `["E0","E1","E2","E3","E4","E5","E6","E7"]` |
| m12 | MINOR | T11, T18, T22 | - | Over size M (ESTIMATE). Split if the planner agrees: T11 = network+data / roles+jobs; T18 = ops jobs+workflow / first deploy; T22 = load test / rollback drill. | planner decides; new numbers change later tickets. |

Asked checks with no finding: T13 has no ALB or replay-done grant in `app` (ALBs and grant are `core`, T11:34, T8). No "data stack", user-to-Kong path, 12 alarms, 14 metric names, rollback by sha, NEW- key, "was" or "v3.2" text in E8.

## Arch 16.2 (rows with an E8 ticket, or applied in prod)
| Row | Built by | Criterion | Result |
|---|---|---|---|
| fa-api, fa-kong images | E7, E2 (copied by T15) | T15:38-40, T16:39 | ok |
| SPA build | E3-T1, E7-T11 (demo) | none for prod | HOLE B1, B2 |
| Promotion, signing | T15 | T15:38-42 | ok, M1, m3 |
| ECR repos, retention, repo policy | T9 | T9 prod plan tests | ok |
| Kubernetes | T23 | T23:32-36 | ok |
| Task definitions, services, autoscaling | T13 | T13:44-51 | ok, M2, M6 |
| Network, SG, NAT, endpoints, logs | T11 | T11:46 | ok |
| IAM, OIDC | T9, T11 | T9, T11:49 | M5 |
| RDS, Valkey, S3, Cognito pool, SSM | T11 | T11:43-47 | M4 |
| ALBs, rules, aliases | T12 (T19) | T12:34 | ok |
| CloudFront, WAF, logs, app record | T12, T19 | T12:35-36, T19:35-39 | ok (B2) |
| Zone, certificates | T10 | T10:38-41, T12:38 | ok |
| Budgets, SNS | T9 (prod part) | T9:39 names bucket/roles; no budget or SNS assert | add "one budget and one SNS topic" to T9:39 (note, not counted) |
| Bootstrap bucket, signing, Explorer, tag, X-Ray | T9 | T9 images_and_account_setup | ok |
| Weekly digest | T17 | T17:36-41 | ok |
| Deploy and operate workflows | T16, T18, T20 | T16:34, T18:40, T20:39 | ok |
| GitHub rulesets, environments | E7-T4 | E7-T4 | ok |
| CI/CD workflows (infra-prod) | T12 | T12:32 | ok |
| OTel, X-Ray | T2 | T2:33-41 | ok |
| Langfuse wrapper | T5 | T5 | ok, m10 |
| EMF, dashboards | T3 | T3:31-39 | M12 |
| Alarms | T4, T14 | T4:38-42, T14:51-55 | ok, M3, m2 |
| DB schema (daily schema-check) | E7-T12 + "E8" | none | HOLE B3 |
| DB roles, readyz | T7 | T7:32 (rls_forced); no `roles` failure case | add "a role with BYPASSRLS gives 503 naming `roles`" (note) |
| Secrets definitions | E7-T6, T11 | T11:47 | M4 |
| Cognito users | T18 | T18:43 | M5; the "list without tenant claim" has no criterion (fix with M5) |
| Langfuse JSON | T21 | T21:32-36 | ok (demo real run only) |
| Load test and stub | T22 | T22:39-47 | M9-M11 |
| Runbooks | T16, T20 | T20:44 drill | ok |

## Arch 15.5 rollback in prod
| Object | Builds | Tests | Result |
|---|---|---|---|
| api | T13 (breaker), T16 item 4 + T14 (alarms), E7-T18 + T16 (manual) | T13:44, T16:37; E7-T18 test_rollback_changed_only (to confirm) | ok |
| worker | same | T13:44, T16:37, T14:51 | ok |
| Kong | same | T13:44, T14:53, T16:37 | ok |
| SPA | E7-T18 (to confirm), copy only | demo only; no prod zip | HOLE B1 |
| DB schema | T16 expand-only; T20 restore | T16:36, T20:39-44 | M7, M8 |
| Prompts, model ids | T16 gate + pipeline | T16:35 | ok |
| Index generation | E7-T20 (to confirm) job, T18 action | E7-T20 test_reindex_drill (to confirm); T18:41 only | m6 |
| Secrets | E7-T18 runbook (to confirm), T11 parameters | E7-T18 secret drill, demo (to confirm) | ok |
| Terraform | T12 infra-prod, E7-T18 `_deploy` | no rollback-specific test (git revert) | ok; name it in the M11 list |

## Walk of the first prod deploy (14.4.1), ticket order
| Step | Needs | State |
|---|---|---|
| bootstrap (T9, laptop) | roles, ECR, signing, SNS, demo repo policy | ok; smoke login and restore grants come later (T16, T20) by laptop apply |
| secrets, domain | GitHub `prod` secrets, delegation | M4; rest ok |
| 1 infra-prod (T10-T12) | certs, core, ALBs, edge, app client, secret header | ok. E7-T6/E7-T10 (to confirm): neither names a Cognito user pool domain, which managed login and `VITE_COGNITO_DOMAIN` (E3-T2) need |
| 2 deploy-prod scope=data (T15, T16) | gate report run id, promotion, expand check, jobs defs, migrate as RDS admin | ok (commands inside fa-api: E7/E2/E4 tickets, to confirm) |
| 3 ops-prod (T18) | job defs and roles, smoke password, tenant public and smoke, ingest sidecar and OpenAI ingest key | M5, m4, m5 |
| 4 deploy-prod scope=all (T16) | app defs, Kong URL, alarms, smoke user, login flow (E7-T10 allows ADMIN_USER_PASSWORD_AUTH), AdminInitiateAuth + SSM grant, smoke-ledger-check | M2 would fail it; SPA zip missing (B1) but the smoke does not see it |
| 5 cutover (T19) | cert, records, callback | B2 |
| after: schema-check daily, restore drill, load test | schedule, check command, erase action, test users | B3, M7-M10 |
Later-ticket needs: M6.

## Per ticket verdict
PASS: T1, T2, T7 (note on `roles`), T8, T10, T12, T17, T21, T23.
PASS with MINOR: T4 (m2), T5 (m10), T6 (m8), T9 (note), epic.md (m11).
FAIL: T3 (M12), T11 (B3, M4, M5, M6), T13 (M2, M6), T14 (M3, M6), T15 (M1), T16 (B1), T18 (M5), T19 (B2), T20 (M7, M8), T22 (M9-M11).

## Script output (E8 lines)
links.py: `0 broken (161 files)`.
check_plan.py: E8 appears under `FAIL plan tables E2-E8 = frontmatter` (T3, T6, T8, T11-T20, T22, T23: expected) and two "read this" lines (T3:22, T4:19, no problem). `OK` no missing dep, number = build order, no dependency on a later number or epic, no cycle, arch_refs anchors. Other FAILs (critical path row, publish-diff) are not ticket findings.

Not checked: AWS/Terraform behaviour except M1 (one AWS doc); E7 tickets are in edit, so E7 facts are "to confirm".

## Second check
2026-12-27, independent re-check (no ticket changed). Read after the E8 files were quiet for 4 min (last write 08:55:45). Verdict: FAIL. B1-B3, M1-M12, m1-m11: 24 of 26 FIXED (M7, M8 not). T7, T9 notes FIXED. m12 open by planner decision. New: 1 BLOCKER (N1), 2 MAJOR, 4 MINOR.
Paths: T<n> = context/finadvisor/epic/E8-observability/tickets/E8-T<n>-*.md.

| id | result | file:line | note / fix |
|---|---|---|---|
| B1 | FIXED | T16:27,41,42 | duplicate of E7-T18, see N4 |
| B2 | FIXED | T19:29,41 | see N5 |
| B3 | FIXED | T14:46,59; T11:34; T14:8 | alert cannot publish, see N2 |
| M1 | FIXED | T15:42 | |
| M2 | FIXED | T13:33,46 | |
| M3 | FIXED | T14:56 | |
| M4 | FIXED | T11:32,47 | |
| M5 | FIXED | T11:34,48; T18:24,45,46; deep-dive/08:93 | |
| M6 | FIXED | T11:51; T12 last criterion; T13:53; T14:61; T18:49-51 | see N6 |
| M7 | NOT FIXED | T20:25,42 | see N1 |
| M8 | NOT FIXED | T20:22,28,32,39 | see N1 |
| M9 | FIXED | T22:24,42 | see N7 |
| M10 | FIXED | T22:25,41,46 | see N3 |
| M11 | FIXED | T22:48 | |
| M12 | FIXED | T3:38 | |
| m1 | FIXED | T20:45 | |
| m2 | FIXED | T4:42 | |
| m3 | FIXED | T15:43 | |
| m4 | FIXED | T18:24 | |
| m5 | FIXED | T18:28,45,47 | |
| m6 | FIXED | T18:26,41 | |
| m7 | FIXED | T13:38,51 | method left to the builder; real check T18:49 |
| m8 | FIXED | T6:24-25 | |
| m9 | FIXED | T22:25 | |
| m10 | FIXED | T5:33 | |
| m11 | FIXED | E8 epic.md:8 | |
| m12 | NOT FIXED (planner: no split) | T11, T18, T22:6 | no action |
| T7 note | FIXED | T7:33 | |
| T9 note | FIXED | T9:39 | |

### New findings and fix texts
**N1 BLOCKER, T20:22,25,32,39,42.** Erasure removes documents, not users: `python -m erasure run --tenant T --doc-key K` (E7-T19:27), `erase_subject(tenant_id, doc_key)` (deep-dive/05-1:90). A synthetic user with messages cannot be erased, so `erasure check --user U` always exits 1 and the launch drill cannot pass. The action also has no input that names what to erase (T20:22). The first check's M7/M8 fix texts carried this error.
- T20:22 "inputs restore time, mode (`drill`, `real`), `tenant` and `doc_key` (required in `drill`; in `real` without them step c is skipped)".
- T20:25 "c. `python -m erasure check --tenant T --doc-key K` ... prints the counts of `documents`, `document_versions` and `chunks` for that key and exits 1 if any row exists."
- T20:32 "Drill: before it, load one committed synthetic document into tenant `smoke` with `ops-prod` `ingest` (input `fixture`, ASSUMPTION; add it to E8-T18 item 4 and its test), note the restore time. In `drill` mode `restore_drill.py` first runs the `erase` job for that `doc_key` (command override) ..." Remove the synthetic user and messages, also in T20:30; T20:39-42 "erased document" instead of "erased user".

**N2 MAJOR, T14:46 and T9:25,39.** An EventBridge rule can publish to SNS only if the topic policy allows `events.amazonaws.com` (https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-troubleshooting.html). No ticket sets it; the plan test passes and the prod alert is silently lost.
- T9 item 2 add: "The SNS topic policy keeps the owner-account statement and allows `events.amazonaws.com` `sns:Publish` (E8-T14)." T9:39 add the assert. T18 after step 4 add: "a `jobs` task of that family stopped with a non-zero exit code gives the subscriber one message".

**N3 MAJOR, T22:25 (with E7-T18:25-26,30).** `deploy-prod manifest=current` runs the smoke check after `kong` and `api`; it needs a `citation` and not `degraded`. With Kong pointed at the stub, a stub answer that the verifier rejects turns the run red and rolls `kong` back, so the load-test setup cannot be applied (inference from the ticket texts, not run).
- T22:22 add: "The stub cites the first source of the prompt with a quote from it, so the smoke check of `_deploy` passes against the stub." T22:39 add: "and the verifier accepts its answer".

**N4 MINOR, T16:27 (T16:19; E7-T18:26).** E7-T18 already builds, stores and reuses the SPA zip for `new`, and `current` copies it. Fix: "E7-T18 builds the SPA step; here only set it for prod (bootstrap bucket, `edge` outputs) and change one case: `current` with scope `spa` rebuilds from the manifest sha and replaces the zip."
**N5 MINOR, T19:41 and T19:25.** A unit test cannot inspect "the run of item 6", and no line says which `edge` output the SPA URIs come from (E7-T10:32 has `public_url`). Fix T19:25 add "the `edge` output `public_url` is `https://app.<domain>`"; T19:41 "Given stubbed `edge` outputs with `app.<domain>`, then the built bundle holds ... (`test_deploy_prod.py::test_spa_redirect_uri`)".
**N6 MINOR, T18:49.** "a second apply with no code change" names no workflow; `deploy-prod current` makes new revisions, so it shows changes. Fix: "a `drift` run after step 4 shows 0 changes and the running task counts are the same".
**N7 MINOR, T22:24,42.** The users are disabled after each run and never enabled, so the L2 run cannot log in. Fix: "`run.py` enables the test users before the run (`admin-enable-user`)".

### Other checks
- No ticket needs a higher number (T11:34 to E8-T14 is a pointer only). No text says users or CloudFront reach Kong.
- links.py: `0 broken (161 files)`.
- check_plan.py, E8: `FAIL plan tables E2-E8 = frontmatter` (T3, T6, T8, T11-T16, T17-T20, T22, T23; expected). OK: no missing dep, number = build order, no later dependency, no cycle, arch_refs anchors. `read this` T3:22, T4:19 (no problem). Other FAILs (critical path row, publish-diff) are not E8 ticket text.
- Not checked: E3/E7 tickets beyond the lines cited; no code or AWS run.

## Third check
2026-12-27, independent check of N1-N7 (no ticket changed). Verdict: FAIL (N1). Paths as above.

| id | result | file:line | exact fix text / note |
|---|---|---|---|
| N1 | NOT FIXED | T18:25, T20:32 (with E7-T19 step 1 and `test_ledger_blocks_reingest`) | Erasure input and check are now right (T20:22,25) and the launch drill can run. New contradiction: `erase` writes an `erasure_ledger` row and the ingest guard refuses the same `doc_key` or `sha256` again, so the 3-monthly drill cannot reload the one committed fixture; `check` then passes on a document that was never there. T18:25 replace "it loads one committed synthetic document into tenant `smoke` instead" with "it loads a copy of the committed synthetic document into tenant `smoke` instead, with a `doc_key` and a content line that hold the run id, so each drill has a new `doc_key` and `sha256`; it prints the `doc_key`". T18:41 add "two `fixture` runs give different `doc_key` and `sha256`". T20:32 add "Use the printed `doc_key` as the `restore` input; `restore_drill.py` fails before `erase` if the key has no rows in prod (`erasure check`, exit 1 expected)." and add that case to `test_restore_drill.py`. |
| N2 | FIXED | T9:25, T9:39, T18:53 | |
| N3 | FIXED | T22:22, T22:39 | |
| N4 | FIXED | T16:27, T16:41 | E7-T18 builds, T16 sets prod and the one changed case. |
| N5 | FIXED | T19:25, T19:41 | |
| N6 | FIXED | T18:50 | |
| N7 | FIXED | T22:24, T22:42 | |

Also checked: `spa`-only before the first manifest fails (T16:27,42) and its real run is in E8-T18 after step 4 (T18:49). No E8 ticket depends on a higher number (check_plan OK). No user id is an erasure input (T20:22,25). No text says users or CloudFront reach Kong (grep, E8). `erase` job is defined by E8-T11:35.
Scripts: links.py `0 broken (161 files)`, exit 0. check_plan.py exit 1: E8 only in `FAIL plan tables E2-E8 = frontmatter` (expected) and two "read this" lines (T3:22, T4:19); dependency, number, cycle, anchor checks OK. Other FAILs (critical path row, publish-diff) are not E8 ticket text.

## Fourth check
2026-12-27, independent check of N1 only (no ticket changed). Verdict: PASS. Paths as above.

| id | result | file:line | exact fix text / note |
|---|---|---|---|
| N1 | FIXED | T18:25, T18:41, T20:32, T20:42 | Each `fixture` load has the run id in `doc_key` and a content line, so the E7-T19 ledger guard (step 1, AC line 37) does not block the next drill. T20 fails before `erase` if the key has no prod rows, with a test. No new contradiction found. Note, not blocking: the T18:41 test names two different keys, not `sha256`. |

links.py: `0 broken (161 files)`, exit 0.
