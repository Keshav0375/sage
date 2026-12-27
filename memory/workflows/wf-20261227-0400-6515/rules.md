# Rules for writing arch v3.3 (boss, 2026-12-27)
Source of truth: context/finadvisor/library/research/r6/decision-v3.3.md (section 12 wins over the rest). Do not decide anything new.
A gap or a conflict goes in your report, not in the arch.

1. Edit in place. Say each fact once, in the file that owns it; other places link to it. Delete text that v3.3 replaces: no old and new
   side by side. Superseded v2 (GCP) blocks and 00-as-built-baseline.md stay as they are.
2. Keep existing headings, because tickets link to them. Exception: 8.6 ("Kong at the edge ...") becomes
   "### 8.6 Edge without Kong, ingest scan and the numeric gate"; report old and new anchor.
3. ADR headings, exactly (others link to them), same shape as ADR-054 to ADR-057, newest first:
   ADR-068: Platform is ECS Fargate ARM, not EKS
   ADR-069: Kubernetes manifests outside the release path
   ADR-070: The api is the edge and Kong is internal only
   ADR-071: Kong as its own service behind an internal ALB
   ADR-072: Three services and scaling on open streams
   ADR-073: Images are built once, promoted by digest and signed
   ADR-074: Rollback per object and deploy order
   ADR-075: Demo runs the real Kong path
   ADR-076: RAG recall check per tenant and unsupported-quote class
   ADR-077: Everything as code
   On an older ADR change only its status line and add one dated "Amended 2026-12-27 (v3.3)" paragraph.
4. Two new files: deep-dive/15-images-and-rollback.md (decision sections 5, 6) and deep-dive/16-everything-as-code.md (section 11).
5. Say which profile a fact is for when demo and prod differ. Mark numbers ESTIMATE, ASSUMPTION or UNCONFIRMED as the decision does.
6. Names: services `api`, `kong`, `worker`; images `fa-api`, `fa-kong`; `KONG_LLM_BASE_URL`; `KONG_STATUS_LISTEN=0.0.0.0:8100`;
   metric `open_streams`, target 60 per 2 vCPU task and 30 per process. Demo about $30 per 160 h, spend stop $28.
7. A ticket that the decision calls NEW-A to NEW-G has no number yet: write "new ticket" plus its title, never the NEW key.
8. Simple English, short sentences, active voice. Deep-dive files stay at 250 lines or less; move superseded v2 text to
   deep-dive/history/<same file name> when a file is longer, and keep the headings that tickets link to.
9. Do not touch epic/, GitHub, AWS or the FinAdvisor repo.

## Who writes what (no overlap)
- Part A: decision-logs.md; deep-dive 10, 11, 14, 15, 16, README.md
- Part B: deep-dive 01, 02, 03, 04, 04-1, 05, 06, 07, 08, 09, 12, 13
- Part C (after A and B): architecture.md, architecture-diagram.md, diagrams/, arch/state.md

## Boss answers to open points (2026-12-27)
- The $20 stop on LLM ledger spend stays. The $28 stop is for AWS demo spend. Two different limits; say so in 14.
- The Kubernetes ticket is the LAST ticket of E8, after the production tickets. It blocks nothing.
- Two Kong alarms: healthy tasks < 2, and /llm errors. Prod has 14 alarms and 15 metric names (demo keeps its 10 metrics). 09 must say this.
- The drift plan uses the read-only role `plan-ro`, one per account.
- deep-dive/12 goes to 250 lines or less (rule 8). Epic links to #source-connectors-r4 and #orchestration: the ticket step repairs them.

## Boss answers, second set (2026-12-27)
- deep-dive/05-1 belongs to Part B: add the C1 partition trigger ("recall or p95 miss for any tenant", next to the chunk count).
- OIDC roles: the demo account has the three roles of today; the prod account has `plan-ro` and `prod-deploy`.
- X-Ray write permission: task roles of `api` and `worker`. S-O1 decides direct export or an ADOT sidecar; the sidecar is the fallback.
- Job sidecars (ingest, eval-probe): `KONG_LLM_BASE_URL=http://localhost:8000/llm`; their rate limit stays 600. Kong listens on 8000 (proxy)
  and 8100 (status). In compose, host port 8100 maps to 8000: that is local only.
