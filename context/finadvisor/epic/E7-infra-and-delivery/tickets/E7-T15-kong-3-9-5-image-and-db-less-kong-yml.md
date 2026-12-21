---
key: "E7-T15"
title: "Kong 3.9.5 image and DB-less kong.yml"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T2"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-edge-only-d22-r4", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-041"]
issue: {"repo":"Keshav0375/FinAdvisor","number":43,"id":6155622006,"node_id":"I_kwDOSfd6OM8AAAABbudWdg","url":"https://github.com/Keshav0375/FinAdvisor/issues/43"}
branch: null
pr: null
updated: "2026-12-20"
---

## Summary
Build the arm64 `kong:3.9.5` image and the DB-less `kong.yml` that strips identity headers, rate limits, limits request size, adds a correlation id and never buffers SSE.

## Description
Retargeted from the v2 Cloud Run ticket. Nothing of v2 remains on master: no `kong/` directory, no gateway stub, no Terraform (E0-T16 deleted them), so build `kong/` from scratch. ECS wiring is E7-T6.

Why (6.5): "Chain: CloudFront -> ALB -> Kong -> api on localhost. OSS plugins only: `rate-limiting` ..., `request-size-limiting` (16 KB), `correlation-id`, `request-transformer` (strip client identity headers). No `ai-*`, no Enterprise plugins, no JWT verification, never a route to `/v1/messages`. SSE chat routes: response and request buffering off. ... Kong returns 404 for any path not listed." And (4.3): "`kong:3.9.5`, DB-less, edge only".

Build in `kong/`:
1. `Dockerfile`: `FROM kong:3.9.5` pinned by digest (no LiteLLM or http-log plugin; ADR-053 keeps `scripts/check_no_litellm.sh` as a guard, so no `litellm` string may appear in `kong/`); `KONG_DATABASE=off`, `KONG_ADMIN_LISTEN=off`, status listener on `127.0.0.1:8100`, proxy listener `0.0.0.0:8000`, proxy access log off, `KONG_DECLARATIVE_CONFIG=/kong/kong.yml`. The image builds for `linux/arm64`.
2. `kong.yml` (`_format_version: "3.0"`), routes from 6.5, all upstream `http://127.0.0.1:${API_PORT}` (api in the same task): `chat` (`POST /v1/chat`), `chat-resume` (`GET /v1/chat/{id}/events`), `api` (prefix `/v1/`), plus a `health` route for `/healthz` and `/readyz` with no plugins (ASSUMPTION: 6.5 lists no health route, but 6.1 serves them unprefixed, the ALB health check is `/healthz` and Kong 404s every unlisted path). Plugins per the 6.5 table: `request-transformer` removing client-supplied `X-Tenant-Id`, `X-User-Id`, `X-Role` (and any `X-Forwarded-User`); `rate-limiting` local policy (6 req/min/user on `chat`, a looser limit on `api`; keep the key per client IP or header as S-K1 allows, ASSUMPTION: rate-limit counter store is local to the single task); `request-size-limiting` 16 KB; `correlation-id` (header `X-Correlation-Id`, echoed on the response); `request_buffering=false` and `response_buffering=false` on the chat routes. No route to `/v1/messages`; unknown paths return 404. Apply whatever plugin substitutions E7-T2 recorded.
3. A CI step (job `kong-config` of 14.3) running `kong config parse kong/kong.yml` with the 3.9.5 image.

Out of scope: ECS task wiring and ALB (E7-T6), JWT verification (api), CloudWatch audit fields (E8), any Cloud Run file, Terraform file or `.github/workflows/ci.yml` edit other than the `kong-config` job.

## Acceptance criteria
- [ ] Given `kong/Dockerfile`, then `FROM kong:3.9.5@sha256:...` is pinned by digest and it is the only `FROM kong` line (`tests/kong/test_dockerfile.py::test_pinned_395_digest`).
- [ ] Given `docker run -v kong.yml:/kong/kong.yml kong:3.9.5 kong config parse /kong/kong.yml`, then it exits 0 and the CI job `kong-config` runs the same command and passes.
- [ ] Given a request through Kong with `X-Tenant-Id: evil` and `X-User-Id: evil`, when it reaches an echo upstream, then neither header is present; the response carries `X-Correlation-Id` (`tests/kong/test_edge.py::test_strips_identity_headers_and_adds_corr_id`).
- [ ] Given a 17 KB body to `POST /v1/chat`, then Kong returns 413; given 7 requests in one minute from one client, then the 7th returns 429 (`test_edge.py::test_size_limit`, `::test_rate_limit`).
- [ ] Given an SSE upstream emitting one event per second, when read through Kong, then events arrive incrementally (inter-arrival under 1.5 s each, not one burst at the end) (`test_edge.py::test_sse_not_buffered`); `GET /v1/messages` returns 404 and `GET /healthz` returns the upstream 200.
