# v3 — 2026-12-17 — run cohere-20261217 — parent v2

## Why this version

Cohere re-plan. All 4 jobs ask for Kubernetes and public cloud, so infra leads the Summary. Keep token cost and latency facts. Soften claims that the facts do not prove.

## Changes

| # | Section | Before | After | Why | Job words | Fact ids | Sources |
|---|---|---|---|---|---|---|---|
| 1 | Summary | AI Engineer, 2 years shipping production agent platforms: multi-agent orchestration over MCP, RAG, LLM gateways with guardrails and eval-driven tuning. Cut token cost 48\% at Kinaxis and latency 77\% at a startup. | AI Engineer with 2 years of production infrastructure: Kubernetes, Helm, ArgoCD, Terraform on Azure, GCP and AWS, plus multi-agent platforms. Cut token cost 48\% at Kinaxis and latency 77\% at a startup. | All 4 jobs ask for Kubernetes and public cloud; lead with infra | Kubernetes, Terraform, ArgoCD, Azure, GCP, AWS | F001, F002, F006, F009, F011 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 2 | Kinaxis Co-op | Built zero-downtime credential rotation for a multi-tenant Kong Konnect gateway. | GCP Cloud SQL backup bullet first. Kubernetes, ArgoCD, IAM and GitHub Actions CI/CD. Fixed Terraform. Cut alerting time from 30 min to about 15 s. | Troubleshooting and alerting match the jobs (Infra, Reliability, Workload) | Kubernetes, ArgoCD, IAM, GitHub Actions, Terraform, alerting | F006, F025 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 3 | Kinaxis Co-op (Kong rotation) | Built zero-downtime credential rotation for a multi-tenant Kong Konnect gateway (Azure Event Grid, HashiCorp Vault, OIDC auth) with dual-write grace periods, keeping tenant traffic live during rollovers. | Zero-downtime credential rotation for a multi-tenant Kong Konnect gateway. Tenant traffic stayed live with no outage. | Reliability signal; plain wording | zero-downtime, multi-tenant | F007 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 4 | Slideoo latency | Cutting cloud spend 35\% and latency by profiling bottlenecks. | Planned lead 'Profiled bottlenecks end to end' was not used: the fact-checker flagged 'end to end'. Kept v2 wording 'by profiling bottlenecks'. Net: no change from v2. | Fact check; no change from v2 | profiling | F011, F024 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 5 | Sentinel b1 | Autonomous incident response with agent orchestration. | Incident automation that detects and diagnoses bad deploys. Claude/GPT fallback dropped for space. | Shows the deploy-failure use case; fallback line cut for space | incident automation, deploys | F014 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 6 | Sentinel b2 | Agent actions with limits. | A human makes the decision for every fix. Limits: 20 tool calls, 2 reflexion loops, 0.7 gate. | Human control and hard limits | human in the loop, limits | F015 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 7 | Claims softened | 2,693 pytest tests; 'Built a merge gate in GitHub Actions'; '60 req/min per advisor'; 'zero-leakage' tests. | 2,000+ pytest tests. 'Built a merge gate in GitHub Actions' kept as stated with fact F021. '60 req/min per advisor' dropped. 'leakage' tests. | Remove claims the facts do not prove | tests, merge gate | F017, F018, F020, F021 | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |
| 8 | Layout fixes | Summary long; interns bullet; RAG agent wording. | Summary trimmed. Interns bullet uses 'mentorship'. RAG agent says 'each of the 4 user roles'. | Layout fit; words only | mentorship, user roles |  | plan-v3.md, job ab5752c5f6cf, job 2e3cdbb69308, job ac0fa70cf45c, job 5e95cd2fdfc2 |

## Locked facts kept

Titles, employers, dates and every number are unchanged unless a fact id says otherwise.

## Scores

| Gate | Result |
|---|---|
| fact_gate | PASS |
| lint | PASS |
| layout | FAIL (engine: Skills \ats labels misplaced in tectonic text layer) |
| ats | {'result': 'PASS', 'pages': 2, 'words': 936, 'warnings': ["\\ats text not extracted: '~' (shown as '$\\sim$')", 'link points to a GitHub Projects board, not a repo: https://github.com/users/Keshav0375/projects/4']} |
| skills_label_extraction | Languages label extracted next to an experience bullet (line 28-29), not next to its skill list |
| keyword_coverage | {'v3': {'ab5752c5f6cf': 1.0, '2e3cdbb69308': 0.857, 'ac0fa70cf45c': 0.875, '5e95cd2fdfc2': 0.75, 'mean': 0.871}, 'v2_baseline': {'ab5752c5f6cf': 1.0, '2e3cdbb69308': 0.857, 'ac0fa70cf45c': 0.875, '5e95cd2fdfc2': 0.75, 'mean': 0.871}} |
| pages | {'v3': 2, 'v2_baseline': 2} |
| v2_layout_check | FAIL (skills rows changed; EXPERIENCE #3, EXPERIENCE #12, PROJECTS #1 at 3 lines in slot 2; HACKATHONS & EVENTS 2 bullets vs 3) |

## Blind judge

Score **4.9** / 10 → BEST for Cohere FDE (holdout +0.9 vs v4); stop: blocked by facts (round job: Software Engineer, ML Workload Platform @ Cohere)

- No job platform, scheduler, K8s controller, CNI, GPU or Go evidence
- No multi-cluster K8s, fleet upgrades or rollback evidence
- Level reads junior; infra work sits under agent work

## Jobs used

- Selected: ab5752c5f6cf, 2e3cdbb69308, ac0fa70cf45c, 5e95cd2fdfc2
- Round job: —
- Holdout job: —
