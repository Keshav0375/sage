# Decision v3.3: platform, request path, Kong, images, rollback (2026-12-27)

Status: DECIDED by the boss, 2026-12-27 (workflow wf-20261226-2358-1134, rulings R1-R15). Skeptic af27a611b777a8903: 27 findings, all applied. The boss then changed R8 and closed two K6 gaps (section 12). Nothing is measured.

Source keys (paths from `sage/`; `W` = `memory/workflows/wf-20261226-2358-1134`, `C` = `context/finadvisor`):
`[R n]` = `W/rulings-v3.3.md`. `[K n]` = `W/frame.md`. `[P1 §n]`, `[P2 §n]`, `[P3 §n]` = `W/proposal-P1-ecs.md`, `-P2-eks.md`, `-P3-middle.md`.
`[PF §n]`, `[DF §n]`, `[AD]`, `[RAG]` = `C/library/research/r6/{platform-facts,delivery-facts,adoption,rag-on-aws}.md`.
`[V32 §n]` = `C/library/research/r5/decision-v3.2.md`. `[DD nn]` = `C/arch/deep-dive/nn-*.md`. ADR = `C/arch/decision-logs.md`.
A number without a source is marked ESTIMATE or ASSUMPTION. UNCONFIRMED = no source found.

Load steps (ASSUMPTION, [V32 §4]): L1 / L2 / L3 = 1 / 10 / 50 questions per second at peak, 12 / 123 / 615 open streams.

## 1. Platform: ECS Fargate ARM (R1, R2)

Covers K5, K6.

**Decision.** ECS Fargate on ARM, in demo and prod. Production runs three services (`api`, `kong`, `worker`), not one [R1; P3 §1].

Why:
- One person builds the system and is the only person on call [V32; `W/design-frame.md`]. No cluster upgrades and no add-ons (EKS: 14 months standard support plus 12 extended, [PF §3]).
- Both security gaps close on ECS: no public IP on tasks, and a role, security group and scaling policy per service [PF §3 current gaps].
- Automatic rollback needs no add-on: circuit breaker and alarm rollback [PF §2].
- ARM. EKS Fargate is x86 only [PF §1].
- Less cost: platform lines $214 / $357 / $552 a month against $291 / $417 / $635 for unsplit EKS Fargate [P3 §8; PF §1 row C] (ESTIMATE; platform lines without LCU, NAT data and jobs, so both sides compare; L3 at 12 api tasks).

**Strongest case against** [P2 §9; PF §2-3]:
- One mechanism for every internal call. Services and one-off Jobs reach Kong by one DNS name. ECS needs an internal ALB and job sidecars instead.
- Controls with no documented ECS equivalent: NetworkPolicy (EKS on EC2 or Auto Mode nodes, not on EKS Fargate), PodDisruptionBudget, hard zone spread, `preStop`, KEDA event scalers. Drain is not capped at 120 s. Admission control can also check Jobs.
- Skill and portability. 82% of container users in the CNCF survey run Kubernetes in production; the sample leans cloud-native and is not all organizations [AD Q1]. Job postings ask for it mostly in SRE and DevOps roles (vendor data, weak) [AD; P2 §9].
- Cost does not decide this. The whole platform is at most about 10% of the L1 bill; the difference to EKS is about 3% (ESTIMATE: $77 of the L1 total) [R1].
- "Every organization uses Kubernetes" is not true: named companies run production on ECS, and others moved to Kubernetes [AD Q1-Q2].

**Keshav prefers Kubernetes.** Its learning and job value was weighed. It lost against operating work for one on-call person and against the load, which fits ECS (12 tasks at the L3 peak, ESTIMATE [V32 §3]). The `kind` job below teaches Kubernetes objects. It does not teach EKS IAM, load balancer control, node scaling or upgrades.

**What would flip the choice** (any one reopens it; review each quarter) [P3 §10]:
- A customer or audit needs pod-level network policy or a Kubernetes platform.
- More than 8 deployable services, or a second person who owns the platform (ASSUMPTION).
- A needed workload that Fargate cannot run (DaemonSet-style agent, GPU).
- After 3 load tests, `open_streams` scaling cannot hold p95 TTFT <= 3.5 s at 1.5x peak.
- 2 or more failed automatic rollbacks in a quarter, or deploy plus rollback over 15 min.
- Keshav decides that hands-on EKS skill is a goal of its own. Then: a time-boxed EKS demo as a learning repo, outside the release path.

The way to EKS later is an estimated 3 to 5 weeks for one person (ESTIMATE, [P3 §10]): an EKS overlay on the kustomize base, new IAM and load balancer setup, the same image digests and data stores.

**Kubernetes as code (R2).** `deploy/k8s/` holds one plain kustomize base: `api`, `worker`, `kong`, `postgres`, `valkey`. CI runs it on a local `kind` cluster. It is not in the release path and gates no merge of product code. It is the last ticket of E7 or E8 and blocks nothing. If the job is red for 30 days, fix it or delete it [R2]. No Helm, no operator, no GitOps. Effort about 3 days, upkeep about 0.5 day a month (ESTIMATE, [P3 §5, §8]).

**ADRs.** Changes ADR-040 (it compared GCP, ECS and Lambda, never ECS with EKS; the one-service, public-subnet prod shape goes) and ADR-059 (prod topology). Keeps ADR-052 (delivery) and the build order of ADR-053; ADR-070 amends ADR-053 (no edge proxy in the walking skeleton).

## 2. Request path (R3, R4)

Covers K1.

**Decision** [R3]:
```
user -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI
SPA: S3 behind CloudFront
```
No user request reaches Kong. Kong loses all `/v1/*` routes and serves `/llm/*` only. SSE returns on the same path.

**Prod network** [P3 §1]: public subnets hold the public ALB and one NAT gateway per zone (2 zones). Private app subnets hold the services, the jobs and the internal ALB. Private data subnets hold RDS and Valkey. S3 gateway endpoint. No task has a public IP. No interface endpoints ($14.60 a month each before data, and NAT is needed anyway [PF §1]).

| Security group | Inbound | Outbound |
|---|---|---|
| public ALB (idle 300 s; api keep-alive 305 s) | 443 from the CloudFront prefix list (secret header rule stays, [DD 14] 14.4) | api:8000 |
| api | 8000 from the public ALB | internal ALB:443 (demo 80), RDS 5432, Valkey 6379, 443 |
| worker and jobs | none | as api; ingest and eval-probe also 443 to OpenAI through their sidecar |
| internal ALB (idle 120 s; Kong keep-alive 125 s) | 443 (demo 80) from api, worker, jobs | Kong 8000 and 8100 |
| kong | 8000, 8100 from the internal ALB | 443 |
| RDS, Valkey | from api, worker, jobs | none |

**Edge jobs that Kong did** [R4; P3 §2; DF §1]:

| # | Job | Owner | Second layer or note |
|---|---|---|---|
| 1 | Path allowlist, 404 | public ALB path rules, default fixed 404 | FastAPI router |
| 2 | Strip `X-User-Id`, `X-Tenant-Id`, `X-Forwarded-User` | api middleware | identity comes from the token only |
| 3 | Strip inbound `X-FA-*` | api middleware; the api builds `/llm` headers from scratch | test: a forged `X-FA-Tenant-Hash` does not reach the tracer |
| 4 | 16 KB body limit on `/v1/*` | WAF size rule with oversize handling **Match** (Continue never blocks, [DF §1]) | Starlette `max_body_size` >= 1.6.0; FastAPI support UNCONFIRMED |
| 5 | Fuse: chat 600, resume 600, rest 1,200 per minute per task [DF §1] | api in-process counter; each process limits to the per-task value / `API_WORKERS` | WAF 2,000 per 5 min per IP [V32 §3], not precise |
| 6 | `X-Request-Id` | api middleware | requests that the edge blocks get none |
| 7 | SSE without buffering | api sends `: ping` every 15 s | CloudFront 30 s between packets, public ALB idle 300 s. AWS names no SSE support: test end to end |
| 8 | Access log whitelist | api structured log | CloudFront logging v2 field selection; ALB access log off (it logs the full URL) |
| 9 | `/healthz`, `/readyz` | public ALB rule to the api target group | ALB health check on the api |
| 10 | `/llm/*` not reachable from the internet | security groups: the public ALB has no Kong target, the Kong ALB is internal | `key-auth` stays; the loopback `ip-restriction` rule is removed |

