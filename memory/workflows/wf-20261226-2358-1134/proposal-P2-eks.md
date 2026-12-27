# P2: EKS Auto Mode (lens: scale and ecosystem) - FinAdvisor v3.3
Src keys: PF = r6/platform-facts.md, DF = r6/delivery-facts.md, AD = r6/adoption.md, v32 = r5/decision-v3.2.md, FR = design-frame.md, dd = arch/deep-dive.
Claim: one declarative API for services, jobs, network policy, disruption, scaling and release, at +$214/+$246/+$259 a month over today's ECS shape at L1/L2/L3 (section 8).

## 1 Topology (diagram in text, subnets, security groups, NAT)
```
user -> CloudFront + WAF -> ALB (public subnets, 2 AZ) -> api pods
  EKS Auto Mode cluster (private subnets, 2 AZ, ARM m7g nodes), namespace fa
    api Deployment --> Service kong:8000 (ClusterIP) --> kong Deployment --NAT--> OpenAI
    worker Deployment, Jobs (migrate, ingest, eval-probe, drills) --^
    api, worker, jobs --> RDS PG17 Multi-AZ / ElastiCache Valkey (private data subnets)
  one NAT gateway per AZ; S3 gateway endpoint
```
- SGs: ALB in 443 from the CloudFront prefix list + secret-header rule; node SG in only from the ALB SG on 8000; RDS and Valkey SG in from the node SG. No pod has a public IP. Pod-level security groups on Auto Mode: UNCONFIRMED, so inside the cluster NetworkPolicy does the work.
- NetworkPolicy must be switched on; default is open (PF s3). Default deny in `fa`; kong ingress only from labels api, worker, job; only api accepts the ALB subnets; only api, worker, jobs egress to 5432/6379; kong egress 443 and Langfuse.
- Limit (inference): IP-based egress rules cannot name api.openai.com. api keeps 443 out (Cognito, Langfuse, AWS); what stops a direct OpenAI call is that api has no OpenAI key.
- Identity: one service account and IAM role per Deployment/Job via Pod Identity (per pod, never per container: PF s3). Kong's role has no AWS grants. Pod Identity agent built into Auto Mode: UNCONFIRMED.
- Demo uses the same manifests; only values differ (section 7).

## 2 Request path and an owner for each of the 10 edge jobs
Path: browser -> CloudFront + WAF -> ALB (pod IP targets) -> api -> Service kong -> Kong `/llm/*` -> OpenAI. Kong has no Ingress and no ALB target.
Ingress is one ALB Ingress (built into Auto Mode or the AWS load balancer controller: which, UNCONFIRMED). ALB facts are the same as for ECS.

