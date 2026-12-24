# Cohere gap report (run cohere-20261217)

Resume read: versions/v2/resume-v2.tex (Keshav calls it "v4"). Facts: facts.json F001-F025. C-ids are NOT approved facts.
Selected jobs: A = ab5752c5f6cf (FDE Infrastructure Specialist), P = 2e3cdbb69308 (FDE Product Infra - Performance), R = ac0fa70cf45c (FDE Product Infra - Reliability), W = 5e95cd2fdfc2 (SWE ML Workload Platform). Holdout 8f02d986fe7a was not read and not used.

## Summary (5 lines)
1. Wording-fixable (8): Kubernetes, Helm, CI/CD+Git, multi-cloud, incident automation, observability/alerting, latency profiling, human-in-the-loop. Facts exist; the resume hides them behind RAG/agent wording.
2. Real skill gap (11): Go, load testing, Prometheus/Grafana, on-call/SRE role, GPU clusters, job schedulers/K8s controllers, ML training workflows, checkpoint storage, virtualization, on-prem/private-cloud rollout, customer-facing enterprise work. No fact, no C-id.
3. Blocked by facts (8 C-ids): C001-C008 would close part of 6 gaps (deploy/release gates, networking/CNI, private network, IaC, ops dashboard, gateway quotas). None may enter the resume until Keshav approves. C005 and C006 are spikes (C006 ran on a mock).
4. Risk in the current resume: F017-F021 have open checks in facts.json (2,693 vs 2,127 tests; "gated merges"; 60 req/min; DLP; zero-leakage). Cohere screens for security-first work, so confirm these before sending.
5. Fit: strongest for R (reliability) and P (performance, one bullet); medium for A; weak for W (no scheduler, GPU or Go work). No job asks for a year count, so no years gap.

## 1. Repeated Cohere keywords across the 4 selected jobs

| Keyword | Jobs | Count |
|---|---|---|
| Kubernetes | A, P, R, W | 4 |
| Python (Go named with it) | P, R, W | 3 |
| Go | P, R, W | 3 |
| Public cloud (GCP/AWS/Azure) | A, P, R | 3 |
| Performance, latency, profiling | P, R, W | 3 |
| Observability / monitoring | P, R, W | 3 |
| Work with product/other teams whose goals differ | P, R, W | 3 |
| OpenTelemetry | P, R | 2 |
| Distributed systems | P, W | 2 |
| On-call | R, W | 2 |
| Networking (CNI, workload networking) | A, W | 2 |
| Sovereign cloud (team context) | P, R | 2 |
| Incident response / automation | R (A: "troubleshoot ... minimize downtime") | 1-2 |
| Helm | A | 1 |
| CI/CD, Git, DevOps | A | 1 |
| Private/hybrid cloud, on-prem deployment | A | 1 |
| Virtualization | A | 1 |
| Customer-facing work | A (R/P: customer environments) | 1 |
| Load testing | P | 1 |
| Prometheus, Grafana | R | 1 |
| Pyroscope (nice) | P | 1 |
| Batch scheduling, job queues, multi-tenant fairness | W | 1 |
| ML training workflows, checkpoint storage, GPU (nice) | W | 1 |
| Infrastructure-as-code | W (R: "observability as code") | 1-2 |

Level note: P, R and W say "we hire at more than one level"; none gives a year count.

## 2. Gap classes

