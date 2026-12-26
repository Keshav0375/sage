---
key: "E7-T15"
title: "Kong edge routes and plugins in the DB-less kong.yml"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T2", "E2-T10"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/08-security-and-privacy.md#86-kong-at-the-edge-ingest-scan-and-the-numeric-gate", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-041-edge-cloudfront-alb-kong-oss-at-the-edge", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":43,"id":6155622006,"node_id":"I_kwDOSfd6OM8AAAABbudWdg","url":"https://github.com/Keshav0375/FinAdvisor/issues/43"}
branch: null
pr: null
updated: "2026-12-26"
---
## Summary
Add the user edge to the existing `kong/` config: routes to the api that strip identity and `X-FA-*` headers, rate limit, limit request size, add a correlation id and never buffer SSE.

## Description
E2-T10 creates `kong/`: the pinned Dockerfile, the templated DB-less `kong.yml`, the `/llm/*` routes and the CI job `kong-config`. This ticket adds the edge to that template. ECS wiring is E7-T6.

Why (6.5): "One Kong container serves two sets of routes: the user edge (`/v1/*`, `GET /healthz`, `GET /readyz`) and the model egress `/llm/*`." "Kong returns 404 for any path not listed."

Add to `kong/kong.yml.tmpl`:
1. Routes, all to the api (loopback in the ECS task; ASSUMPTION: the upstream host is a template variable so compose can point at the `api` service):
   - `chat`: `POST /v1/chat`
   - `chat-resume`: `GET /v1/chat/{id}/events`
   - `api`: prefix `/v1/`
   - `health`: `GET /healthz`, `GET /readyz`, no plugins (6.5 marks its plugins TBD; ASSUMPTION: none)
2. Plugins, on the edge routes only, never global:
   - Strip client-supplied `X-Tenant-Id`, `X-User-Id`, `X-Role`, `X-Forwarded-User` and every inbound `X-FA-*` header, with `request-transformer` or `pre-function` as E7-T2 recorded. `/v1/*` routes only.
   - `request-size-limiting` 16 KB, `/v1/*` routes only.
   - `rate-limiting`, `policy: local`, `limit_by: service`, a fuse for each task (ADR-064): `chat` 600/min, `chat-resume` 600/min, all other `/v1/` routes together (route `api`) 1,200/min (ESTIMATE; E7-T22 checks them). No per-user limit in Kong: the api limits per user and tenant after the token check (E2-T14).
   - `correlation-id`: header `X-Correlation-Id`, echoed on the response.
   - `request_buffering=false` and `response_buffering=false` on `chat` and `chat-resume`.
3. Client address: `ip-restriction` on `/llm/*` must see the real peer. Do not set `trusted_ips` or `real_ip_header` in any way that lets a forged `X-Forwarded-For` be trusted.
4. Apply the plugin substitutions E7-T2 recorded. Run `tests/kong/test_edge.py` in the `kong-config` job (14.3).
5. Audit log (this ticket owns it): `file-log` to `/dev/stdout` on the edge routes only, with the 6.5 whitelist: timestamp, route, method, status, latency, request id, client IP hash. No `Authorization`, no bodies, no query strings, no other headers or raw client IP. The default access log stays off (E2-T10).

Out of scope: the image, the template rendering and the `/llm/*` routes (E2-T10), `langfuse-tracer` (E2-T8), ECS task wiring and ALB (E7-T6), JWT verification (api).

## Acceptance criteria
- [ ] Given every rendered variant of `kong.yml` (offline flag on and off), then the existing CI job `kong-config` runs `kong config parse` on each and passes.
- [ ] Given a request to a `/v1/*` route with `X-Tenant-Id: evil`, `X-User-Id: evil`, `X-Role: evil`, `X-Forwarded-User: evil`, `X-FA-Tenant-Hash: evil` and `X-FA-Anything: evil`, when it reaches an echo upstream, then none of them is present and the response carries `X-Correlation-Id` (`tests/kong/test_edge.py::test_strips_identity_headers_and_adds_corr_id`).
- [ ] Given a 17 KB body to `POST /v1/chat`, then Kong returns 413; then each rendered variant has `rate-limiting` with `policy: local`, `limit_by: service` and `minute` 600 on `chat`, 600 on `chat-resume`, 1200 on `api` and no other per-user limit (`tests/kong/test_edge.py::test_size_limit`, `::test_rate_limit_values`).
- [ ] Given 20 requests in one minute from one client, then none returns 429; given 1,201 requests to `POST /v1/chat` within one minute, some return 429 and `GET /v1/me` still answers (`tests/kong/test_edge.py::test_fuse_per_route`).
- [ ] Given a body over 16 KB to a `/llm/*` route with a valid key, then Kong does not return 413 (`tests/kong/test_edge.py::test_llm_body_over_16kb_not_413`).
- [ ] Given each rendered variant, then no header-stripping or size-limit plugin is global or attached to a `/llm/*` route, so `X-FA-*` sent to `/llm/*` is not stripped by the edge (the `/llm/embeddings` fallback transformer that only adds the key is allowed) (`tests/kong/test_edge.py::test_edge_plugins_scoped_to_v1`).
- [ ] Given a caller outside the `/llm/*` allow list with a valid key that sends `X-Forwarded-For: 127.0.0.1`, then Kong still returns 403 (`tests/kong/test_edge.py::test_forged_xff_still_403`).
- [ ] Given an SSE upstream emitting one event per second, when read through `POST /v1/chat` and `GET /v1/chat/{id}/events`, then events arrive incrementally (inter-arrival under 1.5 s each) (`tests/kong/test_edge.py::test_sse_not_buffered`).
- [ ] Given `GET /healthz` and `GET /readyz`, then the upstream status is returned; given an unlisted path outside `/v1/` (for example `/admin`), then Kong returns 404 (`tests/kong/test_edge.py::test_health_and_unlisted_404`).
- [ ] Given `POST /v1/chat?token=q-secret` with header `Authorization: Bearer h-secret` and body `b-secret`, then stdout has one JSON log line for it with the whitelisted fields, and the Kong logs contain none of `q-secret`, `h-secret`, `b-secret` (`tests/kong/test_edge.py::test_audit_log_whitelist`).
