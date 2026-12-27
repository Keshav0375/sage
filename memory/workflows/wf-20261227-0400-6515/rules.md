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
