# Mentions after the three splits (first = old key, second = old key + b)

| split | file | line text | should point to |
|---|---|---|---|
| E2-T2 | E2-llm-gateway/tickets/E2-T3-kong-model-egress-service.md | ci-compose.yml "split from ci.yml by E2-T2"; trivy in ci-security.yml; test_ci_workflow.py "as E2-T2 leaves it"; required check "set by the E2-T2 script" | first |
| E2-T2 | E2-llm-gateway/tickets/E2-T5-llm-gateway-v0-interface-freeze.md | ci-backend.yml "split from ci.yml by E2-T2" | first |
| E2-T2 | E2-llm-gateway/tickets/E2-T9-valkey-and-answer-cache-move.md | ci-backend.yml job backend-integration, "split from ci.yml by E2-T2" | first |
| E2-T2 | E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md | depends_on ["E0-T16", "E2-T2"] | both (gates and branch_rules.py: first; diff-cover pin: second) |
| E2-T2 | E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md | "diff-cover ... --fail-under=90 (same pin as E2-T2" | second |
| E2-T2 | E3-spa/epic.md | ci-backend.yml job backend-contract "(file from E2-T2)"; ci-security.yml row "E2-T2" | first |
| E2-T2 | E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md | ci-backend.yml "(split from ci.yml by E2-T2)" | first |
| E2-T2 | E5-evaluation-llmops/tickets/E5-T1-replay-smoke-harness-local-target.md | test_workflow_rules.py "made by E2-T2"; "required-check script of E2-T2" | first |
| E2-T2 | E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md | "E2-T2 replaced ci.yml"; test files "made by E2-T2" | first |
| E2-T2 | E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md | protection and script of E2-T2 | first |
| E2-T2 | E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md | "After E2-T2 there is no ci.yml"; branch_rules.py of E2-T2 | first |
| E2-T2 | E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md | test_workflow_rules.py "present from E2-T2" | first |
| E2-T2 | E2-llm-gateway/epic.md | "Sixteen tickets, in build order" | count goes up by one |
| E2-T2 | E2-llm-gateway/epic.md | "E2-T2: split ci.yml ... coverage gate, branch rules ..., E9 in the epic order" | both (split the line) |
| E2-T2 | E2-llm-gateway/epic.md | ci-backend.yml row "lint and types, ..., coverage; gate backend-gate; E2-T2" | both |
| E2-T2 | E2-llm-gateway/epic.md | ci-security.yml and ci-compose.yml rows "E2-T2" | first |
| E2-T2 | E2-llm-gateway/epic.md | "except E2-T2, which needs GitHub branch settings" | first |
| E2-T2 | E2-llm-gateway/epic.md | "Every acceptance criterion of E2-T2 passes: gates required ..., coverage limits hold (E2-T2)" | both |
| E2-T2 | E8-observability/epic.md | "the CI coverage gate passes" (no key) | second (no edit needed) |
| E2-T2 | plan.md | "E2-T2 measures the present value first" | second |
| E2-T2 | plan.md | ticket row "E2-T2, Add the coverage gate to CI and E9 to the epic order, M" | both (new titles, sizes M and S, ticket counts) |
| E2-T2 | plan.md | E3-T1 row depends "E0-T16, E2-T2" | both |
| E2-T2 | plan.md | "E2-T1, E2-T2 and E2-T9 have no dependency" | first (second depends on first) |
| E2-T2 | plan.md | graph COV["E2-T2 coverage gate"] --> E3-T1 | both (label: second) |
| E2-T2 | plan.md | epic E2 row "coverage gate and backend CI" (no key) | both (no edit needed) |
| E2-T2 | epic/ticket-renumber.md | "new, E2-T2, Add the coverage gate to CI and E9 to the epic order" | both |
| E7-T13 | E7-T9 (l.30) | E7-T13 adds `jobs seed` with the E4-T10 seed | first |
| E7-T13 | E7-T9 (l.31) | E7-T13 passes `run --source <id>` as the command override | first |
| E7-T13 | E7-T9 (l.56) | the workflows that run the jobs (E7-T13) | first |
| E7-T13 | E4-T10 (l.21) | E7-T13 runs this command in `index.yml`, after `seed` | first |
| E7-T13 | E7-T11 (l.24) | app client id output of `edge`; `deploy-backend.yml` passes it | second |
| E7-T13 | E7-T12 (l.24) | `Cache-Control` of each S3 object: the upload sets it, E7-T13 | second |
| E7-T13 | E7-T12 (l.44) | Cognito domain (read by `deploy-frontend.yml`) | second |
| E7-T13 | E7-T12 (l.46) | The SPA build and upload (E3, E7-T13) | both (build first, upload second) |
| E7-T13 | E7-T14 (l.8) | depends_on: ["E7-T13"] | second (`write-manifest` job of `env-up.yml`; first comes through it) |
| E7-T13 | E7-T14 (l.22, 23, 26) | `write-manifest` (E7-T13); extend `jobs seed` (E7-T13); `env-up` workflows and base `jobs seed` | `write-manifest` and env-up: second; `jobs seed`: first |
| E7-T13 | E7-T15 (l.8, 31) | depends_on E7-T13; `40-migrate-seed.yml` (E7-T13) | first (old file name; new name `_migrate-seed.yml`) |
| E7-T13 | E7-T16 (l.8, 33) | depends_on E7-T13; add a last job to `env-up.yml` (E7-T13) | second |
| E7-T13 | E7-T16 (l.31, 57) | registry entry without `"migrated": true` | first sets it, second creates the entry |
| E7-T13 | E7-T18 (l.8, 22, 30) | depends_on E7-T13; `deploy-backend.yml` (E7-T13); `env-up` (E7-T13) input `eval_suite` | second |
| E7-T13 | E7-T20 (l.8, 31, 37) | depends_on E7-T13; add step to `_migrate-seed.yml`; move `deploy-backend` / `deploy-frontend` | second in depends_on; `_migrate-seed.yml` and `_build.yml`: first |
| E7-T13 | E7-T21 (l.8, 19, 22) | E7-T13 ships `_smoke.yml`; first version: E7-T13 | second |
| E7-T13 | E7-T23 (l.8, 29) | depends_on E7-T13; `index.yml` (made by E7-T13) | first |
| E7-T13 | E8-T6 (l.24, 25) | the import step is in E7-T13; extend the `10-preflight` checks of E7-T13 | first (`10-preflight` is now `_preflight.yml`) |
| E7-T13 | E8-T10 (l.22) | `prod_account_id: null` in `infra/accounts.json` (E7-T13) | first |
| E7-T13 | E9-T2 (l.8) | depends_on includes E7-T13 | both |
| E7-T13 | E9-T2 (l.21) | `.github/workflows/80-smoke.yml` (E7-T13) | second (now `_smoke.yml`) |
| E7-T13 | E7 epic.md (l.30) | E7-T13 `env-up` and the workflows it calls | both (two lines) |
| E7-T13 | E7 epic.md (l.50, 56-58, 78) | `env-up.yml`, `deploy-backend.yml`, `deploy-frontend.yml`, `_smoke.yml`, `env-up` order and `env-report.json` | second |
| E7-T13 | E7 epic.md (l.51-55) | `_preflight.yml`, `_build.yml`, `infra.yml`, `_migrate-seed.yml`, `index.yml` | first |
| E7-T13 | plan.md (l.197) | E7-T13 row: env-up workflows ... | both (two rows: new titles, sizes M and M, depends) |
| E7-T13 | plan.md (l.198, 200, 202, 204, 205) | E7-T14, T16, T18, T20, T21 depend on E7-T13 | second |
| E7-T13 | plan.md (l.199, 207) | E7-T15, T23 depend on E7-T13 | first |
| E7-T13 | plan.md (l.242) | E9-T2 depends on E7-T13 | both |
| E7-T20 | E3-spa/tickets/E3-T2-api-contract-and-typed-client.md | L53 "the contract check before a deploy (17.4 rule 4, E7)" | second |
| E7-T20 | E3-spa/epic.md | L32, L51 "`deploy-frontend.yml` ... E7" | second (only if a ticket key is wanted) |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md (text now in E7-T13 or E7-T13b) | L25 "E7-T20 later makes `_deploy.yml` and `deploy-demo.yml` and moves `deploy-backend.yml` and `deploy-frontend.yml` onto `_deploy`" | both (first: _deploy, deploy-demo, backend; second: frontend) |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md (text now in E7-T13 or E7-T13b) | L41 "`_deploy`, `deploy-demo.yml`, rollback, the contract checks of a deploy, the green gate report ... schema image file (E7-T20)" | both (contract checks: second) |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T14-demo-users-and-release-manifest.md | L26 "`_deploy` and rollback (E7-T20)" | both |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T15-jobs-schema-check.md | L35 "writing the schema image file (E7-T20)" | first |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L8 depends_on "E7-T20" | both |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L19 "E7-T20 ships `_deploy` with first checks only" | both |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L37 "The frontend (`spa`) check of `deploy_check.py` (the five points of 17.11, E7-T20) stays" | second |
| E7-T20 | E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L39 "`_deploy`, `deploy-demo`, the rollback logic, the schema image file and the runbook text (E7-T20)" | both |
| E7-T20 | E7-infra-and-delivery/epic.md | L9 arch_refs, L37 "E7-T20 `_deploy` and `deploy-demo` with rollback per object" | both (add an E7-T20b line) |
| E7-T20 | E7-infra-and-delivery/epic.md | L56 deploy-backend "(E7-T20 moves it onto `_deploy`)" | first |
| E7-T20 | E7-infra-and-delivery/epic.md | L57 deploy-frontend "(E7-T20 moves it onto `_deploy`)" | second |
| E7-T20 | E7-infra-and-delivery/epic.md | L59 `_deploy.yml`, L60 `deploy-demo.yml`, L83 rollback in the stubbed test | both |
| E7-T20 | E8-observability/tickets/E8-T17-promote-images-to-prod.md | L8 depends_on, L21 "`_deploy.yml` (built by E7-T20)" | first |
| E7-T20 | E8-observability/tickets/E8-T18-deploy-prod-workflow.md | L8 depends_on "E7-T20" (frontmatter), L19, L22, L30 | both |
| E7-T20 | E8-observability/tickets/E8-T18-deploy-prod-workflow.md | L27 "E7-T20 builds the SPA step of `_deploy`" | second |
| E7-T20 | E9-end-to-end-demo/tickets/E9-T5-demo-drills.md | L8 depends_on "E7-T20" | both |
| E7-T20 | plan.md | L38 "E7-T19, E7-T20, E7-T21"; L185 row "Add _deploy and deploy-demo with rollback per object"; L186, L209, L226 depends; L261 critical chain | L185: two rows; L186, L226: both; L209: first; L38: both; L261: recompute |
| E7-T13 | E7-T14 depends_on (missing dependency) | add "E7-T13b" to depends_on | second |
| E7-T13 | E7-T16 depends_on (missing dependency) | add "E7-T13b" to depends_on | second |
| E7-T13 | E7-T18 depends_on (missing dependency) | add "E7-T13b" to depends_on | second |
| E7-T13 | E7-T21 depends_on (missing dependency) | add "E7-T13b" to depends_on | second |
| E7-T20 | E7-T21 depends_on (missing dependency) | add "E7-T20b" to depends_on | second |
| E7-T13 | E9-T2 depends_on (missing dependency) | add "E7-T13b" to depends_on | second |
| E7-T20 | E9-T5 depends_on (missing dependency) | add "E7-T20b" to depends_on | second |
| E7-T20 | E8-T18 depends_on (missing dependency) | add "E7-T20b" to depends_on | second |
| E2-T2 | E3-T1 depends_on (missing dependency) | add "E2-T2b" to depends_on | second |

README.md has no mention that needs a change.
