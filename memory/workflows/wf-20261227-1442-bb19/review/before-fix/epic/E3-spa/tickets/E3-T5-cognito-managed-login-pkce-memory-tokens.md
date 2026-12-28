---
key: "E3-T5"
title: "Cognito login with PKCE, tokens in memory"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T2", "E3-T4", "E1-T12"]
arch_refs: ["deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "decision-logs.md#adr-042-identity-cognito-one-pool-with-tenant-claim", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/17-frontend.md#172-module-tree-and-import-rules", "deep-dive/17-frontend.md#177-login-and-tokens", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules"]
issue: {"repo":"Keshav0375/FinAdvisor","number":433,"id":7043512472,"node_id":"I_kwDOSfd6OM8AAAABo9N4mA","url":"https://github.com/Keshav0375/FinAdvisor/issues/433"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The SPA signs users in through Cognito managed login with Authorization-code + PKCE, keeps tokens only in memory, and attaches the ID token to every `/v1` call.

## Description
Why: "Managed login with Authorization-code + PKCE; the SPA holds no client secret" (8.2 item 1). "All `/v1` routes require `Authorization: Bearer <Cognito ID token>`" (06 6.1). The flow is 17.7. Users are admin-created, so there is no sign-up screen. All api calls use `apiBasePath` of `config.json` on the page origin (17.5, ADR-070).

Build in `frontend/src/features/auth/`, exported only through `index.ts`:
1. `pkce.ts`: S256 verifier and challenge from `crypto.subtle`, random `state`.
2. `AuthProvider` / `useAuth()`. `login()` stores verifier, `state` and the wanted path in `sessionStorage`, then goes to `<domain>/oauth2/authorize`. No client secret. No tenant slug in the URL: the tenant comes from the token claim (06 6.1).
3. `/callback`: check `state`, delete the three values, exchange the code at `<domain>/oauth2/token` with `fetch`. The wanted path must start with one `/` and stay on this origin, else `/`.
4. ID, access and refresh token live in a module variable. Never in `localStorage`, `sessionStorage`, cookies, the query cache, logs or reports. A page reload shows `/login`.
5. Refresh 60 s before the end, one at a time for all callers. If the answer holds a new refresh token, use it (rotation).
6. `logout()`: clear the tokens and the query cache (a hook that `app` passes in; E3-T6 fills it), call `/oauth2/revoke` once (best effort, a failure does not stop logout), then go to `<domain>/logout` with `client_id` and `logout_uri`.
7. Domain and client id come from `config.json` (E3-T4). Redirect addresses are `<page origin>/callback` and `<page origin>/login`. No `VITE_*` value is used.
8. `frontend/src/shared/api/apiFetch.ts`: `apiFetch(path, init)` and `setTokenSource()`. `shared` never imports `features/auth`; `app` connects them (17.2). `apiFetch` adds `Authorization: Bearer <id_token>`. On a 401 it refreshes once and sends the same request once (same headers, also the same `Idempotency-Key`). A second 401 clears the session and shows the signed-out screen. If E3-T2 already made `apiFetch`, extend it.
9. After login read `GET /v1/me` for name and role. The SPA never uses a token claim to allow something.
10. Tests use the mock login and mock api of `frontend/mock-api` (17.13, 17.14). If E3-T2 did not make the `/oauth2/*` endpoints, add them here.

Out of scope: Cognito app client, callback URLs and refresh token life (`edge` stack, E7-T12), JWT verify (E1-T4), role-based screens beyond showing the role, live run: E9-T2.

## Tests
- Unit: `frontend/src/features/auth/pkce.test.ts`, `frontend/src/features/auth/auth.test.tsx`
- Integration: `frontend/src/features/auth/auth.integration.test.tsx` (mock login and mock api)

## Acceptance criteria
- [ ] Given `login()`, then the browser goes to `<domain>/oauth2/authorize` with `response_type=code`, `code_challenge_method=S256`, a `state`, `redirect_uri=<origin>/callback` and no `client_secret` (`frontend/src/features/auth/pkce.test.ts::test_authorize_url`).
- [ ] Given a callback with a wrong `state`, then no token request is made and the signed-out screen shows (`auth.test.tsx::test_state_mismatch_rejected`).
- [ ] Given a completed login, then `localStorage`, `sessionStorage` and `document.cookie` hold no token and the verifier, state and wanted path are deleted (`auth.test.tsx::test_tokens_memory_only`).
- [ ] Given an `apiFetch` call, then it carries `Authorization: Bearer <id_token>`; given a 401 after one refresh, then the session is cleared (`auth.test.tsx::test_bearer_and_401_clears`).
- [ ] Given a token that ends in less than 60 s and two calls at the same time, then exactly one refresh is made and a rotated refresh token replaces the old one (`auth.test.tsx::test_refresh_single_flight`).
- [ ] Given a wanted path `//evil.example` or `https://evil.example`, then the app goes to `/` (`auth.test.tsx::test_return_path_same_origin`).
- [ ] Given `logout()`, then `/oauth2/revoke` is called once, the browser goes to `<domain>/logout` with `client_id` and `logout_uri`, and a following `apiFetch` carries no `Authorization` header, also when revoke fails (`auth.test.tsx::test_logout`).
- [ ] Given `apiFetch("/v1/me")` with `apiBasePath` `/v1`, then the request goes to the page origin; no other api base is set (`auth.test.tsx::test_api_same_origin`).
- [ ] Given the mock login, when a user signs in, then the callback ends on the wanted path, the screen shows the display name from `GET /v1/me`, and after logout the signed-out screen shows (`auth.integration.test.tsx::test_login_me_logout`).
- [ ] `npm run typecheck`, `npm run lint` and `npm run test` exit 0 in `frontend/`; the coverage limit of E3-T1 holds.
