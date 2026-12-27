# Design frame: FinAdvisor v3.3 (platform, request path, Kong, images, rollback)

Binding input: frame.md (K1 to K5). Evidence: context/finadvisor/library/research/r6/{adoption,platform-facts,rag-on-aws,delivery-facts}.md.
Current design: context/finadvisor/arch/deep-dive/{02,04,06,07,08,11,14}, decision-logs.md ADR-040, 041, 054, 058 to 067; r5/decision-v3.2.md.

## Requirements as numbers
| Item | Value | Source |
|---|---|---|
| Load L1 / L2 / L3 | 1 / 10 / 50 questions per second at peak; 12 / 123 / 615 open streams | v3.2, ASSUMPTION |
| Stream | average 12.3 s, longest about 30 s, hard deadline 60 s | v3.2 |
| CPU | 200 ms api CPU per turn, not measured | v3.2, ESTIMATE |
| Availability | 99.5% full answers, 99.9% answer or passages; one region, two zones | v3.2, ASSUMPTION |
| Recovery | RPO 5 min; RTO 2 min zone, 2 h restore | v3.2 |
| Tasks today (kong+api+worker) | peak 2 x 1/2, 4 x 2/4, 12 x 2/4; task-hours 1,460 / 1,988 / 4,100 | v3.2 |
| Bill today | AWS 232 / 535 / 1,261; total 2,127 / 19,277 / 94,180 USD a month | v3.2 section 4 |
| Team | one builder, who is also the only person on call | v3.2 |
| Demo | built <= 60 min, destroyed <= 25 min, about 22 USD of AWS per 160 h, free plan | arch 14.1 |

## Fixed (not open)
Users never reach Kong. Kong OSS 3.9.x DB-less stays the only way to OpenAI, with the custom langfuse-tracer plugin. RDS PG17 pgvector RLS, Valkey, Cognito, SSM, Terraform, GitHub Actions, us-east-1, OpenAI only.
Prod is a separate AWS account. No long-lived AWS keys.

## Decisions to make
1 platform (ECS or EKS) | 2 request path and the 10 edge jobs | 3 Kong as internal service | 4 api and worker split | 5 images | 6 rollback | 7 demo profile | 8 RAG C1 to C3 | 9 cost | 10 change list

## Scope line (binding)
This design does NOT cover: a second region, a second model provider, a Kong licence, a self-hosted model, a service mesh, multi-cloud, changes to data model or retrieval beyond C1 to C3.

## Traps every proposal must handle
- ECS Service Connect: default 15 s per-request timeout, no run-task jobs, TLS needs AWS Private CA (price not in evidence).
- An IAM role is per task or pod, never per container. EKS Fargate: no ARM, no NetworkPolicy, no DaemonSet, no Pod Identity.
- A WAF 16 KB size rule never blocks with the default oversize handling. ALB cannot strip a client header.
- "keep 5" in ECR can delete an image that a rollback or a scale-out needs. The Fargate stop timeout maximum is 120 s.
- Old task definitions read current secret values. A first ECS deployment has nothing to roll back to.
- Only the `env` vault is in Kong OSS: a new key needs new tasks.
- The like-for-like cost against EKS is ECS with private subnets and NAT (row B), not today's row A.
