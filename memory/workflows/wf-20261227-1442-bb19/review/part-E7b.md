FAIL

Scope: E7-T13 to E7-T25 and E7 `epic.md`. 1 blocker, 6 fix, 6 nit. Paths are under `context/finadvisor/epic/E7-infra-and-delivery/`.

## Defects

| severity | ticket file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| blocker | E7-T15 `tickets/E7-T15-demo-users-and-release-manifest.md:22`, `:36`, `:38` | The demo manifest written by `write-manifest` has only four values. Arch and E7-T22 also need `api.git_sha` and the SPA checksum. In `env-up`, `write-manifest` runs last, so after E7-T21/T22 it also overwrites what `_deploy` wrote. The contract check then has no `api.git_sha`, and the SPA checksum check has nothing to compare with. | T15:22 "with the digests of `kong`, `api`, `worker` and the SPA sha, nothing else"; arch 16.3 "one digest each for `kong`, `api` and `worker`, `api.git_sha` and the SPA sha ... `spa` (`git_sha`, `sha256`) with `spa_previous` ... `env-up` writes the first demo manifest"; T22 item 3 "check its SHA-256 against the manifest", item 9 "`<sha>` is `api.git_sha` or `spa.git_sha` of the manifest" | T15:22 old "with the digests of `kong`, `api`, `worker` and the SPA sha, nothing else." new "with two parts (16.3): images (the digests of `kong`, `api`, `worker`, and `api.git_sha`) and `spa` (`git_sha`, `sha256` of the zip, from `images.json`), nothing else. `spa_previous` is empty on a first write. A later change of `write-manifest` keeps fields that are already in the file." T15:36 old "Given digests and an SPA sha, then `manifest.py` writes exactly those four values" new "Given the three digests, the git sha and the zip SHA-256, then `manifest.py` writes exactly `kong`, `api`, `worker`, `api.git_sha`, `spa.git_sha` and `spa.sha256`". T15:38 old "with the four values" new "with those six values". |
| fix | E7-T14 `tickets/E7-T14-env-up-and-first-deploy-workflows.md:30`, `:48` | The ticket contradicts itself. `env-up.yml` writes the registry entry `building`, but its test allows no job with own steps except `write-manifest`, which runs last. | T14:30 "It writes `registry/<env_id>.json` (... `status` `building`, later `up`)"; T14:48 "every job except `write-manifest` only calls a workflow file (`uses:`)"; E7-T13:29 "The registry entry is written by `env-up` (E7-T14)" | T14:30 after "to the bootstrap bucket." add "The job `register` (own steps; it needs `_preflight`; `_build` and `infra` need it) writes the `building` entry." T14:48 old "every job except `write-manifest` only calls" new "every job except `register` and `write-manifest` only calls"; old "both need `_preflight`" new "both need `register`, which needs `_preflight`". |
| fix | E7-T14 `tickets/E7-T14-...md:34` (and E7-T23:22) | No ticket says which job writes `env-report.json`. E7-T23 reads `public_url` from it inside `_smoke.yml`, so it must exist before `_smoke`. It also cannot then hold the duration of `_smoke`. | T14:34 lists the fields and "Upload it", no job; T23:22 "against `public_url` from `env-report.json`"; grep of E7 and E9 tickets finds no writer | T14:34 add at the end: "`deploy-frontend.yml` is followed by the job `report-env` (own steps) that writes the file; `_smoke` needs it. `write-manifest` adds the duration of each job, `_smoke` included, and uploads it again." T14:48: add `report-env` to the jobs with own steps and put it before `_smoke` in the order. (If the writer prefers no new job: DECISION: `_smoke.yml` writes the file, or `_smoke.yml` takes `public_url` from the `edge` output.) |
| fix | E7-T13 `tickets/E7-T13-env-up-workflows.md:30` | `_build.yml` has no git sha input, so it can only build the sha of the run. E7-T14 and E7-T22 ask it for the zip of `frontend_sha`, which can be another commit. | T13:30 names only the input `zip_only`; T14:32 "Input `frontend_sha` ... calls `_build.yml` for the zip only"; T22 test_frontend_sha "a newer commit"; arch 14.5 row 1b: inputs "git sha" | T13:30 old "The workflow has the input `zip_only` (ASSUMPTION): it builds only the frontend zip, no image (E7-T14 calls it so)." new "The workflow has the inputs `sha` (default: the git sha of the run; it checks out and builds that commit) and `zip_only` (ASSUMPTION): with `zip_only` it builds only the frontend zip, no image (E7-T14 calls it so)." T13:57 old "with `zip_only` and a stubbed" new "with `zip_only` and a `sha` other than the run's, and a stubbed"; after "only the frontend zip" add "of that `sha`". |
| fix | E7-T22 `tickets/E7-T22-frontend-deploy-and-contract-check.md:27` | Two rules of 17.11 for the frontend rollback are missing: `spa_previous` is empty after a rollback, and with no `spa` part a failed smoke check only fails the job. | arch 17.11: "After a rollback `spa_previous` is empty: the bad version is not kept." and "no `spa` part in it ... a failed frontend smoke check only fails the job"; T22 has neither | T22:27 after "A rollback by hand is `deploy-frontend` with a version id." add " After a rollback `spa_previous` is empty (17.11). With no manifest or no `spa` part, a failed frontend smoke check only fails the job." Add criterion: "- [ ] Given a rollback, then `spa_previous` is empty; given no `spa` part and a failed smoke check, then nothing is rolled back and the run is red (`tests/infra/test_deploy.py::test_spa_rollback_edges`)." |
| fix | E7-T23 `tickets/E7-T23-smoke-check-and-rollback-drill.md:35` | `tests/smoke` is put in another CI job than E7-T3 says. | T23:35 "The `workflows` job of `ci-infra.yml` also runs `pytest tests/smoke`"; E7-T3:34 "The `iac` job also installs pytest itself and runs `python -m pytest tests/infra` (E7-T23 adds `tests/smoke`" | T23:35 old "The `workflows` job of `ci-infra.yml` also runs" new "The `iac` job of `ci-infra.yml` also runs" |
| fix | E7-T23 `tickets/...:8` | `depends_on` lacks E2-T15, whose `langfuse-tracer` output the smoke checks. It is not in the transitive list either. | T23 item 1.4 "the generation exported by the Kong plugin `langfuse-tracer`"; E2-T15 title "Add the langfuse-tracer Kong plugin"; closure of T23 `depends_on` computed from all frontmatter has no E2-T15 | old `"E2-T11", "E4-T10"]` new `"E2-T11", "E2-T15", "E4-T10"]` |
| nit | E7-T25 `tickets/...:8` | Direct inputs are only transitive: `terraform/app` (E7-T11) and the `jobs` stack and its tests (E7-T9). | T25 item 3 "`terraform/app/drills.tf` ... `terraform/jobs/` ... E7-T11 item 2 ... `test_job_set` (E7-T9)" | old `"E7-T24", "E7-T16"]` new `"E7-T24", "E7-T16", "E7-T9", "E7-T11"]` |
| nit | E7-T19 `tickets/...:59` | The test is weaker than the rule: `eval-run` must come after the manifest, not only after `_smoke`. | T19 item: "after a green `_smoke.yml` and the first demo manifest"; arch 14.5 "then the first demo manifest, and last `eval-run`" | old "then `eval-run` needs `_smoke.yml`;" new "then `eval-run` needs `write-manifest`, which needs `_smoke`;" |
| nit | E7-T17 `tickets/...:31` | `sweep.yml` has no trigger or inputs; `epic.md` sends the reader here for them. | T17:31 names `sweep.yml` only; `env-down` must "call `sweep`" (T17:25); epic.md:66 "see E7-T17" | old "`sweep.yml`, `cost-check.yml`" new "`sweep.yml` (input `env_id`; `workflow_call` and `workflow_dispatch`), `cost-check.yml`". epic.md:66 old "see E7-T17" new "called; by hand" |
| nit | E7-T21 `tickets/...:40` | The Tests list has no "Unit" line (decision rule 7). | T21 "## Tests" has only Integration and Plan | add "- Unit: none. The deploy logic is tested end to end with stubs (Integration)." |
| nit | E7-T23 `tickets/...:3` | The title uses the old workflow name. | arch 14.5: `80-smoke` -> `_smoke.yml`; epic.md:40 "the smoke code and the smoke check step of `_deploy`" | old "Add the 80-smoke script and the smoke check step of _deploy" new "Add the smoke script and the smoke check step of _deploy" |
| nit | `epic.md:44` | "Out of scope: application code and its tests" is wrong: E7-T13, T15, T16, T18, T19, T23, T24 and T25 change `backend/`. | e.g. E7-T18, E7-T24 integration tests in `backend/tests/` | old "Out of scope: application code and its tests (other lanes)," new "Out of scope: application features of other lanes," |

