# Proposal P3 (middle path): ECS Fargate in production now, Kubernetes-ready artifacts, local kind for learning
Picked: ECS for demo AND prod; the same two images also run in a local kind cluster. Rejected: demo on EKS, prod on ECS. The release gate would certify a platform prod does not run, there would be two IaC trees, the control plane adds 160 h x $0.10 = $16.00 per demo-month (PF:15), create "typically takes 15-20 minutes" of the 60 and delete time is UNCONFIRMED (PF:120).
Cites: PF = r6/platform-facts.md, DF = r6/delivery-facts.md, AD = r6/adoption.md, V32 = r5/decision-v3.2.md, DDnn = arch/deep-dive/nn, FR = design-frame.md; ":n" = line.
Scope: RAG C1 to C3 (decision 8) and the ticket change list (10) are not platform matters and are not designed here.
Load (V32 ASSUMPTION; FR:11-17): 1/10/50 questions/s peak, 12/123/615 open streams, 12.3 s average, 30 s longest, 60 s deadline; 99.5% full answer, 99.9% answer or passages; one region, two zones; api CPU 200 ms per turn (ESTIMATE, unmeasured).

## 1 Topology (diagram in text, subnets, security groups, NAT)
```
browser -> CloudFront + WAF -HTTPS-> public ALB            [public subnets, 2 AZ; also 1 NAT gateway per AZ]
                                       | :8000
   [private app subnets]     ECS service api (N) ---------HTTPS---> internal ALB --:8000--> ECS service kong (>=2) --NAT--> OpenAI, Langfuse
                             ECS service worker (1-2) ------^
                             run-task ingest, eval-probe [kong sidecar | job] --NAT--> OpenAI (own project key)
                             run-task migrate, drills (no sidecar)
   [private data subnets]    RDS PG17 Multi-AZ      ElastiCache Valkey (primary + replica)
S3 gateway endpoint ($0, PF:29). No task has a public IP. SPA: S3 behind CloudFront.
```
| Security group | Inbound | Outbound |
|---|---|---|
| alb | 443 from CloudFront prefix list (secret header rule stays, DD14 14.4) | api:8000 |
| api | 8000 from alb | kong-alb:443, rds:5432, valkey:6379, 443 |
| worker / jobs | none | same as api; jobs also 443 to OpenAI through their sidecar |
| kong-alb | 443 from api, worker, jobs only | kong:8000 and :8007 |
| kong | 8000, 8007 from kong-alb | 443 |
| rds / valkey | from api, worker, jobs | none |
- NAT: 2, one per zone, because a single NAT puts every model call in one zone (inference). $73.00/month with IPv4 (PF:43). This is row B, the like-for-like baseline (PF:56, FR:44).
- No interface endpoints: one costs 2 x 730 x $0.01 = $14.60/month before data (PF:28) and NAT is needed anyway for OpenAI (PF:39).
- One task role and one execution role per service, so each reads only its own SSM parameters (identity is per task, PF:82). kong: no AWS API grants. api: S3 read. worker: S3 read/write.

