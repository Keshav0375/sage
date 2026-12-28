# Decision v3.4: build everything first, run the end-to-end demo last (2026-12-27)

> **Ticket numbers.** This file uses the ticket keys before the last renumbering (147 tickets). The final plan has 150 tickets: E2-T2, E7-T13 and E7-T20 of this file were each split in two. Final keys: [ticket-renumber.md](../../../epic/ticket-renumber.md); counts: [README.md](../../../epic/README.md). The `tests/load` tests run in `ci-compose.yml`, not in `ci-infra.yml`.

Keshav: "last epic is end to end demo .. before that we need to complete entire design properly: all infra, ci, evaluation, backend, tracing, all end to end coding + unit test, integration test coverage."
The architecture of v3.3 does not change. Only epics, tickets, order and test rules change. Status: map decided by the boss, tickets not changed yet.

## Rules
1. E2 to E8 are code. A ticket closes on unit tests, integration tests and static proof (Terraform plan tests, actionlint, script tests). It needs no deployed AWS environment.
2. Exceptions: the spikes E4-T1, E7-T1, E7-T2 and E8-T1 use a sandbox account, and evaluation in E5 uses real OpenAI calls through the local Kong. They test the largest unknowns early.
3. E9 is the last epic. It writes no feature code. It runs what E2 to E8 built. A defect found in E9 is a fix PR with a regression test.
4. Every live criterion that leaves a code ticket moves to a named E9 ticket. The code ticket gets a test in its place.
5. Coverage gate in CI (limits are an ASSUMPTION; E2-T2 measures the present value first): backend 80% of lines, unit and integration together; 90% of changed lines in a PR; SPA 80% from E3-T1. The limit never goes down.
6. Test kinds: unit = pure logic. Integration = real Postgres, Valkey and Kong in containers, with a stub OpenAI. Terraform = plan JSON tests for each stack and profile. Workflows = actionlint and tests of their scripts. SPA = vitest and Playwright on the local stack.
7. Each code ticket has a "Tests" list: unit files, integration files (or "none" with the reason), and the plan or workflow test.

## New order (now -> new)
| Epic | Tickets | Change |
|---|---|---|
| E2 LLM gateway | 16 (addendum) | T1 stays. New T2: coverage gate in CI, and E9 in `ORDER` of `epic_flow.py`. T2..T14 -> T3..T15. New T16 (addendum) |
| E3 Frontend | 13 (addendum) | see the addendum |
| E4 Data | 11 | same order |
| E5 Evaluation | 13 | same order |
| E6 Safety | 7 | same order |
| E7 Infra, CI and delivery | 23 | T1..T17 stay. T18 (smoke on a built env) -> E9-T2. T19..T24 -> T18..T23. T22 keeps the smoke check code, its live drill -> E9-T5. T24 keeps the workflows, its runs -> E9-T5. The dependency of T21 on T18 goes away |
| E8 Tracing and production | 25 | T1..T20 stay. T21 (first prod deploy) -> E9-T7. T22 -> T21, keeps the code. T23 -> T22, keeps the restore action. T24 -> T23. T25 -> T24, keeps the stub and the load script. T26 -> E9-T11. T27 (Kubernetes) -> T25 |
| E9 End-to-end demo | 11 | new epic, below |

Total with E0 (16) and E1 (12): 147.

## E9 End-to-end demo
| Key | Title | From |
|---|---|---|
| E9-T1 | Run the full stack locally: all tests, coverage and Playwright with real OpenAI | new |
| E9-T2 | Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left | E7-T18 (keeps its issue) |
| E9-T3 | Check traces, metrics, logs, alarms, budgets and drift on the live demo | live criteria of E7-T3, T4, T5, T11, T12, T15, T16 and E8-T2..T6 |
| E9-T4 | Run the full evaluation and the release gate on the live demo | live criteria of E7-T19 and E5 |
| E9-T5 | Run the demo drills: rollback, reindex, erasure, TTL reaper | live parts of E7-T20, T22, T24 |
| E9-T6 | Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback | new |
| E9-T7 | Production, paid: first deploy from the runbook | E8-T21 (keeps its issue) |
| E9-T8 | Production, paid: domain cutover and edge tests | live part of E8-T22, live criteria of E8-T14, T18, T19, T24 |
| E9-T9 | Production, paid: restore drill | live part of E8-T23 |
| E9-T10 | Production, paid: load test | live part of E8-T25 |
| E9-T11 | Production, paid: rollback drill | E8-T26 (keeps its issue) |

E9-T1 to E9-T6 are the demo. E9-T7 to E9-T11 need the paid production account; the demo does not wait for them.

