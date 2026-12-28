---
key: "E7-T18"
title: "Structured JSON logging with redaction processor"
type: "story"
epic: "E7"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T16"]
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#921-config-keys", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "deep-dive/08-security-and-privacy.md#85-leak-path-controls", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "deep-dive/10-open-questions.md#103-open-after-e1"]
issue: {"repo":"Keshav0375/FinAdvisor","number":207,"id":6263598159,"node_id":"I_kwDOSfd6OM8AAAABdVbsTw","url":"https://github.com/Keshav0375/FinAdvisor/issues/207"}
branch: null
pr: null
updated: "2026-12-27"
---

## Summary
Every log line is JSON with the 9.2 field set and passes through a redactor that drops bodies, queries, prompts and exception text, and the api writes the access log with a field whitelist.

## Description
Implements deep-dive/09-observability.md 9.2 (Logs): "JSON to stdout, redacted before writing: `ts`, `level`, `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`, `env_id`. No request bodies, queries, prompts or exception text for clients." Log groups `/fa/<env_id>/{kong,api,worker}` are created by Terraform (E7-T7), not here. Config key from 9.2.1: `LOG_MAX_FIELD_CHARS=4096` (max characters per log field after redaction; longer values are truncated with a marker).
Build on the kept `backend/src/observability/logging.py` (E0 foundation; do not create a second logging module). It already has `configure_logging(json_output=True)` (structlog: merge_contextvars, level, ISO timestamp, `format_exc_info`, JSON renderer) and `bind_request_context(request_id)`. E2-T16 replaced the two request middlewares with plain ASGI edge middleware, which checks `X-Request-Id` and binds it; `tenant_id` and `user_hash` are bound after the token is verified (`backend/src/auth/principal.py`). Edit these in place: extend the processor list and keep every log call free of a raw `user_id`. Reuse the kept `user_hash()` in `backend/src/observability/tracing.py` (sha256, first 16 hex) instead of writing a second hash. Add `ENV_ID` (default `local`) and `LOG_MAX_FIELD_CHARS` (default 4096) to `Settings` in `backend/src/config.py` and to `.env.example` (the config-vs-env check of E0-T16 requires every key in `.env.example` to be read by `config.py`). Build:
- Processors producing exactly the keys ts, level, trace_id (the 32-hex trace id of the current OTel span, empty if none; this is the id X-Ray shows), request_id, tenant_id, user_hash (the kept `tracing.user_hash`: sha256 of the user id, truncated to 16 hex, never the raw id), event, error_code, env_id (from `ENV_ID`), plus event-specific scalar fields. ASSUMPTION: key `user_hash` per 9.2 replaces the v2 `advisor_hash`; trace id format is the OTel hex form (read with `opentelemetry.trace.get_current_span()`; OTel API is already installed as a Langfuse 5.x dependency, E8-T2 adds the exporter later).
- A redaction processor with a denylist of keys (body, query, prompt, message, messages, content, tool_input, tool_output, sql, params, exc_info, exception, traceback, authorization, token) that replaces the value with "[redacted]", and runs the kept `backend/src/pii/fallback.py` `RegexRedactor` over remaining string values (the only redactor to use; `backend/src/pii/redactor.py` is the retired Cloud DLP client, do not import it).
- Remove format_exc_info: log error_code and exception class name only.
- bind_request_context takes request_id only; `tenant_id` and `user_hash` are bound after the token is verified (`backend/src/auth/principal.py`). A processor replaces any `user_id` key with `user_hash`.
- Truncate any string field longer than `LOG_MAX_FIELD_CHARS` (default 4096) with a marker, after redaction.
Update the cases in the kept `backend/tests/test_logging.py` that assert the old `user_id` / exception-info output; add the new tests to the same file.
Out of scope: the request id check (E2-T16), the Kong access log (E7-T8), Langfuse masking (E0-T8), spans (E8-T2), metrics (E8-T3).

### Access log
The api writes the access log (08 8.3 row 8, 09 9.2). One line per request, `event="http_request"`, with only these extra fields: `method`, `path` (no query string), `status`, `duration_ms`, `client_ip_hash`. The client IP comes from `CloudFront-Viewer-Address` (remove the port), hashed as SHA-256, first 16 hex (ASSUMPTION: same form as `user_hash`). No header: the field is empty. The raw IP is never logged. Turn off the uvicorn access log in `backend/src/entrypoint.py`, because it writes the query string.

### Exception text (10.3)
Handlers in `backend/src/main.py` log exception text (`detail=str(exc)`, `reason=str(exc)`, `exc_info=True`), and driver messages can hold values. Log `error_code` and the exception class name only. The keys `detail` and `reason` are not in the denylist above, so change the call sites. (E2-T11 covers its own route.)

## Tests
- Unit: `backend/tests/test_logging.py`, `backend/tests/test_entrypoint.py`
- Integration: none. The ticket touches no Postgres, Valkey, Kong or S3. The route tests in `test_logging.py` run the app in process.

## Acceptance criteria
- [ ] Given logger.info('x', body='secret text', query='SELECT 1', error_code='INTERNAL'), When captured by a test sink, Then the JSON has body and query equal to '[redacted]', contains the keys ts, level, trace_id, request_id, tenant_id, user_hash, event, error_code, env_id, and the test fails if any other key carries the secret text (pytest backend/tests/test_logging.py).
- [ ] Given logger.exception inside an except ValueError('card 4111 1111 1111 1111'), When captured, Then the line has no 'traceback' or 'exc_info' key and the string '4111' does not appear anywhere in the line (pytest backend/tests/test_logging.py::test_exception_card_number_redacted).
- [ ] Given bound user_id='usr-123', When a line is logged, Then user_hash equals `tracing.user_hash("usr-123")` (16 hex) and 'usr-123' does not appear in the line (backend/tests/test_logging.py::test_user_hash_matches_tracing).
- [ ] Given an active OTel span, When a line is logged, Then trace_id equals the span's 32-hex trace id; with no span it is an empty string (backend/tests/test_logging.py::test_trace_id_matches_span).
- [ ] Given a field value of 10000 characters and LOG_MAX_FIELD_CHARS=4096, When logged, Then the field is at most 4096 characters plus the marker and the line is still valid JSON (test_logging.py::test_field_truncation).
- [ ] Given a route that raises `ValueError("secret driver text")` and one that raises a `FinAdvisorError` with that message, when requested, then no log line contains "secret driver text" (`backend/tests/test_logging.py::test_handlers_log_no_exception_text`).
- [ ] Given `GET /v1/me?token=q-secret` with `Authorization: Bearer h-secret` and `CloudFront-Viewer-Address: 203.0.113.7:4321`, then there is one `http_request` line with the whitelisted fields, `client_ip_hash` is the hash of `203.0.113.7` (also tested with an IPv6 address), and the output holds none of `q-secret`, `h-secret`, `203.0.113.7` (`backend/tests/test_logging.py::test_access_log_whitelist`).
- [ ] Given a request with an `X-Request-Id` that the E2-T16 middleware accepts, then the access line has that value as `request_id` (`backend/tests/test_logging.py::test_access_log_request_id`).
- [ ] Given the server started by `src.entrypoint api`, then uvicorn gets `access_log=False` (`backend/tests/test_entrypoint.py::test_uvicorn_access_log_off`).
