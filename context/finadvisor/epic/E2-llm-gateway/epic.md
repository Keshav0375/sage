---
key: "E2"
title: "LLM gateway and answer workflow"
phase: 1
phase_name: "Walking skeleton"
repo: "FinAdvisor"
status: "todo"
depends_on: ["E0", "E1"]
arch_refs: ["deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9", "deep-dive/12-ai-system.md#123-model-routing-d2-adr-043", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#128-sse-contract-d5", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/06-interfaces-and-contracts.md#65-kong-routes-and-plugins-oss-395-db-less-d22-d29-d33-d34-adr-054", "deep-dive/08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22", "decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only", "deep-dive/09-observability.md#95-spend-control", "decision-logs.md#adr-043-llm-gateway-models-and-fallback", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume", "decision-logs.md#adr-051-observability-and-spend-control-on-aws", "decision-logs.md#adr-054-model-egress-through-kong-custom-langfuse-tracer-plugin", "decision-logs.md#adr-055-models-openai-with-ollama-for-local-use", "decision-logs.md#adr-056-embeddings-text-embedding-3-small-rerank-by-gpt-6-luna", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers", "deep-dive/12-ai-system.md#1215-openai-token-limits-tiers-and-shed-ladder-d43-adr-060", "decision-logs.md#adr-060-control-openai-tokens-not-slots", "decision-logs.md#adr-061-no-rerank-score-means-passages-only", "decision-logs.md#adr-062-budget-per-tenant-with-reservations", "decision-logs.md#adr-063-stream-resume-from-valkey-and-safe-drain", "decision-logs.md#adr-064-request-limits-at-three-levels-and-https-to-the-origin"]
issue: {"repo":"Keshav0375/FinAdvisor","number":355,"id":7043430672,"node_id":"I_kwDOSfd6OM8AAAABo9I5EA","url":"https://github.com/Keshav0375/FinAdvisor/issues/355"}
updated: "2026-12-27"
---
## Goal
Lane L-GATEWAY: every model call goes api -> Kong `/llm/*` -> OpenAI. One in-process `llm_gateway` (`LLMGateway.stream(GatewayRequest)`) returns a cited answer from a strict JSON contract, with a breaker, a `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, a token shed ladder, a monthly budget per tenant and a spend ledger. Valkey holds the answer cache, the request limits and the SSE resume stream. `POST /v1/chat` streams it over the SSE contract the SPA builds to. Only the Kong container holds the OpenAI key. Kong is internal only; users reach the api, which does the edge jobs. The backend PR checks are split by job, each with one required gate, and a coverage limit.

## Scope
Seventeen tickets, in build order. `master` stays green after each one.
- E2-T1: spike S-K1, model part: prove on `kong:3.9.5` with a stub that Kong can carry every model call.
- E2-T2: spikes S-L1 and S-E1 through Kong (answer, embedding and rerank latency and quality; rate limit).
- E2-T3: split `ci.yml` into `ci-backend.yml`, `ci-security.yml` and `ci-compose.yml` with gate jobs, branch rules for `master` and `main`, and the backend import check.
- E2-T4: coverage gate (all lines and changed lines) in `backend-gate`, and E9 in the epic order.
- E2-T5: the `kong/` service with five protected `/llm/*` routes, in compose and `ci-kong.yml`.
- E2-T6: gateway v0, the `GatewayRequest`/`GatewayEvent` freeze, strict JSON parser; removes the `anthropic` package.
- E2-T7: price table, `llm_ledger` appends inside the Kong transport, OpenAI cassettes.
- E2-T8: `text-embedding-3-small` embeddings through Kong, new embedding generation.
- E2-T9: `gpt-6-luna` rerank through Kong, demo gate refit; removes the last Voyage code.
- E2-T10: Valkey in compose and CI, and the answer cache moved to it (drops `answer_cache`).
- E2-T11: answer workflow and SSE mapper (SSE contract freeze), Valkey resume stream, no-score gate.
- E2-T12: breaker, tier degrade, concurrency slot, token shed ladder.
- E2-T13: per-tenant monthly budgets and ledger export/import.
- E2-T14: request limits per user and tenant in the api after the token check.
- E2-T15: custom Kong plugin `langfuse-tracer`, one generation per call with no text.
- E2-T16: api edge middleware: header strip, body limit, fuse, request id.
- E2-T17: api routes for conversations and feedback.

Out of scope:
- E3: SSE client and UI.
- E4: ingest, and the Kong sidecar it uses.
- E5: eval harness, golden set, the real gate fit, runner-side spend.
- E6: full verifiers and guards (E2 has the hooks only).
- E7: AWS deployment, infrastructure CI, indexing and deploy workflows.
- E8: api traces, metrics, `/readyz`, Langfuse unit cap.
- E9: every live run on AWS and the demo.
- Prod profile (ElastiCache, Multi-AZ, alarms, load test): E4, E7 and E8.

## ADRs
- ADR-043: the in-process gateway and the retrieval-only last tier (amended by ADR-060).
- ADR-044: retrieve-first workflow, SSE events and sentence-gated release.
- ADR-051: the `llm_ledger` is the spend truth; its global stop is superseded by ADR-062.
- ADR-054: all model egress through Kong, with the custom `langfuse-tracer` plugin.
- ADR-055: OpenAI models, replacing the Anthropic and Voyage providers (amended by ADR-062).
- ADR-056: `text-embedding-3-small` embeddings and `gpt-6-luna` rerank.
- ADR-057: JSON citation contract with own verifiers.
- ADR-058: Valkey for the answer cache, request limits and stream resume. It supersedes ADR-048; the cache key fields stay.
- ADR-060: control OpenAI tokens, not slots.
- ADR-061: no rerank score means passages only.
- ADR-062: budget per tenant and month with reservations.
- ADR-063: stream resume from Valkey.
- ADR-064: request limits (the api part: per user, per tenant, and the fuse).
- ADR-070: the api is the edge and Kong is internal only.
- ADR-079: one workflow for one job (decision v3.4, addendum 2).

## Workflows
| Workflow file | What starts it | What it does | Ticket |
|---|---|---|---|
| `ci-backend.yml` | PR and push to `main`, `master` | lint and types, unit, integration, migrations, coverage; gate `backend-gate` | E2-T3, E2-T4 (E3-T2 adds the API contract) |
| `ci-security.yml` | PR, push, weekly | pip-audit, gitleaks, trivy; gate `security-gate` | E2-T3 (npm audit comes with the frontend, E3) |
| `ci-compose.yml` | PR and push | the full stack starts and is healthy; gate `compose-gate` | E2-T3 |
| `ci-kong.yml` | PR and push | config parse, plugin unit tests, integration with a stub OpenAI; gate `kong-gate` | E2-T5 (E2-T15 adds the plugin) |

`ci.yml` is removed. Only the gate jobs and `ticket-title` (into `master`) are required checks. None of these files deploys, indexes or evaluates.

## Exit criteria
All run locally in docker compose, with a stub upstream or cassettes and no OpenAI key, except E2-T3 and E2-T5, which need GitHub branch settings, and E2-T4, which needs the E9 epic issue number (no AWS). Paths are in the FinAdvisor repo; `pytest` runs from `backend/`.
- [ ] Every acceptance criterion of E2-T3 passes: the gates `backend-gate`, `security-gate` and `compose-gate` are required on `master` and `main`, direct pushes are blocked, and the coverage limits hold (E2-T4).
- [ ] `bash tests/kong/check_kong.sh` passes: 401 without `apikey`, 200 with either consumer key, 404 for `/v1/*`, the offline route 404 when off, one upstream request on a 500, and all rendered variants pass `kong config parse` (E2-T5).
- [ ] `tests/compose/check_compose.sh` passes with `kong` healthy and fails if any other service gets `OPENAI_API_KEY` (E2-T5).
- [ ] `bash tests/kong/check_langfuse_tracer.sh` passes: one generation per call, no `X-FA-*` upstream, no text exported, a Langfuse failure does not change the call (E2-T15).
- [ ] `pytest tests/llm_gateway/test_payload.py tests/llm_gateway/test_parser.py tests/llm_gateway/test_retry.py` passes: exact strict-schema request; malformed output releases no unverified text (E2-T6).
- [ ] `pytest tests/llm_gateway/test_transport_ledger.py tests/llm_gateway/test_cassettes.py tests/integration/test_llm_ledger.py` passes: chat, embedding and rerank calls are each ledgered; cassettes replay offline (E2-T7).
- [ ] `pytest tests/unit/test_embed.py tests/unit/test_rerank.py tests/integration/test_v3_schema.py` passes, with the FTS-only and RRF fallbacks (E2-T8, E2-T9).
- [ ] `python scripts/fit_gate.py --check` and `python scripts/check_gate_committed.py` exit 0; the gate set is still labelled demo (E2-T9).
- [ ] `pytest tests/chat_pipeline tests/integration/test_chat.py` passes: SSE event order, refusal and `sufficient=false` paths, idempotent replay, resume, a turn with Valkey stopped, passages only with no rerank score, no leak of question text (E2-T11). The 40-fixture smoke belongs to E5.
- [ ] `pytest tests/llm_gateway/test_breaker.py tests/llm_gateway/test_degrade.py tests/llm_gateway/test_concurrency.py tests/llm_gateway/test_shed.py tests/chat_pipeline/test_busy.py` passes (E2-T12).
- [ ] `pytest tests/integration/test_budget.py tests/integration/test_ledger_export.py` passes: a tenant at its budget makes no paid call and gets passages only, others are not affected; parallel reserves never pass the limit; export and import keep each tenant's total (E2-T13).
- [ ] Every acceptance criterion of E2-T10 passes: the answer cache is in Valkey, a stopped Valkey is a miss, and `answer_cache` is dropped (E2-T10).
- [ ] Every acceptance criterion of E2-T14 passes: 429 with `Retry-After` over the user or tenant limit, fail open when Valkey is down (E2-T14).
- [ ] `pytest tests/unit/test_edge.py tests/test_entrypoint.py` passes: forged headers are stripped, 413 over 16 KB, the fuse per process, the request id check, the ping, keep-alive 305 s (E2-T16).
- [ ] Every acceptance criterion of E2-T17 passes (E2-T17).
- [ ] `bash backend/scripts/spikes/s_k1/run.sh` and `pytest tests/spikes` pass; `docs/spikes/S-K1.md`, `S-L1.md` and `S-E1.md` are committed with their ADR addendum text. Without an OpenAI key every live number is marked `UNVERIFIED` (E2-T1, E2-T2).

Measured later, not E2 exit criteria (arch 12.13, `env` target): first-token p50 < 2.0 s and p95 < 3.5 s after warm-up, full answer p95 < 8 s. Owner: E9 (live run: E9-T4, latency and evaluation), on the environment of E7 with the smoke set from E5.
