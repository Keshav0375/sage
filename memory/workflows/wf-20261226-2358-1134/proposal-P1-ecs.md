# Proposal P1: ECS Fargate ARM, services api, kong, worker (lens: SIMPLICITY)
Sources: DF=design-frame.md; PF=r6/platform-facts.md; DL=r6/delivery-facts.md (section); V=r5/decision-v3.2.md (section); 06/08/14=deep-dive files. "PF price" = PF unit price table.
Load (DF): L1/L2/L3 = 1/10/50 QPS, 12/123/615 open streams (ASSUMPTION); 99.5% full, 99.9% answer or passages; RPO 5 min; one builder.

## 1 Topology (diagram in text, subnets, security groups, NAT)
```
user -> CloudFront (+WAF, header Function) -> public ALB [public subnets, 2 zones]
   -> api service   [private app subnets] --> internal ALB [private app] -> kong service [private app] -> NAT -> OpenAI
      worker service [private app] ---------^
      run-task jobs  [private app]  task = [kong sidecar | job] -> NAT -> OpenAI
   api, worker, jobs -> RDS PG17 Multi-AZ, ElastiCache Valkey [private data subnets]
```
| SG | inbound | outbound |
|---|---|---|
| alb-pub | 443 from CloudFront prefix list; secret header rule (14.4) | api:8000 |
| api | 8000 from alb-pub | alb-int:443, rds 5432, valkey, 443 (AWS APIs, Langfuse) |
| worker, jobs | none | as api |
| alb-int | 443 from api, worker, jobs | kong:8000, kong:8100 |
| kong | 8000 and 8100 (status) from alb-int only | 443 |
| rds, valkey | from api, worker, jobs only (Kong has no data access) | none |
- One NAT gateway per zone (2), S3 gateway endpoint, no interface endpoints (NAT carries ECR API, SSM, Logs). No task has a public IP. This is PF row B.
- One IAM task role per service (roles are per task, never per container: PF section 3). Kong's role has no S3 or data grants; only the Kong execution role reads the OpenAI key parameter.