## Split check: older acceptance criteria and their owner now

Old E7-T13 (`split/before/E7-T13-env-up-workflows.md`):

| Older criterion (test) | Owner |
|---|---|
| test_actions_pinned, test_guard_first_step, test_refuses_prod, test_workflow_basics | T13 (its five files) and T14 (its files) |
| test_preflight_gates, test_migrate_seed_import, test_ingest_waits_on_job_container, test_api_build_context, test_jobs_seed, test_build_once | T13 |
| test_env_up_order | T14; "infra applies core before edge" is T13 test_infra_order |
| test_openai_key_only_in_infra | T13 (TF_VARs) and T14 (no other env-up job) |
| test_corpus_sources | T13; "after seed" is T14 test_env_up_order |
| test_cognito_outputs_passed | T13 (migrate-seed), T14 (deploy-backend, config.json) |
| test_env_report_fields, test_frontend_upload, test_backend_apply_waits_healthy, test_first_smoke, test_registry_status_up, test_fail_at_stops_later_jobs, test_deploy_index_eval_separate, test_frontend_zip_on_demand | T14 |

Old E7-T20 (`split/before/E7-T20-release-and-rollback.md`):

| Older criterion (test) | Owner |
|---|---|
| test_shape, test_scope_and_order, test_no_gate_report_refused, test_env_up_needs_no_gate, test_manifest_parts, index/eval separation | T21 (backend) and T22 (frontend) |
| test_rollback_changed_only, test_auto_rollback_is_red, test_first_deploy, test_schema_image, test_bad_manifest_noop, test_rollback_at_kong, test_rollback_at_worker, test_demo_worker_in_api_task, test_runbook_rows, test_current_and_version | T21 |
| test_spa_build_and_reuse, test_rollback_at_spa, test_frontend_older_report, contract tests, test_demo_all_order, test_spa_smoke_points, test_frontend_sha, test_frontend_zip_job, test_api_git_sha, test_first_deploy (contract), SPA runbook text | T22 |