- The shared demo task uses the `api` security group (it covers api, worker and valkey, because Valkey is on localhost).
- Edge error bodies: the WAF size rule answers a custom 413 and the ALB default a fixed 404, both JSON in our error shape (06 6.1). The SPA shows
  its general error for any body it cannot read. ESTIMATE of work: small; it goes into the WAF, ALB and SPA error tickets.
- DB connections, prod, pool 10 per process: L1 2 x 10 + 10 = 30; L2 4 x 20 + 20 = 100; L3 12 x 20 + 20 = 260, 380 at 18 tasks; a deploy can
  double it. All below 60% of the maximum. This replaces 40 / 120 / 360 in 07.
- deep-dive/12: moving the bodies of 12.9 and 12.15 to 12-1-token-limits-and-cost.md is approved; headings stay in 12. README gets the new files.

## Boss answers, third set (2026-12-27)
- Public ALB listener: prod 443, demo 80 (no domain). In both, only the CloudFront prefix list plus the secret header may enter. Fix the
  security group rows in 08 8.3 (443; demo 80).
- Edge error codes in 06 6.1: 413 `PAYLOAD_TOO_LARGE` (WAF rule and api) and 404 `NOT_FOUND` (ALB default and api), not retryable. If 06 already
  has a code for the same case, use that one.
- 02 2.5: add one line: the two Kong alarms cost about $0.20 a month more and are not in the table (ESTIMATE). Totals stay.
- Part C also applies the first set of answers to Part A files (14: $20 LLM stop beside the $28 AWS stop; Kubernetes ticket is the last of E8;
  drift plan role plan-ro) and settles 10:30-31 if decision v3.3 answers those two test questions.
- Settled: 413 is the existing `INPUT_TOO_LONG`; `PAYLOAD_TOO_LARGE` is not used. Only 404 `NOT_FOUND` is new.