### 2a. Wording-fixable (fact exists, resume hides it)
| Ask (jobs) | Fact ids | Where it shows now | Fix |
|---|---|---|---|
| Kubernetes (A, P, R, W) | F006, F009, F014, F016 | Skills row and bullets, but the summary says only agents/RAG | Add "Kubernetes (AKS), Helm, ArgoCD, Terraform" words to the summary line. Say "debugged", "deployed", "secured". Do NOT say "administered production clusters": no fact says this. |
| Helm (A) | F009 | Skills row; coop bullet 2 | Keep "Helm/ArgoCD Kubernetes templates". |
| CI/CD, Git (A) | F006, F008, F016, F017 | Several bullets | Name "GitHub Actions CI/CD" in each. F021 only after Keshav confirms the gate ran. |
| AWS/Azure/GCP (A, P, R) | F001, F006, F010, F014 | Skills row, Slideoo bullet | Already present. Add the three clouds in the summary. |
| Automated incident diagnosis, know when a person decides (R) | F014, F015 | Sentinel bullets 1-2 | Use job words "incident automation", "detect, diagnose, remediate", "human decides". |
| Alerts teams trust, observability (P, R, W) | F006, F025, F005 (token metrics), F014 (Datadog) | Coop bullet 4 | Lead with "alerting cut detection from 30 min to ~15s". OpenTelemetry is in the skills list (facts.skills) but has no bullet fact: keep it in Skills only. |
| Profile and improve performance across a stack (P, R, W) | F011, F024, F010 | Slideoo bullet 2 | Use "profiled bottlenecks", "latency". Keep 77% (3+ min to 40s). |
| Reliability, zero downtime (R) | F007 | Coop bullet 3 | Use "keeping tenant traffic live", "multi-tenant". |
| Rate limits / quotas for agents (stretch job) | F005, F020 | Kinaxis bullet 4 | Fine as is. F020 "60 req/min" is a planned item per facts.json checks: do not stress it. |
| Work with other teams (P, R, W) | F003, F013 | Intern bullet 2; Slideoo bullet 4 | Add "shared harness for the team" wording. Thin; do not claim product-team partnership. |
| Retries, partial failure (W) | F020 (circuit breaker, fallback; built), F007 (dual-write grace) | FinAdvisor bullet 4 | Use "circuit breaker", "fallback". |

### 2b. Real skill gaps (no fact, no C-id) - learning plan only, never the resume
- Go (P, R, W). Resume lists Python only.
- Load testing for distributed systems (P).
- Prometheus, Grafana (R). Datadog and OpenTelemetry in skills do not cover this.
- On-call / site reliability role (R, W, 24x7 rotation). No fact names on-call.
- Job platform, batch scheduler, K8s controllers, multi-tenant fairness (W).
- ML training, RL sandboxes, checkpoint storage (W). GPU clusters (W, nice).
- Model serving or inference engines (no job asks for it here; Keshav listed it as a theme; candidates file confirms none found).
- Virtualization (A).
- Enterprise customer-facing deployment: no fact (Slideoo "2,000+ users" is end users, not enterprise customers).
- Private cloud / on-prem rollout (A): no fact. candidates file: "No on-prem deployment found."
- Pyroscope (P, nice).

### 2c. Blocked by facts (need Keshav approval first)
| Ask | Candidate | Status | What it would add |
|---|---|---|---|
| Release gates, deploy strategy, rollback (R, A) | C001 (sha-tagged deploy, smoke test, promote/rollback on AKS) | built, not approved | Strongest fit for "release gates" and A "rollout". |
| Release gates, deploy failure, runtime checks (R) | C002 (deploy-fail scenarios, /health degraded 10 min) | built, not approved | Reliability, observability. |
| Networking, CNI (A, W) | C003 (NetworkPolicy, Cilium allow rule in Terraform) | built, not approved | Networking. Cilium is a CNI, but this is one rule, not "CNI work at scale". Do not stretch it. |
| Private/hybrid cloud, networking (A) | C004 (Private Google Access, private DNS zone) | built, not approved | Private network on GCP only. Not on-prem. Do not call it on-prem or sovereign. |
| Quotas, rate limits, gateway (stretch job; A) | C005 (Kong rate limit keyed by SHA-256 of token) | SPIKE, local harness only | Label as spike if used. Not production. |
| Model routing, egress (stretch job) | C006 (Kong to Anthropic spike) | SPIKE, mock, provisional | Label as spike and mock. Weak; skip. |
| Observability, performance (P, R) | C007 (ops.v1 events, reconciler, dashboard, Lighthouse) | built, not approved | Observability. Lighthouse is a web check, not service load testing. |
| IaC, automation (W, A) | C008 (Terraform-only infra, destroy to zero) | built, not approved | Infrastructure-as-code. |