## 2 Request path and an owner for each of the 10 edge jobs
Path: browser -> CloudFront + WAF -> public ALB -> api -> (retrieval in RDS) -> internal ALB -> Kong -> OpenAI; SSE back the same way. No user path reaches Kong (K1).
Rule of this lens: AWS owns network and size; the api owns everything about identity, headers, limits and logs, so it behaves the same in compose, kind and ECS. api middleware is plain ASGI, not `BaseHTTPMiddleware` (open Starlette issue, DF:69).
| # | Job (DF:31-42) | Owner | Second layer / note |
|---|---|---|---|
| 1 | path allowlist, 404 | public ALB path rules, default fixed 404 | FastAPI router |
| 2 | strip X-User-Id, X-Tenant-Id, X-Forwarded-User | api middleware; identity from the token only | ALB cannot strip (DF:12). No CloudFront Function: one less artifact |
| 3 | strip inbound X-FA-* | api middleware; api builds /llm headers from scratch, never forwards client headers | test: forged X-FA-Tenant-Hash does not reach the tracer |
| 4 | 16 KB body on /v1/* | WAF size rule, oversize handling **Match** (Continue never blocks, DF:13,49) | Starlette `max_body_size` >= 1.6.0; FastAPI support UNCONFIRMED (DF:69) |
| 5 | fuse 600/600/1,200 per min per task | api in-process counter | WAF 2,000 per 5 min per IP (V32:106), not precise (DF:50) |
| 6 | X-Request-Id | api middleware | blocked requests get none (DF:38) |
| 7 | SSE unbuffered | api `: ping` every 15 s | CloudFront 30 s between packets (DF:56), public ALB idle 300 s (DF:39). AWS names no SSE support: test end to end |
| 8 | access log whitelist | api structured log | CloudFront logging v2 field selection; ALB access log off (logs full URL, DF:40) |
| 9 | /healthz, /readyz | ALB rule to api target group | ALB health check on api |
| 10 | /llm/* not from internet | security groups: public ALB has no Kong target, Kong ALB is internal | key-auth stays; `ip-restriction` loopback rule removed (DF:186) |

## 3 Kong as internal service: discovery for api, worker AND one-off jobs, stream timeouts, replicas, scaling, health, config change, key rotation, upgrade, failure
| Topic | Design |
|---|---|
| Discovery: api, worker, drills | internal ALB with an HTTPS listener; `KONG_URL` = a DNS name in our domain pointing to it (ACM certificate for that name: ASSUMPTION). ALB to Kong is HTTP inside the VPC (ASSUMPTION: acceptable) |
| Discovery: ingest, eval-probe | keep the localhost Kong sidecar of today (DD06 6.5; DF:92): same image, own OpenAI project key (ADR-067), ingest load cannot starve chat. No new plugin to separate keys |
| Discovery: migrate | none needed (DD06 6.5) |
| Why not Service Connect / Cloud Map | SC: 15 s default per request and no run-task (DF:87,92), TLS needs AWS Private CA, price not in evidence (FR:37). Cloud Map: app retries itself (DF:88) |
| Stream timeouts | internal ALB idle 120 s; Kong service read/write 65,000 ms (default 60,000 is between reads, DF:99), retries 0, `response_buffering=false` (PF:104); api deadline 60 s is the real limit |
| Replicas | L1 2 x 0.5 vCPU/1 GB, L2 2 x 1/2, L3 min 2, about 3 average, max 6 x 1/2; spread over 2 zones. Sizes ESTIMATE; load test decides. At least 2 as LiteLLM advises; Kong's own advice UNCONFIRMED (DF:82) |
| Scaling | target tracking on CPU 50% (ESTIMATE) |
| Health | ALB check on port 8007 `/status/ready` (503 without valid config, DF:102); `KONG_STATUS_LISTEN=0.0.0.0:8007` (default is loopback, DF:103); admin API off (DF:121) |
| Drain | deregistration 90 s; entrypoint turns SIGTERM into `kong quit` with a 90 s timeout; stopTimeout 120 s (max, PF:65). Whether ECS honours STOPSIGNAL is UNCONFIRMED (DF:106) |
| Config change | `kong.yml` baked into the image; `kong config parse` in CI (DF:112); new digest, rolling 100/200 with circuit breaker and alarms. No `/config` push |
| Key rotation (OpenAI) | new key in a NEW SSM name (`/.../openai/v2`), new task definition, new tasks (`env` vault only, DF:117-119), verify, revoke the old key only after the rollback window (7 days, ASSUMPTION) |
| Key rotation (consumer key) | Kong accepts two credentials for one consumer, deploy Kong, then callers, then remove the old one (inference; test in compose) |
| Upgrade | bump base digest within 3.9.x, demo gate, rolling deploy; rollback = previous task definition. OSS 3.9 end of life UNCONFIRMED (PF:101) |
| One task fails | ALB ejects it; a stream on it breaks, client resumes by the existing resume route; ECS replaces it |
| All Kong fails | no answer AND no query embedding, since `/llm/embeddings` is in Kong (DD06 6.5): passages only survives just for cached queries. So Kong is on the 99.9% path: min 2, alarm on healthy < 2. No direct-to-OpenAI bypass |
| Rate limit on /llm | `local`, per replica, loop guard only (PF:104, DD06 6.5) |

## 4 api and worker split with the scaling signal for open streams
- Three services from two images. api: command `api`. worker: same image, command `worker`. Each has its own role, security group and deploy (closes gap b, PF:95).
- api size: L1 2 x 1/2; L2/L3 2 x 4 tasks, peak 4 and 12, max 18 (V32:98). This reuses the v3.2 task-hours although Kong and worker left the task, so it is an upper bound.
- CPU check at L3: 50 q/s x 0.2 s = 10 vCPU busy; 12 x 2 = 24 vCPU = 42% (ESTIMATE). One zone lost: 6 x 2 = 12 vCPU = 83% (V32:99), tight until scale-out.
- Scaling signal: api publishes `open_streams` per task every 20 s; target tracking on the average, start target 40 (ESTIMATE; 615 / 12 = 51 at L3 peak). A second CPU 50% policy covers non-stream load; scale-out on either (inference). ALB request count is not used: a 30 s stream counts as one request (PF:69). No built-in open-stream signal is confirmed (PF:126).
- Scheduled floor on working days stays (V32:101). No scale-in protection (blocks deploys, V32:101). Scale-in and deploy: deregistration 90 s, graceful shutdown, stopTimeout 120 s; longest turn 30 s.
- worker: 1 x 0.5/1 at L1, 2 at L2/L3 (ESTIMATE), no autoscaling; alarm on outbox age (V32:119).

## 5 Images: names, bases, promotion demo to prod by digest, retention
| Image | Used by | Base and rules |
|---|---|---|
| `fa-api` (arm64) | api, worker, run-task jobs | multi-stage python slim pinned by digest, non-root, read-only root (DF:130,134); ECS Exec then unavailable |
| `fa-kong` (arm64) | kong service, job sidecars | official Kong 3.9.5 Ubuntu pinned by digest, `USER kong`, writable /tmp and /var/run/kong volumes (DF:105,137), plugin + `kong.yml` template |
| SPA | not an image | zip by git sha in S3, copied to the CloudFront bucket |
- Build on `ubuntu-24.04-arm` (DF:154); actions pinned by SHA (DF:141); provenance default plus `sbom: true` (DF:142); ECR enhanced scan for OS and language (DF:138), about 20 images x $0.09 = $1.80/month (ESTIMATE; DF:140); ECR managed signing (DF:144); tags immutable, `sha-<git>`.
- Promotion: demo-account ECR replicates to prod-account ECR (set up before the first push; only new pushes, policies not copied, DF:151). `deploy-prod` takes the digests from the demo release report, checks both exist in prod ECR, deploys `repo@sha256`, then adds tag `prod-<sha>`. Same digest after replication is inference (DF:151): that check fails closed. Prod keeps its own copy because a free-plan account closes (DD14 14.4.1).
- Signature is checked in the deploy job, not by ECS (native Fargate check UNCONFIRMED, DF:147). Trade: a hand-registered task definition is not checked. A lifecycle hook (DF:145) is the later step.
- Retention replaces "keep 5" (can delete a needed image, DF:23): prod repo keeps the last 30 `prod-*` images and expires untagged after 14 days; demo repo keeps 30. No in-use protection exists (DF:153), so a weekly job fails if any digest of the last 3 task definition revisions is missing. Tag-prefix rule behaviour: inference, test with a lifecycle preview.
- kind loads the same digests or local builds; assumes an arm64 laptop (ASSUMPTION).
- Kubernetes-ready contract: config only from env vars, SIGTERM drains, `/healthz` + `/readyz`, logs to stdout, non-root, read-only root, no AWS SDK call needed to boot. `deploy/k8s/` holds one plain kustomize base (api, worker, kong, postgres, valkey, probes, securityContext, preStop, PDB). A non-blocking CI job runs it on kind with replayed LLM answers when those files or Dockerfiles change. Effort about 3 days (ESTIMATE). No Helm, no operator, no GitOps.

## 6 Rollback per object with an ESTIMATE of the time
| Object | Trigger | Steps | Time (ESTIMATE; documented times UNCONFIRMED, DF:159) | Cannot undo |
|---|---|---|---|---|
| api | breaker (min 3 failures, DF:168) or 5xx/TTFT alarm | automatic to last COMPLETED; else redeploy old revision | 5-10 min | DB writes |
| worker | breaker or outbox-age alarm (no LB health, DF:160) | as api | 5-10 min | jobs done |
| Kong image or config | breaker, `/llm` error alarm | old task definition (old digest) | 5-10 min; drain up to 2 min extra | `local` counters |
| SPA | smoke or manual | copy previous sha zip, invalidate `index.html` | 5 min | browser caches (DF:175) |
| DB schema | migration or data bug | expand-only, so roll the image back and leave the schema; data damage: PITR to a new instance, erasure replay, switch (V32:114,118) | 0 / 2 h | writes after the restore point, about 5 min RPO |
| Prompts, model ids | release gate or quality alarm | git revert, new image, same pipeline | 30 min | a model OpenAI shut down (DF:178) |
| Index generation | reindex-drill or recall drop | flip pointer back (DD14 14.8) | 1 min | documents only in the new generation |
| Secrets | auth errors | previous task definition points to the previous SSM name | 5-10 min | a revoked key |
| Terraform | plan or apply fault | revert commit, apply | 10-30 min | deleted data |
- Old task definitions read CURRENT secret values (DF:171): hence a new parameter name per rotation.
- First prod deploy has nothing to return to (DF:159): deploy a baseline and pass `/readyz` and a smoke test before DNS points at prod.
- The breaker covers ECS deployments only, not SPA, schema or index (DF:190). Deploy order: migration, kong, api, worker, SPA; reverse for rollback.

## 7 Demo profile: cost, create and destroy time
- Same Terraform modules, smaller: task A [api | worker | valkey] 1 vCPU/2 GB (as today) and service kong 1 x 0.5/1 behind the internal ALB, so the new Kong path is what gets certified. Public subnets with public IPs, no NAT, RDS micro single-AZ. Demo does NOT test private subnets, NAT, or separate api/worker roles.
- Cost per 160 h: about $22.3 today (V32:178) + Kong 160 x $0.01975 = 3.16 + internal ALB 160 x $0.0225 = 3.60 + 1 IPv4 160 x $0.005 = 0.80 = **about $29.9** (ESTIMATE, LCU excluded). Just under the $30 envelope (DD14 14.7). A NAT per zone would add 160 x 2 x $0.045 = $14.40.
- Create: <= 60 min cap; +3 to 5 min for one service and one ALB (ESTIMATE). Destroy: today 20-25 min against the 25 cap (DD14 14.6, ESTIMATE); kong and internal ALB are destroyed in parallel with app, but the margin is thin: measure in the first skeleton.
- ECS/Fargate on the free plan is UNCONFIRMED (PF:118). kind: $0 AWS.

## 8 Platform cost at L1/L2/L3 with the arithmetic from the unit prices in platform-facts.md
Fargate ARM $0.03238/vCPU-h, $0.00356/GB-h (PF:21): 0.5/1 = $0.01975/h, 1/2 = $0.0395, 2/4 = $0.0790. Task-hours from PF:42; Kong and worker hours ESTIMATE. 730 h.
| Part (USD/month) | L1 | L2 | L3 |
|---|---|---|---|
| api | 1,460 h x .0395 = 57.67 | 1,988 x .079 = 157.05 | 4,100 x .079 = 323.90 |
| kong | 1,460 x .01975 = 28.84 | 1,460 x .0395 = 57.67 | 2,190 x .0395 = 86.51 |
| worker | 730 x .01975 = 14.42 | 1,460 x .01975 = 28.84 | 28.84 |
| public ALB + 2 IPv4 (PF:43) | 23.73 | 23.73 | 23.73 |
| internal ALB 730 x .0225 | 16.43 | 16.43 | 16.43 |
| 2 NAT + 2 IPv4 (PF:43) | 73.00 | 73.00 | 73.00 |
| **Platform** | **214.09** | **356.72** | **552.41** |
- Excluded, as in PF:55: LCU, NAT data, logs, data stores, jobs, second environment. NAT data ESTIMATE at 150 KB/question (ASSUMPTION) and 0.198/1.98/9.9 M questions (V32:168 divided by 4.3k x $1/M): 30/297/1,485 GB x $0.045 = $1.34/13.37/66.83.
- Against PF:47-50: A (today) 88.70/190.72/368.13; B 154.40/253.78/420.63; C EKS Fargate 290.83/417.39/635.32; D Auto Mode 303.16/533.10/919.14. The split costs B + $59.69/102.94/131.78. C and D there are unsplit, so EKS with the same split would be higher (inference).
- Whole AWS bill = V32:166 - old Fargate - old IPv4 + new Fargate (incl. jobs 1.58) + 14.60 IPv4 + 65.70 NAT hours + 16.43: L1 232.38-59.25-14.60+102.51+96.73 = **357.77**; L2 535.31-158.63-17.24+245.14+96.73 = **701.31**; L3 1,260.77-325.48-27.80+440.83+96.73 = **1,445.05**. Total with OpenAI and Langfuse (V32:174) + 125.39/166.00/184.28 = 2,252 / 19,443 / 94,364. Platform is under 10% of the total at L1 and under 1% at L3.
- Operating burden: 3 services, 2 ALBs, 2 images; no cluster version, no add-ons. kind upkeep about 0.5 day/month (ESTIMATE).

## 9 The three strongest arguments FOR and the three strongest AGAINST this proposal
FOR
1. One person builds and is on call (FR:18): no cluster upgrades or add-ons (14 + 12 month version clock, PF:88), with breaker, blue/green and canary available with no add-on (PF:79). Named teams moved back to ECS over maintenance (AD:28).
2. It fixes the real gaps (public task IPs, shared role and scaling, user traffic on Kong) without EKS (PF:94-95), for $77/$61/$83 less than EKS Fargate even with C unsplit, on ARM, which EKS Fargate lacks (PF:37).
3. The move to Kubernetes stays cheap: same images by digest, probes and drain already exercised on kind, and edge logic lives in the api, not in AWS-only features.
AGAINST
1. It is not what Keshav asked for and not production Kubernetes: kind teaches objects, not IAM, load balancer controller, node scaling or upgrades. Job postings for platform roles often ask for it (AD:74, weak evidence).
2. Two deploy descriptions (Terraform task definitions, kustomize). The non-gating one will drift.
3. ECS lacks NetworkPolicy, PDB, preStop and KEDA equivalents (PF:71-77); a later move to EKS redoes IaC, IAM and rollback.

## 10 Measurable triggers that would prove it wrong, and the migration path away
Triggers (any one reopens the decision; review quarterly):
- A written customer or audit requirement for pod-level network policy or a Kubernetes platform.
- More than 8 deployable services, or a second person who owns the platform (ASSUMPTION thresholds).
- A needed workload that Fargate cannot run (DaemonSet-style agent, GPU). Self-hosted models are out of scope today (FR:32).
- After 3 load tests, `open_streams` scaling cannot hold p95 TTFT <= 3.5 s (V32:119) at 1.5x peak.
- 2 or more failed automatic rollbacks, or deploy + rollback over 15 min, in a quarter.
- The goal becomes hands-on EKS skill for the job search: then run a time-boxed EKS demo as a learning repo, outside the release path.
- The kind job is red for more than 30 days: the "ready" claim is false; fix or delete it.
Migration (ESTIMATE 3-5 weeks, one person): EKS overlay on the kustomize base; Terraform cluster, IAM (Pod Identity, not on EKS Fargate, PF:84), load balancer controller; same digests; RDS, Valkey, ECR, CloudFront unchanged; run both and move the CloudFront origin or ALB weight 10/50/100; keep ECS 2 weeks for rollback.
Makes harder later: Kubernetes ecosystem tools (PF:97), Gateway API / Kong Operator (PF:106), mesh-style policy.
Risks to test first: SSE through CloudFront + 2 ALB hops; Kong drain on ECS; digest equality after replication; destroy within 25 min.