Header removal is in the api as plain ASGI middleware, not in a CloudFront Function [R4]. Not `BaseHTTPMiddleware` (open Starlette issue, [DF §1]). The same code runs in compose, `kind`, demo and prod.

What is lost: the route and limit rules were in one Kong file. They are now split between Terraform (ALB, WAF) and api code, and local compose has no ALB or WAF [DF §1].

**ADRs.** Changes ADR-041 (Kong is no longer the edge), ADR-064 (the per-task fuse moves from Kong to the api; WAF and per-user limits stay; TLS to the origin stays) and ADR-045 ("Kong is edge hygiene only" no longer holds). Keeps ADR-042 (the api verifies the token), ADR-044 (SSE events and ping) and ADR-063 (resume and drain).

## 3. Kong as an internal service (R5, R6, R7, R14)

Covers K1, K2.

**Decision** [R5; P3 §3]:

| Topic | Design |
|---|---|
| Placement | own ECS service, private subnets, behind an internal ALB |
| Callers: api, worker, drills | `KONG_LLM_BASE_URL` = `https://<internal name>/llm` (demo `http://`, listener HTTP :80). Prod: HTTPS listener with a certificate for our domain. ALB to Kong is HTTP inside the VPC (ASSUMPTION: acceptable). Demo: HTTP inside the VPC, because the demo has no domain. This is an accepted difference |
| Callers: ingest, eval-probe | keep a Kong sidecar (same image) with their own OpenAI project key, so ingest cannot starve chat (ADR-067) |
| Callers: migrate | none needed |
| Not used | Service Connect: 15 s default per-request timeout (0 turns it off), no `run-task`, TLS needs AWS Private CA (price not in evidence). Cloud Map: the app must retry itself [DF §2] |
| Stream timeouts | internal ALB idle 120 s; Kong service read and write 65,000 ms; retries 0; `response_buffering=false`; `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s` so Kong closes idle connections after the ALB does (the Kong 3.9.5 default is not checked); the api deadline of 60 s is the real limit |
| Replicas | L1 2 x 0.5 vCPU/1 GB; L2 2 x 1/2; L3 min 2, about 3 on average, max 6 x 1/2; spread over 2 zones (sizes ESTIMATE; load test decides) |
| Scaling | target tracking on CPU 50% (ESTIMATE) |
| Health | ALB check on port 8100 `/status/ready` (503 without a valid config); `KONG_STATUS_LISTEN=0.0.0.0:8100`; admin API off |
| Drain | deregistration 90 s; the entrypoint turns SIGTERM into `kong quit` with a 90 s timeout; `stopTimeout` 120 s (Fargate maximum). Whether ECS honours `STOPSIGNAL` is UNCONFIRMED |
| Config change | `kong.yml` is in the image; `kong config parse` in CI; new digest, rolling 100% / 200% with circuit breaker and alarms. No `/config` push |
| Upgrade | bump the base digest within 3.9.x, demo gate, rolling deploy; rollback = previous task definition |
| Rate limit on `/llm` | `local`, per replica, loop guard only. `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` per route on the `kong` service (ESTIMATE; the 600 default would answer 429 at about 1,000-2,250 calls a minute per route per replica) |

**Key rotation (R7).**
- OpenAI key: write the new key under a **new** SSM parameter name (for example `.../openai/v2`), register a new task definition, start new tasks, verify. An old task definition reads the current value of its parameter, so it still reads its old key.
- Revoke the old key only after the 7-day rollback window (ASSUMPTION, [R7]).
- A leaked key is revoked at once. Then old revisions no longer work, and that is accepted.
- Consumer key (`KONG_LLM_API_KEY`): Kong accepts two credentials for one consumer; deploy Kong, then the callers, then remove the old one. New parameter name too (inference; test in compose).
- A new key needs new tasks, because only the `env` vault is in Kong OSS [DF §2].

**Failure.**
- One task fails: the ALB removes it. A stream on it breaks; the client uses the existing resume route. ECS replaces the task.
- All Kong tasks fail: no generated answer and no query embedding. **Every question gets passages only** (full-text search, `retrieval_degraded`), not only questions whose embedding is cached. Exact answer-cache hits are still served. Ingest jobs use their sidecar and are not affected.
- So Kong is on the 99.5% full-answer path, not on the 99.9% "answer or passages" path. Keep minimum 2 tasks and an alarm on healthy < 2. No direct call to OpenAI that bypasses Kong.

### Check of R6 against the design

R6 corrects P1, P2 and P3. P3 §3 says "passages only survives just for cached queries". `C/arch/deep-dive/07-scaling-failure-modes-and-recovery.md` section 7.0 says:
- line 18: "OpenAI fully down (answer, degrade, rerank and embeddings together) | errors and stage timeouts on every `/llm/*` call | FTS only with OR words, retrieval-only passages ($0); `retrieval_degraded`. One vendor serves all four"
- line 19: "Kong `/llm/*` fails (now on every model call; a plugin bug also hits ingest) | call errors | same result as OpenAI down; there is no direct path (D29); ingest job stays `queued`. If the whole Kong container is down, the `/v1/*` edge is down too"

**Result: the design supports R6.** DD 12 (12.12) and DD 02 (2.2) say the same. Two differences to carry into the change list:
1. The last sentence of line 19 ("the `/v1/*` edge is down too") becomes false under R3.
2. The code does not do this yet. `FinAdvisor/backend/src/retrieval/retriever.py` has the full-text-only fallback, but its `websearch_to_tsquery('simple', :query)` needs **every** word, so many natural questions would find nothing. The OR-word search is planned in ticket E2-T6 (`C/epic/E2-llm-gateway/tickets/E2-T6-openai-embeddings-through-kong.md`, line 29). Until it is merged, do not count on passages only. No chat route exists yet either.

**Kong OSS risk (R14).** Latest OSS release is 3.9.5 (2026-11-19). No statement of support for OSS 3.9 was found [PF §4]. Act when one of these happens: a critical CVE in Kong OSS with no fix for 30 days, or no OSS release for 12 months. Way out: another gateway behind the same `/llm/*` contract. Only `llm_gateway` and the `fa-kong` image change. The `langfuse-tracer` plugin would have to be written again for the new gateway (inference).

**ADRs.** Changes ADR-054 (Kong becomes a separate internal service; every model call still goes through it) and ADR-041 (the edge role ends). Keeps ADR-043 and ADR-060 (model ladder, token control, no direct path), ADR-055 and ADR-056 (models), ADR-061 (no query vector means passages only) and ADR-067 (separate OpenAI projects).

## 4. api and worker split and scaling (R8)

**Decision** [R8; P3 §4]:
- Three services from two images. `api` and `worker` use `fa-api` with different commands. Each service has its own task role, execution role, security group and deploy. `api` reads S3; `worker` reads and writes S3; `kong` has no AWS API grants.
- api tasks: L1 1 vCPU/2 GB, floor 2; L2 and L3 2 vCPU/4 GB, peaks 4 and 12, max 18 (ESTIMATE, [V32 §3]).
- Scaling has three parts:
  1. Target tracking on `open_streams` per task. The api emits it with CloudWatch EMF, one value per minute. Target **60** per task for 2 vCPU tasks and **30** for 1 vCPU tasks (ESTIMATE). Each uvicorn process emits its own count, so the CloudWatch target is per process: per-task target / `API_WORKERS` (30 in both sizes, with `API_WORKERS` = vCPU count). The fuse is divided the same way. Test with `API_WORKERS=2`. The load test sets the final value.
  2. Target tracking on CPU 50% (ESTIMATE). Either policy can scale out.
  3. The scheduled floor on working days [V32 §3].
