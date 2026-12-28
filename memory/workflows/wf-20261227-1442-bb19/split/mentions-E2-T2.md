| file | line text | should point to |
|---|---|---|
| E2-llm-gateway/tickets/E2-T3-kong-model-egress-service.md | ci-compose.yml "split from ci.yml by E2-T2"; trivy in ci-security.yml; test_ci_workflow.py "as E2-T2 leaves it"; required check "set by the E2-T2 script" | first |
| E2-llm-gateway/tickets/E2-T5-llm-gateway-v0-interface-freeze.md | ci-backend.yml "split from ci.yml by E2-T2" | first |
| E2-llm-gateway/tickets/E2-T9-valkey-and-answer-cache-move.md | ci-backend.yml job backend-integration, "split from ci.yml by E2-T2" | first |
| E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md | depends_on ["E0-T16", "E2-T2"] | both (gates and branch_rules.py: first; diff-cover pin: second) |
| E3-spa/tickets/E3-T1-replace-next-js-14-with-a-vite-react-19-ts-scaff.md | "diff-cover ... --fail-under=90 (same pin as E2-T2" | second |
| E3-spa/epic.md | ci-backend.yml job backend-contract "(file from E2-T2)"; ci-security.yml row "E2-T2" | first |
| E4-data-platform/tickets/E4-T9-athena-glue-dbt-gold-models.md | ci-backend.yml "(split from ci.yml by E2-T2)" | first |
| E5-evaluation-llmops/tickets/E5-T1-replay-smoke-harness-local-target.md | test_workflow_rules.py "made by E2-T2"; "required-check script of E2-T2" | first |
| E7-infra-and-delivery/tickets/E7-T3-terraform-bootstrap-stack.md | "E2-T2 replaced ci.yml"; test files "made by E2-T2" | first |
| E7-infra-and-delivery/tickets/E7-T4-terraform-github-and-drift.md | protection and script of E2-T2 | first |
| E7-infra-and-delivery/tickets/E7-T5-pr-ci-v3-deltas.md | "After E2-T2 there is no ci.yml"; branch_rules.py of E2-T2 | first |
| E7-infra-and-delivery/tickets/E7-T13-env-up-workflows.md | test_workflow_rules.py "present from E2-T2" | first |
| E2-llm-gateway/epic.md | "Sixteen tickets, in build order" | count goes up by one |
| E2-llm-gateway/epic.md | "E2-T2: split ci.yml ... coverage gate, branch rules ..., E9 in the epic order" | both (split the line) |
| E2-llm-gateway/epic.md | ci-backend.yml row "lint and types, ..., coverage; gate backend-gate; E2-T2" | both |
| E2-llm-gateway/epic.md | ci-security.yml and ci-compose.yml rows "E2-T2" | first |
| E2-llm-gateway/epic.md | "except E2-T2, which needs GitHub branch settings" | first |
| E2-llm-gateway/epic.md | "Every acceptance criterion of E2-T2 passes: gates required ..., coverage limits hold (E2-T2)" | both |
| E8-observability/epic.md | "the CI coverage gate passes" (no key) | second (no edit needed) |
| plan.md | "E2-T2 measures the present value first" | second |
| plan.md | ticket row "E2-T2, Add the coverage gate to CI and E9 to the epic order, M" | both (new titles, sizes M and S, ticket counts) |
| plan.md | E3-T1 row depends "E0-T16, E2-T2" | both |
| plan.md | "E2-T1, E2-T2 and E2-T9 have no dependency" | first (second depends on first) |
| plan.md | graph COV["E2-T2 coverage gate"] --> E3-T1 | both (label: second) |
| plan.md | epic E2 row "coverage gate and backend CI" (no key) | both (no edit needed) |
| epic/ticket-renumber.md | "new, E2-T2, Add the coverage gate to CI and E9 to the epic order" | both |

README.md: no mention of E2-T2 or of the second part's topics that needs a change.
