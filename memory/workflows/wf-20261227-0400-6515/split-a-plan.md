# Split content, part A: decisions (planner, 2026-12-27). FINAL keys only
C1, C2 ... = the acceptance criteria of the old text, in order of appearance (the main file holds the whole old text before the edit).
General rules: move text word for word where possible; no new scope; each old criterion, or each clause of a mixed one, is in exactly one part. Number the items of each part from 1 and correct every "item N" in the criteria. Keep the frontmatter fields `key`, `issue`, `branch`, `pr`, `status`. Each part has Summary, Description (Why, Build, Out of scope), Acceptance criteria. The new part names the main part only where it uses it.

## Pair 1: E7-T6 (main) and E7-T7
- **E7-T6**, title "Terraform core: VPC, RDS PG17, buckets, Cognito, SSM, ECS cluster", size M, depends_on ["E7-T3"]. Old items 1, 3, 4, 5, 6, 7, the `profile` variable, and the outputs subnets, bucket names, pool id, parameter ARNs, cluster, RDS address. Add to the RDS item: E7-T7 makes the `rds` security group and attaches it; until then nothing can reach the instance. Criteria C1, C2, C3, C7, C8, C10, and from C6 only the clause on the CloudFront log bucket (new test name `test_core_plan.py::test_log_bucket_expiry`). Summary must not name roles, security groups or log groups as its work. "The `prod` values are E8-T12 and E8-T13." The secret header belongs to E7-T10. Out of scope: roles, security groups, log groups (E7-T7); ALBs etc. (E7-T10); task definitions (E7-T9, E7-T11, E7-T24); the rest as today.
- **E7-T7**, title "Terraform core: IAM roles, security groups and log groups", size M, depends_on ["E7-T6"]. Old items 2, 8, 9 and the outputs security groups, role ARNs, log groups. It declares the variables `edge_mode` (default `cloudfront`, result of E7-T1) and `demo_allowed_cidrs` (empty by default); E7-T10 uses them for the listener. The `rds` group is attached to the instance of E7-T6. Criteria C4, C5, C6 (without the bucket clause), C9 (the apply with `psql` needs the security group), C11.
- arch_refs. T6: 14.4, 14.4.1, 16.2, 08 8.3, 08 8.4, 06 6.6, 05 5.4, 11.5, ADR-059, ADR-067. T7: 14.4, 16.2, 08 8.3, 08 8.4, 05 5.4, ADR-075.

## Pair 2: E7-T10 and E7-T11 (main)
- **E7-T10**, title "Terraform core: both ALBs, listeners and rules", size S, depends_on ["E7-T7"]. Old items 1 to 6 (section "ALBs, in terraform/core/"). `edge_mode` and `demo_allowed_cidrs` exist from E7-T7. Security groups come from E7-T7. Criteria C1, C2, C3 (plan tests; no running task needed). Out of scope: services and tasks (E7-T11), CloudFront and WAF (E7-T12), prod HTTPS listeners (E8-T14).
- **E7-T11**, title "Terraform app: demo api and kong services", size M, depends_on ["E7-T8", "E7-T9", "E7-T10", "E2-T14"]. Old items 7 to 11, renumbered 1 to 5, criteria C4 to C10 with item 8 -> item 2. Roles, security groups and log groups come from E7-T7, target groups and ALB DNS names from E7-T10. Add before the criteria: for the two "built env" criteria, before `env-up` exists (E7-T13), push the images by hand, run `migrate` from the `jobs` stack (E7-T9; this is why E7-T9 is a dependency) and give `cognito_app_client_id` a dummy value (ASSUMPTION).
- arch_refs. T10: 14.4, 16.2, 04 4.2, 08 8.3, 06 6.1, 07 deploy-drain, ADR-070, ADR-071, ADR-075. T11: 14.4, 16.2, 16.3, 04 4.3, 04 4.13, 08 8.3, 06 6.5, 06 6.6, 07 deploy-drain, ADR-071, ADR-075, ADR-063, ADR-058.

## Pair 3: E7-T13 (main) and E7-T14
- **E7-T13**, title "env-up workflows: preflight to frontend and smoke hook", size M, depends_on as on disk. Old items 1 to 9, 12, 13. Changes:
  - `jobs seed`: T13 adds it to `backend/src/entrypoint.py`; it runs the E4-T10 seed command and passes on its exit code. E7-T14 adds the Cognito script after it.
  - The last `env-up` job keeps the name `write-manifest` and needs `80-smoke`. In T13 it only sets registry status `up`. E7-T14 adds the manifest write before that.
  - Criteria: all that T14 does not take. C10 without the `get-object` clause. C11 without the manifest clause. From C15 (`jobs seed`): `jobs seed` runs the E4-T10 seed and a failed seed exits non-zero (`backend/tests/test_entrypoint.py::test_jobs_seed`).
  - Out of scope: demo users and manifest (E7-T14), destroy (E7-T16), smoke checks (E7-T18), `eval-run` (E7-T19), `_deploy`, rollback, schema image file (E7-T21).
- **E7-T14**, title "Add the Cognito demo users and the release manifest", size S, depends_on ["E7-T13"]. Old items 10 and 11 (with the Dockerfile `COPY scripts`, the `eval` user and the change of `jobs seed` and `write-manifest`). Criteria C8 (manifest shape), C9 (idempotent), C17 (`eval` user row), from C15 the clause that the seed runs before the Cognito script and a failed seed skips it (`test_entrypoint.py::test_jobs_seed_then_cognito`), from C10 the `get-object` clause after a green `env-up`, from C11 the clause that no manifest exists after the `fail_at` run. Count the criteria by content, not by my number, if they differ.
- arch_refs. T13: as today. T14: 14.5, 14.5a, 16.2, 16.3, 08 8.4, 05 5.4, ADR-052.

