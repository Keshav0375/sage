---
name: code-backend
description: Rules for editing the FinAdvisor FastAPI backend, its settings, API edge, auth and errors.
---

# Backend code

SQL and policies: `sde:code-database`. Model calls: `sde:code-ai`. Logs and traces:
`sde:code-observability`. Tests: `sde:test-unit`.

## Python (source: `CLAUDE.md`, `backend/pyproject.toml`, `backend/ruff.toml`)

- `from __future__ import annotations`, full type hints (mypy `strict` on `backend/src/`), line
  length 100. No `Any` except at an untyped library.
- Async I/O only; CPU work such as Presidio goes to a process pool
  (`context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#45-api-modules-container-api`).
- Pydantic models for cross-boundary data; FastAPI `Depends()`; no module-level mutable state.
  Routers call services; no business logic in `backend/src/api/`.
- Specific exceptions only, derived from `FinAdvisorError` in `backend/src/errors.py`, mapped to
  HTTP in `backend/src/main.py`.
- No comments but the "why". No TODO or FIXME: name a ticket key.

## A new or changed setting

Every tunable value is a field of `Settings` in `backend/src/config.py`, read through `_env`
(source: `CLAUDE.md`, rule 2). Change together:

1. `backend/src/config.py` (bounds with `gt`/`le`; secrets are `SecretStr`, have no default and
   refuse blank or placeholder values);
2. `.env.example` (and `.env.integration` if required to boot);
3. `docker-compose.yml`, block `x-backend-env`;
4. `backend/tests/conftest.py` `TEST_ENV` when required, plus a case in
   `backend/tests/test_settings.py`;
5. the job env in `.github/workflows/ci.yml` (from E2-T3: `ci-backend.yml`) when required, and
   `backend/tests/docker/check_image.sh`.

URL settings keep the https rule of `_url_safe`. Arch key names are exact:
`context/finadvisor/arch/deep-dive/12-ai-system.md#1210-config-keys-v31-target`.

## API contract (`context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#61-http-api-v1-served-by-api-same-origin-as-the-spa-through-cloudfront`)

- Product routes are under `/v1` and need a Bearer Cognito ID token. `/healthz`, `/readyz` do not.
- Errors: `{"error": {"code", "message", "request_id", "retryable"}}`, a stable code, a fixed
  message, never exception text. Another user's id answers 404.
- Each route: fixed `operation_id`, response model, error models; then regenerate the contract
  files (`context/finadvisor/arch/deep-dive/17-frontend.md#174-api-contract`, built by E3-T2 in
  `docs/contracts/`). Add fields first, remove later.

## Identity and edge

- Identity comes only from the verified token; tier, jurisdictions and role come from `users`;
  `custom:role` never authorizes; wrong cell is 421
  (`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#82-authentication-and-identity-d21-adr-042`).
  Use `backend/src/auth/`; do not decode tokens elsewhere.
- Edge jobs are plain ASGI middleware, not `BaseHTTPMiddleware`: strip identity and `X-FA-*`
  headers, drop inbound `traceparent`, request id, 16 KB body limit, per-task fuse, SSE pings
  (`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22`,
  ADR-070; built by E2-T16 in `backend/src/api/edge.py`).
- User and tenant limits are counted after the token check in Valkey and fail open when it is down
  (same section and `context/finadvisor/arch/deep-dive/08-security-and-privacy.md#86-edge-without-kong-ingest-scan-and-the-numeric-gate`).

## Borders (`context/finadvisor/arch/deep-dive/17-frontend.md#172-module-tree-and-import-rules`)

Nothing imports `src.api` except `main.py`; `llm_gateway` and `retrieval` do not reach into the
chat pipeline or each other's internals (only `interfaces.py` or `types.py`). The exact list is
ASSUMPTION until E2-T3 adds the test (`backend/tests/unit/test_import_rules.py`, built by
E2-T3).
