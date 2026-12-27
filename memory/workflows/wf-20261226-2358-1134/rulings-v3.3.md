# Boss rulings for decision v3.3 (2026-12-27)
Base: proposal P3 (proposal-P3-middle.md). Take its text and numbers unless a ruling below says otherwise.

R1 Platform. ECS Fargate ARM in demo and prod. Reasons: one builder who is also on call; both security gaps close on ECS;
   automatic rollback without add-ons; ARM; less cost. Strongest case against: P2 section 9, state it fairly (one mechanism for services
   and jobs, NetworkPolicy, PDB, preStop, KEDA, skill value; platform cost is at most about 10% of the L1 bill).
   Keshav prefers Kubernetes: say openly that learning value was weighed and what would flip the choice.
R2 Kubernetes as code. Keep deploy/k8s (one kustomize base: api, worker, kong, postgres, valkey), run on local kind in CI, not in the
   release path. It is the LAST ticket of E7 or E8 and blocks nothing. Red for 30 days = fix or delete.
R3 Request path. User -> CloudFront + WAF -> public ALB -> api -> internal ALB -> Kong -> OpenAI. Kong loses all /v1/* routes.
R4 Edge jobs. P3 section 2 table. Header removal is in the api (plain ASGI middleware), not a CloudFront Function: identity comes from
   the token only, and the api builds /llm headers from scratch.
R5 Kong service. P3 section 3. Ingest and eval-probe jobs keep a Kong sidecar with their own OpenAI project key. Internal ALB: HTTPS
   with a certificate for our domain in prod; HTTP inside the VPC in the demo, which has no domain (say so as an accepted difference).
R6 Correction to P1, P2 and P3: a full-text-only path EXISTS in the design (deep-dive/07 7.0: Kong or OpenAI down -> FTS with OR words,
   passages only, retrieval_degraded). So loss of all Kong tasks = passages only for every question, not only cached ones. Check it.
R7 Key rotation: a NEW SSM parameter name per rotation (P3), so an old task definition still reads its old key. Revoke the old key only
   after the 7-day rollback window; if a key leaked, revoke at once and accept that old revisions no longer work.
R8 Scaling: api target tracking on open_streams per task (EMF, one value per minute) plus CPU 50% and the scheduled floor. Target 40 for
   2 vCPU tasks, 20 for 1 vCPU tasks (ESTIMATE). Load test sets the final value.
R9 Images: fa-api and fa-kong. Build once. Trivy + pip-audit in CI, ECR basic scan on push, SBOM and provenance. Promotion = copy the
   digest that passed the demo gate from demo ECR to prod ECR at deploy-prod, fail if the digest differs, then sign in prod ECR (ECR
   managed signing) and verify in the deploy job. No replication rule. Prod keeps the last 30 prod-* images; demo keeps 30; untagged
   expire after 14 days. A weekly job scans the deployed digests again and fails if a digest of the last 3 task definition revisions is gone.
R10 Rollback: P3 section 6. Rolling deploy with circuit breaker and alarm rollback stays (ADR-066). Baseline deploy before DNS.
   Order: migration, kong, api, worker, SPA; reverse for rollback. A rollback drill is part of the prod launch gate.
R11 Demo: P3 section 7 (task [api | worker | valkey] + kong service + internal ALB, public subnets, no NAT), about $29.9 per 160 h.
   If the destroy cap of 25 min fails in the first skeleton, the fallback is the Kong sidecar in the demo (P1 section 7).
R12 RAG: C1 accept (eval job, per tenant). C2 accept as design text and trigger only, no build. C3 accept as a separate report-only
   failure class. C4 and C5: test arms only, no new tickets now.
R13 Everything as code (K6): one table. Rules: Terraform for all AWS and for GitHub settings; Alembic for schema, roles, grants, RLS,
   indexes and seed; kong.yml + plugin in the image; tracing setup, dashboards and alarms as code; prompts, model ids, eval sets and
   gates in git; a scheduled `terraform plan` finds drift. Deploys may not leave Terraform and the running task definition in conflict:
   say who owns the image digest. List every manual step (first bootstrap apply, SSM secret values, OpenAI and Langfuse projects, ...).
   Read /Users/keshav/Projects/FinAdvisor (read only) and mark each path "exists" or "new".
R14 Kong risk: no OSS support statement for 3.9 was found. Trigger to act: a critical CVE in Kong OSS without a fix for 30 days, or no OSS
   release for 12 months. Way out: another gateway behind the same /llm/* contract; only llm_gateway and the fa-kong image change.
R15 Cost: recompute from P3 section 8, add NAT data and LCU for both ALBs, and show v3.2 beside v3.3 at L1/L2/L3.
