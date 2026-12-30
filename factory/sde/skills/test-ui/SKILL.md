---
name: test-ui
description: How to test the FinAdvisor frontend with vitest, the mock api and local Playwright specs.
---

# Frontend tests

Rules under test: `sde:code-frontend`. Owner doc:
`context/finadvisor/arch/deep-dive/17-frontend.md#1714-tests-and-coverage`.

## Run

The npm scripts are built by E3-T1 and `npm run e2e` by E3-T13. Through the factory wrapper:

```
python3 -I factory/sde/scripts/worktree.py run <KEY> -- sh -c 'cd frontend && npm ci && <cmd>'
```

`npm run lint`, `npm run typecheck`, `npm run test:unit`, `npm run test:integration`,
`npm run coverage`, `npm run build`, and from E3-T2 `npm run types:check`. Browser:
`npx playwright install chromium` once, then `npm run e2e`.

Before E3-T13 merges the repo has no Playwright: after every `npm ci` run
`npm i --no-save @playwright/test@1.66.1 @axe-core/playwright@4.14.1` (pins:
`context/finadvisor/arch/deep-dive/11-tech-stack.md#111-runtime-and-application`).

Bash `timeout: 600000` on every test call; exit 3 `PENDING` means run the same command again (never in
the background, never end your turn to wait).

## vitest

- Unit: reducer, SSE parser, PKCE, error mapping, config check, contrast of token pairs.
- Integration: a screen with the real client code against `frontend/mock-api` (built by E3-T2),
  Testing Library with jsdom: chat, resume, refusal, 401, delete.
- There is one mock api and it plays `docs/contracts/examples/` (built by E3-T2); no MSW, no second stub. The
  test picks delays, drops and errors by the question text.
- Coverage 80% of lines, 90% of changed lines in a PR (ASSUMPTION).

## Playwright (ui-tester)

- Product specs live in `frontend/e2e/` (`login`, `answer`, `refusal`, `unauth`, `history`,
  `a11y`, `layout`, built by E3-T13) and are part of the diff only when the ticket asks.
- The ui-tester's own specs go to a temporary `e2e-local/` folder under `frontend/` (built by E3-T1), then move to
  `<KEY>/ui-specs/` as evidence, with `test-results/` and `playwright-report/`; never commit them.
- Chromium only, against the mock api and mock login: no AWS, no model.
- Before E3-T12 there is no frontend image: serve with `npm run dev` or `vite preview` on a free
  port bound to 127.0.0.1 (Bash `run_in_background: true`), and stop only what you started.
- A ticket with no screen criterion: PASS with a page load check (no console error).
- Find elements by role and accessible name; wait for conditions, never fixed sleeps.
- Check on each changed screen: loading, empty, error with Retry, data; keyboard only; focus
  returns after the source panel closes; 320 px width without sideways scroll; `@axe-core/playwright`
  with no WCAG 2.2 AA violation; no console error and no CSP violation.
- Security cases: a `<script>` in model text does not run; after a 401 no request carries a
  token; no token in `localStorage` or `sessionStorage`.

## Evidence

In `ui-tests.md`: command, exit code, spec and test names with pass or fail, the URL and port
used, screenshot paths for a failure, and what was checked by hand. "Looks right" without a spec
or screenshot is not evidence. A UI criterion no test can reach is listed as not verified.

Automatic accessibility tools find only part of the problems: keep the keyboard walk
(`context/finadvisor/arch/deep-dive/17-frontend.md#178-design-system-and-accessibility`).