## Pair 4: E7-T21 (main) and E7-T22
- **E7-T21**, title "Add _deploy and deploy-demo with rollback per object", size M, depends_on as on disk. Old items 1, 2, 3, 4, 5, 7, 8. The smoke step of `_deploy` is a hook that runs `scripts/smoke/deploy_check.py`; here a first version only: the target group of the service is healthy and `/v1/me` without a token returns 401 (ASSUMPTION, as the first `80-smoke`). E7-T22 replaces its body. `scripts/infra/manifest.py` is E7-T14. Criteria: the ones with stubs in `tests/ci/test_deploy_workflows.py` and `tests/infra/test_deploy.py`.
- **E7-T22**, title "Add the smoke check step and the live rollback drill", size M, depends_on ["E7-T21"]. Old item 6 (whole), and the live drill with `deploy-demo`: bad image, `skip_destroy` proof, earlier version id, `current`, reverted SSM name. Criteria: `test_deploy_check.py::test_fail_cases`, `test_smoke_cache_key.py`, `test_smoke_ledger_check.py`, and the four criteria on a built env (bad image, ACTIVE revisions, earlier version id and `current`, reverted SSM name). It corrects the runbook of E7-T21 if the drill shows a difference.
- arch_refs. T21: as today without 12.6. T22: 14.8, 15.5, 15.6, 16.3, 08 8.4, 12 12.6, ADR-074.

## Mentions (what each split key means)
| Topic | Ticket |
|---|---|
| network, NAT, RDS, buckets, Cognito pool, SSM parameters and random passwords, cluster, warehouse around | E7-T6 |
| task and execution roles, security groups, log groups, role names, RDS admin login for the first migrate | E7-T7 |
| ALBs, listeners, rules, target groups, secret header, 404 default | E7-T10 |
| `app` stack, services, container env, `/readyz` container check, Valkey container, Kong service limit 6000 | E7-T11 |
| `env-up` and jobs 10 to 80, images build, `migrated` flag, guard and `accounts.json`, `env-report.json`, SPA zip path, base `jobs seed` | E7-T13 |
| demo Cognito users, `users.idp_sub`, `manifest.py`, `releases/<env_id>.json` | E7-T14 |
| `_deploy`, `deploy-demo`, order, rollback logic, schema image file, runbook | E7-T21 |
| `deploy_check.py`, `smoke_ledger_check`, reuse of `scripts/smoke/login.py`, live proofs: `skip_destroy`, provider behaviour after an ECS rollback, forced bad image, secret rollback | E7-T22 |
| ladder, gate fit, `SIMILARITY_FLOOR`, 15 against 30, 0.3% rerank rule, FTS arm, parent limit | E5-T10 |
| recall per tenant against an exact scan (C1), run of the unsupported-quote class (C3), extra retrieval after a refusal (C5) | E5-T11 |
| prod account, roles of `bootstrap`, ECR, signing, SNS topic, persist bucket | E8-T9 |
| destroy guard in prod (fills `accounts.json`), prod stacks in the drift plan | E8-T10 |
| prod network, security groups, RDS, ElastiCache, buckets | E8-T12 |
| prod secrets in SSM (write-only), task roles, log groups, job definitions, `schema-check` schedule | E8-T13 |
| `ops-prod` workflow and its jobs, `cognito_user.py` | E8-T20 |
| first prod deploy: run of tenants, users, first corpus | E8-T21 |
| load test, fuse and scaling values, stub OpenAI | E8-T25 |
| rollback drill (launch gate) | E8-T26 |

If the E5 or E8 file on disk is no longer a stub and says otherwise, its text wins. A mention of both topics names both keys. A line that lists tickets for a topic gets both keys if both build it. Examples that are easy to miss:
- arch 16.2: "Network, security groups ..." = E7-T6, E7-T7, E8-T12, E8-T13; "IAM roles" = E7-T3, E7-T7, E8-T9, E8-T13; "RDS, Valkey ..., SSM names" = E7-T6, E8-T12, E8-T13; ALB row = E7-T10; Cognito users = E7-T14, E8-T20; infra scripts = E7-T13, E7-T14, E7-T16; Secrets = E7-T6, E7-T7, E7-T22; runbooks add E8-T21; deploy workflows add E7-T22.
- arch 16.1 and E7-T4: the prod part of the drift plan = E8-T10. arch 16.3 on prod SSM values = E8-T13 (three times).
- arch 14 item `ops-prod` of the first deploy = E8-T21; 14.8 pass list and 15.5 launch gate = E8-T26; decision-logs: code path E8-T20, first tenants and corpus E8-T21.
- arch 13 spend-file rows and 09 export: E5-T3, E5-T10, E5-T11, E7-T19.
- E7-T16 reads the manifest digests: add E7-T14 to its depends_on.
- E7-T9: `jobs seed` = "E7-T13 adds `jobs seed` with the E4-T10 seed; E7-T14 adds the Cognito users".
- "E7-T11 item 8" is now "E7-T11 item 2". Search every "item N" that points to one of the eight files.

## E4-T10 and E7-T24 (erasure drill document)
- E4-T10 adds one synthetic document to one firm, set apart for the erasure drill, committed as the other firm documents and loaded by `run --source firms`. Tenant and `doc_key` are repo constants (names ASSUMPTION) next to the firm ids of this ticket. No golden question uses it. Correct "three documents" where the count changes. Two criteria: after ingest the constants find exactly that document; a repo test finds the `doc_key` in no committed golden file.
- E7-T24: `erasure-drill` takes tenant and `doc_key` from these constants, not from an input (read arch 14.5 row 4 and use its rule). Correct its text and criteria where they say otherwise.
