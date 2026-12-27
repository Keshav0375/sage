# Map v3.4 (scope decision, 2026-12-27). Source: decision-v3.4 with its addendum. Total 147.

## 1. Moved keys (old -> new). Every key not listed stays. E0, E1, E2-T1 stay.
- E2: T2->T3, T3->T4, T4->T5, T5->T6, T6->T7, T7->T8, T8->T9, T9->T10, T10->T11, T11->T12, T12->T13, T13->T14, T14->T15
- E3: T2->T5, T3->T7, T4->T8, T5->T9, T6->T13
- E7: T18->E9-T2, T19->T18, T20->T19, T21->T20, T22->T21, T23->T22, T24->T23
- E8: T21->E9-T7, T22->T21, T23->T22, T24->T23, T25->T24, T26->E9-T11, T27->T25

## 2. New tickets (issue null, branch null, pr null, status todo, updated 2026-12-27)
| Key | Slug | Title | Size | depends_on (new keys) |
|---|---|---|---|---|
| E2-T2 | coverage-gate-and-epic-order | Add the coverage gate to CI and E9 to the epic order | S | [] |
| E2-T16 | conversation-and-feedback-routes | Add the api routes for conversations and feedback | M | E2-T10, E2-T15 |
| E3-T2 | api-contract-and-typed-client | API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api | M | E3-T1, E2-T10, E2-T15, E2-T16 |
| E3-T3 | design-system-base-components | Design system: tokens, base components, accessibility tests | M | E3-T1 |
| E3-T4 | app-shell-and-runtime-config | App shell: routes, layout, error boundary, config.json at run time | M | E3-T3 |
| E3-T6 | api-client-layer | API client layer: token, error codes, retry rules, query cache | M | E3-T2, E3-T5 |
| E3-T10 | conversations-and-feedback-ui | Conversations: list, open, delete; feedback on an answer | M | E3-T6, E3-T8, E2-T16 |
| E3-T11 | frontend-monitoring | Frontend monitoring: errors, page speed, request id link to backend traces | S | E3-T6, E3-T7 |
| E3-T12 | frontend-container-and-compose | Frontend container and compose service | S | E3-T4 |
| E9-T1 | full-stack-local-run | Run the full stack locally: all tests, coverage and Playwright with real OpenAI | M | E2-T16, E3-T13, E4-T11, E5-T13, E6-T7, E7-T17 |
| E9-T3 | live-observability-check | Check traces, metrics, logs, alarms, budgets and drift on the live demo | M | E9-T2, E7-T4, E8-T2, E8-T3, E8-T4, E8-T5, E8-T6, E8-T7 |
| E9-T4 | live-evaluation-and-release-gate | Run the full evaluation and the release gate on the live demo | M | E9-T2, E5-T13, E7-T18 |
| E9-T5 | demo-drills | Run the demo drills: rollback, reindex, erasure, TTL reaper | M | E9-T4, E7-T19, E7-T20, E7-T21, E7-T22, E7-T23 |
| E9-T6 | record-the-demo | Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback | S | E9-T3, E9-T4, E9-T5 |
| E9-T8 | prod-cutover-and-edge-tests | Production, paid: domain cutover and edge tests | S | E9-T7, E8-T21 |
| E9-T9 | prod-restore-drill | Production, paid: restore drill | S | E9-T7, E8-T22 |
| E9-T10 | prod-load-test | Production, paid: load test | S | E9-T8, E8-T24 |

## 3. New depends_on for moved or changed tickets (new keys; every other list is only mapped)
| Key | depends_on |
|---|---|
| E3-T1 | E0-T16, E2-T2 |
| E3-T5 | E3-T4, E1-T12 |
| E3-T7 | E3-T2, E3-T6, E2-T10 |
| E3-T8 | E3-T3, E3-T7 |
| E3-T9 | E3-T8, E2-T11 |
| E3-T13 | E3-T5, E3-T9, E3-T10, E3-T12 |
| E7-T20 | mapped list without E9-T2 |
| E7-T21 | E7-T13, E7-T14, E7-T20, E2-T10, E4-T10 |
| E8-T21 | mapped list without E9-T7 |
| E8-T22 | mapped list without E9-T7 |
| E9-T2 | E9-T1, E7-T4, E7-T13, E7-T14, E7-T15, E7-T16, E7-T21, E8-T7 |
| E9-T7 | E9-T4, E8-T19, E8-T20, E8-T23 |
| E9-T11 | E9-T7, E9-T10 |

## 4. New titles of moved tickets
| Key | Title |
|---|---|
| E3-T1 | Scaffold the React app with modules, import rules, coverage and its own CI job |
| E3-T5 | Cognito login with PKCE, tokens in memory |
| E3-T7 | SSE client with sentence-gated rendering |
| E3-T8 | Cited answer UI: sanitized markdown, citation panels |
| E3-T9 | Degraded, refusal and error UI, footers |
| E3-T13 | Playwright: login, streamed answer, refusal, 401, history, accessibility |
| E7-T21 | Add the 80-smoke script and the smoke check step of _deploy |
| E7-T19 | TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E8-T21 | Prod cutover code: app domain, Cognito callback and edge test script |
| E8-T22 | Add the prod restore action: restore, replay, switch |
| E8-T24 | Add the stub OpenAI and the load test script |
| E9-T2 | Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left |
| E9-T7 | Production, paid: first deploy from the runbook |
| E9-T11 | Production, paid: rollback drill |

## 5. Epics
- E9: folder `E9-end-to-end-demo`, lane L-DEMO, title "End-to-end demo", phase 4, phase_name "Data platform", repo FinAdvisor, status todo, depends_on E0..E8, issue null, updated 2026-12-27.
- E3: title "Frontend: React app, separate from the backend"; folder `E3-spa` stays.
- Moved files (E7-T18, E8-T21, E8-T26) keep their slug and their `issue:` object; `epic:` becomes E9.
