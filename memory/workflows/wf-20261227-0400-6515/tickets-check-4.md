# tickets-check 4: arch 16.2 / 15.5 coverage, Kong internal, rules fourth set

Short form `E7-T3:43` = line 43 of the ticket file under `/Users/keshav/Projects/sage/context/finadvisor/epic/<epic>/tickets/E7-T3-*.md`. Findings give full paths.

## 1. Table 16.2

| Item | Arch names | Built by | Criterion | Result |
|---|---|---|---|---|
| fa-api Dockerfile/build | E7-T13 | exists; context change E4-T9; env-up build E7-T13 | E4-T9:43; E7-T13:47 | OK. .dockerignore path C6 |
| fa-kong Dockerfile | E2-T2, E7-T8 | E2-T2, E7-T8 | E2-T2:73; E7-T8:42 | OK |
| SPA build | E3-T1, E7-T13 | E3-T1, E7-T13 (manifest sha E7-T14, previous zip E7-T21) | E3-T1:33; E7-T21:47 | OK |
| Image promotion, signing | E8-T17 | E8-T17 (drift E8-T19) | E8-T17:40; E8-T19:36 | OK |
| ECR repos, retention, policy | E7-T3, E8-T9 | E7-T3, E8-T9 | E7-T3:44; E8-T9:38 | C1 (plan tests not in CI) |
| Local compose | E2-T2, E2-T8 | E2-T2, E2-T8 | E2-T2:69; E2-T8:60 | OK |
| Kubernetes manifests | E8-T27 | E8-T27 | E8-T27:32; E8-T27:35 | OK |
| Kong config and plugin | E2-T2, E2-T13, E7-T8 | same | E2-T13:65; E7-T8:41 | OK; plugin tests run in job kong-config, not kong-plugin (C10) |
| Backend code, api edge jobs | E2-T14 | E2-T14 | E2-T14:41; E2-T14:42 | OK |
| Task defs, services, autoscaling | E7-T9, E7-T11, E8-T15 | same | E7-T9:59; E7-T11:47; E8-T15:48 | C1, C3 |
| Network, SG, NAT, endpoints, logs | E7-T6, E7-T7, E8-T12, E8-T13 | same | E7-T7:51; E8-T12:43 | C1 |
| IAM roles, OIDC | E7-T3, E7-T7, E8-T9, E8-T13 | same | E7-T3:42; E7-T7:52; E8-T9:39 | C1 |
| RDS, Valkey, S3, Cognito pool, SSM | E7-T6, E8-T12, E8-T13 | same | E7-T6:42; E8-T12:40; E8-T12:41 | C1, C9 |
| ALBs, listeners, rules, aliases | E7-T10, E8-T14, E8-T22 | E7-T10, E8-T14 | E7-T10:32; E8-T14:34 | C1 |
| CloudFront, WAF, logs, SPA bucket, client, app. record | E7-T12, E8-T22 | E7-T12, E8-T14 (rate rule), E8-T22 | E7-T12:38; E7-T12:41; E8-T22:36 | C1 |
| Domain zone, certificates | E8-T11 | E8-T11 | E8-T11:38 | OK (validate); plan test C1 |
| Budgets, SNS topic | E7-T3 | E7-T3 | E7-T3:45 | C1 |
| Bootstrap bucket, signing, explorer, tag, X-Ray | E7-T3, E8-T9 | same | E7-T3:41; E8-T9:38 | C1 |
| Weekly digest job | E8-T19 | E8-T19 | E8-T19:35 | OK |
| Deploy/operate workflows | E8-T18, E7-T21, E7-T22, E8-T20, E8-T23, E7-T24 | same | E7-T21:37; E8-T18:35; E8-T20:35 | C3; tests/ci part OK |
| GitHub rulesets, environments | E7-T4 | E7-T4 | E7-T4:35; E7-T4:36 | OK |
| CI/CD workflows | E7-T5, E7-T13, E8-T14 | same | E7-T5:41; E8-T14:32 | C1 |
| OpenTelemetry, X-Ray | E8-T2 | E8-T2 | E8-T2:34; E8-T2:40 | OK |
| Langfuse wrapper, masking | E2-T13, E8-T5 | exists; E2-T13, E8-T5 | E2-T13:66; E8-T5:33 | OK |
| Logging and redaction | E7-T17 | E7-T17 | E7-T17:37 | OK |
| EMF metrics | E8-T3 | E8-T3 | E8-T3:32 | OK |
| Dashboards | E8-T3 | E8-T3 | E8-T3:38 | OK |
| Alarms | E8-T4, E8-T16 | same | E8-T4:39; E8-T16:51 | C1 (terraform test in no CI job) |
| DB schema, indexes | E1; E7-T15 | E7-T15 (daily prod schedule E8-T13) | E7-T15:38; E8-T13:34 | OK |
| DB roles, grants, RLS | E1-T3, E8-T7, E7-T15 | same | E7-T15:40; E8-T7:32 | OK |
| Seed data | E4-T10, E7-T13, E7-T14 | same | E4-T10:40; E7-T13:49; E7-T14:29 | C2 |
| Prompts | E5-T13 | E5-T13 (image COPY E5-T12) | E5-T13:34 | OK |
| Model ids | E2-T4 | E2-T4 | E2-T4:85 | OK |
| Retrieval gate thresholds | E1-T8, E5-T10, E5-T11 | E5-T10 | E5-T10:47 | OK in ticket; arch names E5-T11 (C7) |
| Eval sets | E5-T1, E5-T3, E6-T6 | same | E5-T1:37; E5-T3:52; E6-T6:35 | OK |
| Release gate | E7-T19 | E7-T19 | E7-T19:35 | OK |
| Secrets: definitions, access | E7-T6, E7-T7, E8-T13, E7-T22 | same | E7-T6:44; E7-T22:34 | C1 (plan tests) |
| Warehouse, Athena, Glue | E4-T9 | E4-T9 | E4-T9:41; E4-T9:36 | C1 (dbt tests and plan test not in CI) |
| TTL reaper | E7-T20 | E7-T20 | E7-T20:30 | C1 |
| Infra scripts, account lists | E7-T13, E7-T14, E7-T16 | same | E7-T16:43; E7-T14:28 | C1 |
| Cognito users | E7-T14, E8-T20 | same | E7-T14:29; E8-T20:41 | C2, C4; no ticket writes "disable the user" |
| Langfuse datasets, scores, prices | E8-T24 | E8-T24 | E8-T24:33; E8-T24:34 | OK |
| Load test, OpenAI stub | E8-T25 | E8-T25 | E8-T25:38 | C1 (tests/load not in CI) |
| Runbooks | E7-T21, E8-T18, E8-T21, E8-T23, E8-T26 | same (E8-T21 first deploy) | E8-T26:29 | OK (CI: none) |

