# finadvisor: arch state

## Decided
- ADR-040 to ADR-053 (2026-12-13, v3): AWS free-plan platform in us-east-1, one ECS Fargate task (kong, api, worker), RDS PG17 with pgvector, Cognito, CloudFront edge, Anthropic and Voyage direct, AI system design (D1-D9), evaluation and LLMOps (D15-D17), demo-on-demand delivery with destroy and sweep (D25, D26).
- Decision source: `library/research/r5/decision-v3.md` (D1-D28, rulings R1-R4). Evidence: `library/research/r5/synthesis.md`, `library/research/r5b/synthesis.md`.
- ADR-001 to ADR-039 are v2 history; where marked superseded, ADR-040 to ADR-053 rule (see decision-logs.md line 3).

## Stage reached
- Evidence (r5, r5b) done. Design (decision-v3.md) done. Arch written: architecture.md, architecture-diagram.md, deep-dive 00-14, decision-logs ADR-040 to ADR-053.
- Skeptic checks of the arch done; residuals closed in design-finish.
- Next step: the plan step (epic/plan.md, epics and tickets, then the GitHub board).
- Build is paused until Keshav says go.

## Open items (full list: deep-dive/10-open-questions.md)
- Spike S-C1: `search_result` spec and field names; Haiku 5.5 and Sonnet 5.5 citation support; Sonnet 5.5 TTFT and thinking behaviour; Anthropic rate tier; cache write cost.
- Spike S-V1: Voyage latency, default dim, free tier.
- Spike S-A1: CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings.
- Spike S-O1: Python OTLP/SigV4 exporter to X-Ray.
- Spike S-D1: Athena + dbt-athena on plain Parquet rewrite + gold rebuild.
- Other spikes (S-K1 Kong SSE, S-C2 Cognito, Lambda on the free plan) and unverified facts: see 10-open-questions.md.
