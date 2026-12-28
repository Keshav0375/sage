# Mentions of E7-T20 (and of topics now in E7-T20b)

| file | line text | should point to |
|---|---|---|
| E3-spa/tickets/E3-T2-api-contract-and-typed-client.md | L53 "the contract check before a deploy (17.4 rule 4, E7)" | second |
| E3-spa/epic.md | L32, L51 "`deploy-frontend.yml` ... E7" | second (only if a ticket key is wanted) |
| E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md | L25 "E7-T20 later makes `_deploy.yml` and `deploy-demo.yml` and moves `deploy-backend.yml` and `deploy-frontend.yml` onto `_deploy`" | both (first: _deploy, deploy-demo, backend; second: frontend) |
| E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md | L41 "`_deploy`, `deploy-demo.yml`, rollback, the contract checks of a deploy, the green gate report ... schema image file (E7-T20)" | both (contract checks: second) |
| E7-infra-and-delivery/tickets/E7-T14-demo-users-and-release-manifest.md | L26 "`_deploy` and rollback (E7-T20)" | both |
| E7-infra-and-delivery/tickets/E7-T15-jobs-schema-check.md | L35 "writing the schema image file (E7-T20)" | first |
| E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L8 depends_on "E7-T20" | both |
| E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L19 "E7-T20 ships `_deploy` with first checks only" | both |
| E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L37 "The frontend (`spa`) check of `deploy_check.py` (the five points of 17.11, E7-T20) stays" | second |
| E7-infra-and-delivery/tickets/E7-T21-smoke-check-and-rollback-drill.md | L39 "`_deploy`, `deploy-demo`, the rollback logic, the schema image file and the runbook text (E7-T20)" | both |
| E7-infra-and-delivery/epic.md | L9 arch_refs, L37 "E7-T20 `_deploy` and `deploy-demo` with rollback per object" | both (add an E7-T20b line) |
| E7-infra-and-delivery/epic.md | L56 deploy-backend "(E7-T20 moves it onto `_deploy`)" | first |
| E7-infra-and-delivery/epic.md | L57 deploy-frontend "(E7-T20 moves it onto `_deploy`)" | second |
| E7-infra-and-delivery/epic.md | L59 `_deploy.yml`, L60 `deploy-demo.yml`, L83 rollback in the stubbed test | both |
| E8-observability/tickets/E8-T17-promote-images-to-prod.md | L8 depends_on, L21 "`_deploy.yml` (built by E7-T20)" | first |
| E8-observability/tickets/E8-T18-deploy-prod-workflow.md | L8 depends_on "E7-T20" (frontmatter), L19, L22, L30 | both |
| E8-observability/tickets/E8-T18-deploy-prod-workflow.md | L27 "E7-T20 builds the SPA step of `_deploy`" | second |
| E9-end-to-end-demo/tickets/E9-T5-demo-drills.md | L8 depends_on "E7-T20" | both |
| plan.md | L38 "E7-T19, E7-T20, E7-T21"; L185 row "Add _deploy and deploy-demo with rollback per object"; L186, L209, L226 depends; L261 critical chain | L185: two rows; L186, L226: both; L209: first; L38: both; L261: recompute |