No older criterion is without an owner. The halves agree, except the manifest shape (blocker above, older than the split).

## Other checks
- Removed lines of T15 to T25: each live check is in E9-T2 or E9-T5, or replaced by a test.
- No criterion of T13 to T25 needs a deployed AWS environment.
- deploy, index and eval: no ticket makes one workflow do the work of another. `index-flip` in `index.yml` is in line with ADR-079.
- `epic.md`: the 25 tickets, their order and the workflow table agree with the tickets, apart from the rows above.
- Outside this part (not counted): arch 16.3 still says E7-T23 proves `skip_destroy` and the provider behaviour; that is now E9-T5. arch 14.3 gives `ci-infra.yml` to E7-T5, the tickets give its creation to E7-T3.

## Read
In full: E7-T13 to E7-T25, `epic.md`, the decision file, both older split tickets for T13/T20, arch 14.3, 14.5, 14.5a, 14.10, 15.5, 15.6, 16.2, 16.3, 17.11.
By diff (removed lines): T13 to T25. By grep only: E7-T3, T5, T9, T12, E9-T2, E9-T5, E2/E4/E5/E8 titles and dependencies.

## Not checked
E7-T1 to T12; arch 15.1 to 15.4 and 17.4; whether each named test file path exists in the FinAdvisor repo; GitHub issues and board; Terraform and GitHub Actions behaviour against vendor docs (no web).

## Reviewer ruling
Checker: af754ac465ee5b1b2 (researcher:skeptic, sonnet). Rejected defects: none.
- Blocker E7-T15:22: confirmed against 16.3 (line 69), which needs `api.git_sha` and the `spa` part with `git_sha` and `sha256`.
- E7-T14:34: use the job `report-env`; do not use the other options in that row.
- E7-T14:48: two rows change this sentence. Apply them once, together. New text: "every job except `register`, `report-env` and `write-manifest` only calls a workflow file (`uses:`), `_build` and `infra` do not need each other and both need `register`, which needs `_preflight`, `_migrate-seed` needs both, and `index`, `deploy-backend`, `deploy-frontend`, `report-env`, `_smoke` and `write-manifest` run after it in that order". Keep the rest of the criterion.
- `register`, `report-env` and `write-manifest` have own steps and use `env-admin`, so each declares `environment: demo` (see part-E7a.md, row E7-T3:26).
