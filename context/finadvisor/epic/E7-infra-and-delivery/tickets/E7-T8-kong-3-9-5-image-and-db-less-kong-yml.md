---
key: "E7-T8"
title: "Make fa-kong a service image: status 8100 and graceful stop"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T5", "E2-T15"]
arch_refs: ["deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/06-interfaces-and-contracts.md#66-configuration-keys", "deep-dive/04-components-and-responsibilities.md#43-kong-container-kong-d22-r4-d29-d33-d34", "deep-dive/15-images-and-rollback.md#151-images", "deep-dive/07-scaling-failure-modes-and-recovery.md#deploy-drain", "deep-dive/08-security-and-privacy.md#85-leak-path-controls", "deep-dive/14-delivery-workflows.md#143-pr-ci-d17", "decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb"]
issue: {"repo":"Keshav0375/FinAdvisor","number":43,"id":6155622006,"node_id":"I_kwDOSfd6OM8AAAABbudWdg","url":"https://github.com/Keshav0375/FinAdvisor/issues/43"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
The `fa-kong` image runs as its own internal service and as a job sidecar: `/llm/*` routes only, status on port 8100, a clean stop and set timeouts.

## Description
Why (06 6.5): "Kong serves the model egress `/llm/*` only (ADR-070, ADR-071); it has no user route." and "ALB health check on port 8100 `/status/ready` (503 without a valid config), with `KONG_STATUS_LISTEN=0.0.0.0:8100`; admin API off."

E2-T5 creates `kong/` (Dockerfile, `kong.yml.tmpl`, `entrypoint.sh`, the five `/llm/*` routes, the second consumer credential, the CI job `kong-config`). Parts below that E2-T5 already did are only checked here. E2-T15 adds the `langfuse-tracer` plugin. This ticket changes those files.

1. `kong/Dockerfile`:
   - Base stays Kong 3.9.5, the official Ubuntu image pinned by digest, `USER kong` (15.1).
   - `KONG_STATUS_LISTEN=0.0.0.0:8100`. `KONG_ADMIN_LISTEN=off` stays.
   - `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`, so Kong closes an idle connection after the internal ALB does (ALB idle 120 s).
   - The container runs with a read-only root and two writable volumes, `/tmp` and `/var/run/kong`. Set the Kong prefix under `/var/run/kong` (ASSUMPTION).
2. `kong/entrypoint.sh`: trap `SIGTERM` and `SIGQUIT`, write one log line with the signal name, then run `kong quit` with a 90 s timeout (07 deploy drain). Whether ECS honours `STOPSIGNAL` is UNCONFIRMED, so both signals must work.
3. `kong/kong.yml.tmpl`:
   - Kong service `read_timeout` and `write_timeout` 65,000 ms, `retries: 0`, routes with `response_buffering: false`.
   - Each of the five routes has `key-auth` (`hide_credentials: true`), `rate-limiting`, `ai-proxy`, `langfuse-tracer`. No `ip-restriction`: 08 8.3 row 10 says there is no loopback rule.
   - No user route: no `/v1/*`, `/healthz` or `/readyz`, and no plugin that changes `X-FA-*` headers. The api does that work (E2-T16).
   - The second consumer credential from `KONG_LLM_API_KEY_NEXT` (E2-T5) stays.
4. Access log: `file-log` to `/dev/stdout` on the five routes, with a field whitelist: timestamp, route, method, status, latency, `X-FA-Request-Id`. No `Authorization`, no consumer key, no bodies, no query strings. `KONG_PROXY_ACCESS_LOG=off` stays.
5. `KONG_LLM_RATE_LIMIT_PER_MINUTE` stays an env value of the entrypoint (default 600). The `kong` service sets 6000 (E7-T11), the job sidecars 600 (E7-T9).
6. The health command of the job sidecar is `kong health` (06 6.5, ASSUMPTION; this ticket tests it).

Out of scope: the `/llm/*` routes and their models (E2-T5), the plugin (E2-T15), task definitions (E7-T9, E7-T11) and the ALB (E7-T10). The image on AWS; live run: E9-T2.

## Tests
- Unit: `tests/kong/test_render.py`.
- Integration: `tests/kong/check_kong.sh` (real Kong container, stub OpenAI), `tests/compose/check_compose.sh`.

## Acceptance criteria
- [ ] `python -m unittest tests/kong/test_render.py` passes `test_llm_routes_only` (the five `/llm/*` paths and no other; no `ip-restriction`), `test_timeouts` (65000, 65000, retries 0, `response_buffering` false) and `test_rate_limit_env` (6000 when the env says 6000).
- [ ] `bash tests/kong/check_kong.sh`: with `--read-only --tmpfs /tmp --tmpfs /var/run/kong` the container is healthy, `kong health` exits 0, `GET :8100/status/ready` from another container answers 200, and `GET :8000/v1/me` and `GET :8000/healthz` answer 404.
- [ ] Same script: with an empty or broken config, `:8100/status/ready` does not answer 200.
- [ ] Same script, run once with `docker kill -s TERM` and once with `-s QUIT` during a slow stub stream: the stream ends complete, the log names the signal, and the container exits 0 within 90 s.
- [ ] Same script: the running nginx config has `keepalive_timeout 125s`, and a second request on a connection that was idle for 121 s gets 200. The PR records the 3.9.5 default without the env.
- [ ] Same script: after `POST /llm/answer?token=q-secret` with body `b-secret`, stdout has one JSON line with only the whitelisted fields, and the logs contain none of `q-secret`, `b-secret` or the consumer key.
- [ ] `bash tests/compose/check_compose.sh` passes, and in `ci-kong.yml` the job `kong-config` (both rendered variants) and `kong-gate` are green.
