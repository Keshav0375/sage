---
key: "E3-T1"
title: "Scaffold the React app with modules, import rules, coverage and its own CI job"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T16", "E2-T3", "E2-T4"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/17-frontend.md#171-two-systems-and-their-border", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#1714-tests-and-coverage", "deep-dive/11-tech-stack.md#111-runtime-and-application", "deep-dive/14-delivery-workflows.md#1431-merge-rules-adr-079", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "decision-logs.md#adr-078-frontend-and-backend-are-two-separate-systems", "decision-logs.md#adr-079-one-workflow-for-one-job-and-merge-rules", "deep-dive/16-everything-as-code.md#164-manual-steps"]
issue: {"repo":"Keshav0375/FinAdvisor","number":190,"id":6263565998,"node_id":"I_kwDOSfd6OM8AAAABdVZurg","url":"https://github.com/Keshav0375/FinAdvisor/issues/190"}
branch: null
pr: null
updated: "2026-12-27"
---

## Summary
A new `frontend/` Vite + React 19 + TypeScript app with checked module borders builds, lints, type-checks and tests with coverage, and its own workflow `ci-frontend.yml` gives the required check `frontend-gate`.

## Description
Paths are in the FinAdvisor repo. This implements arch 4.4 ("static files on S3 behind CloudFront ... React 19 + TypeScript + Vite, with modules `app`, `features` and `shared`"), the "SPA build" row of arch 16.2 (`frontend/`, Vite, CI check: vitest and build), 17.2 and 17.14. The SPA calls the api on its own origin only (ADR-070). E0-T16 deleted all v2 frontend code, vitest wiring and the `frontend` CI job, so this ticket starts from scratch. Nothing in `frontend/` exists on master.

**1. App.** Create in `frontend/`:
- `package.json` and a committed `package-lock.json`. Exact pins from arch 11.1: Node 26 LTS, react and react-dom 19.3.1, typescript 5.9.3, vite 8.4.6, `@vitejs/plugin-react` 6.4.0, vitest and `@vitest/coverage-v8` 5.1.2, `@testing-library/react` 16.3.3, eslint 10.17.0, `typescript-eslint` 8.77.0, plus jsdom. Add react-markdown 10.1.0 and eventsource-parser 4.1.4 here (E3-T7 and E3-T8 use them). No `next`. zustand and MSW are not used.
- Scripts: `dev`, `build`, `preview`, `lint`, `typecheck` (`tsc --noEmit`), `test` (`vitest run`), `test:unit`, `test:integration`, `coverage` (`vitest run --coverage`).
- `index.html` (no inline script or style), `src/app/main.tsx` (exports `mount(element)`), `src/app/App.tsx` (placeholder shell), empty module folders `src/features/` and `src/shared/{api,config,ui,lib,monitoring}/`.
- `vite.config.ts`: the dev server proxies `/v1` to `process.env.DEV_PROXY_TARGET`, default `http://localhost:8000`, so the SPA stays same-origin. SPA fallback, so deep links work in dev and in `vite preview`. `build.assetsInlineLimit: 0` and `build.sourcemap: 'hidden'` (17.9, 17.12). No `VITE_*` value is used.
- Two vitest projects: `unit` (`src/**/*.test.ts(x)` without `.int.`) and `integration` (`src/**/*.int.test.ts(x)`).
- `tsconfig.json` with `strict: true` and the alias `@/` to `src/`, `eslint.config.js`, `.gitignore` entries for `node_modules`, `dist` and `coverage`.

**2. Import rules (17.2).** One ESLint config block per layer with the core rule `no-restricted-imports`, no plugin: (1) imports go `app` -> `features` -> `shared`; (2) a feature never imports another feature; (3) `app` imports a feature only through its `index.ts`; (4) imports across folders use `@/`, relative imports stay inside one feature. `no-restricted-syntax` forbids dynamic `import()` outside `src/app`, and forbids `dangerouslySetInnerHTML` (17.9). `@typescript-eslint/no-explicit-any` is an error in `src/`. File rules (17.2): one component per file, with its CSS Module and test next to it and the same name; hooks are `useName.ts`; `docs/repo-layout.md` lists these rules.

**3. `.github/workflows/ci-frontend.yml`** (new; ADR-079). Starts on `pull_request` and `push` to `main` and `master`, with no path filter on the workflow. `permissions: contents: read`, a concurrency group, `timeout-minutes` on each job, actions pinned to a full SHA with a tag comment, a `NODE_VERSION` env. Working directory `frontend`, `actions/setup-node` with the npm cache, `npm ci`.