- ALB request count is not used: a 30 s stream counts as one request [PF §2].
- No scale-in protection (it blocks deploys). Deregistration: `api` target group 120 s (ADR-063, no ticket change), Kong 90 s; `stopTimeout` 120 s; longest turn about 30 s (ESTIMATE).
- worker: 1 x 0.5/1 at L1, 2 at L2 and L3 (ESTIMATE), no autoscaling; alarm on outbox age.

Arithmetic (ESTIMATE):
- CPU at L3: 50 q/s x 0.2 s = 10 vCPU busy; 12 tasks x 2 = 24 vCPU = 42%. One zone lost: 6 x 2 = 12 vCPU = 83%, tight until scale-out.
- Streams at L3: 615 / 12 = 51 per task, under the target of 60 (615 / 60 = 11 tasks). At 60 streams a 2 vCPU task runs at about 50% CPU (60 / 12.3 s x 0.2 s = 0.98 vCPU), so both signals agree. The load test settles the target.

**ADRs.** Changes ADR-059 and ADR-040 ("N equal tasks" becomes three services). Changes ADR-066 (one more scaling metric and a Kong health alarm; the ADR says 12 alarms). Keeps ADR-046 (outbox worker), ADR-058 (Valkey), ADR-062 (budget per tenant) and ADR-063 (resume, drain).

## 5. Docker images (R9)

Covers K3, K6.

**Decision** [R9; P3 §5; DF §3]:

| Image | Used by | Base and rules |
|---|---|---|
| `fa-api` (arm64) | api, worker, `run-task` jobs | multi-stage `python:3.12-slim` pinned by digest, non-root, read-only root (then ECS Exec does not work). `backend/Dockerfile` exists with pinned base and user 10001 |
| `fa-kong` (arm64) | kong service, job sidecars | official Kong 3.9.5 Ubuntu pinned by digest, `USER kong`, writable `/tmp` and `/var/run/kong` volumes, `langfuse-tracer` plugin and `kong.yml` template. New |
| SPA | not an image | zip by git sha in S3, copied to the CloudFront bucket. Cognito settings are build-time (`VITE_*`), so it is built per environment from the certified sha; prod keeps `releases/spa/<sha>.zip` in its persist bucket |

- **Build once.** arm64 runner, actions pinned by SHA, tags immutable (`sha-<git>`), deploy by `repo@sha256`.
- **Checks in CI:** Trivy and pip-audit (both jobs exist in `.github/workflows/ci.yml`; Trivy scans only the api image today, so E2-T2 adds a `kong/` build and `trivy image` scan of `fa-kong`). ECR **basic** scan on push. SBOM and provenance (`sbom: true`). Enhanced (Inspector) scan is not used.
- **Promotion:** at `deploy-prod`, copy the digest that passed the demo release gate from demo ECR to prod ECR. Fail if the digest in prod differs. Then the prod registry signs it (ECR managed signing) and the deploy job verifies the signature. No replication rule. Copy by digest keeping the same digest is UNCONFIRMED [DF §3], so the check fails closed. The `prod-<sha>` tag keeps the image in the retention set.
- The signature is checked in the deploy job, not by ECS. A task definition registered by hand is not checked. No manual registration is allowed (K6). A lifecycle hook is a later step.
- The deploy job needs read access to the demo repositories from the prod account (ASSUMPTION: an ECR repository policy, in Terraform).
- **Retention** replaces "keep 5" ([DD 14] 14.4), which can delete an image that a rollback or scale-out needs: prod keeps the last 30 `prod-*` images; demo keeps 30; untagged images expire after 14 days. ECR has no protection for images in use [DF §3]. Check the rules with a lifecycle preview.
- **Weekly job:** scan the deployed digests again, and fail if a digest of the last 3 task definition revisions is missing.

Prices: ECR storage $0.10 per GB-month [PF unit prices]. Basic scan price UNCONFIRMED [DF §3]. Neither is in section 9.

**ADRs.** Changes ADR-066 ("deploy the image that passed the demo gate" now means: copy, compare digest, sign, verify) and ADR-052 (the bootstrap ECR rule "keep 5"). Keeps ADR-040 (arm64, ECR), ADR-054 (plugin in the Kong image) and ADR-053 (build order).

## 6. Rollback (R10)

Covers K4.

**Decision** [R10; P3 §6]: rolling deploy (100% / 200%) with circuit breaker and alarm rollback stays (ADR-066). Times are ESTIMATE; documented times are UNCONFIRMED [DF §4].

| Object | Trigger | Steps | Time | Cannot undo |
|---|---|---|---|---|
| api | circuit breaker (at least 3 failures) or 5xx or TTFT alarm | automatic to the last COMPLETED deployment; else apply an older manifest | 5-10 min | database writes |
| worker | circuit breaker or outbox-age alarm (no load balancer health) | as api | 5-10 min | jobs already done |
| Kong image or config | circuit breaker or `/llm` error alarm (internal ALB `HTTPCode_Target_5XX_Count`, kong target group) | automatic; by hand: apply an older manifest | 5-10 min, drain up to 2 min more | `local` counters |
| SPA | smoke test or manual | copy the previous sha zip, invalidate `index.html` | 5 min | browser caches |
| Database schema | migration or data bug | expand-only migrations: roll back the image, keep the schema. Data damage: point-in-time restore to a new instance, erasure replay, switch | 0 / 2 h | writes after the restore point (RPO about 5 min) |
| Prompts, model ids | release gate or quality alarm | git revert, new image, same pipeline | 30 min | a model that OpenAI shut down |
| Index generation | reindex drill or recall drop | point the active pointer back (generation 1 is deleted only after verify) | 1 min | documents only in the new generation |
| Secrets | auth errors | revert the parameter name in git and apply (R7) | 5-10 min | a revoked key |
| Terraform | plan or apply fault | revert the commit, apply | 10-30 min | deleted data |

- **First prod deploy** has nothing to return to. Deploy a baseline, pass `/readyz` and a smoke test, and only then point DNS at prod [R10].
- **Order:** migration, kong, api, worker, SPA. Rollback in reverse: SPA, worker, api, kong. The workflow changes one service per apply, because one apply cannot keep an order. The migration stays (expand-only).
- The circuit breaker covers ECS deployments only. It does not cover the SPA, the schema or the index [DF §5].
- **Launch gate:** a rollback drill is part of the prod launch gate.
- Retention (section 5) keeps every image that these steps need.

**ADRs.** Keeps ADR-066 (rolling deploy, circuit breaker, alarm rollback) and adds to it: deploy order, baseline before DNS, drill. Keeps ADR-065 (restore and erasure replay), ADR-050 (release gate) and ADR-057 and ADR-044 (answer contract, rolled back with the image).

## 7. Demo profile (R11)

**Decision** [R11; P3 §7]:
- One task `[api | worker | valkey]`, 1 vCPU/2 GB, and a `kong` service (1 x 0.5/1) behind an internal ALB. So the demo tests the real Kong path.
- Public subnets with public IPs. No NAT. RDS micro, one zone. Internal ALB listener is HTTP (no domain).
- The demo does **not** test private subnets, NAT, TLS to the internal ALB, or separate api and worker roles. Prod covers them with the post-deploy smoke test and the load test.

| Cost per 160 h | Arithmetic | USD |
|---|---|---|
| Demo today (ADR-052, ESTIMATE, [V32 §4]) | - | 22.30 |
| Kong task | 160 h x $0.01975 [PF unit prices] | 3.16 |
| Internal ALB | 160 h x $0.0225 (LCU not counted) | 3.60 |
| One public IPv4 | 160 h x $0.005 | 0.80 |
| Third WAF rule (16 KB) | $1 a month x 160 / 730 h | 0.22 |
| **Total** | ESTIMATE | **30.08 (about 30.1)** |