## 2. Table 15.5

| Object | Built by | Criterion | Result |
|---|---|---|---|
| api | E7-T11 (breaker), E8-T18 (alarms), E7-T21 (by hand) | E7-T11:51; E8-T18:38; E7-T22:31 | OK |
| worker | E8-T15, E8-T18, E7-T21 | E8-T18:38; E7-T21:46 | Prod OK; demo has no worker service (C3) |
| Kong image or config | E7-T11/E8-T15, E8-T16 (fa-llm-errors), E8-T18, E7-T10 (drain 90 s) | E8-T16:53; E7-T21:45; E8-T26:29 | OK |
| SPA | E7-T21, E8-T18 | E7-T21:47; E8-T26:29 | OK |
| Database schema | E8-T18 (expand-only), E8-T8, E8-T23 | E8-T18:37; E8-T23:44; E8-T23:46 | OK |
| Prompts, model ids | E5-T13, E7-T19, E7-T21 | E5-T13:35 | Built; no criterion tests the revert (C8) |
| Index generation | E1-T10 (done), E7-T24 | E7-T24:36; E7-T24:37 | OK |
| Secrets | E7-T21 (runbook), E7-T22 | E7-T22:34 | OK |
| Terraform | E7-T21 (runbook table) | - | No criterion (C8) |

## 3. Kong search (E2 to E8 tickets, epics, plan.md, epic/README.md)

Result: no text lets a user, browser, CloudFront or the public ALB reach Kong, and none keeps Kong as the edge. Checked by two greps (kong with public/user/edge/CloudFront/JWT words; old edge-plugin names) and by reading the hits.
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T10-terraform-core-albs.md:32`: "no public target group or rule leads to Kong".
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T8-kong-3-9-5-image-and-db-less-kong-yml.md:41`: only the five `/llm/*` paths.
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-skeleton-smoke-80-smoke.md:44` and `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T18-skeleton-smoke-80-smoke.md:45`: live and plan exposure checks.
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E2-llm-gateway/tickets/E2-T2-kong-model-egress-service.md:37`: compose port bound to 127.0.0.1, local only.
- `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T7-terraform-core-iam-and-log-groups.md:32`: internal ALB inbound only from api, worker, jobs. E8-T14 and E7-T12 keep the public ALB without a Kong target.
- `E7-infra-and-delivery/epic.md:46` mentions "Kong at the edge" only to say ADR-070 replaced it.

## 4. rules.md fourth set