| Job | Does |
|---|---|
| `changes` | `ci_gate.py changed --side frontend` |
| `frontend-static` | `npm run lint`, `npm run typecheck` |
| `frontend-unit` | `npm run test:unit` |
| `frontend-integration` | `npm run test:integration` |
| `frontend-coverage` | `npm run coverage` (unit and integration together); in a PR also `diff-cover` on the Cobertura report with `--fail-under=90` (same pin as E2-T4; `fetch-depth: 0`; fails if no lines are reported when `frontend/src` changed) |
| `frontend-build` | `npm run build`, makes the zip without `*.map`, `node scripts/check_build.mjs` |
| `frontend-gate` | `if: always()`, needs all jobs above, `ci_gate.py results` |

- The work jobs use `needs: changes` and skip when it gives `run=false`.
- This ticket adds `--side frontend` to `ci_gate.py changed` (no `--side` = the backend rule of E2-T3). It gives `run=false` only when every changed file is under `backend/`, is under `docs/` but not `docs/contracts/`, or ends in `.md`. An unknown path or a push gives `run=true`.
- Coverage limits: 80% of lines (v8) and 90% of changed lines in a PR. Both are ASSUMPTIONS. The limits never go down. Generated types (`schema.d.ts`) and test files do not count.
- The job `frontend-coverage` is an ASSUMPTION: it runs the tests again, which is simpler than merging reports.
- `scripts/check_build.mjs`: the zip has no `.map` file, and the first JavaScript load is at most 200 KB gzip (17.12, ASSUMPTION).
- `ci-security.yml`: add job `npm-audit` (`npm ci` from the lock file, `npm audit`); `security-gate` needs it.

**4. Required check.** Add `frontend-gate` to the constant in `.github/scripts/branch_rules.py`. Manual step until E7-T4 takes it over (16.4): the owner makes the new gate required by `gh api`: after one green run, run the script, so the check is required on `master` and `main` (GitHub only). Add the workflow to `docs/ci.md`, `docs/repo-layout.md` and `tests/ci/test_ci_workflow.py`.

Out of scope: design system (E3-T3), shell and routes (E3-T4), auth (E3-T5), SSE and screens (E3-T7 to E3-T10), Playwright (E3-T13), Dockerfile (E3-T12), S3/CloudFront deploy (E7). Live run: E9-T2.

## Tests
- Unit: `frontend/src/app/App.test.tsx`, `frontend/src/shared/lib/boundaries.test.ts`.
- Integration: `frontend/src/app/main.int.test.tsx`. The mock api does not exist yet (E3-T2), so it mounts the real entry only.
- Plan / workflow: `tests/ci/test_ci_workflow.py`, `tests/ci/test_workflow_rules.py`, `tests/ci/test_branch_rules.py`, `tests/ci/test_frontend_ci.py`.

## Acceptance criteria
- [ ] Given a clean checkout, when `npm ci && npm run build` runs in `frontend/`, then it exits 0 and `dist/index.html` plus hashed assets exist. `npm run lint`, `npm run typecheck` and `npm run test` exit 0. `App.test.tsx::renders_app` renders `<App/>` and `main.int.test.tsx::test_mount_renders_shell` mounts the shell into an empty element.
- [ ] `boundaries.test.ts::test_each_rule_rejects_bad_example` runs ESLint on one bad example per rule (shared imports features, feature imports feature, app imports a feature file that is not `index.ts`, relative import across folders, `import()` outside `app`, `dangerouslySetInnerHTML`, `any`) and each gives an error; `::test_good_example_passes` gives none.
- [ ] Given `package.json`, then no `next` or `eslint-config-next` entry exists and zustand is not used; `vite preview` returns `index.html` for GET `/c/abc` and `/callback` (`tests/ci/test_frontend_ci.py::test_no_old_dependencies`; a `curl` step in `frontend-build`).
- [ ] `tests/ci/test_frontend_ci.py::test_coverage_limits` passes: the vitest config has `lines: 80`, the coverage job has `--fail-under=90`, and the build job runs `check_build.mjs`. The `frontend-coverage` log of the PR shows the total and the diff-cover result.
- [ ] `tests/ci/test_ci_workflow.py` passes with the frontend jobs and `npm-audit` expected. `tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`, `::test_no_workflow_path_filter`, `::test_gate_results`, `::test_workflow_basics` and the new `::test_changed_paths_frontend` pass (only `backend/` files give `run=false`; `frontend/`, `docs/contracts/`, `.github/`, an unknown path and a push give `run=true`).
- [ ] `tests/ci/test_branch_rules.py::test_required_checks_are_job_ids` passes with `frontend-gate` in the list. After one green run, the output of `gh api repos/Keshav0375/FinAdvisor/branches/{master,main}/protection/required_status_checks --jq '.contexts'` in the PR lists `frontend-gate` next to `backend-gate`, `security-gate` and `compose-gate`.
