> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 3. System context and boundaries (v3, AWS)


Source: decision-v3 D10, D20-D24, R3-R4; [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29-D33, D38 (ADR-054, ADR-055). Context diagram: [architecture-diagram.md](../architecture-diagram.md) section 1.

```mermaid
flowchart LR
    adv["Advisor (browser)"]
    tadm["Tenant admin (browser)"]
    op["Operator (Keshav)"]
    subgraph sys["FinAdvisor v3 (AWS us-east-1, one cell use1-a)"]
        fa["Platform: CloudFront, ALB, ECS app (kong, api, worker), RDS, S3"]
    end
    cog["Cognito (in account)"]
    lf["Langfuse Hobby"]
    gh["GitHub Actions"]
    subgraph egress["External model processor (reached only through Kong)"]
        oai["OpenAI API (chat, rerank, embeddings)"]
    end
    oll["Ollama on the developer Mac (local only)"]
    subgraph srcs["Public sources (read only)"]
        ecfr["S2 eCFR 17 CFR 275"]
        sec["S1 SEC 497K sample"]
        eur["S3 EUR-Lex PRIIPs"]
        uk["S4 legislation.gov.uk"]
        obq["S5 ObliQA (eval seeds)"]
    end
    adv -->|"HTTPS SPA + /v1 SSE"| fa
    tadm -->|"HTTPS /v1/admin"| fa
    op -->|"dispatch workflows"| gh
    gh -->|"OIDC, terraform, run-task"| fa
    fa -->|"verify ID tokens (JWKS)"| cog
    fa -->|"Kong /llm routes"| oai
    fa -.->|"local compose only"| oll
    fa -->|"traces, scores, datasets (api); generations (Kong)"| lf
    fa -->|"HTTPS fetch, throttled"| ecfr
    fa --> sec
    fa --> eur
    fa --> uk
    fa -.->|"commit questions only"| obq
```

Boundaries:
- Users reach the system only through CloudFront. The ALB accepts only the CloudFront prefix list plus a secret header; the task SG accepts only the ALB SG; RDS accepts only the task SG, in private subnets; there is no NAT, egress is 443 plus 5432 to the RDS SG from public-subnet tasks (D20, D22). Fallback if CloudFront is blocked (S-A1): ALB HTTPS with an imported self-signed cert, SPA served by api.
- The tenant boundary is inside the database (RLS FORCE, D13), not at the network. All tenants share one cell `use1-a`; `cell_id` is in keys and a mismatch returns 421 (D27).
- Trust: browsers, source documents, retrieved passages and tool output are untrusted; retrieved text is spotlighted and scanned (D6). Identity comes only from a verified Cognito token; entitlements from the DB (D21).
- Model egress: every model call (chat, rerank, embeddings, evals, ingest) goes api, worker or job -> Kong on localhost (`/llm/*`) -> OpenAI (D29, D33). OpenAI is the only external model processor. Ollama is local only (`host.docker.internal:11434` from compose; `OLLAMA_ENABLED=false` in AWS, D32). `/llm/*` is not reachable from the internet. The OpenAI key lives only in Kong.
- Privacy (D38, amends ADR-038): prompt, passage, rerank and embedding text leaves AWS to OpenAI. Presidio still runs first. Provider retention terms are UNCONFIRMED. No real client data exists; the corpus is public plus synthetic overlays (D10).
- Observability egress: Langfuse Hobby receives traces and scores from the api SDK, and one generation per model call from the Kong `langfuse-tracer` plugin (no prompt, passage or answer text, D34); X-Ray and CloudWatch stay in the account (D24).
- Audit: gateway audit through CloudWatch Logs and S3, not Cloud Logging or BigQuery (ADR-041).

Sources (all read-only; one Connector Protocol with 2 implementations, D11; v2 connector limits are in [r5b A5](../../library/research/r5b/A5-datasets.md)):

| Source | Phase | Access | Goes to |
|---|---|---|---|
| S2 eCFR 17 CFR 275 | skeleton | versioner API, `Accept-Encoding: gzip` (else 406); non-authentic compilation | tenant `public` |
| S3 EUR-Lex PRIIPs Reg 1286/2014 + RTS 2017/653 (EN) | phase 2 | consolidated text, CC BY 4.0, label "consolidated, not authentic" | tenant `public` |
| S4 legislation.gov.uk (UK PRIIPs-related SIs) | phase 2 | OGL v3.0, fetched at build time with attribution; FCA Handbook avoided until permission (r5b A5) | tenant `public` |
| S1 SEC 497K, sample of 50 funds | phase 2 | declared User-Agent, <= 10 req/s cap (SEC), reproducible script fetch, not committed | tenant `public` (R3: no private publisher bucket) |
| S5 ObliQA questions (Apache-2.0) | eval only | committed questions, labelled ADGM | eval seeds, not indexed |

Withdrawal classes (retire vs erase) and the FCA kill switch of v2 are not in decision-v3: TBD (not in decision-v3); erasure is per ADR-047.
