# arch-check-1: v3.3 consistency check (researcher:skeptic)

Paths are under `context/finadvisor/arch/`. `dd` = `deep-dive/`. `dec` = `library/research/r6/decision-v3.3.md`.
Counts: 2 BLOCKING, 11 MINOR.

| id | sev | fact | A | B | right, and why | exact fix text |
|---|---|---|---|---|---|---|
| F1 | BLOCKING | How smoke and backend checks reach the public ALB | `dd/14-delivery-workflows.md:111` Done = "`/readyz` 200 through the public ALB"; `:92` "`/llm/*` through the public ALB returns 404" (same in `dd/12-ai-system.md:227`) | `dd/08-security-and-privacy.md:54` public ALB inbound only "from the CloudFront prefix list"; `dd/14:120` "how the test reaches it is open"; `dd/09-observability.md:144` "`80-smoke` ... calls `/readyz` through CloudFront" | B. A GitHub runner is not in the prefix list (boss third set: only the prefix list plus secret header). The listener rules also come later, in `edge` (`dd/14:112`). A builder of `60-backend` or `80-smoke` from A writes a check that cannot pass. | `dd/14:111` Done: "ECS services stable and the `api` target group healthy; both tasks healthy". `dd/14:92`: replace "`/llm/*` through the public ALB returns 404" with "the `/llm/*` exposure check (open, see below)". `dd/12:227`: "Edge test: `/llm/*` is not reachable from the internet ([14.5a](14-delivery-workflows.md#145a-per-workflow-contract))". Same wording for `dd/06:98` "`/llm/answer` on the public URL returns 404" and the `dd/08` done-check. |
| F2 | BLOCKING | Which stack holds the `api` and `kong` service task definitions | `dd/14:55` `core`: "ECS cluster, task definitions (except the drills)" | `dd/16-everything-as-code.md:27` "Task definitions, services, autoscaling / `terraform/app/`"; `dd/14:56` drills are in `app` "because they need the internal ALB name" | B (dec 11; dec 10c E8-T9 "apply the `core` job definitions"). The `api` needs the internal ALB name too (`KONG_LLM_BASE_URL`, `dd/06:129`), and that ALB is made in `app`. E7-T5 from A and E7-T8 from B would both define them. | `dd/14:55`: "ECS cluster, job task definitions (`migrate`, `seed`, ingest, `eval-probe`; the drills and the service task definitions are in `app`)". `dd/16:27` path: "`terraform/app/` (services and their task definitions), `terraform/core/` (job task definitions)". |
| F3 | MINOR | Profile of the WAF rate rule | `dd/08:71` "WAF 2,000 per 5 min per IP, not precise" (no profile; also `dd/06:30`, `decision-logs.md:201` ADR-070) | `dd/11-tech-stack.md:68` "prod also has a rate rule of 2,000 per 5 min per IP"; `dd/04:14` "rate rule (prod; ADR-064)" | B. dec 10c: demo tests expect 3 WAF rules (E7-T9), prod adds the rate rule (E7-T23). Rules file 5. | `dd/08:71`: "prod only: WAF 2,000 per 5 min per IP, not precise". ADR-070: "and, in prod, 2,000 per 5 min per IP". |
| F4 | MINOR | Who applies the prod `core` stack | `dd/14:74` "`infra-prod` (`dns-prod`, `core`, `edge` ...) and `deploy-prod` (`app`)" | `dd/14:164` `deploy-prod` must "apply the `core` job definitions with the new digest before `migrate`"; `dd/14:116` same | Both are decided (dec 10c NEW-E, E8-T9). A is incomplete. | `dd/14:74`: "and `deploy-prod` (`app`, and the `core` job definitions with a new digest)". |
| F5 | MINOR | Epic of the Kubernetes ticket | `decision-logs.md:222` "It is the last ticket of E7 or E8" | `dd/14:41` "It is the last ticket of E8 and blocks nothing" | B. Boss answer 1: the last ticket of E8, after the production tickets. It wins over dec 1. | ADR-069: "It is the last ticket of E8, after the production tickets, and blocks nothing". |
| F6 | MINOR | CI job names | `dd/14:36` job `supply-chain` holds trivy, pip-audit, gitleaks (the table also has `lint-type`, `unit`, `integration`) | `dd/16:18` CI `compose`, `trivy`, `pip-audit`; `:26` `backend-static`, `backend-unit`, `backend-integration`. The repo `ci.yml` has these jobs (`trivy:` at line 325) and no `supply-chain` | B (dec 10c E2-T2 "in the `trivy` job"; dec 11). | `dd/14` 14.3 rows: rename to the real jobs (`backend-static`, `backend-unit`, `backend-integration`, `trivy`, `pip-audit`, `gitleaks`), or add one line: "Row names are groups; the `ci.yml` job names are in [16.2](16-everything-as-code.md#162-what-is-code)". |
| F7 | MINOR | Kong task count without a profile | `decision-logs.md:170` ADR-071 "Replicas: L1 2 x 0.5 vCPU / 1 GB ..." and later "Keep minimum 2 tasks and alarm on healthy < 2" | `dd/14:56` demo "`kong` (1 x 0.5 vCPU / 1 GB)"; `dd/02:30` "Prod keeps at least 2 tasks" | B (dec 7). | ADR-071: "Prod replicas: L1 ..." and "In prod keep minimum 2 tasks and alarm on healthy < 2". |
| F8 | MINOR | Does the demo emit `open_streams` | `dd/11:95` "(demo: <= 10 metrics; `open_streams` drives api scaling)"; `dd/04:37` each process emits it, no profile | `dd/09:21` the five added names are "prod only, as the demo has no autoscaling"; `dd/09` 9.10 "Demo: at most 10 EMF metric names" | B (dec 10c E8-T3: the demo keeps its 10). From A the demo would have 11 names and fail the done-check. | `dd/11:95`: "(demo: <= 10 metrics; prod: `open_streams` drives api scaling)". `dd/04:37`: "**`open_streams`** (emitted in prod only):". |
| F9 | MINOR | `request_id` in edge error bodies | `dd/06:9` errors are `{code, message, request_id, retryable}` and `:24` the WAF 413 and ALB 404 are "JSON in our error shape" | `dd/08:72` "requests that the edge blocks get none" | B. A static WAF or ALB body cannot hold a request id. The empty-or-omitted choice is not decided by dec; this is a gap for the boss. | `dd/06:24`, add: "These two bodies carry no `request_id` value." |
| F10 | MINOR | Admin route in the context diagram (older than v3.3) | `diagrams/03-3-system-context-and-boundaries-v3-aws.mmd:23` "HTTPS /v1/admin" | `dd/06:21` "Admin, escalation and quarantine routes: TBD" | B. A path allowlist built from A would open an undecided path. | mmd: `tadm -->|"HTTPS /v1"| fa`, then render the PNG. |
| F11 | MINOR | ALB fallback against the security group | `dd/08:36` and `dd/14:61` demo fallback "ALB HTTPS" when CloudFront is blocked | `dd/08:37` and `:54` "Both: security group allows only the CloudFront origin-facing prefix list" | Gap: in the fallback there is no CloudFront, so users are blocked. Boss answer 3 covers the normal path only. | `dd/14:61`, add: "In this fallback the public ALB security group also allows the user addresses (value TBD)." Boss to confirm. |
| F12 | MINOR | Pointer to the body limit value and the sizes | `dd/08:182` "body limit (value in [12.2])"; `dd/14:76` "Sizes per load step and monthly cost: [architecture]" | `dd/12` 12.2 has "size cap" with no value (value 16 KB is in `dd/08:70`); `architecture.md` 13.1 has no sizes (they are in `dd/07` 7.0) | The files that hold the values. | `dd/08:182`: "body limit 16 KB (8.3 row 4)". `dd/14:76`: "Sizes per load step: [07 7.0](07-scaling-failure-modes-and-recovery.md#70-v3-aws-failure-modes-scale-and-recovery); monthly cost: [2.5](02-quality-attributes.md#25-cost-monthly-us-east-1)." |
| F13 | MINOR | Is `open_streams` priced | `dd/02:101` prices "15 x $0.30" metrics, and the 15 include `open_streams` (`dd/09:21`, `:40`) | `dd/02:116` "Not priced: ... the `open_streams` metric and the two new alarms" | A (arithmetic). B copies dec 9. | `dd/02:116`: delete "the `open_streams` metric and". |

