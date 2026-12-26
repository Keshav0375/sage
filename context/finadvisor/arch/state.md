# finadvisor: arch state

## Decided
- ADR-040 to ADR-053 (2026-12-13, v3): AWS free-plan platform in us-east-1, one ECS Fargate task (kong, api, worker), RDS PG17 with pgvector, Cognito, CloudFront edge, AI system design (D1-D9), evaluation and LLMOps (D15-D17), demo-on-demand delivery with destroy and sweep (D25, D26).
- ADR-054 to ADR-057 (2026-12-24, v3.1): every model call goes through Kong with a custom `langfuse-tracer` plugin; OpenAI is the only provider (Anthropic and Voyage removed); `text-embedding-3-small` (1024) and `gpt-6-luna` rerank; JSON citation contract with own verifiers. Parts of earlier ADRs are superseded (dated amendments).
- Decision sources: `library/research/r5/decision-v3.md` (D1-D28, rulings R1-R4), amended by `library/research/r5/decision-v3.1.md` (D29-D40). Evidence: `library/research/r5/synthesis.md`, `library/research/r5b/synthesis.md`.
- D40 (2026-12-25, Keshav): OpenAI is the only model provider; the local LLM is removed (no resources to host it); supersedes D32; ADR-055 amended.
- ADR-001 to ADR-039 are v2 history; where marked superseded, ADR-040 to ADR-067 rule (see decision-logs.md line 3).

- v3.2 decided 2026-12-26: `library/research/r5/decision-v3.2.md` (D41-D50, ADR-058 to ADR-067). Two profiles (demo, prod), Valkey, per-tenant budgets, token control, no rerank score = passages only, recovery and prod delivery. Where older text differs, v3.2 rules. The decision passed its skeptic check.

## Stage reached
- Evidence (r5, r5b) done. Design (decision-v3.md) done. Arch written: architecture.md, architecture-diagram.md, deep-dive 00-14, decision-logs ADR-040 to ADR-067.
- Skeptic checks of the v3 arch done; residuals closed in design-finish. The v3.1 edit passed its skeptic check on 2026-12-25 (0 blocking, 2 minor, both fixed after the check): `memory/workflows/wf-20261224-1741-5c7e/arch-check.md`.
- v3.2: arch text is being updated (not checked yet). Nothing is measured; no load test has run.
- Next step: ticket changes from decision-v3.2 section 6 (35 changed, 12 new), then the cycle check. Merged E1 code still uses the removed providers and must be replaced.
- Build is paused until Keshav says go.

## Open questions for Keshav (work continues with the recommendation; detail: [section 10](deep-dive/10-open-questions.md))
1. A second model provider? Recommend no.
2. A reranker that is not OpenAI? Recommend no.
3. A domain name for prod? Recommend yes.
4. Budget per tenant in prod? Recommend $50 a month to start, alert at 80%.
5. How long to keep messages? Recommend 90 days, after a lawyer's answer; message deletion stays off until then.
6. Copy backups to a second region? Recommend no until a contract asks.
7. First load step? Recommend L1.
8. Langfuse Core or Pro? Recommend Core.

## Open items (full list: deep-dive/10-open-questions.md)
- Spike S-L1 (was S-C1): terra and luna TTFT and token rate, strict-schema streaming, quote accuracy, cached prefix, rate tier, through Kong.
- Spike S-E1 (replaces S-V1, closed as obsolete): `text-embedding-3-small` query latency; luna rerank latency (p95 target < 700 ms, timeouts + errors <= 0.3% at 1,500 ms) and score stability. A large risk (UNCONFIRMED).
- Spike S-K1: Kong 3.9.5 without a licence: SSE, `ai-proxy` pass-through and body size, embeddings `preserve`, the custom plugin.
- Full answer p95 < 8 s is at risk (UNCONFIRMED until S-L1).
- On the Build tier, terra fits about 2.4 QPS and 15-candidate luna rerank about 3.6 QPS (ESTIMATE); the account's tier is UNCONFIRMED (S-L1).
- Not measured: terra tokens/s, CPU per turn, memory, search time, 15 vs 30 candidates, the similarity floor (decision-v3.2 section 8).
- The vendor of the cross-vendor judge audit is open.
- Spike S-A1: CloudFront on the free plan; SSE through it; read timeout 30 s with 15 s pings.
- Spike S-O1: Python OTLP/SigV4 exporter to X-Ray.
- Spike S-D1: Athena + dbt-athena on plain Parquet rewrite + gold rebuild.
- Other spikes (S-C2 Cognito, Lambda on the free plan) and unverified facts: see 10-open-questions.md.