## 2 Request path and an owner for each of the 10 edge jobs
Turn: CloudFront -> public ALB -> api (token check, limits, budget) -> internal ALB -> Kong /llm/* -> OpenAI; SSE returns the same way. Users never reach Kong. Kong's /v1/* routes, size limit and transformer are deleted. Owners (DL section 1):
| # | job | owner | second layer |
|---|---|---|---|
| 1 | path allowlist, 404 | public ALB rules, default fixed 404 | FastAPI router |
| 2 | strip X-User-Id, X-Tenant-Id, X-Forwarded-User | CloudFront viewer-request Function (ALB cannot strip: DF) | api takes identity from the token only |
| 3 | strip inbound X-FA-* | same Function | api middleware drops them |
| 4 | 16 KB body on /v1/* | api: Starlette max_body_size (>=1.6.0) | WAF size rule, oversize handling Match (default Continue never blocks) |
| 5 | fuse 600/600/1,200 per min per task | api in-process counter | WAF per-IP rate rule |
| 6 | X-Request-Id | api middleware | ALB and CloudFront ids |
| 7 | SSE, no buffering | api `: ping` 15 s; public ALB idle 300 s (08 8.6) | CloudFront timeout 30 s between packets; live smoke (SSE statement UNCONFIRMED) |
| 8 | access log whitelist | api structured log | WAF redaction; ALB access logs stay off (they log the full URL) |
| 9 | /healthz, /readyz | public ALB rule and health check -> api | none |
| 10 | /llm/* not reachable from internet | SGs: the public ALB has no Kong target; kong SG takes alb-int only | key-auth, ALB default 404 |
- Use pure ASGI middleware, not BaseHTTPMiddleware (open Starlette issue, DL section 1).
- Kong ip-restriction moves from loopback to the private app subnet CIDRs (it sees the internal ALB address).

## 3 Kong as internal service: discovery for api, worker AND one-off jobs, stream timeouts, replicas, scaling, health, config change, key rotation, upgrade, failure
- **Discovery:** an internal ALB with one stable name (KONG_URL) for api and worker. Not Service Connect: 15 s default per-request timeout and no run-task support (DL section 2). Not Cloud Map DNS: the app would need its own health and retry logic.
- **Jobs:** ingest and eval-probe keep today's Kong sidecar from the same image (06 6.5), on localhost. So each keeps its own OpenAI project key (ADR-067) and bulk ingest never loads serving Kong. Migrate and drills need no Kong; one that does uses KONG_URL.
- **Timeouts:** internal ALB idle 120 s (turn deadline 60 s, V section 3); Kong read_timeout 60 s is between two reads (DL section 2); retries 0; response_buffering off on streams. TLS to the ALB with an ACM certificate on the prod domain (price not in evidence, ASSUMPTION 0); ALB to Kong is HTTP inside the VPC.
- **Replicas:** 2, one per zone: 0.5 vCPU/1 GB at L1 and L2, 1 vCPU/2 GB at L3 (ASSUMPTION; Kong CPU per stream is not measured). Max 6, target tracking CPU 50%. The `local` loop-guard limit is per replica.
- **Health:** status_listen 0.0.0.0:8100; ALB checks /status/ready (200 only with a valid config). ECS replaces unhealthy tasks; circuit breaker on.
- **Config change:** kong.yml baked in the image; CI `kong config parse` on each rendered variant; rolling 100%/200%. No /config pushes, admin API off.
- **Provider key rotation** (only the env vault in OSS): create new OpenAI key, write SSM, force a new deployment, wait until steady, revoke the old key.
- **Consumer key rotation:** kong.yml holds current and next key-auth credentials; deploy Kong, then api and worker, then remove the old one.
- **Upgrade:** new base digest, kong config parse, demo gate, prod rolling. `kong quit` drain default is 10 s, so set the quit timeout to 90 s (mechanism with ECS STOPSIGNAL UNCONFIRMED) and stopTimeout 120 s; test one deploy during open streams. 3.9 OSS end of life is UNCONFIRMED.
- **Failure:** one task lost: the ALB removes it; its open streams break and the client gets an error. All lost: api breaker opens, cached answers still serve. Passages-only needs the query embedding through Kong, so it works only if retrieval has a lexical-only path (UNCONFIRMED, see Questions). No bypass to OpenAI.

## 4 api and worker split with the scaling signal for open streams
- One api image, two services; the worker runs a different command. Separate roles: api reads S3 silver; worker keeps the write grants (08 8.3).
- **api:** 2 x 1 vCPU/2 GB at L1; 2 x 2/4 off-peak, peak 4 at L2; peak 12 (max 18) at L3 (V section 3, sizes kept although Kong leaves the task: conservative).
- **Signal:** each api process publishes `open_streams` once a minute (EMF log line); target tracking on the per-task average, 50 per 2 vCPU task (ESTIMATE: 615/12 = 51), plus CPU 50% and the scheduled floor. ALB RequestCountPerTarget counts requests, not open streams (PF section 2). That two policies scale to the larger result is UNCONFIRMED.
- CPU check: 50 QPS x 0.2 s = 10 vCPU of 24 = 42% (ESTIMATE).
- **Drain:** deregistration 120 s, stopTimeout 120 s (Fargate maximum); longest turn 60 s fits.
- **worker:** 1 task 0.5/1 GB, no autoscaling; ECS replaces it. Outbox relay and retention already take an advisory lock (14.8.2), so 2 is safe if relay age alarms.
- Connection pools stay as V section 3 (api count unchanged) plus one worker pool of 10 (ASSUMPTION).

## 5 Images: names, bases, promotion demo to prod by digest, retention
| image | base (pinned by digest) | runs |
|---|---|---|
| fa-api | python slim, multi-stage, non-root user (ASSUMPTION over distroless: fewer surprises) | api, worker, migrate, jobs |
| fa-kong | official kong 3.9.5, USER kong; plus langfuse-tracer and kong.yml template | service and job sidecars |
- arm64 on `ubuntu-24.04-arm` runners; tag = git sha, immutable tags; task definitions name the digest.
- Read-only root filesystem with bind-mount volumes for /tmp and /var/run/kong; drop ALL capabilities (DL section 3).
- Scan: Trivy in CI (actions pinned by SHA) and ECR basic scan on push. Provenance default plus `sbom: true`. No signature verification: the ECS hook is a Lambda and skips run-task jobs (DL section 3).
- **Promotion:** deploy-prod (manual approval, OIDC) copies the digest that passed the demo gate from demo ECR to prod ECR with a registry copy tool, then fails unless the prod digest is equal (copy-by-digest UNCONFIRMED). No rebuild. SPA: the same built files, to `releases/<sha>/`.
- **Retention:** remove "keep 5" (it can delete a rollback image). Prod repos: expire untagged only; they hold only promoted images. Demo repos: keep 50. Cost ESTIMATE: 200 releases x 0.5 GB x $0.10 = $10/month upper bound.

## 6 Rollback per object with an ESTIMATE of the time
Times are ESTIMATE, none measured (DL section 4); rehearse each before launch.
| object | trigger -> steps | time | cannot undo |
|---|---|---|---|
| api | breaker or alarm, automatic; manual: update service to previous task definition | 5-8 min | DB writes |
| worker | breaker or outbox-age alarm -> previous task definition | 3-5 min | jobs done |
| Kong image | breaker or 5xx alarm -> previous task definition | 3-5 min | broken streams |
| Kong config | same as image (baked) | 3-5 min | rate counters |
| SPA | copy previous `releases/<sha>/`, invalidate | 5-10 min | browser caches |
| schema | expand-only, so roll code back; bad data: PITR to a new instance, erasure replay | 0 min / 2 h | writes after the restore point |
| prompts, model ids | git revert, gate, deploy | 30-60 min | a model OpenAI shut down |
| index generation | flip the pointer back | under 5 min | after generation 1 is deleted; documents only in generation 2 |
- Order: Kong deploys first and stays compatible with the previous api; roll back in reverse.
- Old task definitions read current SSM values: a rollback does not restore a secret or parameter. So never revoke a key until the new deployment is steady, and keep non-secret settings in the task definition.
- A first ECS deployment has nothing to roll back to: deploy and prove one good version of each service before CloudFront points at it.

## 7 Demo profile: cost, create and destroy time
- Demo stays one task [kong | api | worker | valkey], public subnet, no NAT, no internal ALB, one zone (14.4). Same two images; only env differs (KONG_URL=localhost, ip-restriction loopback). The new edge code (section 2) runs in demo too.
- Cost about $22.3 of AWS per 160 h (ESTIMATE, ADR-052 via V section 4): unchanged. Free-plan allowance for Fargate is UNCONFIRMED (PF section 5).
- Create <= 60 min, destroy <= 25 min: targets from DF, not measured.
- The demo does not prove the split, NAT or the internal ALB. Prod covers it: post-deploy smoke (one streamed turn) and the load test before each step (14.8.1).

## 8 Platform cost at L1/L2/L3 with the arithmetic from the unit prices in platform-facts.md
USD a month, 730 h, prod only. Rates (PF price): 1/2 = 0.03238 + 2 x 0.00356 = 0.0395/h; 2/4 = 0.0790; 0.5/1 = 0.01975. Task-hours from V section 3-4. All ESTIMATE.
| line | arithmetic | L1 | L2 | L3 |
|---|---|---|---|---|
| api | 1,460 x .0395; 1,988 x .079; 4,100 x .079 | 57.67 | 157.05 | 323.90 |
| kong | 1,460 h x .01975; same; 1,460 h x .0395 | 28.84 | 28.84 | 57.67 |
| worker | 730 x .01975 | 14.42 | 14.42 | 14.42 |
| jobs | 20 h x .079 (V) | 1.58 | 1.58 | 1.58 |
| public ALB | 730 x .0225 + (0.5/2/8 LCU) x 730 x .008 | 19.35 | 28.11 | 63.15 |
| internal ALB | same, LCU assumed equal | 19.35 | 28.11 | 63.15 |
| ALB IPv4 | 2 x 730 x .005 | 7.30 | 7.30 | 7.30 |
| NAT + its IPv4 | 2 x 730 x .045 + 2 x 730 x .005 | 73.00 | 73.00 | 73.00 |
| NAT data | 100 KB/question (ASSUMPTION): 19.8/198/990 GB x .045 | 0.89 | 8.91 | 44.55 |
| **platform** | | **222.40** | **347.32** | **648.72** |
- Today's same lines (V: Fargate + IPv4 + ALB): 93.20 / 203.98 / 416.43. Increase +129 / +143 / +232.
- AWS subtotal becomes 232.38 - 93.20 + 222.40 = 361.58; 535.31 - 203.98 + 347.32 = 678.65; 1,260.77 - 416.43 + 648.72 = 1,493.06. OpenAI is over 90% of the total bill (V section 4).
- Like for like (PF row B, one task shape, no internal ALB): 154.40 / 253.78 / 420.63. EKS rows C: 290.83 / 417.39 / 635.32; D: 303.16 / 533.10 / 919.14. Rows C and D assume no separate Kong service or internal ALB, so do not compare them with 222/347/649 directly.
- Not priced: logs, ECR, ACM, Spot, Savings Plans, cross-zone data.

## 9 The three strongest arguments FOR and the three strongest AGAINST this proposal
FOR
1. Least to operate for one person: no control plane fee, versions, nodes or add-ons to upgrade (PF sections 1, 3). Rollback on failed deploys is built in; a plain Kubernetes Deployment has none (PF section 2).
2. It closes both gaps without EKS: no public task IPs, and separate role, network and scale for api, Kong and worker (PF section 3, "Current gaps").
3. Smallest change from the binding design: same Terraform, images, ARM, ALB, drills. ARM stays, which EKS Fargate cannot give (PF section 1).
AGAINST
1. Keshav prefers Kubernetes; job postings for platform roles ask for it often (weak evidence), and ECS skills and config do not transfer (adoption.md Q4). Figma and Duolingo moved off ECS for ecosystem, at far larger size.
2. The split costs +$129 to +$232 a month and adds an ALB hop and a Kong single dependency; on one task, localhost was cheaper and simpler.
3. Demo and prod differ in shape, and weaker primitives: no PodDisruptionBudget, preStop, NetworkPolicy or KEDA; the stream signal is our own code.
"Every production team uses Kubernetes" is not supported: named firms run ECS; the 82% figure is container users in a cloud-native survey (adoption.md Q1-Q2).

## 10 Measurable triggers that would prove it wrong, and the migration path away
Capacity (before launch and at each step, 14.8.1):
- Internal hop adds > 20 ms p95, or breaks streams in > 0.1% of turns outside deploys.
- Open streams per api task > 80 for 5 min more than twice a month despite the scaling signal.
- A rollback rehearsal of api or Kong takes > 15 min.
Platform (review each quarter):
- Need for an operator or chart that ECS cannot run (self-hosted model or StatefulSet; today out of scope).
- More than 8 long-running services, or a second engineer on call who already runs EKS (ASSUMPTION thresholds).
- A customer contract requires Kubernetes or pod-level network policy.
Migration to EKS Auto Mode (ARM): images, RDS, Valkey, Cognito, CloudFront and SSM stay. Add a cluster in the same private subnets, Helm charts for the 3 services and jobs, Pod Identity roles, HPA/KEDA on the same `open_streams` value; register pods behind a second ALB target group and shift weight, Kong first; keep ECS for rollback for 2 weeks, then delete. Effort 2-4 weeks for one person (ESTIMATE, weak).
Cheaper way back: if the split is not worth its cost, return Kong to a sidecar (one variable, KONG_URL).

## Questions (conservative choice taken)
1. Is there a lexical-only retrieval path when Kong or OpenAI is down? ASSUMPTION: not guaranteed; add it or accept that 99.9% does not cover loss of both Kong tasks.
2. Accept a one-task demo that does not exercise the split? ASSUMPTION: yes.
3. Is +$73 NAT acceptable to remove public task IPs? ASSUMPTION: yes, real money (DF).