## Checked and found consistent
- Ports: api 8000, Kong 8000 and 8100, compose host 8100 to 8000, public ALB 443/demo 80, internal ALB 443/demo 80.
- Timeouts and keep-alives: public ALB 300 s, api 305 s, internal ALB 120 s, Kong 125 s and 65,000 ms, api deadline 60 s, ping 15 s.
- Drain: api 120 s, Kong 90 s, `stopTimeout` 120 s.
- Rate limits and fuses: 600/600/1,200 over `API_WORKERS`; 6 and 120 per minute; Kong 6000, sidecar 600.
- Body limit 16 KB, oversize Match.
- Error codes: 413 `INPUT_TOO_LONG`, 404 `NOT_FOUND`; no `PAYLOAD_TOO_LARGE`.
- Names: `api`/`kong`/`worker`, `fa-api`/`fa-kong`, `KONG_LLM_BASE_URL`, `KONG_STATUS_LISTEN`, `plan-ro`/`env-admin`/`eval-rw`/`prod-deploy`.
- Task sizes and counts per load step (the profile gap is F7); `open_streams` targets 60/30/30.
- Alarms prod 14, demo 4; metric names 15 and 10 (the gap is F8).
- Costs: L1/L2/L3 totals, AWS subtotals, demo $30.08; $28 AWS stop and $20 ledger stop kept apart.
- Retention 30 / 30 / 14 days; no live "keep 5".
- Security groups (08), prod network, DB connections 30 / 100 / 260 (380).
- WAF rule counts in the cost tables (demo 3).
- Deploy order and rollback order.
- Scheduled jobs: retention, weekly digest, drift, schema check, Langfuse check: no conflicting statement.
- ADR-068 to ADR-077 "Amends" lists match the status lines and dated paragraphs of the older ADRs.
- Diagrams main-02 to main-13, 04-1, 14-142, `big-picture.py`: no v3.2 edge-Kong, localhost-Kong, one-service or public-subnet-prod text.
- C1 partition trigger is in `dd/05-1:32`.
- Links and anchors between arch files (script over `arch/**/*.md`): none broken.
- Already recorded as open, so not a finding: `/readyz` through CloudFront against "only `/v1/*`" (`dd/10:31`); `/llm` exposure test (`dd/10:30`).

## Not checked
- Rendered PNG and SVG content (only their file times, all 2026-12-27).
- `diagrams/05-52` entities against `dd/05`; `dd/04-2` (superseded).
- `dd/05`, `05-1`, `12-1`, `13`, most of `12`: searched by term, not read in full.
- ADR-040 to ADR-067 bodies, except 040, 041, 052, 054, 066, 067 (others: status lines only).
