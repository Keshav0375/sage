---
key: "E3-T12"
title: "Frontend container and compose service"
type: "story"
epic: "E3"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E3-T4", "E3-T2"]
arch_refs: ["deep-dive/17-frontend.md#1713-local-container-and-compose", "deep-dive/17-frontend.md#179-security-headers-csp-sanitizing", "deep-dive/17-frontend.md#1710-configjson-build-once-cache-rules", "deep-dive/17-frontend.md#177-login-and-tokens", "deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront"]
issue: {"repo":"Keshav0375/FinAdvisor","number":522,"id":7324015188,"node_id":"I_kwDOSfd6OM8AAAABtIuaVA","url":"https://github.com/Keshav0375/FinAdvisor/issues/522"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The frontend runs as its own non-root nginx container in compose, with the CloudFront behaviour, and a mock login makes a local sign-in work.

## Description
Implements 17.13: "It is for local use and CI only, is scanned by trivy, and never goes to ECR." Paths are relative to the FinAdvisor repo.

**Image** `frontend/Dockerfile`: stage 1 builds with Node, stage 2 is `nginx/nginx-unprivileged` (stable, pinned by digest), user 101, port 8080, read-only root with a small `/tmp` volume.

**nginx** (templates in `frontend/deploy/`)
- A path without a dot gives `/index.html`. A missing `/assets/` file is 404.
- `Cache-Control`: `/assets/*` `public, max-age=31536000, immutable`; `/index.html` `no-cache`; `/config.json` `no-store`.
- `/config.json` comes from environment variables (`environment`, `apiBasePath`, `cognito.domain`, `cognito.clientId`, `release`).
- Headers of 17.9, without HSTS. The list is one committed file `frontend/deploy/security-headers.json` (ASSUMPTION), which E7-T12 reads for CloudFront. The Cognito domain is a variable in the CSP. One include file holds the headers and every `location` includes it, because `add_header` in a `location` replaces those above.
- `/v1/` goes to `${API_UPSTREAM}` (default `http://api:8000`) with `proxy_buffering off`, read timeout 65 s, `CloudFront-Viewer-Address` set by nginx itself, and a body over 16 KB refused with 413 JSON `INPUT_TOO_LONG` in the 6.1 shape, no `request_id`.

**Compose**
- Service `frontend`: `127.0.0.1:${FRONTEND_HOST_PORT:-8080}`, starts when `api` is healthy.
- Profile `local-auth`: service `mock-login` (login part of `frontend/mock-api`; add it if missing): `/oauth2/authorize`, `/oauth2/token` with PKCE check, `/oauth2/revoke`, `/logout`, JWKS. `mock-login` uses `network_mode: "service:api"` (it shares the network of the `api` container) and listens on port 9100. So the api reaches it at `http://localhost:9100`, which `backend/src/config.py` allows, and no security check changes. Only the override file `docker-compose.local-auth.yml` adds the publish `127.0.0.1:9100:9100` to the `api` service (`docker-compose.yml` does not have it). Every `local-auth` run uses `-f docker-compose.yml -f docker-compose.local-auth.yml --profile local-auth`, so two stacks without the profile still run side by side (`tests/compose/check_compose.sh`). It makes the key at start and signs tokens with the issuer, client id and `custom:tenant_id` that the api expects. It also needs one tenant and one user in the database: a one-shot seed service runs `frontend/mock-api/seed.sql` (ASSUMPTION). The tenant id and `sub` that `mock-login` signs come from `MOCK_LOGIN_TENANT_ID` and `MOCK_LOGIN_SUB` (default: the seed.sql user).
- A committed env file `frontend/deploy/local-auth.env` (fake values, no secret) sets `COGNITO_*`, with `COGNITO_JWKS_URL` = `http://localhost:9100/.well-known/jwks.json` (path as the mock defines it). `cognito.domain` of `config.json` is `http://localhost:9100`. This profile exists only in compose and CI.

**CI**: job `frontend-container` in `ci-frontend.yml` builds and runs the check script; `frontend-gate` needs it. trivy in `ci-security.yml` scans the image.

Out of scope: ECR, S3, CloudFront (E7), Playwright (E3-T13).
Live run: E9-T1.

## Tests
- Unit: none; there is no app code with logic except the mock login, which the check script covers.
- Integration: `tests/compose/check_frontend.sh` (real containers, curl)
- Plan / workflow: `tests/ci/test_frontend_container.py` (also `test_local_auth_env`), `tests/ci/test_workflow_rules.py`

## Acceptance criteria
- [ ] Given the running stack, `bash tests/compose/check_frontend.sh` exits 0: `/` and `/c/abc` give `index.html`; a missing asset is 404; the cache headers above are right; `/config.json` holds the values of the environment.
- [ ] The same script: the headers of the list are on `/`, a deep link, `/config.json`, a missing asset and a `/v1/` answer; a 17 KB POST gives 413 `INPUT_TOO_LONG`; a stream through `/v1/` arrives in more than one part.
- [ ] The same script with profile `local-auth`: a PKCE code exchange at `mock-login` gives a token, and `GET /v1/me` through the container returns 200 with it and 401 without it.
- [ ] Given profile `local-auth`, then the api starts with the unchanged URL check of `backend/src/config.py` and `COGNITO_JWKS_URL` has the host `localhost` (`tests/ci/test_frontend_container.py::test_local_auth_env`).
- [ ] The container runs as uid 101 with a read-only root (`check_frontend.sh`, `docker inspect`).
- [ ] The nginx template sends each header of `security-headers.json` except HSTS with the same value, the base image is pinned by digest, and no workflow pushes this image (`tests/ci/test_frontend_container.py::test_headers_and_image`).
- [ ] `frontend-gate` needs `frontend-container` (`tests/ci/test_workflow_rules.py::test_gate_needs_all_jobs`), and trivy scans the image in `ci-security.yml` (green run in the PR).