- The envelope is about $30 ([DD 14] 14.7): $0.08 over (ESTIMATE). R11 says about $29.9, without the WAF rule.
- **Spend stop:** the `env-up` preflight stop rises from $22 ([DD 14] 14.9; 14.7 says "$20 of total ledger spend") to **$28**: $30 less one 10 h session at about $1.9 (ASSUMPTION). At 30.08 / 160 = $0.188 an hour, $28 is reached after about 149 h (ESTIMATE).
- Create <= 60 min: about 3-5 min more for one service and one ALB (ESTIMATE). Destroy <= 25 min: today 20-25 min (ESTIMATE, [DD 14] 14.6), so the margin is thin. Measure in the first skeleton.
- **Fallback:** if the 25 min destroy cap fails in the first skeleton, the demo uses a Kong sidecar in the one task: `[kong | api | worker | valkey]`, no internal ALB, about $22.3 [R11; P1 §7]. Then the demo no longer tests the internal ALB path.
- ECS and Fargate on the free plan: UNCONFIRMED [PF §5].

**ADRs.** Changes ADR-040 and ADR-059 (demo task shape and internal ALB). Amends ADR-052 (the layer-2 TTL reaper must stop all ECS services and delete all ALBs of the env; "$0.14 per hour" becomes about $0.19). Keeps the ADR-052 create and destroy targets, TTL, sweep and ADR-058 (Valkey container in demo).

## 8. RAG changes (R12)

Source: [RAG §5]. No change to the data model or retrieval path now.

| Id | Ruling | What it means |
|---|---|---|
| C1 | **Accept** | An eval job, per tenant: HNSW + RLS results against an exact scan for each firm (smallest tenant, strictest tier, past `as_of`), on a build with about 30% superseded rows. The partition trigger becomes "recall or p95 miss for any tenant", next to the chunk count. Fix order: iterative scan (set), partial index on current rows, exact scan for small tenants, LIST partitions. About $0 a month (ESTIMATE) |
| C2 | **Design text and trigger only, no build** | Silo option for a customer who needs hard isolation: its own RDS and KMS key; compute, Valkey and S3 stay shared. It needs a `shard_id` column on `tenants` (not there today) and connection routing, a copy of the PUBLIC corpus that receives every publish and erasure, and one migration run per silo. Trigger (ADR-002): CMEK or performance isolation required, real firm data, or more than 50 tenants. Cost at L1 size: $94.17 + $11.50 = $105.67 a month, plus $1 KMS, backup storage, CPU credits and alarms (ESTIMATE) |
| C3 | **Accept** | "The quote is real but the sentence is not supported" is its own offline failure class, report only. About $0.18 per 400 answers with `gpt-6-luna` (ESTIMATE). The release gate thresholds do not change |
| C4 | **Test arm only, no new ticket** | Language-aware text search config (EN, DE, FR) against `simple` in arm A1; arm A3 stays the next candidate. Adopt only on a win. No direct evidence |
| C5 | **Test arm only, no new ticket** | One extra retrieval after a gate refusal, as a flagged eval arm. No measured gain |

Not changed: no Bedrock Knowledge Bases, OpenSearch, S3 Vectors, GraphRAG, default agent loop or Lambda [RAG §6].

**ADRs.** Changes ADR-050 (adds C1 and the C3 failure class; C4 and C5 as arms) and ADR-049 (adds the silo text and its trigger; the one-cell design stays). Keeps ADR-046, ADR-056, ADR-057 and ADR-061.

## 9. Cost (R15)

All USD per month, us-east-1, on demand, 730 h. All quantities are ESTIMATE. Unit prices: [PF unit prices].
Fargate ARM $0.03238 per vCPU-h and $0.00356 per GB-h, so per task-hour: 0.5/1 = $0.01975; 1/2 = $0.0395; 2/4 = $0.0790.

### New platform lines

| Line | Arithmetic (L1; L2; L3) | L1 | L2 | L3 |
|---|---|---|---|---|
| api | 1,460 h x 0.0395; 1,988 h x 0.079; 4,100 h x 0.079 [P3 §8] | 57.67 | 157.05 | 323.90 |
| kong | 1,460 h x 0.01975; 1,460 h x 0.0395; 2,190 h x 0.0395 | 28.84 | 57.67 | 86.51 |
| worker | 730 h x 0.01975; 1,460 h x 0.01975; same | 14.42 | 28.84 | 28.84 |
| jobs | 20 h x 0.079 [V32 §4] | 1.58 | 1.58 | 1.58 |
| **Fargate** | | **102.51** | **245.14** | **440.83** |
| Public IPv4 | 4 x 730 x 0.005 (2 ALB, 2 NAT) | 14.60 | 14.60 | 14.60 |
| Public ALB hours | 730 x 0.0225 | 16.43 | 16.43 | 16.43 |
| Public ALB LCU | 0.5; 2; 8 LCU x 730 x 0.008 [V32 §4] | 2.92 | 11.68 | 46.72 |
| Internal ALB hours | 730 x 0.0225 | 16.43 | 16.43 | 16.43 |
| Internal ALB LCU | 0.5; 2; 8 LCU x 730 x 0.008 (ASSUMPTION: no more than the public ALB) | 2.92 | 11.68 | 46.72 |
| NAT hours | 2 x 730 x 0.045 | 65.70 | 65.70 | 65.70 |
| NAT data | 29.7; 297; 1,485 GB x 0.045 | 1.34 | 13.37 | 66.83 |
| **Platform total** | | **222.85** | **395.03** | **714.26** |

- NAT data: 150 KB per question (ASSUMPTION, [P3 §8]) x 198k; 1.98M; 9.9M questions a month [V32 §4].
- Internal ALB LCU check: the same 1,485 GB over 730 h is about 2 GB an hour at L3, about 2 LCU on bytes. 50 questions/s x 3 model calls = 150 new connections/s at worst, 6 LCU. So 8 LCU is an upper bound (ASSUMPTION: 1 LCU = 1 GB/h or 25 new connections/s; not in [PF]).

### v3.2 beside v3.3

| Line | v3.2 L1 | v3.3 L1 | v3.2 L2 | v3.3 L2 | v3.2 L3 | v3.3 L3 |
|---|---|---|---|---|---|---|
| Fargate | 59.25 | 102.51 | 158.63 | 245.14 | 325.48 | 440.83 |
| Public IPv4 | 14.60 | 14.60 | 17.24 | 14.60 | 27.80 | 14.60 |
| Public ALB (hours + LCU) | 19.35 | 19.35 | 28.11 | 28.11 | 63.15 | 63.15 |
| Internal ALB (hours + LCU) | 0 | 19.35 | 0 | 28.11 | 0 | 63.15 |
| NAT (hours + data) | 0 | 67.04 | 0 | 79.07 | 0 | 132.53 |
| Data stores, WAF, CloudFront, logs, Cognito (v3.3: +$1 third WAF rule) | 139.18 | 140.18 | 331.33 | 332.33 | 844.34 | 845.34 |
| **AWS subtotal** | **232.38** | **363.03** | **535.31** | **727.36** | **1,260.77** | **1,559.60** |
| OpenAI + Langfuse (unchanged, [V32 §4]) | 1,894.44 | 1,894.44 | 18,741.60 | 18,741.60 | 92,918.74 | 92,918.74 |
| **Total** | **2,126.82** | **2,257.47** | **19,276.91** | **19,468.96** | **94,179.51** | **94,478.34** |
| Change | | +130.65 | | +192.05 | | +298.83 |

