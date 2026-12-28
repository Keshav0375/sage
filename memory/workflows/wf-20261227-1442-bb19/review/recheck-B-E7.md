PASS

Recheck of the corrections for E7 files, arch 14 and arch 16. Accepted findings: 37, on 43 table lines, all closed; 0 open, 0 wrong. New: 0 blocker, 0 fix, 5 nit. E7 `depends_on`: script check, every entry exists and is lower than its ticket. No E7 criterion added by the corrections needs a deployed AWS env.

Paths relative to `context/finadvisor/`. One finding can give more than one line. In some rows the evidence column shortens the file text (with "..." or a description); the line number points to the full text.

| id (report + row) | file:line | closed / open / wrong | evidence quote |
|---|---|---|---|
| E7a E7-T5:47 | epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md:47 | closed | ':!tests/infra/test_workflows.py' |
| E7a E7-T4:26 (ruling E7-2), T4 part | epic/E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md:26 | closed | ASSUMPTION: a classic protection has no import into a ruleset |
| E7a E7-T4:26, criteria | epic/E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md:47 | closed | with the classic kind each branch has an `import` block |
| E7a E7-T4:26, 16.4 step 15 | arch/deep-dive/16-everything-as-code.md:94 | closed | E7-T4 takes over the rules |
| E7a E7-T3:26 + 7b ruling | epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md:26 | closed | every job that assumes env-admin declares `environment: demo` |
| E7a E7-T3:26, criterion | epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md:47 | closed | `sub` condition ends in `:environment:demo` |
| E7a E7-T12:43 | epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md:43 | closed | `frontend/deploy/security-headers.json` (E3-T12). Terraform reads it |
| E7a E7-T12:43, depends_on | epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md:8 | closed | "E3-T12" |
| E7a E7-T5:31 | epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md:31 | closed | same pinned Terraform as `iac`, without AWS credentials |
| E7a E7-T3:8 | epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md:8 | closed | "E2-T2" |
| E7a E7-T5:8 | epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md:8 | closed | "E2-T4" |
| E7a E7-T6:8 | epic/E7-infra-and-delivery/tickets/E7-T6-terraform-core-stack.md:8 | closed | "E4-T9" |
| E7a E7-T8:8 | epic/E7-infra-and-delivery/tickets/E7-T8-kong-3-9-5-image-and-db-less-kong-yml.md:8 | closed | "E2-T15" |
| E7a E7-T9:8 | epic/E7-infra-and-delivery/tickets/E7-T9-terraform-jobs-stack.md:8 | closed | "E4-T2", "E2-T10" |
| E7a E7-T11:8 | epic/E7-infra-and-delivery/tickets/E7-T11-terraform-app-stack.md:8 | closed | "E4-T7" |
| E7a E7-T5:23 | epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md:23 | closed | `docs/repo-layout.md`, `backend/tests/test_settings.py` |
| E7a E2-T2:45 | epic/E2-llm-gateway/tickets/E2-T2-coverage-gate-and-epic-order.md:45 | closed | (E2-T4, E3-T1, E5-T1, E7-T3) |
| E7a E7-T9:72 | epic/E7-infra-and-delivery/tickets/E7-T9-terraform-jobs-stack.md:72 | closed | exits 0 (output in the PR) |
| E7a E7-T12:67 | epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md:49 | closed | Unit: none. Terraform only. (old 401 criterion gone) |
| E7a E7-T12:31 (ruling E7-1) | epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md:31 | closed | static mount sends the headers of `security-headers.json` (`...::test_api_sends_security_headers`) |
| E7b E7-T15:22/36/38 | epic/E7-infra-and-delivery/tickets/E7-T15-demo-users-and-release-manifest.md:22 | closed | digests, `api.git_sha`, `spa` (`git_sha`, `sha256`); criteria at :36 and :38 say six values |
| E7b E7-T14:30 (ruling E7-3) | epic/E7-infra-and-delivery/tickets/E7-T14-env-up-and-first-deploy-workflows.md:30 | closed | register (own steps) ...; the three jobs declare `environment: demo` |
| E7b E7-T14:34 | epic/E7-infra-and-delivery/tickets/E7-T14-env-up-and-first-deploy-workflows.md:34 | closed | job `report-env` writes the file; `_smoke` needs it |
| E7b E7-T14:48 (merged ruling) | epic/E7-infra-and-delivery/tickets/E7-T14-env-up-and-first-deploy-workflows.md:48 | closed | both need `register`, which needs `_preflight` |
| E7b E7-T13:30 | epic/E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md:30 | closed | inputs `sha` ... and `zip_only`; criterion at :57 |
| E7b E7-T22:27 | epic/E7-infra-and-delivery/tickets/E7-T22-frontend-deploy-and-contract-check.md:27 | closed | both rules; criterion `test_spa_rollback_edges` at :45 |
| E7b E7-T23:35 | epic/E7-infra-and-delivery/tickets/E7-T23-smoke-check-and-rollback-drill.md:35 | closed | The `iac` job of `ci-infra.yml` |
| E7b E7-T23:8 | epic/E7-infra-and-delivery/tickets/E7-T23-smoke-check-and-rollback-drill.md:8 | closed | "E2-T15" |
| E7b E7-T25:8 | epic/E7-infra-and-delivery/tickets/E7-T25-reindex-and-erasure-drill-workflows.md:8 | closed | "E7-T9", "E7-T11" |
| E7b E7-T19:59 | epic/E7-infra-and-delivery/tickets/E7-T19-release-gate-eval-run-workflow.md:59 | closed | `eval-run` needs `write-manifest`, which needs `_smoke` |
| E7b E7-T17:31 | epic/E7-infra-and-delivery/tickets/E7-T17-env-down-and-sweep.md:31 | closed | `sweep.yml` (input `env_id`; `workflow_call` and `workflow_dispatch`) |
| E7b epic.md:66 | epic/E7-infra-and-delivery/epic.md:66 | closed | called; by hand |
| E7b E7-T21:40 | epic/E7-infra-and-delivery/tickets/E7-T21-release-and-rollback.md:41 | closed | Unit: none. The deploy logic is tested end to end with stubs |
| E7b E7-T23:3 | epic/E7-infra-and-delivery/tickets/E7-T23-smoke-check-and-rollback-drill.md:3 | closed | Add the smoke script and the smoke check step of _deploy |
| E7b epic.md:44 | epic/E7-infra-and-delivery/epic.md:44 | closed | application features of other lanes |
| E2 E7-T4:23 | epic/E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md:23 | closed | (E2-T2 section 3) |
| E3 E3-T12 maps, E7-T13 (ruling E3-3) | epic/E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md:30 | closed | without any `*.map`; maps to `-maps.zip`; test_build_once :56 |
| E8 T10 row, E7-T13:34 | epic/E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md:34 | closed | E9-T7 fills it |
| E8 T14 row, E7-T12:46 | epic/E7-infra-and-delivery/tickets/E7-T12-terraform-edge-stack.md:46 | closed | the WAF rate rule (E8-T14) |
| E9 new defect, arch 14.5 row 1f | arch/deep-dive/14-delivery-workflows.md:117 | closed | `manifest`, `scope`; `frontend_sha` (frontend side) |
| E9 pointers, E7-T5:39 | epic/E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md:39 | closed | Live run: none (tests of this ticket). |
| ruling E7-4, arch 16.3 skip_destroy | arch/deep-dive/16-everything-as-code.md:67 | closed | E9-T5 proves it live |
| ruling E7-4, arch 14.3 ci-infra row | arch/deep-dive/14-delivery-workflows.md:36 | closed | E7-T3, E7-T5 |

