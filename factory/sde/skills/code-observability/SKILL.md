---
name: code-observability
description: Rules for FinAdvisor logs, traces, metrics, alarms and the Langfuse Kong plugin.
---

# Observability code

Owner doc: `context/finadvisor/arch/deep-dive/09-observability.md#91-tracing`. Spend ledger and
budgets: `sde:code-ai`.

## Never leaves the process

No question, prompt, passage or answer text, exception text for clients, token, name or email in
logs, spans, metrics, traces or events; only ids, hashes, counts and fixed codes. Sources:
`context/finadvisor/arch/deep-dive/08-security-and-privacy.md#85-leak-path-controls`,
`CLAUDE.md` rule 3.

- Logs: `structlog` only, never `print` or stdlib `logging`. Fields `ts, level, trace_id,
  request_id, tenant_id, user_hash, event, error_code, env_id`; `user_hash` is the first 16 hex
  of SHA-256 of `users.id`.
- SQL parameters are hidden (`hide_parameters=True` in `backend/src/db/session.py`).

## Traces (source: `context/finadvisor/arch/deep-dive/09-observability.md#911-span-names`, D34)

- The Langfuse SDK is used in one place, `backend/src/observability/tracing.py`. Sensitive spans
  export no input or output. Tracing never fails or delays a request.
- The api makes pipeline spans and scores, no generations; the Kong plugin makes one generation
  per `/llm/*` call. So nothing is counted twice.
- Use the span names of the arch (`chat.turn`, `retrieval.hybrid_sql`, `llm.stream`, ...). Do not
  invent new ones for listed steps.
- OTel to X-Ray by OTLP with SigV4 (built by E8-T2): the Python exporter is UNCONFIRMED (S-O1),
  with ADOT sidecar, then logs only, as fallbacks.

## `langfuse-tracer` plugin (built by E2-T15, in `kong/plugins/`)

Contract: `context/finadvisor/arch/deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054`.
Reads and then removes every `X-FA-*` header; bounded queue; drop and count when full; follows
`X-FA-Trace-Sample`; never delays a model call.

## Metrics and alarms
(source: `context/finadvisor/arch/deep-dive/09-observability.md#92-metrics-and-logs`)

- CloudWatch EMF, built by E8-T3. Demo: at most 10 metric names, exactly the first arch table;
  prod: 15. A new name needs the arch, not only the code. No tenant or user id as a dimension
  (cost: each dimension value is a metric).
- Demo 4 alarms and 2 Budgets, prod 14 alarms
  (`context/finadvisor/arch/deep-dive/09-observability.md#94-alarms-and-slos`); built by E8-T4
  and E8-T16.
- Other signals are structured log events, not metrics.

## Free-tier limits

- Langfuse Hobby: 50k units a month; keep the client-side unit counter and drop order, error and
  refusal traces last
  (`context/finadvisor/arch/deep-dive/09-observability.md#93-langfuse-hobby-and-unit-budget`).
- Log retention 3 days demo, 30 prod. Log groups are made by Terraform so destroy removes them.

## Health

`/healthz` is liveness. `/readyz` checks DB, role flags and FORCE RLS, pgvector >= 0.8, Kong key
set, verifier, JWKS; not Valkey, no live model call
(`context/finadvisor/arch/deep-dive/09-observability.md#96-health`).
