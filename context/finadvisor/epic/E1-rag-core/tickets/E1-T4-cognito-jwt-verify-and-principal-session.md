---
key: "E1-T4"
title: "Verify Cognito JWTs with PyJWT and set the tenant session"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "M"
status: "done"
depends_on: ["E1-T3","E1-T12"]
arch_refs: ["deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042","deep-dive/05-1-rls-indexes-versioning-and-deletion.md#511-row-level-security","decision-logs.md#adr-042"]
issue: {"repo":"Keshav0375/FinAdvisor","number":385,"id":7043465071,"node_id":"I_kwDOSfd6OM8AAAABo9K_bw","url":"https://github.com/Keshav0375/FinAdvisor/issues/385"}
branch: "feat/E1-T4-cognito-jwt-principal"
pr: "https://github.com/Keshav0375/FinAdvisor/pull/464"
updated: "2026-12-24"
---
## Summary
The api verifies Cognito tokens (signature, iss, client_id/aud, token_use, exp) and a principal dependency sets transaction-local `app.*` settings from the DB entitlements.

## Description
Existing (kept by E0-T16): `backend/src/db/session.py`, `backend/src/config.py`, `.env.example`, `backend/src/errors.py` (`AuthorizationError`). The v2 `backend/src/auth/**`, `api/{schemas,router}.py` and `JWT_SECRET` are deleted; build `backend/src/auth/` anew (`jwt.py`, `principal.py`) with no HS256 or shared secret anywhere. `main.py` mounts only `/healthz` and `/readyz`, so the AC route is a stub route defined in the test app that uses the principal dependency; no product route is added here.

Settings (put back by this ticket; add to `Settings` in `backend/src/config.py` AND to `.env.example` with test-safe values): `COGNITO_USER_POOL_ID`, `COGNITO_APP_CLIENT_ID`, `COGNITO_REGION`, `COGNITO_JWKS_URL` (default derived from region and pool id); the issuer is derived as `https://cognito-idp.<region>.amazonaws.com/<pool id>`. Add `pyjwt[crypto]` to `backend/pyproject.toml` and the lockfile (`python-jose` stays installed but unused; pruning is a later ticket).

Quote 8.2: "The `api` verifies `iss`, `aud`, `token_use`, `exp` and signature against a cached JWKS ... The cache has a refresh on unknown `kid`." and "Tokens carry identity only; entitlements come from the DB."

Build:
- `PyJWT >= 2.15.1` with `PyJWKClient` (JWKS cache lifespan 300 s, `algorithms=["RS256"]` only; the 2026 CVEs were in `PyJWKClient`, so pin the latest release in `poetry.lock`; joserfc and python-jose are rejected, plan.md P1). Check `iss` = pool issuer URL, `token_use` and `client_id` (access token) or `aud` (id token) in code, per the claim result of `docs/spikes/S-C2.md` (E1-T12). Settings names are the four above (names proposed).
- Principal dependency: read `custom:tenant_id`; map `sub` -> `users.idp_sub` (unique per tenant); load `tier`, `jurisdictions`, `role` from `users` with a short TTL cache (TTL bounds revocation; knob `PRINCIPAL_CACHE_TTL_S`, default 60, ASSUMPTION); unknown tenant or user -> 401 `UNAUTHENTICATED`; no tenant-discovery endpoint.
- Session: after verify, in each request transaction run `set_config('app.tenant_id', $1, true)` plus `app.user_id`, `app.role`, `app.tier`, `app.jurisdictions` with bind parameters (tx-local; pooled connections never carry a setting).
- The api never reads `X-User-Id`, `X-Tenant-Id` or `X-Forwarded-User` (Kong strips them; the api ignores them anyway).
- The 421 on `home_cell` mismatch is E1-T11.

Out of scope: Cognito pool creation (E7), SPA login (E3-T5), multi-login.

## Acceptance criteria
- [ ] Given tokens made with a local RSA key and a fake JWKS, when verifying, then a valid token passes and each of these is rejected with 401: wrong `iss`, wrong `client_id`/`aud`, wrong `token_use`, expired, `alg=none`, `alg=HS256` signed with the public key: `backend/tests/unit/test_cognito_jwt.py` (one test per case).
- [ ] Given a token whose `kid` is not in the cached JWKS, when verified, then the JWKS is refetched once and a token with the new key passes: `test_cognito_jwt.py::test_unknown_kid_refreshes_jwks`.
- [ ] Given a valid token for a `sub` absent from `users`, when calling a protected route, then 401 `UNAUTHENTICATED` and no DB setting is applied: `backend/tests/integration/test_principal.py::test_unknown_user_401`.
- [ ] Given a valid token and a request sending `X-Tenant-Id: <other tenant>`, when `SELECT current_setting('app.tenant_id')` runs in the request, then it equals the token tenant, and a second request on the same pooled connection with no principal raises: `test_principal.py::test_header_ignored_and_settings_tx_local`.
- [ ] Given `.env.example`, when the E0-T16 key check runs (every key in `.env.example` is read by `config.py` or is a compose host port), then it exits 0 and `Settings` loads with the four `COGNITO_*` keys and no `JWT_SECRET`: `backend/tests/test_settings.py::test_cognito_keys_loaded`.
- [ ] `poetry show pyjwt` reports >= 2.15.1 and `poetry check --lock` passes (`scripts/check_pins.sh` or CI step).