## Risk
The first full run on AWS is late, so an AWS problem shows late. The spikes, the plan tests and E9-T2 as the first AWS ticket lower this risk. They do not remove it.

## How to apply
Scripts of memory/workflows/wf-20261227-0400-6515: apply_split_map.py, check_plan.py, links.py, publish_v33.py (copy and adapt: baseline commit, epic E9, counts, a fresh GitHub backup). All mentions of old keys change in one pass, new key from old key, never in a chain.
Board: Epic option "E9 End-to-end demo", Lane "L-DEMO", phase options stay by id. New epic issue E9; moved issues keep their number and get the new parent.
Live criteria list: find with a full read of each ticket; the table above comes from a text search and can miss some.

## Addendum: frontend and backend are two separate systems (Keshav, 2026-12-27)
Keshav: "what about frontend in react and all properly modular ... make backend and frontend separate so they talk each other but exist separately like real production systems."

### Decision (ADR-078, new)
1. Two applications: `frontend/` (React 19, TypeScript, Vite) and `backend/` (FastAPI). No shared code. Each has its own dependencies, tests, coverage, CI jobs, release version, deploy and rollback. One git repo stays, because one person works on both; a split into two repos later needs no design change.
2. They talk only through the HTTP contract: REST and SSE on `/v1/*`. The contract is a committed OpenAPI file made from the api, plus JSON Schemas for the SSE events. The frontend gets its TypeScript types from it. CI fails on a breaking change and on types that are not current.
3. Compatibility: the api supports the present and the previous frontend version, because a browser can hold old files. Contract changes add first and remove later. So each side deploys alone, in any order.
4. Hosting: the frontend is static files on S3 behind CloudFront; the backend is ECS behind the public ALB. Same origin through CloudFront (`/` = S3, `/v1/*` = ALB), so there is no CORS. The frontend is not served from ECS in AWS: static files need no server.
5. Build once: one zip by git sha for all environments. Environment values (api base path, Cognito domain and client id, release) come from `config.json`, written at deploy and never cached. This replaces "built per environment with `VITE_*`" in arch 15.
6. Locally the frontend runs as its own container (nginx, non-root, same security headers) in compose, next to the api.
7. Security: Content-Security-Policy and the other security headers at CloudFront, tokens in memory only, sanitized markdown, no source maps in public.

### Module rules
- `src/app` (start, routes, providers), `src/features/<name>` (auth, chat, citations, conversations, feedback), `src/shared` (api client, ui components, lib, config).
- Imports go one way: app -> features -> shared. A feature never imports another feature; it exports through its `index.ts`. ESLint enforces it in CI.
- Server data in one query cache; stream state in the chat feature; no global store for server data.
- The backend keeps its modules (arch 4.5); an import check in CI enforces the borders there too, if E2 to E6 have none now.

### E3 Frontend, new order (13)
| New | Title | From |
|---|---|---|
| E3-T1 | Scaffold the React app with modules, import rules, coverage and its own CI job | E3-T1 |
| E3-T2 | API contract: OpenAPI and SSE schemas, typed client, breaking-change check, mock api | new |
| E3-T3 | Design system: tokens, base components, accessibility tests | new |
| E3-T4 | App shell: routes, layout, error boundary, `config.json` at run time | new |
| E3-T5 | Cognito login with PKCE, tokens in memory | E3-T2 |
| E3-T6 | API client layer: token, error codes, retry rules, query cache | new |
| E3-T7 | SSE client with sentence-gated rendering | E3-T3 |
| E3-T8 | Cited answer UI | E3-T4 |
| E3-T9 | Degraded, refusal and error UI, footers | E3-T5 |
| E3-T10 | Conversations: list, open, delete; feedback on an answer | new |
| E3-T11 | Frontend monitoring: errors, page speed, request id link to backend traces | new |
| E3-T12 | Frontend container and compose service | new |
| E3-T13 | Playwright: login, streamed answer, refusal, 401, history, accessibility | E3-T6 |

E2-T16 (new, last in E2): api routes for conversations and feedback (`GET /v1/conversations`, `GET /v1/conversations/{id}`, `/messages`, `DELETE`, `POST /v1/messages/{id}/feedback`) of arch 6.1. They had no ticket. If E1 or `master` already has one of them, the ticket says so and tests it.
E7 changes, no new ticket: CloudFront security headers and cache rules (E7-T12); `_deploy` runs for the frontend only or the backend only, each with its own rollback, and CI jobs run by path but the required checks always report (E7-T5 and the `_deploy` ticket); the skeleton upload writes `config.json` (E7-T13).
E9-T5 also deploys and rolls back the frontend alone and the backend alone, and runs the previous frontend against the present api. E9-T6 shows it.

