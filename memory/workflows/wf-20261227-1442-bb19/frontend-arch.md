# Frontend and workflow arch (v3.4): decisions, versions, open points

Binding text: arch/deep-dive/17-frontend.md, 14 (14.3, 14.3.1, 14.5, 14.8), 15, 16, ADR-078, ADR-079, diagrams main-14 and main-15. This file is a short index.

## Decisions
- ADR-078: frontend and backend are two systems in one repository. The only border is `docs/contracts/` (OpenAPI and SSE schemas). No shared package. Types by openapi-typescript, breaking changes found by oasdiff.
- The frontend is one zip per git sha. The same zip goes to demo and prod. `config.json` holds the environment values. The nginx image is for local use and CI only.
- ADR-079: seven PR workflows (`ci-backend`, `ci-frontend`, `ci-kong`, `ci-infra`, `ci-security`, `ci-compose`, `eval-smoke`), each with one gate job. Required checks: the gates and `ticket-title`.
- `index.yml`, `eval-run.yml`, `deploy-backend.yml`, `deploy-frontend.yml` are separate. Only `env-up` joins them; evaluation there is optional (`eval_suite`).
- Merge: PR only, all gates green, administrators too, auto-merge, branch deleted.

## Decided in the check round
- The green gate report is a rule for prod only. `env-up` and `deploy-demo` have no gate.
- New input `frontend_sha`: a frontend-only release of a newer commit is possible. `deploy-frontend.yml` gets the zip from `_build.yml` if it does not exist.
- New manifest field `api.git_sha`: the contract check reads it.
- First deploy without a manifest: the check compares the two contracts of the same run.
- Move of `ci.yml`: PR 1 moves the jobs with no path skip; gates become required; PR 2 adds the path skip.
- Each `changes` job has the shown name `<part>-changes`.
- Until E7-T4, new gates are added to the branch rules with `gh api` (manual step in 16.4).

## Tickets that must follow (planners)
- E2-T2: two PRs for the move; `warehouse/` in the backend paths; backend import check in `backend-static`.
- E2-T2, E2-T3, E3-T1, E5-T1: the manual step that makes the new gate required.
- E5-T1: path list and `changes` job of eval-smoke.
- E7-T4: import the branch rules that exist.
- E7-T5: `frontend/deploy/` in the paths; `tests/infra` header compare test; `tests/load` tests.
- E7-T20: `_deploy` with `frontend_sha`, `api.git_sha`, first deploy. E7-T13: zip build job in `deploy-frontend.yml`.
- E8-T18: prod use only. E9-T7: see if scope `all` asks for approval two times.

## Versions (11-tech-stack.md, all have links)
- Node.js 26, React 19.3.1, TypeScript 5.9.3 (not 7), Vite 8.4.6, react-router 8.5.5, react-query 5.108.11
- openapi-typescript 7.13.0, openapi-fetch 0.17.0, oasdiff 1.46.0, eventsource-parser 4.1.4, react-markdown 10.1.0, web-vitals 6.2.3
- vitest 5.1.2, Testing Library 16.3.3, Playwright 1.66.1, @axe-core/playwright 4.14.1, ESLint 10.17.0, typescript-eslint 8.77.0

## Open points (no answer needed now; the ticket measures them)
- Rulesets on a private repository need a paid GitHub plan. E7-T4 checks it; fallback: classic protection with "do not allow bypassing".
- UNCONFIRMED: CloudFront adds the security headers to error answers too; CORS on the Cognito revoke route.
- ASSUMPTION: coverage limits (80% of lines, 90% of changed lines), first JavaScript load 200 KB, the time of `env-up`, the role that builds the zip for prod.
- Deep-dive 14 is over 250 lines. Not split, because tickets link to its headings.
- Two `_deploy` calls of scope `all` can have another run between them. The contract check guards each call.

Check report: frontend-arch-check.md.
