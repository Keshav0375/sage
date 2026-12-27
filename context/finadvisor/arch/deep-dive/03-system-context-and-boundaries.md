> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 3. System context and boundaries (v3, AWS)


Source: decision-v3 D10, D20-D24, R3-R4; [decision-v3.1](../../library/research/r5/decision-v3.1.md) D29-D33, D38 (ADR-054, ADR-055); [decision-v3.2](../../library/research/r5/decision-v3.2.md) D41, D42, D47, D50; [decision-v3.3](../../library/research/r6/decision-v3.3.md) sections 1-3 and 7 ([ADR-070](../decision-logs.md#adr-070-the-api-is-the-edge-and-kong-is-internal-only), [ADR-071](../decision-logs.md#adr-071-kong-as-its-own-service-behind-an-internal-alb)). End-to-end picture: [architecture-diagram.md](../architecture-diagram.md) section 1; the context diagram is below.

![3. System context and boundaries (v3, AWS)](../diagrams/03-3-system-context-and-boundaries-v3-aws.png)

[Diagram source](../diagrams/03-3-system-context-and-boundaries-v3-aws.mmd)

Boundaries:
- Request path: user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI. The SPA comes from S3 behind CloudFront. The user path ends at the api. Kong is inside: no user request reaches it.
- Network: users reach the system only through CloudFront. The public ALB accepts only the CloudFront prefix list plus a secret header. Each service has its own security group; the chain is in [08 8.3](08-security-and-privacy.md#83-network-and-iam-d18-d19-d20-d22) (D20, D22). Prod: tasks and the internal ALB are in private app subnets with no public IP, RDS and Valkey in private data subnets, one NAT gateway per zone; CloudFront to ALB is HTTPS only, with an own domain and ACM certificate (D47). Demo: public subnets with public IPs and no NAT. Demo fallback if CloudFront is blocked (S-A1): ALB HTTPS with an imported self-signed cert, SPA served by api (its access rule: [04 4.1](04-components-and-responsibilities.md#41-cloudfront-and-waf-d22-adr-041)).
- Valkey (D41): demo, a container in the task, localhost only; prod, ElastiCache in private subnets with TLS, encryption at rest and an RBAC user, open only to the api, worker and job security groups. Keys hold only uuids, a hash and a minute.
- Accounts (D42): prod runs in its own AWS account. It has no destroy tools, and the demo destroy tools refuse its account id.
- The tenant boundary is inside the database (RLS FORCE, D13), not at the network. All tenants share one cell `use1-a`; `cell_id` is in keys and a mismatch returns 421 (D27).
- Trust: browsers, source documents, retrieved passages and tool output are untrusted; retrieved text is spotlighted and scanned (D6). Identity comes only from a verified Cognito token; entitlements from the DB (D21).
- Model egress: every model call (chat, rerank, embeddings, evals, ingest) goes api, worker or job -> internal ALB -> Kong (`/llm/*`) -> OpenAI (D29, D33). The ingest and eval-probe jobs use a Kong sidecar in their own task. OpenAI is the only external model processor. `/llm/*` is not reachable from the internet. The OpenAI keys live only in Kong. Chat, ingest and evals use separate OpenAI projects, each with its own key and limit, so ingest and evals do not use up the chat limits (D50).
- Privacy (D38, amends ADR-038): prompt, passage, rerank and embedding text leaves AWS to OpenAI. Presidio still runs first. Provider retention terms are UNCONFIRMED. No real client data exists; the corpus is public plus synthetic overlays (D10).
- Observability egress: Langfuse (Hobby in demo, Core with sampling in prod) receives traces and scores from the api SDK, and one generation per model call from the Kong `langfuse-tracer` plugin (no prompt, passage or answer text, D34); X-Ray and CloudWatch stay in the account (D24).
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