- AWS check: v3.2 subtotal - v3.2 Fargate - v3.2 IPv4 + v3.3 Fargate + IPv4 + NAT + internal ALB. L1: 232.38 - 59.25 - 14.60 + 102.51 + 14.60 + 67.04 + 19.35 = 362.03, + 1 WAF rule = 363.03.
- These totals are higher than [P3 §8] (357.77 / 701.31 / 1,445.05) by NAT data and the internal ALB LCU, as R15 asks. P3 already held the public ALB LCU inside the v3.2 ALB line.
- Platform total as a share of the bill: 9.9% at L1, 2.0% at L2, 0.8% at L3.
- Not priced, as before: S3, Athena, ECR, SSM, SNS, cross-zone traffic, domain, Route 53 (also the name for the internal ALB), the new EMF metric and alarm, snapshots, tax.
- **Demo:** about $30.1 per 160 h (section 7), up from about $22.3. A NAT per zone in the demo would add 160 x 2 x $0.045 = $14.40, so the demo has none.

**ADRs.** Changes ADR-059 (its monthly cost in [DD 02] 2.5 takes the v3.3 column) and ADR-052 (demo cost envelope margin, section 7). Keeps ADR-051 and ADR-062 (spend guards) and ADR-060 (OpenAI stays the main cost).

## 10. Change list

For the next workflow. Nothing here is applied. Paths are under `C/`. Ticket keys are the new keys of `C/epic/ticket-renumber.md`.

### 10a. Arch files

| File and section | How it changes |
|---|---|
| `arch/architecture.md` 2 | Kong is on the full-answer path (99.5%), not the "answer or passages" path (section 3) |
| `arch/architecture.md` 3, 4 (Compute, Edge, Model egress) | three services; request path of section 2; `KONG_LLM_BASE_URL` is the internal ALB, not localhost; link ADR-068 to ADR-072 |
| `arch/architecture.md` 6 | "Kong is part of every model call ... not only the edge" drops the edge wording; S-K1 row drops the edge SSE part; add the R14 risk and the demo margin (section 7) |
| `arch/architecture.md` 8, 12, 13, 13.1 | security group chain (section 2); Kong alarms; deploy order and image promotion; L1 prod cost about $2,257 (section 9, ESTIMATE); demo about $30.1 |
| `arch/architecture-diagram.md` 1, 2, 5, 7, 9, 10, 11 | Kong appears once, behind the api; sources to redraw: `diagrams/big-picture.py`, `main-02`, `03`, `05`, `07`, `09`, `10`, `11`, `03-3-...`, `04-1-flow-1-...`, `14-142-...`; add the new deep-dive files to the nodes |
| `deep-dive/01` lines 48-61 | Kong-as-edge wording and compute shape |
| `deep-dive/02` 2.2, 2.5 | Kong availability row; cost takes the v3.3 column of section 9 |
| `deep-dive/03` 3 | user path ends at the api; Kong is inside |
| `deep-dive/04` 4.1, 4.2, 4.3, 4.5, 4.6, 4.11, 4.13 | WAF size rule; public ALB targets the api; Kong section rewritten (no `/v1/*`); api gains the edge middleware; three services |
| `deep-dive/04-1` 4.14 | flow 1 without edge Kong |
| `deep-dive/05` lines 85, 90, 113 | check only: ingest keeps its sidecar (R5), so the text should stand |
| `deep-dive/06` 6.1, 6.5, 6.6 | "behind Kong" goes; 6.5 = `/llm/*` only, no `ip-restriction`; `KONG_LLM_BASE_URL`, parameter names per rotation. Keep the 6.5 heading text: ticket `arch_refs` use its anchor |
| `deep-dive/07` 7.0 (lines 7-19, 39, task table) | line 19 "the `/v1/*` edge is down too" is false under R3; three services; scaling signal; Kong failure rows. The file is 307 lines (limit 250): move the superseded 7.1-7.6 to a history file |
| `deep-dive/08` 8.1, 8.3, 8.4, 8.6 | edge owners table (section 2); network and IAM per service; key rotation; 8.6 loses "Kong at the edge". Its anchor `#86-kong-at-the-edge-...` is in E4-T8, E6-T2, E6-T3, E6-T5, E6-T6, E7-T2, E7-T7: update those links with the heading |
| `deep-dive/09` 9.1, 9.2, 9.4 | ADOT per service; `open_streams` metric; access log owner is the api; prod alarms gain Kong healthy < 2 and `/llm` errors |
| `deep-dive/10` | close "ECS or EKS"; add the UNCONFIRMED items of sections 2-7 |
| `deep-dive/11` 11.4, 11.5 | NAT in prod, internal ALB, kind, image signing, GitHub Terraform provider |
| `deep-dive/12` lines 151, 189, 227; 12.12 | guardrail "Edge" row; `KONG_LLM_BASE_URL` default; last failure row drops the `/v1/*` sentence. The file is 283 lines (limit 250): split |
| `deep-dive/13` 13.4, 13.5 | C1 per-tenant eval job, C3 failure class, C4 and C5 arms |
| `deep-dive/14` 14.3, 14.4, 14.4.1, 14.5a, 14.6, 14.7, 14.8, 14.9 | ECR retention (replaces "keep 5"); prod network; two services in demo; spend stop $28 (14.5, 14.9); reaper covers all services and ALBs; deploy order; drift job |
| New `deep-dive/15-images-and-rollback.md` | sections 5 and 6 of this file |
| New `deep-dive/16-everything-as-code.md` | section 11 of this file |
| `arch/state.md`, `epic/plan.md` | status; section 10c and 10d |

### 10b. New ADRs

"Supersedes" replaces the named part. "Amends" changes it and keeps the rest.

| ADR | Title | Decision in one line | Supersedes / amends |
|---|---|---|---|
| ADR-068 | Platform: ECS Fargate ARM, not EKS | ECS in demo and prod, with the flip triggers of section 1 | amends ADR-040, ADR-059; keeps ADR-052, ADR-053 |
| ADR-069 | Kubernetes manifests outside the release path | one kustomize base run on kind in CI; red for 30 days = fix or delete | none (new) |
| ADR-070 | The api is the edge; Kong is internal only | section 2 path and edge-job owners | supersedes the edge-Kong part of ADR-041; amends ADR-064 (fuse moves to the api), ADR-045, ADR-053 (no edge proxy in the walking skeleton); keeps ADR-042, ADR-044, ADR-063 |
| ADR-071 | Kong as its own service behind an internal ALB | `/llm/*` only, sidecar for ingest and eval-probe, new SSM name per key rotation, R14 trigger | amends ADR-054, ADR-041; keeps ADR-043, ADR-055, ADR-056, ADR-060, ADR-061, ADR-067 |
| ADR-072 | Three services and scaling on open streams | `api`, `kong`, `worker`; `open_streams`, CPU 50% and a scheduled floor | amends ADR-040, ADR-059, ADR-066; keeps ADR-046, ADR-058, ADR-062, ADR-063 |
| ADR-073 | Images: build once, promote by digest, sign | `fa-api`, `fa-kong`; copy demo to prod, verify, keep 30 | amends ADR-066, ADR-052 ("keep 5"); keeps ADR-040, ADR-053, ADR-054 |
| ADR-074 | Rollback per object and deploy order | table of section 6; baseline before DNS; drill in the launch gate | amends ADR-066; keeps ADR-044, ADR-050, ADR-057, ADR-065 |
| ADR-075 | Demo runs the real Kong path | demo task plus `kong` service and internal ALB, about $30.1 per 160 h; sidecar fallback | amends ADR-040, ADR-059, ADR-052 (reaper covers all services and ALBs; $0.14 per hour becomes about $0.19); keeps ADR-058 |
| ADR-076 | RAG: per-tenant recall check, unsupported-quote class | C1 and C3 accepted, C2 text only, C4 and C5 arms | amends ADR-049, ADR-050; keeps ADR-046, ADR-056, ADR-057, ADR-061 |
| ADR-077 | Everything as code | section 11; Terraform owns the task definition and the deploy supplies the digest | amends ADR-052 |

ADR-011 (v2, Kong at the edge) was already replaced by ADR-041; ADR-070 is where K1 ends that role.

### 10c. Tickets

Changed (29):