## Boss answers, third set: arch-check findings (2026-12-27). These win over arch-check.md where they differ
Apply every fix text of arch-check.md (B1-B12, M1-M32) with these decisions:
- **B3 stacks.** Order: `bootstrap` -> (`dns-prod`, prod only) -> `core` -> `edge` -> `jobs` -> `app`.
  - `core`: adds both ALBs, listeners, target groups, listener rules (path allowlist, secret header, default 404). It has NO task definition. All task and execution roles, security groups and log groups stay in `core`, so a deploy role needs only `iam:PassRole`.
  - `edge`: CloudFront, WAF, SPA bucket, Cognito app client.
  - `jobs` (new small stack): job task definitions only (`migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger import, the ops jobs of B10). Input: the image digests. Applied after the images exist and before `migrate`.
  - `app`: services, autoscaling, alarms, service and drill task definitions. Input: the image digests.
  - Demo: `20-build-images` may run beside `core` and `edge`; `jobs` needs the images. `60-backend` = `app`; `70-frontend` = SPA upload only. `infra-prod` = `dns-prod`, `core`, `edge` and takes no digest. `deploy-prod` = `jobs`, migrate, `app`. Destroy in the reverse order. This also replaces the fix texts of B2 and M2. State keys, table 16.2, 14.5, 14.5a, 14.6 and diagrams follow.
- **B4.** Alias records for `origin.` and the internal Kong name are in `core` (the ALBs are there). The certificates and the zone are in `dns-prod`.
- **B5.** Yes: all services changed in the run go back, and also the `jobs` definitions. The migration stays (expand only).
- **B6.** One reusable workflow `_deploy` (inputs `env`, `manifest` = `new` | `current` | a version id, `scope` = `all` | `data` | one service | `spa`). `new` needs the run id of a green gate report (M12). `current` = a new revision with the same images, for a key rotation. A version id = rollback by hand. A version id must be a manifest that passed before. Callers: `deploy-prod` (approval, role `prod-deploy`) and `deploy-demo` (role `env-admin`; only for the rollback test and the launch drill; the demo writes its manifest in the bootstrap bucket under its env id). 14:156 changes to say this.
- **B9 smoke.** Tenant `smoke` with a $5 monthly budget (ASSUMPTION), one Cognito user, same login method as `80-smoke`, password in SSM. The check runs after `kong` and after `api`: one fixed question through CloudFront; it needs a `citation` and `done`, not `degraded`, and a new ledger row. The answer must not come from the answer cache: the question holds the run id (E7 proves that the cache key changes). Host: the CloudFront default domain until the cutover, then `app.`. The WAF is on from the first `edge` apply.
- **B10 first prod deploy.** `infra-prod` -> `deploy-prod` scope `data` (`jobs`, migrate, schema-check) -> `ops-prod` `tenant-create`, `user-create` (Cognito user and `users` row together), `ingest` (public corpus) -> `deploy-prod` scope `all` with the smoke check = baseline manifest -> cutover (`app.` alias and record, Cognito callback). The first deploy has no older manifest: a failure stops the job, and DNS does not point to it yet. `ops-prod` (approval, role `prod-deploy`) has the actions `tenant-create`, `user-create`, `ingest`, `index-flip`, `restore`. One new ticket for tenants, users and first corpus; `restore` stays with the restore ticket, `index-flip` with the reindex ticket.
- **B11.** Use the reviewer's text, not c3's. **B12.** Accepted.
- **M7** omit `request_id`. **M9** the source range is the variable `demo_allowed_cidrs`, empty by default. **M14** fail on a new HIGH or CRITICAL that has a fix; it reports, it blocks nothing. **M16** first apply and each later change of `bootstrap` and `github`: from a laptop, with the plan in the PR; the drift job finds differences. **M19** CloudFront standard logs to an S3 log bucket of `core`, 30 days (ASSUMPTION), without query strings if the log format permits it. **M24** the Kong error alarm also counts `HTTPCode_ELB_5XX` of the internal ALB.
- **M28 / M31.** `skip_destroy = true` on all task definitions. Old revisions then stay ACTIVE, so `env-down` deregisters the revisions of the env by family name, and `sweep` ignores INACTIVE ones. ASSUMPTION; E7-T16 proves it. Not blocking with this text.
- ADRs: add the new stack order, `_deploy` and `ops-prod` to the v3.3 ADR they belong to; no new ADR number. Say in decision-v3.3.md section 12 (one short paragraph) that rules.md third set changed the stacks.
- **DB roles of the ops jobs.** `tenant-create` and `user-create` run as `fa_owner` with the same task role rules and RLS policy as `seed` (05:72, 10.3); they are the only other jobs that read that password. `ingest` and `index-flip` run as `fa_worker`, as ingest does today. `restore` is an AWS action first (new RDS instance); it needs no app role; E7's restore ticket sets its IAM grants. No new DB role.
- Fuse keys: `RATE_LIMIT_FUSE_{CHAT,RESUME,OTHER}_PER_MIN` replaces `rate_limit_per_min` everywhere. WAF: `AWSManagedRulesCommonRuleSet` stays the only named group (ASSUMPTION).

## Boss answers, fourth set: gaps found by the ticket writers (2026-12-27)
- **Warehouse:** E4-T9 writes `terraform/core/warehouse.tf` (Glue database, Athena workgroup). E7-T6 keeps the file and does not define these resources again.
- **Firm documents:** `seed` makes tenants and users only; the `ingest` job loads the firm documents with `--source firms`. E7-T11 runs it in `50-ingest-index`, after `seed`.
- **Image build context:** the repository root with `-f backend/Dockerfile` and a `.dockerignore`, because `prompts/`, `warehouse/dbt/` and `eval/judge-status.json` go into `fa-api`. The first open ticket that needs one of these folders makes the change (compose, CI build and `trivy` together); E7-T11 builds the same way.
- **Quarantine decision:** `quarantine_items` gets `decision` (`release` or `reject`), `decided_by`, `decided_at`, all empty until an operator decides. E4-T8 adds the columns in a migration; E6-T5 uses them. No UI.
- **C1 "miss":** for a tenant, recall@6 of the index against an exact scan is below 0.95, or retrieval p95 is above its latency budget (both ASSUMPTION).
- **C4:** the corpus is English, so the DE and FR arm does not run. Trigger: the first DE or FR document. Remove the C4 run from E5-T10.
- **HTTP hosts for `KONG_LLM_BASE_URL`:** `localhost`, `kong` (compose), `kind` service names, and `internal-*.elb.amazonaws.com` (demo). Every other host needs `https`.
- **E5-T10** is too large. I split it at the end in one pass with all other proposed splits: the ladder stays, the C1, C3 and C5 checks become the next ticket.