| # | Job (DF s1) | Owner | Second layer / note |
|---|---|---|---|
| 1 | path allowlist, 404 | ALB rules, default fixed 404 | FastAPI router |
| 2 | strip X-User-Id, X-Tenant-Id, X-Forwarded-User | CloudFront viewer-request Function (ALB cannot strip) | api ignores them, identity from token |
| 3 | strip inbound X-FA-* | same Function, delete every `x-fa-` header (inference) | api middleware |
| 4 | 16 KB body on /v1/* | WAF size rule with oversize handling **Match** (Continue never blocks) | Starlette max_body_size (FastAPI support UNCONFIRMED) |
| 5 | fuse 600 / 600 / 1,200 per min | api in-process per-pod counter | WAF rate rule; uvicorn --limit-concurrency |
| 6 | X-Request-Id | api middleware | blocked requests get none |
| 7 | SSE, no buffering | api `: ping` 15 s; ALB idle 300 s; CloudFront 30 s between packets | SSE statement from AWS: UNCONFIRMED, test it |
| 8 | access log whitelist | api structured log | CloudFront logging v2 field selection; ALB log carries full URL |
| 9 | /healthz, /readyz | ALB rule to api; readinessProbe | pod readiness gates (PF s2) |
| 10 | /llm/* not from internet | no ALB target for Kong + NetworkPolicy + key-auth | test `/llm/answer` through ALB: 404 |

## 3 Kong as internal service
- Discovery: `http://kong.fa.svc:8000` for api, worker and drills, `http://kong-batch.fa.svc:8000` for ingest and eval Jobs; a Job is just a pod, so in-cluster DNS works (inference). Contrast: Service Connect has no run-task jobs and a 15 s default per-request timeout (DF s2). No kong sidecar in any job.
- Balancing: ClusterIP picks a random backend per connection, no retries (inference, DF s2). api keeps its one retry; bound client keepalive so pods even out. Plain HTTP in cluster (no mesh, FR scope).
- Stream timeouts: no proxy between api and Kong, so no per-request timeout. Kong service read_timeout 65,000 ms (default 60,000, between reads; turn deadline 60 s), retries 0, response_buffering=false.
- Replicas: 2, topologySpreadConstraints maxSkew 1 DoNotSchedule across zones, PodDisruptionBudget minAvailable 1. HPA on CPU, min 2, max 4 (ESTIMATE). Pod request 0.5-1 vCPU / 1 GB (ASSUMPTION).
- Rate limit: `local` is per pod; on `/llm/*` it stays a loop guard. Spend truth stays the DB budget (v32 s3).
- Health: readiness `/status/ready`, liveness `/status`; set status_listen 0.0.0.0:8007 (default is 127.0.0.1). Admin API off.
- Config change: kong.yml template and langfuse-tracer baked into the image (as dd14.4); CI `kong config parse`; a change is a new digest and a rolling update (maxUnavailable 0). No in-place ConfigMap edits, no POST /config.
- Drain: preStop sleep 5 s, then `kong quit -t 70`; terminationGracePeriodSeconds 90.
- Key rotation: only the `env` vault in OSS. Deploy job reads SSM and writes a new **versioned** Secret `openai-key-vN`; `helm upgrade` rolls Kong; revoke the old key after rollout. No CSI add-on. Ingest and evals use their own OpenAI projects and keys (D50, dd6.5), so a 1-replica `kong-batch` Deployment and Service (same image, those Secrets, 0.25 vCPU, always on in prod) serves those Jobs; eval-probe keeps the offline route off.
- Upgrade: 3.9.x patch = new image, rolling. A 3.10+ OSS release and a 3.9 OSS EOL are UNCONFIRMED (PF s4).
- Failure: one pod dies, the other serves; a stream on the dead pod breaks. Both down: api breaker opens; model answers stop. Passages still need the query embedding through Kong, so full-text-only passages must be built and tested (ASSUMPTION). No bypass to OpenAI. Caller view while Kong restarts: UNCONFIRMED.

## 4 api and worker split with the scaling signal for open streams
| Deployment | request (ASSUMPTION) | min / max | scale signal |
|---|---|---|---|
| api | 1 vCPU / 2 GB, 1 process | 2 / 20 | open streams per pod, target 35, plus CPU 60% |
| worker | 0.25 vCPU / 0.5 GB | 2 / 2 | fixed |
| kong | 0.5-1 vCPU / 1 GB | 2 / 4 | CPU |
- Arithmetic: L1/L2/L3 open streams 12/123/615 (v32). 615/35 = 17.6, so 18 pods; 123/35 = 3.5, so 4; L1 = floor 2. CPU check at L3: 50 QPS x 0.2 s CPU = 10 vCPU; 10/18 = 56% (CPU figure ESTIMATE, not measured).
- Signal: api publishes its open-stream count; KEDA (add-on I install) scales on it (PF s2). ALB RequestCountPerTarget counts requests, not streams (PF s2). Which KEDA scaler (Valkey with TLS, CloudWatch) and KEDA defaults: UNCONFIRMED; spike it, with per-pod keys with a TTL so a dead pod does not leave a count.
- Scheduled floor for business hours (v32 s3): a KEDA cron trigger (UNCONFIRMED) or a CronJob patching minReplicas.
- Scale-down: HPA window 300 s (PF s2). Drain: preStop 15 s for ALB deregistration, then up to 60 s turn deadline; grace 90 s. No Fargate 120 s cap.
- worker has no HPA: it is outbox relay plus sampled judge. Own role, own policy, restarts do not cut user streams.
- Node changes: PDB minAvailable on api and kong; Karpenter respects PDBs (PF s2). Nodes are replaced at most every 21 days, default 14 (PF s3), so drain is exercised routinely.

## 5 Images: names, bases, promotion demo to prod by digest, retention
| Image | Contents | Base (digest-pinned, multi-stage, non-root) |
|---|---|---|
| `fa/api` (arm64) | api, worker, all Jobs; command differs | python slim (support policy UNCONFIRMED) |
| `fa/kong` (arm64) | Kong 3.9.5 + langfuse-tracer + kong.yml template | official kong:3.9.5 ubuntu, USER kong |
| SPA | not an image: versioned S3 prefix | - |
- Pod securityContext: runAsNonRoot, readOnlyRootFilesystem, allowPrivilegeEscalation=false, drop ALL; emptyDir for Kong /tmp and /var/run/kong.
- Build: GitHub Actions on `ubuntu-24.04-arm`; actions pinned by SHA; scan on push (ECR basic = OS packages; Enhanced adds language, $0.09 first + $0.01 rescan); provenance default, `sbom: true`.
- Signature admission (Kyverno or policy-controller, DF s3) would cover Jobs too, which the ECS hook does not (inference). Not installed on day one: one more controller.
- Promotion: build once, demo gate passes, record the digest in git; ECR replication to the prod account (only new pushes); manifests reference `repo@sha256:`. Same digest after replication is inference, copy-by-digest UNCONFIRMED: the deploy job checks the digest exists in prod or stops.
- Retention: replace "keep 5" (DF s3: no in-use protection). Release tags `rel-*`: keep last 30; other tags: expire 30 days after push; untagged: 7 days. Deploy refuses a rollback target that is missing. Replication does not copy policies, so set them in both accounts. Cost 60 images x 0.5 GB (ASSUMPTION) x $0.10 = $3/month.

## 6 Rollback per object with an ESTIMATE of the time
Kubernetes does NOT roll back a stalled Deployment by itself (DF s4). So the deploy workflow runs `helm upgrade --atomic --timeout 10m` (--atomic behaviour not in evidence: UNCONFIRMED) and, failing that, `kubectl rollout status` then `rollout undo`, plus a CloudWatch alarm that tells Keshav.
| Object | How | Time (ESTIMATE) | Cannot undo |
|---|---|---|---|
| api, worker | git revert of the digest, redeploy; emergency `rollout undo` (keeps 10 revisions) | 3-6 min, drain included | DB writes, jobs done |
| Kong image and config | same, one digest holds both | 2-4 min | in-memory counters |
| OpenAI key | point at previous Secret version only if not yet revoked | 3 min | a revoked key |
| SPA | point back to old S3 prefix, invalidate | "several minutes" (DF s4) | browser caches |
| schema | expand/contract, old code still runs; else PITR to new instance | 0 / up to 2 h (v32 RTO) | writes after restore point |
| prompts, model ids | revert commit, redeploy | 5-10 min | a shut-down model |
| index generation | flip active pointer back before the old one is deleted | 1 min | documents only in new generation |
| cluster version | no rollback assumed (UNCONFIRMED); rebuild cluster from Terraform + manifests | about 1 h | - |
- Trap: an old ReplicaSet names an old Secret and env values are read at start. So roll back by redeploying the old digest with the **current** config values, not by replaying old manifests.
- First deploy has nothing to roll back to; the demo gate comes before prod.

## 7 Demo profile: cost, create and destroy time
| Item, 160 h | Arithmetic | USD |
|---|---|---|
| EKS control plane | 160 x 0.10 | 16.00 |
| 1 m7g.large Auto Mode node (all pods, demo requests cut to fit 2 vCPU) | 160 x (0.0816 + 0.00979) | 14.62 |
| ALB + 2 IPv4 | 160 x 0.0225 + 2 x 160 x 0.005 | 5.20 |
| 1 node IPv4, public subnet, no NAT (demo only) | 160 x 0.005 | 0.80 |
| Demo platform | | 36.62 |
- ECS demo platform for comparison: 160 x 0.0395 + 0.80 + 5.20 = 12.32 (1 task 1 vCPU/2 GB, ASSUMPTION). So demo AWS goes about $22.3 (FR) - 12.32 + 36.62 = **$46.6** (ESTIMATE; EBS excluded, price UNCONFIRMED).
- **Blocker risk:** Auto Mode on the free plan is UNCONFIRMED and m7g is not in the listed free-plan EC2 types (PF s5). Spike this first; if refused, the demo account needs the Paid plan (ASSUMPTION: credits still apply).
- Create: EKS "typically 15-20 min" with eksctl (PF s5); with Terraform + RDS + Helm, under 60 min ESTIMATE. Destroy: EKS delete time UNCONFIRMED; 25 min target must be measured. Order: `helm uninstall`, wait until ALB is gone, then `terraform destroy` (else orphaned ALB, inference).

## 8 Platform cost at L1/L2/L3 with the arithmetic from the unit prices in platform-facts.md
Fixed: control plane 730 x 0.10 = 73.00; NAT 2 x 730 x 0.045 + 2 x 730 x 0.005 = 73.00; ALB 730 x 0.0225 + 7.30 = 23.73; sum 169.73.
Node-hour price: m7g.large 0.0816 + 0.00979 = 0.091392; m7g.xlarge 0.1632 + 0.01958 = 0.18278.
| Load | Nodes (ESTIMATE: allocatable about 3.8 of 4 vCPU) | Arithmetic | USD/month |
|---|---|---|---|
| L1 | 2 m7g.large, all month | 2 x 730 x 0.091392 + 169.73 | **303** |
| L2 | 2 m7g.xlarge (two-zone floor; peak fits) | 1,460 x 0.182784 + 169.73 | **437** |
| L3 | 6 for 260 h, 2 for 470 h = 2,500 node-h | 2,500 x 0.182784 + 169.73 | **627** |
- L3 peak fit: 18 api + 4 kong + 2 worker = about 20.5-22.5 vCPU on 6 x 3.8 = 22.8. Tight; a surge adds a 7th node briefly (not priced).
- PF row D brackets this: packed 303/351/544, peak all month 303/703/1,771.

| | L1 | L2 | L3 |
|---|---|---|---|
| ECS today, public IPs (PF row A) | 89 | 191 | 368 |
| ECS private + NAT (row B, like for like) | 154 | 254 | 421 |
| Extra over B / over A | 149 / 214 | 183 / 246 | 206 / 259 |
| Over A as share of the total bill 2,127 / 19,277 / 94,180 (v32) | 10% | 1.3% | 0.3% |
- Excluded: LCU, NAT data, logs, control-plane audit logs (charged, opt-in), EBS, Jobs, data stores, demo. Extended support costs 0.60/h instead of 0.10 (+$365/month): upgrade on time.
- Making it small: one prod cluster, one namespace, no standing staging cluster. Public-subnet nodes would drop $73 NAT (inference) and are rejected for prod.

Work for one builder (all ESTIMATE, no verified small-team hours exist, AD Q3): first build 8-12 days against 3-5 for splitting ECS services; upkeep 1-2 days a month. Keep it small: Auto Mode (manages nodes, VPC CNI, CoreDNS, kube-proxy), one Helm chart, Terraform, deploy from GitHub Actions. Add-on list is **KEDA only** (+ load balancer controller if not built in). No Argo, mesh, Operator, KIC or in-cluster Prometheus.

## 9 The three strongest arguments FOR and the three strongest AGAINST this proposal
FOR
1. One mechanism for every internal call: services AND one-off Jobs reach Kong by the same DNS name, with no 15 s proxy default, no AWS Private CA and no job sidecars (DF s2).
2. Controls ECS has no documented equivalent for, in one API: NetworkPolicy (EKS only, on these nodes), PodDisruptionBudget, hard zone spread, preStop, KEDA event scalers (PF s2-3); drain not capped at 120 s. Admission control can check Jobs too.
3. Skill and portability: 82% of container users in the CNCF survey run it in production (cloud-native-leaning sample, not all organizations); postings ask for it mostly in SRE 71%, DevOps 70%, backend 36%, AI engineer 17% (vendor, WEAK) (AD Q1, Q4). Figma and Duolingo moved for the ecosystem (large teams). Manifests and Helm chart move to another Kubernetes; AWS parts do not.
AGAINST
1. Operating work lands on the only on-call person: version upgrades (14 months standard), add-ons, manifests, KEDA. More Retail and Old Mutual moved to ECS to cut maintenance; Delightroom saw DNS failures after moving to Auto Mode (AD Q2-3).
2. Money and demo: +$214-259 a month over today, demo about doubles, and the free plan may refuse it (PF s5).
3. Weaker release safety by default: no automatic rollback; ECS gives circuit breaker, alarm rollback, blue/green and canary with no add-on (PF s2). Also the load does not need it: 615 streams and 12 tasks fit ECS, and ECS gets the api/Kong split, private subnets and per-service roles without EKS (PF s3 gaps a, b).

## 10 Measurable triggers that would prove it wrong, and the migration path away
Triggers (any one):
- Spike (before any ticket): Auto Mode cannot run on the demo account, or create > 60 min, or destroy > 25 min in 2 of 3 runs.
- Cluster work > 2 days a month, averaged over 3 months, or an upgrade takes > 1 day.
- A cluster-caused incident (DNS, node churn, KEDA) breaks 99.5% in a month.
- Extended-support billing appears on any invoice.
- After 6 months: no NetworkPolicy, PDB or KEDA behaviour ever exercised in a test that ECS could not pass.
Makes hard later: cluster upgrades forever; nodes share a kernel between pods (PF s3); a second account-level toolchain (Helm, kubectl) next to Terraform.
Way out to ECS Fargate (same VPC, ALB, images, data; ESTIMATE 3-5 days): 1) images unchanged; 2) three ECS services with roles and SGs; 3) Kong discovery by Service Connect with perRequestTimeout 0 or > 60 s, or internal ALB (Jobs need the ALB or Cloud Map); 4) KEDA signal becomes an ECS custom metric; 5) shift by ALB/DNS, then delete the cluster. Kept portable on purpose: no CRDs in app code, only KEDA's ScaledObject.