| Key | Change |
|---|---|
| E2-T2 | `/llm/*` routes without loopback `ip-restriction`; compose sends no user traffic to Kong; optional `KONG_LLM_API_KEY_NEXT` as a second credential, with a test; build and `trivy image` `kong/` in the `trivy` job |
| E2-T12 | out-of-scope line and 6.5 reference: no edge Kong, the fuse is NEW-A |
| E5-T2 | report schema gets the "quote real, sentence not supported" class (C3, report only) |
| E5-T10 | add the C1 per-tenant exact-scan job, the C3 run, and the C4 and C5 arms; new dependency E4-T10 (firms), and the fixture with about 30% superseded rows is part of the ticket |
| E7-T4 | ECR retention of section 5 (not keep 5); basic scan on push; immutable tags; versioned bucket holds `releases/` |
| E7-T5 | security groups for `kong` and the internal ALB; parameter names with a version; drill task definitions move to `app` (they need the internal ALB name, ASSUMPTION) |
| E7-T7 | was edge routes; now the `fa-kong` service image: status 8100, SIGTERM to `kong quit`, `/llm/*` only. Drops the dependency on E7-T2; `KONG_STATUS_LISTEN=0.0.0.0:8100`; read and write timeout 65,000 ms; `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`; `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` (ESTIMATE) with a plan test |
| E7-T8 | demo: task [api, worker, valkey] + `kong` service + internal ALB; public ALB targets api:8000; new dependency on NEW-A; demo internal listener HTTP :80; public default 403 becomes 404 |
| E7-T9 | WAF 16 KB rule with oversize Match; CloudFront logging field selection; `/v1/*` behaviour unchanged; forward `CloudFront-Viewer-Address`; tests expect 3 WAF rules |
| E7-T10 | build with SBOM and provenance; apply `kong` before `api`; write the release manifest (section 11); `env-up` spend stop $28, not $22 |
| E7-T11 | destroy the second service and ALB; measure the 25 min cap; fallback to the sidecar |
| E7-T13 | smoke: path through the internal ALB, forged identity and `X-FA-*` headers, SSE end to end, `/llm/*` closed; new dependency on NEW-A |
| E7-T14 | report C3 in the gate output without a threshold |
| E7-T16 | two services, order kong, api, worker, SPA and reverse; SPA zip by sha in S3; rollback by manifest; key rotation runbook |
| E7-T20 | prod ECR with managed signing and retention; read access to demo repositories; prod role for them; extend the drift workflow (NEW-B) to the prod stacks |
| E7-T21 | private app subnets, one NAT per zone, security group table of section 2 (replaces "no NAT") |
| E7-T22 | three services, no public IP, internal ALB with HTTPS, `open_streams` + CPU + floor, Kong min 2; new dependencies E7-T7, E8-T3; new dependencies NEW-D, NEW-E; alias records for the internal name and `origin.` in `app` (ASSUMPTION); per-process `open_streams` target; `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` with a plan test; `api` deregistration stays 120 s |
| E7-T23 | DNS cutover after the baseline deploy, only: CloudFront alias, `app.` record, WAF rate rule (tests expect 4 rules), Cognito callback; ALB rules to the api; zone and certificates move to NEW-D; new dependency E8-T9 |
| E7-T24 | restore drill also records the steps of the section 6 schema row |
| E8-T2 | ADOT sidecar in the `api` and `worker` task definitions |
| E8-T3 | add `open_streams` (one value a minute) and Kong widgets; the metric names become 15: the demo keeps its 10, prod gets 5 (ASSUMPTION: prod only, as the demo has no autoscaling); each process emits its own count; test with `API_WORKERS=2` |
| E8-T5 | 6.5 reference only: confirm the plugin export cap with Kong as its own service |
| E8-T8 | add alarms: Kong healthy < 2 and `/llm` errors (14 prod alarms, was 12), defined as internal ALB `HTTPCode_Target_5XX_Count` of the kong target group |
| E8-T9 | copy digest, compare, sign, verify; deploy order; baseline before DNS; weekly scan and digest-exists job; `deployment_configuration.alarms` for `kong` (`/llm` error alarm) and `worker` (outbox age), with plan tests; apply the `core` job definitions with the new digest before `migrate`; build the prod SPA from the certified sha and keep `releases/spa/<sha>.zip`; run `jobs schema-check` after migrate; new dependencies NEW-E, NEW-F |
| E8-T10 | set the `open_streams` targets and Kong sizes; rollback drill as part of the launch gate; pass criteria: no `/llm` 429 from Kong; "Kong fuse 429" becomes "api fuse 429"; `kong` SG egress to the stub |
| E7-T12 | the api writes the access log with the field whitelist and takes `X-Request-Id` from NEW-A; new dependency on NEW-A; client IP from `CloudFront-Viewer-Address`, hashed |
| E7-T15 | reaper Lambda sets every ECS service of the env to 0 and deletes all its ALBs by the `env` tag (still only if ADR-052 enables layer 2); test with two of each |
| E5-T11 | "localhost Kong" becomes the Kong address of its environment |
| E6-T6 | guard evals move from `backend/evals/guards/` to `eval/guards/` |

Link only, not counted: the `arch_refs` anchor of 8.6 in E4-T8, E6-T2, E6-T3, E6-T5 and E6-T6.

Added (7). NEW keys get their number at the next renumbering.

| Key | Epic | Ticket | Depends on |
|---|---|---|---|
| NEW-A | E2 | api edge middleware: replace `RequestContextMiddleware` and `request_logging_middleware` with plain ASGI; strip identity and `X-FA-*` headers; build `/llm` headers from scratch; 16 KB body limit; per-process fuse (per-task limit / `API_WORKERS`); validate the client `X-Request-Id`; `timeout_keep_alive=305` in `run_api` (`backend/src/entrypoint.py`); forged-header test; a test that the E2-T9 ping still arrives | E2-T9, E2-T12 |
| NEW-B | E7 | `terraform/github/` (rulesets, environments) and a scheduled `terraform plan` drift workflow | E7-T4 |
| NEW-C | E8 | `deploy/k8s/` kustomize base and a kind CI job (R2). Last ticket, blocks nothing | E2-T2, E2-T8, E7-T7, E4-T7 |
| NEW-D | E7 | `terraform/dns-prod/`: zone, ACM certificates for `origin.`, `app.` and the internal Kong name, DNS validation, output ARNs | E7-T20 |
| NEW-E | E7 | `.github/workflows/infra-prod.yml`: plan, `prod` environment approval, apply of `dns-prod`, `core`, `edge` with role `prod-deploy` | E7-T21, NEW-D |
| NEW-F | E7 | `jobs schema-check` in `fa-api`: read columns, `pg_get_indexdef`, `pg_policies`, role flags, grants and `alembic_version`; compare with a committed fingerprint that CI regenerates from the migrations on empty PG17 and diffs; daily `run-task` in prod and after migrate | E7-T5, E7-T10 |
| NEW-G | E8 | Ops scripts as code: `langfuse_sync.py` (datasets, score configs, model prices, `--check`) and `cognito_user.py` (prod users, by dispatch with approval) | E2-T13, E7-T21, NEW-E |

Removed (1):

| Key | Why |
|---|---|
| E7-T2 | edge part of spike S-K1: Kong has no edge routes. E2-T1 keeps the model part, including unlicensed load and SSE for `/llm/*`. Move the `X-FA-*` strip test to NEW-A |

No change found: E2-T1 (in progress), E2-T3 to E2-T11, E2-T13, E3, E4 (links apart), E7-T1, E7-T3, E7-T6, E7-T17 to E7-T19, E8-T1, E8-T4, E8-T6, E8-T7. This comes from a text search, not a full reading of every ticket.

GitHub: the 36 changed issues and 12 tickets without an issue from v3.2 are still open work (`W/v3.3-ticket-impact.md`), and v3.2 ticket text still needs its independent check.

### 10d. Build order