## Addendum 2: one workflow for one job (Keshav, 2026-12-27)
Keshav: "separation of workflows.. deployment, indexing, evaluation, unit test and integration tests to pass before merge, delete branch on merge, make sure ci has these, update tickets and epic around ci, frontend."

### State on GitHub today (read 2026-12-27)
`ci.yml` holds all PR jobs in one file. `master` requires `compose`, `ticket-title`, `backend-static`, `backend-unit`, `backend-integration`, `pip-audit`, `gitleaks`, `trivy`. `main` has no protection. Auto-merge and "delete branch on merge" are on for the repo.

### Workflows (binding; ADR-079)
| Group | Workflow file | Starts on | Does | Ticket |
|---|---|---|---|---|
| PR check | `ci-backend.yml` | PR, push | lint and types, unit, integration (Postgres, Valkey, stub Kong), migrations, coverage, api contract | E2-T2 (split and coverage); E3-T2 adds the contract |
| PR check | `ci-frontend.yml` | PR, push | lint, types, module borders, unit, integration (components with the mock api), coverage, build, Playwright | E3-T1; E3-T13 adds Playwright |
| PR check | `ci-kong.yml` | PR, push | config parse, plugin unit tests, integration with a stub OpenAI | E2-T3; E2-T14 adds the plugin |
| PR check | `ci-infra.yml` | PR, push | Terraform format, validate, lint, plan tests; actionlint; script tests | E7-T5 |
| PR check | `ci-security.yml` | PR, push, weekly | pip-audit, npm audit, gitleaks, trivy | E2-T2 moves it |
| PR check | `ci-compose.yml` | PR, push | the full stack starts and is healthy | E2-T2 moves it |
| PR check | `eval-smoke.yml` | PR | 40 recorded questions, 0 live calls | E5-T1 |
| Indexing | `index.yml` | by hand, or called | ingest, embed, publish a new index generation; `index-flip` is a separate action. No deploy, no evaluation | E7-T13 |
| Evaluation | `eval-run.yml` | by hand, or called | full evaluation on an environment, writes the release gate report. No deploy | the release gate ticket |
| Deploy | `deploy-backend.yml`, `deploy-frontend.yml` | by hand, or called | one side only, through `_deploy`. Needs a green gate report. No indexing, no evaluation | the `_deploy` ticket |
| Infrastructure | `infra.yml`, `env-up.yml`, `env-down.yml`, `drift.yml` and the prod files | by hand, timer | as arch 14; `env-up` only calls the others in order | E7 |
| Repo | `pr-ticket.yml`, `epic-flow.yml` | PR, issue | present files, no change | - |

If arch 14 already has a file for a row (`50-ingest-index`, `60-backend`, `70-frontend`, `eval-run`, `deploy-demo`, `deploy-prod`), keep its behaviour and use the name of this table; write old name -> new name in arch 14. `deploy-demo` and `deploy-prod` stay as the environment callers with approval; they call the backend and the frontend deploy.

### Merge rules
1. Unit and integration tests of the backend and of the frontend must pass before a merge to `master` and to `main`. Direct pushes are blocked, for administrators too.
2. Each `ci-*` workflow always starts and has one last job (`backend-gate`, `frontend-gate`, `kong-gate`, `infra-gate`, `security-gate`, `compose-gate`, `eval-smoke-gate`). It runs with `if: always()`, passes when each needed job passed or was not needed for the changed paths, and fails on a failed or cancelled job. Only the gate jobs and `ticket-title` are required checks. A path filter on the workflow itself is not allowed: a required check that never starts blocks the PR.
3. The change of required checks and the split of `ci.yml` go in an order that never leaves `master` without the test checks: add the new gates, make them required, then remove the old names.
4. A merged branch is deleted (repo setting). E7-T4 (`terraform/github`) keeps this setting, auto-merge and the branch rules as code, and the drift check reports a change by hand.
5. Workflows share code only through `workflow_call` files with a name that starts with `_`. Each has least-privilege permissions, a concurrency group and a time limit.
6. `tests/ci` proves the rules: each gate job needs all jobs of its file, and no deploy file calls ingest or evaluation.

### Epics
E2 holds the backend CI, E3 the frontend CI, E5 the evaluation check, E7 the infrastructure CI, indexing, deploy and repo rules. The epic files say which workflow files they own. No new ticket; if E2-T2 gets larger than M, write it in replan.md and propose a split.