Also blocked by open checks on existing facts: F017 (test count), F018 (zero-leakage tests), F019 (DLP pass), F020 (60 req/min), F021 (gate has not run). The resume already states these; Keshav must confirm or soften them.

## 3. Which resume bullets serve Cohere
Ranked best to least for the FDE/infra roles (A, P, R) with W as secondary.

| Rank | Bullet start | Facts | Why |
|---|---|---|---|
| 1 | "Debugged a GCP Cloud SQL backup pipeline failing 0/21 exports..." | F006, F025 | Kubernetes, ArgoCD, Terraform, CI/CD, IAM, alerting, troubleshooting. Hits A, R, W. |
| 2 | "Built a multi-agent incident responder: Datadog alerts flow..." | F014 | Incident automation on AKS (R). |
| 3 | "Built trust controls into the agents..." | F015 | "Know when a person makes the call" (R); safety limits. |
| 4 | "Built zero-downtime credential rotation for a multi-tenant Kong Konnect gateway..." | F007 | Availability, multi-tenant (R, A). |
| 5 | "Rebuilt the multimodal LLM pipeline ... cutting generation latency 77%..." | F011, F024 | Only profiling/latency bullet (P). |
| 6 | "Secured the FastAPI pod on AKS with Entra ID..." | F016 | Kubernetes, security, no secrets in cluster (A: security requirements). |
| 7 | "Hardened Kong AI Gateway as the guardrail layer..." | F005 | Quotas, rate limits, security-first fit; stretch job. |
| 8 | "Cut idle cost with Terraform, one ARM64 AKS node..." | F017 | IaC, CI checks. Test count unconfirmed. |
| 9 | "Removed a retired data source from 3 RAG agents..." | F009 | Helm/ArgoCD templates. |
| 10 | "Owned the end-to-end architecture ... scaling to 10x traffic..." | F010 | Azure + AWS, scale; thin on infra detail. |

Serve Cohere least (move down or cut first when space is short):
- "Led a team of interns and partnered with company leadership..." (F013): management, no infra.
- "Benchmarked candidate LLMs for production..." (F012): model evaluation, not platform.
- "Built rolling conversation compaction ..." (F004): application logic, C#.
- "Engineered a self-hosted MCP server ... OAuth2 ..." (F008): test tooling; some CI value.
- "Built an orchestrator-subagent SDLC system ..." (F002) and "Generalized it into a shared agentic harness..." (F003): agent tooling; F003 "declarative sandbox policies" helps the stretch job only.
- FinAdvisor bullets 2-3 (F018, F019): RAG, row-level security, PII; low fit, and F018/F019 have open checks.
- Hackathons (F022, F023), certifications: no infra value.
- Summary line (F001): says "agent platforms, MCP, RAG" and lists no Kubernetes or infra terms. See 2a.

## 4. Top changes (ranked by jobs asking x fit)
1. Summary: add Kubernetes, Helm, Terraform, Azure/AWS/GCP, incident automation words (A, P, R, W; F001, F006, F009, F014).
2. Move F006 bullet first in the Kinaxis co-op block; lead with the alert/detection result (A, R, W).
3. Rewrite F014/F015 with "incident automation", "detect, diagnose, remediate", "human decides" (R).
4. Keep F011 latency bullet and use "profiled bottlenecks, latency" (P, R).
5. Confirm or soften F017-F021 (all jobs; risk, not a gain).
6. Ask Keshav to approve C001 and C002 for release-gate and rollback proof (R, A). Then C008 (IaC) and C003 (networking, small claim).
7. Learning plan: Go, load testing (k6 or similar), Prometheus/Grafana, a Kubernetes scheduler or controller project (P, R, W).

## 5. Stretch job 378248a73db5 (Staff Agent Infrastructure)
Topics: secure code execution for agents, agent identity and trust, model routing, quotas, agent state. Facts that match: F003 (sandbox policies), F005 (Kong rate limits), F015, F016 (identity), F020 (routing, fallback), F002. It is a Staff/Senior Staff level role; the resume shows about 2 years. Treat as a stretch and do not tune the resume for it.