Epic order stays E2 to E8; production tickets are built last (ADR-053). `a -> b` means b needs a. New or changed edges are marked `*`.

| Step | Order | Edges that matter |
|---|---|---|
| 1 E2 | E2-T1 to E2-T13 in number order, then NEW-A | E2-T9, E2-T12 -> NEW-A* |
| 2 E3 to E6 | unchanged | as in ticket files |
| 3 E7 demo | E7-T1, T3, T4, NEW-B, T6, T5, T7, T8, T9, T10, NEW-F, T11, T12, T13, T14, T15, T16, T17, T18 | E7-T4 -> NEW-B*; E2-T2 -> E7-T7; E7-T5, E7-T7, NEW-A* -> E7-T8; NEW-A* -> E7-T12, E7-T13; E7-T5, E7-T10 -> NEW-F*; E4-T10 -> E5-T10* |
| 4 E8 demo | E8-T1 to E8-T7 | E7-T8, E7-T12 -> E8-T3 |
| 5 Production | E7-T19, T20, NEW-D, T21, NEW-E, T22, E8-T8, E8-T9, E7-T23, E7-T24, E8-T10 | E7-T20 -> NEW-D* -> NEW-E* -> E7-T22; NEW-E, NEW-F* -> E8-T9; E8-T3*, E7-T7*, E7-T21 -> E7-T22 -> E8-T8 -> E8-T9 -> E7-T23* -> E8-T10 |
| 6 Kubernetes | NEW-C | needs E2-T2, E2-T8, E4-T7, E7-T7; **nothing needs it** |

## 11. Everything as code (R13, K6)

No console or hand change in any environment, except the manual steps below. "exists" = in `/Users/keshav/Projects/FinAdvisor` on 2026-12-27; "new" = not there yet. "plan" = the scheduled `terraform plan` (NEW-B; daily is an ASSUMPTION) on `bootstrap`, `github` and the prod stacks (the prod part is added by E7-T20); demo stacks are destroyed after use. `TF` = Terraform. `CI` = `.github/workflows/ci.yml`. Every "new" path, check and drift check is a design, not built.

| Item | Repo path | exists or new | Tool | CI check | Apply | Drift check | Rollback | Ticket |
|---|---|---|---|---|---|---|---|---|
| `fa-api` Dockerfile and build | `backend/Dockerfile`, `backend/.dockerignore` | exists | Docker buildx | CI `compose`, `trivy`, `pip-audit` | `env-up` build job | deployed digest = manifest | old digest | E7-T10 |
| `fa-kong` Dockerfile | `kong/Dockerfile`, `kong/entrypoint.sh` | new | Docker buildx | `kong-config`, image build | as above | as above | old digest | E2-T2, E7-T7 |
| SPA build | `frontend/` | new | Vite | vitest, build | `70-frontend` | sha in the manifest | previous zip | E3-T1, E7-T10 |
| Image promotion, signing | `.github/workflows/deploy-prod.yml` | new | crane or ECR copy (UNCONFIRMED), ECR signing | actionlint, gate tests | dispatch with approval | weekly digest job | previous manifest | E8-T9 |
| ECR repos, retention, repo policy | `terraform/bootstrap/` | new | TF | fmt, validate, tflint, checkov | first apply by hand | plan | revert, apply | E7-T4, E7-T20 |
| Local compose | `docker-compose.yml`, `docker-compose.override.yml`, `Makefile` | exists | Compose | CI `compose` (`tests/compose/check_compose.sh`) | `docker compose up` | none (local) | git revert | E2-T2, E2-T8 |
| Kubernetes manifests | `deploy/k8s/` | new | kustomize | kind job | CI only | none (not deployed) | git revert | NEW-C |
| Kong config and plugin | `kong/kong.yml.tmpl`, `kong/plugins/langfuse-tracer/` | new | DB-less file in the image | `kong config parse`, `kong-plugin` tests | new digest, rolling deploy | none needed: admin API off, no push | previous task definition | E2-T2, E2-T13, E7-T7 |
| Backend code, api edge jobs | `backend/src/` (`main.py`) | exists (middleware new) | Python | CI `backend-static`, `backend-unit`, `backend-integration` | image deploy | manifest | old digest | NEW-A |
| Task definitions, services, autoscaling | `terraform/app/` | new | TF | plan JSON tests in `tests/infra/` | `60-backend`; `deploy-prod` | plan | manifest of last good release | E7-T8, E7-T22 |
| Network, security groups, NAT, endpoints | `terraform/core/` | new | TF | checkov, plan tests | `30-infra` (demo); `infra-prod` (prod) | plan | revert, apply | E7-T5, E7-T21 |
| IAM roles, GitHub OIDC | `terraform/bootstrap/`, `terraform/core/` | new | TF | plan tests (no access keys) | as their stack (`core` in prod: `infra-prod`) | plan | revert, apply | E7-T4, E7-T5, E7-T20 |
| RDS, Valkey, S3, Cognito, SSM names | `terraform/core/` | new | TF | plan tests | `30-infra` (demo); `infra-prod` (prod) | plan | revert; data by restore only | E7-T5, E7-T21 |
| Public ALB, internal ALB, CloudFront, WAF rules | `terraform/app/`, `terraform/edge/` | new | TF | plan tests | `60-backend`, `70-frontend` (demo); `infra-prod` (`edge`), `deploy-prod` (`app`) | plan | revert, apply | E7-T8, E7-T9, E7-T23, NEW-E |
| Domain, certificates | `terraform/dns-prod/` | new | TF | validate | `infra-prod` | plan | revert, apply | NEW-D |
| Budgets, alarm SNS topic | `terraform/bootstrap/` | new | TF | plan tests | first apply by hand | plan | revert, apply | E7-T4 |
| GitHub rulesets, environments | `terraform/github/` | new | TF GitHub provider | validate, tflint | by hand from a laptop (ASSUMPTION) | plan (needs a read token) | revert, apply | NEW-B |
| CI/CD workflows | `.github/workflows/` (`ci.yml`, `epic-flow.yml`, `pr-ticket.yml`) | exists (deploy workflows and `infra-prod.yml` new) | GitHub Actions | `tests/ci/`, actionlint (new) | merge | git is the source | git revert | E7-T6, E7-T10, NEW-E |
| OpenTelemetry, X-Ray | `backend/src/observability/otel.py`, ADOT in `terraform/app/` | new | SDK, TF | span tests | image and TF | plan | old digest | E8-T2 |
| Langfuse wrapper and masking | `backend/src/observability/tracing.py` | exists | Langfuse SDK | `backend/tests/test_tracing.py` | image deploy | manifest | old digest | E2-T13, E8-T5 |
| Logging and redaction | `backend/src/observability/logging.py` | exists (processor changes new) | structlog | `backend/tests/test_logging.py` | image deploy | manifest | old digest | E7-T12 |
| EMF metrics | `backend/src/observability/metrics.py` | new | EMF | name-set test | image deploy | manifest | old digest | E8-T3 |
| Dashboards | `terraform/app/dashboard.tf` | new | TF | plan tests | `60-backend`, `deploy-prod` | plan | revert, apply | E8-T3 |
| Alarms | `terraform/app/alarms.tf`, `alarms_prod.tf` | new | TF | `terraform test` | as above | plan | revert, apply | E8-T4, E8-T8 |
| Database schema, indexes | `backend/migrations/versions/` | exists | Alembic | `backend-integration` upgrade, `backend/tests/test_migrations.py`, fingerprint regenerate and diff (new) | `40-migrate-seed`; migrate task first in prod | `jobs schema-check`, daily and after migrate (new) | expand-only: keep schema; damage: point-in-time restore | E1 (done), later per feature; NEW-F |
| DB roles, grants, RLS | `backend/migrations/versions/` (`0003`-`0005`) | exists | Alembic | `backend/tests/integration/test_leak_matrix.py`, `test_rls_roles.py` | as above | `jobs schema-check` (policies, role flags, grants); `/readyz` `rls_forced` and `roles` checks, new (E8-T7) | new forward migration | E1-T3, E8-T7, NEW-F |
| Seed data (embedding generation; demo firms) | `backend/migrations/versions/0002_v3_schema.py`; firms seed under `backend/src/` | exists; firms seed new | Alembic, seed command | integration tests | `40-migrate-seed` | seed report | rebuild the demo; forward fix in prod | E4-T10, E7-T10 |
| Prompts | `prompts/<name>/<hash>.md` | new | git, loader | hash-name check | image deploy; mirror to Langfuse is best effort | Git is canonical; the mirror is not checked | git revert, new image | E5-T12 |
| Model ids | `backend/src/config.py`, `.env.example` | exists (OpenAI ids new) | settings | model lifecycle and no-hardcoded-model tests | task definition env | plan | git revert | E2-T4 |
| Retrieval gate thresholds | `backend/src/retrieval/gate_thresholds.json`, `backend/scripts/check_gate_committed.py` | exists | fit script, git | check script | image deploy | manifest | git revert | E1-T8, E5-T10 |
| Eval sets | `eval/golden/`, `eval/replay/`, `eval/guards/` | new | git, validator | `eval-smoke`, golden validator | used by CI and `eval-run` | git is the source | git revert | E5-T1, E5-T3, E6-T6 |
| Release gate | `backend/src/eval/gate.py` | new | Python | gate tests | `eval-run`, `deploy-prod` | git is the source | git revert | E7-T14 |
| Secrets: definitions and access | `terraform/core/`, `.env.example` | exists (`.env.example`), TF new | TF, SSM | `gitleaks`, plan tests | values: see manual steps | plan sees names, not rotated values | previous parameter name (R7) | E7-T5, E7-T16 |
| Warehouse models, Athena workgroup, Glue | `warehouse/dbt/`, `terraform/core/` (ASSUMPTION) | new | dbt, TF | dbt tests (`warehouse/dbt/tests/`), plan tests | dbt run job; TF as `core` | plan; dbt tests | git revert, rerun models | E4-T9 |
| TTL reaper Lambda and schedule (if ADR-052 enables it) | `scripts/infra/reaper.py`, `terraform/bootstrap/` | new | Python, TF | `tests/infra/test_reaper.py` | first apply by hand | plan | revert, apply | E7-T15 |
| Infra scripts and account lists | `scripts/infra/`, `infra/accounts.json`, `infra/sweep-allowlist.json` | new | Python, JSON | `tests/infra/` | run by the workflows | git is the source | git revert | E7-T10, E7-T11 |
| Cognito users | demo seed code under `scripts/` (ASSUMPTION); prod `scripts/ops/cognito_user.py` run by a workflow with approval; the email is an input and is never committed | new | seed command, AWS SDK | seed test, script test | `40-migrate-seed` (demo); dispatch (prod) | the script lists users without a tenant claim | disable the user | E7-T10, NEW-G |
| Langfuse datasets, score configs, model prices | `observability/langfuse/*.json`, `scripts/ops/langfuse_sync.py` | new | Langfuse public API (confirm each endpoint in NEW-G) | schema test, dry run | workflow after merge | the same script with `--check`, weekly | git revert, sync | NEW-G |
| Load test and OpenAI stub | `tests/load/` | new | Python | `tests/load/test_run.py`, `test_stub_openai.py` | run by hand | git is the source | git revert | E8-T10 |
| Runbooks | `docs/runbooks/` | new | Markdown | none | - | drills | git revert | E7-T16, E7-T24, E8-T9 |

