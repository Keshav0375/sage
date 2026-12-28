---
key: "E3-T4"
title: "App shell: routes, layout, error boundary, config.json at run time"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T3"]
arch_refs: ["deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#173-routes-and-screens", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules", "deep-dive/17-frontend.md#1711-deploy-and-rollback-of-each-side-alone", "deep-dive/17-frontend.md#1714-tests-and-coverage"]
issue: {"repo":"Keshav0375/FinAdvisor","number":518,"id":7324012248,"node_id":"I_kwDOSfd6OM8AAAABtIuO2A","url":"https://github.com/Keshav0375/FinAdvisor/issues/518"}
branch: null
pr: null
updated: "2026-12-27"
---

## Summary
The app loads `/config.json` before the first render and shows its routes in one layout, with a not-found screen, an error boundary and safe messages when it cannot start.

## Description
Paths are in the FinAdvisor repo. This implements arch 17.3 and 17.10: "Environment values come at run time from `/config.json` ... There is no built-in default." One build serves all environments. No `VITE_*` value is used.

**1. Config, `frontend/src/shared/config/`.** `loadConfig()` fetches `/config.json` with `cache: "no-store"` and checks each field:

`{"environment": "demo", "apiBasePath": "/v1", "cognito": {"domain": "https://...", "clientId": "..."}, "release": "<git sha>"}`

Every field is a non-empty string; `apiBasePath` starts with one `/` (not `//`); `cognito.domain` is an `https:` address, or `http://localhost` / `http://127.0.0.1` for local use (ASSUMPTION). If the file is missing or wrong, `main.tsx` renders a plain page that says the app cannot start. None of the values is secret.

**2. Local file.** `frontend/deploy/config.local.json` (mock login values) is served as `/config.json` by a small plugin in `vite.config.ts` for `dev` and `preview`. It is not copied into `dist/`.

**3. Routes** with `react-router` 8.5.5 in declarative mode (`BrowserRouter`), in `src/app/routes.tsx` as one table with a `requiresLogin` flag:

| Route | Screen | Login needed |
|---|---|---|
| `/` | new chat | yes |
| `/c/:conversationId` | one conversation | yes |
| `/login` | signed-out screen | no |
| `/callback` | ends the login | no |
| any other | not found, with a link to `/` | no |

Screens are placeholders here. E3-T5 adds the login guard. `/v1/*`, `/assets/*`, `/config.json`, `/healthz` and `/readyz` are never frontend routes.

**4. Shell, `src/app/`.** Providers frame (config in React context), layout with a header, a side panel slot for conversations and the main area, built from `shared/ui`. An error boundary shows a general error with a reload button, never the error message text. On `vite:preloadError` show "A new version is available" with a reload button; do not reload alone, because a reload loses the login (17.11).

**5. Lazy loading (17.3).** `src/app/routes.tsx` loads the chat screen (`/` and `/c/:conversationId`) and the conversation list with `React.lazy`; login, callback and not found are in the first load. `Suspense` shows the `Skeleton` of the part. The two chat routes use the same lazy component, so the change from `/` to `/c/<id>` does not remount it. `scripts/check_build.mjs` also fails when the chat screen is in the first JavaScript load.

**6. Small screens (17.3).** The layout works from 320 px wide. Below 48rem (ASSUMPTION) a button "Conversations" opens the side panel slot in a `Panel`; from 48rem it is at the side. CSS media queries only; no sideways scroll.

Out of scope: login and guard (E3-T5), query client (E3-T6), `apiFetch` (E3-T5), disclaimer and footers (E3-T9), error reports (E3-T11), writing `config.json` at deploy (E7). Live run: E9-T2.

## Tests
- Unit: `frontend/src/shared/config/config.test.ts`, `frontend/src/app/routes.test.ts`, `frontend/src/app/ErrorBoundary.test.tsx`.
- Integration: `frontend/src/app/shell.int.test.tsx` (real app entry, `fetch` stubbed for `/config.json`). No mock api: the shell makes no `/v1` call, and this ticket does not depend on E3-T2.

## Acceptance criteria
- [ ] `config.test.ts::test_valid_config_loads` (the request has `cache: "no-store"`) and `::test_missing_or_wrong_field_fails` (404, bad JSON, each field missing, `apiBasePath` `//evil.example`, a non-local `http:` domain) pass.
- [ ] `routes.test.ts::test_no_reserved_path` fails if a route matches `/v1/*`, `/assets/*`, `/config.json`, `/healthz` or `/readyz`; `::test_login_flags` matches the table above.
- [ ] `ErrorBoundary.test.tsx::test_render_error_shows_general_text`: a thrown error with the text `secret-question` shows the general error and reload button, and the text is not in the DOM.
- [ ] `shell.int.test.tsx::test_lazy_screen_shows_skeleton`: while the chat part loads, its skeleton shows; then the screen shows. `/login` renders with no request for the chat part. `::test_no_remount_new_chat` proves that `/` to `/c/abc` keeps the same node.
- [ ] `tests/ci/test_frontend_ci.py::test_chat_not_in_first_load`: `check_build.mjs` fails on a sample build that has the chat part in the first load, and passes on the real build.
- [ ] `shell.int.test.tsx::test_deep_links_render`: `/`, `/c/abc`, `/login`, `/callback` and `/nope` each show their screen, `/nope` with a link to `/`.
- [ ] `shell.int.test.tsx::test_cannot_start_page` (config 404 gives the plain page and no route renders) and `::test_preload_error_offers_reload` (the notice shows and `location.reload` is not called before the click) pass; `::test_shell_axe` finds no violation.
- [ ] `npm run build` exits 0 and `dist/` holds no `config.json`; `curl` on `vite preview` `/config.json` returns the local file (step in `frontend-build`).
