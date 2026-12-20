---
key: "E8-T8"
title: "Structured JSON logging with redaction processor"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "blocked"
depends_on: []
arch_refs: ["deep-dive/09-observability.md#92-metrics-and-logs", "deep-dive/09-observability.md#921-config-keys", "decision-logs.md#adr-051"]
issue: {"repo":"Keshav0375/FinAdvisor","number":207,"id":6263598159,"node_id":"I_kwDOSfd6OM8AAAABdVbsTw","url":"https://github.com/Keshav0375/FinAdvisor/issues/207"}
branch: "feat/E8-T8-structured-json-logging-with-redaction"
pr: null
updated: "2026-12-15"
---

## Summary
Every log line is JSON with the 9.3 field set and passes through a redactor that drops bodies, queries, prompts and exception text.

## Description
Implements deep-dive/09-observability.md 9.2 (Logs): "JSON to stdout, redacted before writing: `ts`, `level`, `trace_id`, `request_id`, `tenant_id`, `user_hash`, `event`, `error_code`, `env_id`. No request bodies, queries, prompts or exception text for clients." Log groups `/fa/<env_id>/{kong,api,worker}` are created by Terraform (E7), not here. Config key from 9.2.1: `LOG_MAX_FIELD_CHARS=4096` (max characters per log field after redaction; longer values are truncated with a marker).
Extend backend/src/observability/logging.py (structlog already present; it currently binds user_id and renders exception info). Build:
- Processors producing exactly the keys ts, level, trace_id (the 32-hex trace id of the current OTel span, empty if none; this is the id X-Ray shows), request_id, tenant_id, user_hash (sha256 of the user id, never the raw id), event, error_code, env_id (from `ENV_ID`), plus event-specific scalar fields. ASSUMPTION: key `user_hash` per 9.2 replaces the v2 `advisor_hash`; trace id format is the OTel hex form.
- A redaction processor with a denylist of keys (body, query, prompt, message, messages, content, tool_input, tool_output, sql, params, exc_info, exception, traceback, authorization, token) that replaces the value with "[redacted]", and runs the v2-E4 PII scrubber (backend/src/pii) over remaining string values.
- Remove format_exc_info: log error_code and exception class name only.
- bind_request_context takes request_id, tenant_id, user_id (hash applied inside).
- Truncate any string field longer than `LOG_MAX_FIELD_CHARS` (default 4096) with a marker, after redaction.
Out of scope: Kong file-log (v2-E2-T15, to the same CloudWatch groups), Langfuse masking (E0-T8), spans (E8-T2), metrics (E8-T3).

## Acceptance criteria
- [ ] Given logger.info('x', body='secret text', query='SELECT 1', error_code='INTERNAL'), When captured by a test sink, Then the JSON has body and query equal to '[redacted]', contains the keys ts, level, trace_id, request_id, tenant_id, user_hash, event, error_code, env_id, and the test fails if any other key carries the secret text (pytest backend/tests/observability/test_logging.py).
- [ ] Given logger.exception inside an except ValueError('card 4111 1111 1111 1111'), When captured, Then the line has no 'traceback' or 'exc_info' key and the string '4111' does not appear anywhere in the line (pytest backend/tests/observability/test_logging.py::test_exception_card_number_redacted).
- [ ] Given bound user_id='usr-123', When a line is logged, Then user_hash is a 64-hex sha256 and 'usr-123' does not appear in the line (backend/tests/observability/test_logging.py::test_user_hash_is_sha256_hex).
- [ ] Given an active OTel span, When a line is logged, Then trace_id equals the span's 32-hex trace id; with no span it is an empty string (backend/tests/observability/test_logging.py::test_trace_id_matches_span).
- [ ] Given a field value of 10000 characters and LOG_MAX_FIELD_CHARS=4096, When logged, Then the field is at most 4096 characters plus the marker and the line is still valid JSON (test_logging.py::test_field_truncation).