### 11.1 Who owns the image digest

**Terraform owns the task definition and the service. The deploy workflow supplies the digest.** No `ignore_changes` on either, and no registration by hand or by another tool.

- After a deploy passes, the workflow writes a release manifest (api and kong digests, SPA sha) to `releases/<env>.json` in the versioned persist bucket (ASSUMPTION). Every apply and the scheduled plan read the digests from it, so a plan with no code change shows no change.
- Rollback by hand applies an older manifest, one service per apply. No old revision is redeployed by hand. A manifest holds digests and the SPA sha only; a secret rollback reverts the parameter name in git and applies.
- After an automatic ECS rollback, the service points to an older revision than Terraform state. The deploy job fails and applies the last good manifest again, so both agree. If that step fails, the scheduled plan reports the difference. The behaviour of the AWS provider here is UNCONFIRMED; test it in E7-T16.
- Secret values are not in git. In the demo, `env-up` writes them to SSM from GitHub environment secrets (E7-T5), so they are also in Terraform state (encrypted bucket). In prod, E7-T21 writes them to SSM from GitHub `prod` environment secrets (E7-T21 item 4).

### 11.2 Manual steps

| # | Step | When | Why it cannot be code |
|---|---|---|---|
| 1 | Create the AWS accounts (demo; prod on a paid plan), set MFA on root | once | an account and its payment data must exist before any API call |
| 2 | First `terraform apply` of `bootstrap` from a laptop, per account | once | it creates the state bucket and the OIDC roles that CI needs |
| 3 | Create a GitHub token or App for `terraform/github/`, apply it, set environment reviewers' accounts | once, at expiry | the first credential cannot create itself |
| 4 | Put secrets in GitHub environment secrets (demo and `prod`); the workflows write SSM | setup, each rotation | a value is never in git |
| 5 | Create the OpenAI projects (chat, ingest, eval), keys and project limits; revoke old keys | setup, each rotation | the design has no API or provider step for it (UNCONFIRMED) |
| 6 | Add prepaid OpenAI credit; raise the tier or cap | as needed | payment |
| 7 | Create the Langfuse projects and keys, choose the plan | setup | console signup; no Terraform in the design (UNCONFIRMED) |
| 8 | Confirm the SNS email subscription | once per topic | AWS sends a confirmation link |
| 9 | Buy the domain and delegate its name servers | once | registrar and payment |
| 10 | Approve each prod deploy | each release | the approval is the control |
| 11 | Start a rollback, a restore or an erasure replay | on an incident | a person decides; the steps themselves are workflows and tasks |
| 12 | Human labels for the eval set (E5-T5, E5-T7) | once | human judgement; the labels are then committed |
| 13 | Set the fields and views of the GitHub Project board | once | the design manages rulesets and environments only |
| 14 | Start the workflow that creates a prod Cognito user (NEW-G) | per user | a person decides who gets access; the step itself is code |

## Open

**Rulings in doubt**
- None. R8 was in doubt; section 12 settles it.

**Not fixed or not verified**
- No console-change exception: the break-glass line is removed because K6 forbids hand changes. If Keshav wants one for incidents, he must grant it.
- Not checked: the Kong 3.9.5 keep-alive default and whether `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT` overrides it cleanly; the uvicorn and ALB 502 cause is inference. Test both in E7-T7 and E8-T10.

## 12. Boss amendments after the check (2026-12-27)
1. **R8:** the scaling target is 60 open streams per 2 vCPU task and 30 per 1 vCPU task (30 per process), as the skeptic proposed. L3 stays at 12 tasks, so L3 costs $69.52 less than in the checked draft.
2. **K6:** Langfuse objects and prod Cognito users get a code path (NEW-G), because Keshav wants everything as code.
3. **Demo cost:** $30.08 per 160 h is accepted as "about $30"; the spend stop is $28.
4. **No console exception,** also not for incidents. Keshav can grant one later.
5. **Ticket size:** the planner splits each ticket that no longer fits one pull request. E8-T9 is the first candidate (image promotion, deploy with rollback, weekly digest job). NEW-G comes in build step 5, after NEW-E, before E8-T10.
6. **Stacks:** the third set of boss answers in `memory/workflows/wf-20261227-0400-6515/rules.md` changed the stacks after this file. The order is `bootstrap`, `dns-prod` (prod only), `core`, `edge`, `jobs`, `app`, with deploys through `_deploy` and prod run-tasks through `ops-prod`. Where this file differs, that set wins.
