---
key: "E3-T6"
title: "Scaffold Vite + React 19 + TS frontend"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E0-T16"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/11-tech-stack.md#111-runtime-and-application", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge"]
issue: {"repo":"Keshav0375/FinAdvisor","number":190,"id":6263565998,"node_id":"I_kwDOSfd6OM8AAAABdVZurg","url":"https://github.com/Keshav0375/FinAdvisor/issues/190"}
branch: "feat/E3-T6-replace-next-js-14-with-a-vite-react-19"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/341"
updated: "2026-12-25"
---

## Summary
A new `frontend/` Vite + React 19 + TypeScript app builds, lints, type-checks and tests, with a `frontend` CI job and a trivy frontend image scan that are required checks on `master`.

## Description
Implements deep-dive/04-components-and-responsibilities.md §4.4 ("Vite + React 19 + TypeScript single-page app ... static files in S3 behind CloudFront") and ADR-041. E0-T16 deleted all v2 frontend code, the frontend dev image, vitest wiring and the `frontend` CI job, so this ticket scaffolds from scratch; nothing in `frontend/` exists on master.

Create in `frontend/`:
- `package.json` (+ committed `package-lock.json`) with pinned vite, @vitejs/plugin-react, react and react-dom 19, typescript, vitest, jsdom, @testing-library/react, eslint (flat config). Scripts: `dev`, `build`, `preview`, `lint`, `typecheck` (`tsc --noEmit`), `test` (`vitest run`). Add zustand, react-markdown and eventsource-parse here (E3-T2 and E3-T3 use them); no `next`.
- `index.html`, `src/main.tsx`, `src/App.tsx` (renders a placeholder shell), `src/App.test.tsx` (smoke test rendering `<App/>`), `vite.config.ts` (dev server proxies `/v1` to `process.env.VITE_DEV_PROXY_TARGET`, default `http://localhost:8000`, so the SPA stays same-origin; SPA fallback so deep links work in dev and `vite preview`), `tsconfig.json`, `eslint.config.js`, `.gitignore` entries for `node_modules` and `dist`.
- `frontend/Dockerfile`: a dev image that runs the Vite dev server (documented port 5173, non-root user, pinned base image). No compose service: the arch does not ask for one.

CI in `.github/workflows/ci.yml` (match the pinned-SHA, read-only-token style of the existing jobs; update `tests/ci/test_ci_workflow.py` to expect the new job):
- Add the `frontend` job (working-directory `frontend`, `actions/setup-node` with the npm cache, `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`) and a `NODE_VERSION` env.
- Extend the `trivy` job: build `frontend/Dockerfile` and `trivy image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed` it, as the backend image is scanned.
- Add `frontend` to the required status checks of `master` (branch protection; needs repo admin, do it after the PR is green and note it in the PR).

Out of scope: auth, SSE, screens (E3-T1..T4), Playwright (E3-T5), S3/CloudFront deploy (E7).

## Acceptance criteria
- [ ] Given a clean checkout, when `npm ci && npm run build` runs in `frontend/`, then it exits 0 and `dist/index.html` plus hashed assets exist (fails before: no `frontend/`).
- [ ] `npm run lint`, `npm run typecheck` and `npm run test` exit 0, with at least one smoke test rendering `<App/>`.
- [ ] Given `package.json`, when searched, then no `next` or `eslint-config-next` dependency exists, and `vite preview` returns `index.html` for GET `/t/acme` (SPA fallback, asserted by a vitest or curl check).
- [ ] Given `docker build frontend`, then it succeeds and the trivy step in CI passes the frontend image with no HIGH or CRITICAL finding; `tests/ci/test_ci_workflow.py` passes with the `frontend` job and the frontend trivy step expected.
- [ ] Given the PR, when CI finishes, then the `frontend` job is green, and `gh api repos/Keshav0375/FinAdvisor/branches/master/protection/required_status_checks --jq '.contexts'` lists `frontend` next to `backend-static`, `backend-unit`, `backend-integration`, `compose`, `pip-audit`, `gitleaks`, `trivy`.