## New defects

No new blocker or fix defect. Five nits.

| severity | file:line | defect | evidence | exact text change |
|---|---|---|---|---|
| nit | arch/deep-dive/16-everything-as-code.md:73 | Still sends the live proof of the AWS provider behaviour to E7-T23, which tests with stubs. No check is lost. (Left over; part-E7b noted it, ruling E7-4 named only `skip_destroy`.) | E9-T5:49 (AC4) "Record what `terraform plan` showed right after the automatic ECS rollback (provider behaviour UNCONFIRMED)" | "test it in E7-T23." -> "E9-T5 records it live (AC4)." |
| nit | arch/decision-logs.md:67 | Same kind of old owner for `skip_destroy`; arch 14.6 and 16.3 now say E9-T5. | "(ASSUMPTION; E7-T23 proves it)" | -> "(ASSUMPTION; E9-T5 proves it live)" |
| nit | arch/deep-dive/14-delivery-workflows.md:111 | Row 1 says `env-up` only calls others; E7-T14 now has three jobs with own steps. | E7-T14:21 "only the small jobs `register`, `report-env` and `write-manifest` have own steps" | "(umbrella, only calls the others in order)" -> "(umbrella, calls the others in order; only `register`, `report-env` and `write-manifest` have own steps)" |
| nit | epic/E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md:26 | `test_env_admin_jobs_use_demo` is named in item 3 but in no criterion. (The report's text was applied as written.) | grep of the ticket: one hit | add criterion: "- [ ] Given a workflow job that assumes `env-admin` without `environment: demo`, then `tests/infra/test_workflows.py::test_env_admin_jobs_use_demo` fails; on the files of the repo it passes." |
| nit | epic/E7-infra-and-delivery/tickets/E7-T14-env-up-and-first-deploy-workflows.md:34 | `write-manifest` uploads `env-report.json` again after `_smoke`; E7-T23 writes `smoke.status` into the same file. The text does not say which copy it edits, so the status can be overwritten. | E7-T23:50 "writes `smoke.status` into `env-report.json`" | "`write-manifest` adds the duration of each job, `_smoke` included, and uploads it again." -> "`write-manifest` reads `envs/<env_id>/env-report.json` again, adds the duration of each job, `_smoke` included, keeps every other field and uploads it." |

## Not checked
- E2 to E6, E8, E9 files, apart from the lines quoted (E2-T2 job list, E3-T11:40, E9-T5 AC4).
- `epic/plan.md`, `README.md`, `ticket-renumber.md` tables against the new frontmatter (the boss regenerates them).
- GitHub issues and board (E7-T23 has a new title; issue #492 needs it at publish).
- No web, AWS or FinAdvisor repo check. No test or actionlint was run; these are text files.