| Item | Arch | Tickets | Result |
|---|---|---|---|
| warehouse.tf owner | 16.2 "`warehouse/dbt/`, `terraform/core/` (ASSUMPTION)", E4-T9 | E4-T9:41; E7-T6:34 "Keep that file, do not define them again"; E8-T12 item 4 keeps them in prod | Agree |
| Firm documents through ingest | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/05-data-model-and-storage.md:72 "loads the firm documents after `seed`, with `--source firms`" | E4-T10:41; E7-T13:46 "all after `seed`" (E7-T13 is today's key of the old E7-T11) | Agree |
| Image build context | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/15-images-and-rollback.md:12 | E4-T9:28 (compose, CI `trivy` build and scan, check_image.sh, root .dockerignore); E4-T9:43; E7-T13:47 | Agree. E4-T9 is the first open ticket that puts one of the three folders in the image (E2-T4 keeps its prompt under `backend/src/`; E5-T12 adds judge-status and prompts later). Side effect: C2 |
| Quarantine columns | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/05-data-model-and-storage.md:45 "`decision` (`release`, `reject`), `decided_by`, `decided_at`, empty until decided" | E4-T8:34; E6-T5:35 | Agree |
| C1 miss | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md:71 "below 0.95, or retrieval p95 above its latency budget" | E5-T11:32 | Agree |
| C4 English only | decision-logs.md:51 "C4 does not run now"; but /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md:54 "(ADR-076, E5-T11 ...): language-aware text search config (EN, DE, FR)" | E5-T10:25 out of scope; no C4 in E5-T11 | Tickets right; arch 13 line stale (C5) |
| HTTP hosts for KONG_LLM_BASE_URL | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md:129 "`localhost`, the compose and `kind` service names of Kong, and `internal-*.elb.amazonaws.com`" | E2-T4:88; E7-T9 sidecars use localhost; E7-T11 uses the internal ALB DNS name | Agree |
| E5-T10/T11 split | /Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md:68; 13:134 "E5-T10 compares them" | ladder, 15 vs 30 and floor in E5-T10 (E5-T10:48); C1, C3, C5 in E5-T11 (E5-T11:35) | Agree; 16.2 gate row is stale (C7) |

## 5. Findings

### C1 MAJOR: no ticket runs `tests/infra`, `terraform test`, `warehouse/dbt/tests` or `tests/load` in CI
Ticket: `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md:34`: "add an `iac` job ... `terraform fmt -check -recursive`, `terraform init -backend=false && terraform validate`, `tflint` in `terraform/bootstrap`. Update `tests/ci/test_ci_workflow.py`." E7-T5 widens `iac` to fmt, validate, tflint, checkov, actionlint only. E8-T4 says "`terraform test` on the `app` stack in CI" (`/Users/keshav/Projects/sage/context/finadvisor/epic/E8-observability/tickets/E8-T4-four-alarms-and-slos.md:39`) but no ticket adds that step.
Arch: `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/16-everything-as-code.md:25` CI check "plan JSON tests in `tests/infra/`"; also "plan tests", "`tests/infra/test_reaper.py`", "dbt tests (`warehouse/dbt/tests/`)", "`tests/load/test_run.py`", "`terraform test`".
Tried to refute: searched E2 to E8 for a CI job or step with these folders; only `tests/ci` (backend-static), `tests/kong` (kong-config) and `tests/compose` are wired. ASSUMPTION: today's `ci.yml` does not already run these new folders (FinAdvisor repo not read).
Fix:
- E7-T3 item 8, add: "The `iac` job also runs `python -m pytest tests/infra` and, in each `terraform/*/` directory with `*.tftest.hcl` files, `terraform test`. No AWS credentials." Criterion: "Given a failing test in `tests/infra/`, then the `iac` job fails (`tests/ci/test_ci_workflow.py::test_iac_runs_infra_tests`)."
- E4-T9, add: "`backend-integration` runs `pytest warehouse/dbt/tests tests/infra/test_warehouse_tf.py`", with a `tests/ci` criterion.
- E8-T25, add: "CI runs `tests/load/test_stub_openai.py` and `test_run.py` in the `compose` job."

### C2 MAJOR: E7-T14 `COPY scripts` copies the wrong folder after E4-T9
Ticket: `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T14-demo-users-and-release-manifest.md:23`: "`backend/scripts/demo_cognito_users.py`, run by the `seed` task ... Also add `COPY scripts` in the runtime stage of `backend/Dockerfile`."
Earlier ticket: `/Users/keshav/Projects/sage/context/finadvisor/epic/E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md:28`: "Prefix every `COPY` source in `backend/Dockerfile` with `backend/`."
Arch: `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/15-images-and-rollback.md:12` "the build context is the repository root".
From the root, `COPY scripts` takes the repo `scripts/` (it exists: `scripts/check_pg_major.sh`, and E7-T13 adds `scripts/infra/`). The build passes and `jobs seed` fails in AWS.
Fix: replace with "Also add `COPY backend/scripts/ ./scripts/` in the runtime stage." Add criterion: "Given the built `fa-api` image, then `scripts/demo_cognito_users.py` is in its work directory (`tests/compose/check_compose.sh`)."

### C3 MAJOR: `_deploy` does not say what `worker` means in the demo, which has no worker service
Ticket: `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-release-and-rollback.md:26` "`kong` + smoke check, `api` + smoke check, `worker`, SPA" and "A service passes only when its PRIMARY deployment is COMPLETED"; `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T21-release-and-rollback.md:41` "the first `app` apply makes all three services". E7-T21 is used with `deploy-demo`.
Neighbour: `/Users/keshav/Projects/sage/context/finadvisor/epic/E7-infra-and-delivery/tickets/E7-T11-terraform-app-stack.md:47` "there are exactly two services `api` and `kong`".
Arch: `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/14-delivery-workflows.md:59` "Demo: two services, one task [`api`, `worker`, `valkey`] ... and `kong`". 15.6 gives the order without a demo case (arch gap too).
Fix: add to E7-T21 item 2: "Demo: there is no `worker` service. The `worker` step (and scope `worker`) applies `app` with `worker_image` and checks the PRIMARY deployment of the `api` service; the first demo apply makes two services (ASSUMPTION)." In item 3 write "all services". Criterion: "Given `env=demo` and `scope=all`, then no ECS call names a `worker` service (`tests/infra/test_deploy.py::test_demo_worker_in_api_task`)."

### C4 MINOR: prod Cognito script path differs from 16.2
`/Users/keshav/Projects/sage/context/finadvisor/epic/E8-observability/tickets/E8-T20-ops-prod-tenants-users-corpus.md:24` "`backend/src/ops/cognito_user.py`"; `/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/16-everything-as-code.md:56` "`backend/scripts/ops/cognito_user.py`". Fix: change the arch path to `backend/src/ops/cognito_user.py` (in the image already, imported by `jobs user-create`).

### C5 MINOR: arch 13 still gives E5-T11 the DE/FR arm
`/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/13-evaluation-and-llmops.md:54`. Fix: "One test arm (ADR-076, E5-T11; adopt only on a win): one extra retrieval after a gate refusal. The language-aware arm does not run; trigger: the first DE or FR document."

### C6 MINOR: 16.2 keeps `backend/.dockerignore` and names E7-T13 for it
`/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/16-everything-as-code.md:16`; `/Users/keshav/Projects/sage/context/finadvisor/epic/E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md:28` "Move `backend/.dockerignore` to a root `.dockerignore`". Fix: path `.dockerignore`, tickets E4-T9, E7-T13.

### C7 MINOR: 16.2 gate-threshold row names E5-T11
`/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/16-everything-as-code.md:49`; E5-T11 is now C1/C3/C5 and says "a new threshold or gate change" is out of scope. Fix: "E1-T8, E5-T10".

### C8 MINOR: two rollback rows have no test (ticket-content K4)
Prompts/model ids and Terraform in 15.5. Prompt revert ships as an image, so the image rollback tests cover the mechanics. Fix: E5-T13 criterion "Given a reverted prompt file, then `load_prompt` returns the old `prompt_version`"; E7-T21 criterion "`docs/runbooks/release-and-rollback.md` has one row per object of 15.5, Terraform included (`tests/ci/test_deploy_workflows.py::test_runbook_rows`)".

### C9 MINOR: E8-T12 builds the prod Cognito pool, env buckets and cluster but no criterion tests them
`/Users/keshav/Projects/sage/context/finadvisor/epic/E8-observability/tickets/E8-T12-terraform-prod-data.md:32` item 4. Arch 16.2 row RDS/S3/Cognito: "plan tests". Fix: criterion "Given the prod plan JSON, then there is one user pool, the env buckets with the CloudFront log bucket, one ECS cluster, the Glue database and workgroup, and log retention 30 (`test_core_prod_plan.py::test_demo_parts_in_prod`)".

### C10 MINOR: job name `kong-plugin`
`/Users/keshav/Projects/sage/context/finadvisor/arch/deep-dive/14-delivery-workflows.md:39` names a job; `/Users/keshav/Projects/sage/context/finadvisor/epic/E2-llm-gateway/tickets/E2-T13-langfuse-generation-spans.md:50` adds the plugin tests to `kong-config`. The tests run. Fix the arch name, or leave it.

## Not checked
FinAdvisor repo, GitHub, AWS. Split pairs, E7 order, E8 order (other checkers). Ticket descriptions were read in part: the criteria and the lines the greps hit, not every sentence of all E2 to E8 tickets. Criteria of E0/E1 tickets named in 16.2 (done tickets).
