---
key: "E3-T2"
title: "Cognito managed login with PKCE, tokens in memory"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T1", "E1-T12"]
arch_refs: ["deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042", "deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront", "deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront", "decision-logs.md#adr-042-identity-cognito-one-pool-with-tenant-claim", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only"]
issue: {"repo":"Keshav0375/FinAdvisor","number":433,"id":7043512472,"node_id":"I_kwDOSfd6OM8AAAABo9N4mA","url":"https://github.com/Keshav0375/FinAdvisor/issues/433"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The SPA signs users in through Cognito managed login with Authorization-code + PKCE, keeps tokens only in memory, and attaches the ID token to every `/v1` call.

## Description
Why: "Managed login with Authorization-code + PKCE; the SPA holds no client secret" (8.2 item 1) and "All `/v1` routes require `Authorization: Bearer <Cognito ID token>`" (6.1). Users are admin-created, so there is no sign-up screen. The SPA calls the api through CloudFront on its own origin: every api call is a relative `/v1/...` path (6.1, ADR-070). The app client is created in the `edge` stack because its callback URLs need the CloudFront domain (8.2 item 1).

Build in `frontend/src/auth/`:
1. `pkce.ts`: S256 code verifier and challenge from `crypto.subtle`, random `state`. The verifier and state live in `sessionStorage` only for the redirect round trip and are deleted on callback.
2. `AuthProvider` / `useAuth()`: `login()` redirects to the Cognito managed-login `/oauth2/authorize` URL; the `/callback` route validates `state`, exchanges the code at `/oauth2/token` (no client secret), and holds `id_token`, `access_token`, `refresh_token` and expiry in a module-level variable (memory), never in localStorage, sessionStorage or cookies. `logout()` clears memory and redirects to `<domain>/logout` with `client_id` and `logout_uri`. A page reload means a new login (accepted, a refresh-token persistence is not in the arch).
3. `apiFetch(path, init)`: adds `Authorization: Bearer <id_token>`; refreshes with the refresh token before expiry (60 s skew), once; on 401 after a refresh it clears the session and shows the signed-out screen. Reads `GET /v1/me` after login for `{display_name, role, tier}`.
4. Config from Vite env at build time: `VITE_COGNITO_DOMAIN`, `VITE_COGNITO_CLIENT_ID`, `VITE_COGNITO_REDIRECT_URI`, `VITE_COGNITO_LOGOUT_URI`. No tenant slug in the URL: the tenant comes from the token claim (6.1). The claim name `custom:tenant_id` is read by the api only; the SPA never decodes it for authorisation.

Out of scope: Cognito app client and callback URLs (`edge` stack, E7-T12), JWT verify (E1-T4), role-based screens beyond showing the role.

## Acceptance criteria
- [ ] Given `login()`, when called, then the browser is sent to `<domain>/oauth2/authorize` with `response_type=code`, `code_challenge_method=S256`, a `state`, and no `client_secret` (`frontend/src/auth/pkce.test.ts::test_authorize_url`).
- [ ] Given a callback with a wrong `state`, when handled, then no token request is made and the signed-out screen shows (`auth.test.tsx::test_state_mismatch_rejected`).
- [ ] Given a completed login (mocked token endpoint), when storage is inspected, then `localStorage`, `sessionStorage` and `document.cookie` hold no token and the verifier is deleted (`auth.test.tsx::test_tokens_memory_only`).
- [ ] Given an `apiFetch` call, then the request carries `Authorization: Bearer <id_token>`; given a 401 after one refresh, then the session is cleared (`auth.test.tsx::test_bearer_and_401_clears`).
- [ ] Given a signed-in session, when `logout()` is called, then the browser goes to `<domain>/logout` with `client_id` and `logout_uri`, and a following `apiFetch` carries no `Authorization` header (`auth.test.tsx::test_logout`).
- [ ] Given `apiFetch("/v1/me")`, then the request goes to the page origin; no api base URL is configured (`auth.test.tsx::test_api_same_origin`).
- [ ] `npm run typecheck` and `npm run test` exit 0.
