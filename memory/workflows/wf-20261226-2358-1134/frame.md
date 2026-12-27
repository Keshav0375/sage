# Frame: ECS Fargate or Kubernetes for FinAdvisor production

Keshav's position (test it fairly, do not assume it is right or wrong): "every organization in production uses
Kubernetes, so it is better to use it". Suggested shape: load balancer -> backend replicas in a Kubernetes cluster,
backend talks with Kong. Keshav wants: why the current design is better; if it is not, how to build a scalable, secure
production system that uses this suggestion.

Current prod design (binding): CloudFront + WAF -> ALB (2 zones) -> one ECS Fargate ARM service, N equal tasks
[kong | api | worker]; api -> Kong on localhost /llm/* -> OpenAI; RDS PG17 Multi-AZ; ElastiCache Valkey. us-east-1.
No NAT: tasks sit in public subnets with a public IPv4, inbound from the ALB SG only.
Load steps (ASSUMPTION): L1/L2/L3 = 1/10/50 QPS at peak; tasks 2 x 1vCPU/2GB, 4 x 2/4, 12 x 2/4 (max 18).
A turn is a stream of up to about 30 s. One builder (Keshav). The demo is built and destroyed on demand (AWS free plan).
ADR-040 compared GCP, ECS and Lambda. It never compared ECS with EKS: that is a real gap.

Read: context/finadvisor/arch/deep-dive/07-scaling-failure-modes-and-recovery.md (7.0 only),
context/finadvisor/arch/deep-dive/02-quality-attributes.md (2.5), context/finadvisor/arch/deep-dive/08-security-and-privacy.md,
context/finadvisor/library/research/r5/decision-v3.2.md, context/finadvisor/arch/decision-logs.md (ADR-040, 041, 054, 059, 066).

Rules: today is 2026-12-26; prefer 2026 sources, give the date and URL of each. Mark ESTIMATE, ASSUMPTION, UNCONFIRMED.
Survey numbers need the population asked (a CNCF survey asks cloud-native people, not all organizations).
Do not send project or personal details to outside services. Another workflow (wf-20261225-2343-175b) is editing
tickets: do not touch arch, epic, tickets, GitHub, AWS or the FinAdvisor repo.

## Added by Keshav, 2026-12-26
- Use Claude in Chrome for web reading (load the researcher:browser skill first): one tab per agent, read-only.
  If the extension does not answer after 2 tries, use the normal web tools and say so in the output.
- Also research different RAG system designs on AWS (output: context/finadvisor/library/research/r6/rag-on-aws.md).
