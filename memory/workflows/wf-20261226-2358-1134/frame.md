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

## Added by Keshav, 2026-12-27 (binding for the design)
Keshav's words: "there is no way user directly interacts with kong. firewall is good. from load balancer.. how we
gonna manage kongs.. we have to make sure there is backend things. where is docker managed backend images.. and
rollbacks? we need a major design research, then change arch, epics and tickets, and renumber tickets."
Reading of this (boss):
- K1. No user traffic reaches Kong. Path: user -> CloudFront + WAF -> load balancer -> backend -> Kong -> OpenAI.
  Kong is an internal AI gateway only. This reverses the edge role of Kong (ADR-011 scope, ADR-041, ADR-054, ADR-064).
  Every job that edge Kong does today (strip identity headers, size limit, rate fuse, correlation id, SSE without
  buffering, anything else in deep-dive/06 and /08) needs a named new owner: WAF, load balancer or api.
- K2. Say how Kong is run and managed: placement, replicas, scaling, config changes, key rotation, health, upgrade,
  rollback, and what happens when it fails.
- K3. Docker images are a first-class part of the design: build, base image, non-root, scan, sign or provenance, ECR,
  tag and digest, promotion of one image from demo to prod, retention. Name each image. Existing text: deep-dive/14.
- K4. Rollback is a first-class part of the design: api, Kong image, Kong config, worker, SPA, database schema, prompts
  and models, index generation. For each: trigger, steps, time, and what cannot be rolled back.
  Retention must keep every image that a rollback needs (ECR keeps only 5 now: check it).
- K5. Kubernetes stays a serious candidate (he prefers it). ECS or EKS must be decided with evidence.
The gate "no arch, ticket or code change" holds for this workflow. The arch and ticket change is the next workflow.
- K6 (Keshav, 2026-12-27, binding): "make sure we are maintaining everything as code: docker, kubernetes, kong, backend,
  all infra, all tracing logic, all database logic, everything". So: no console or hand change in any environment. For
  each item the design names the file or folder in the repo, the tool, the CI check, how it is applied, how drift is
  found, and how it rolls back. Cover at least: Dockerfiles and build, platform manifests (ECS task definitions or
  Kubernetes manifests), Kong config and plugins, all AWS resources, network and IAM, WAF rules, database schema, roles,
  grants, RLS policies, indexes and seed data, tracing (OpenTelemetry, Langfuse, X-Ray), dashboards, alarms, budgets,
  prompts, model ids, eval sets and gates, CI/CD workflows, GitHub settings (branch rules, environments), runbooks.
  Secrets: the definition and access rules are code; the value never is. List each unavoidable manual step.
