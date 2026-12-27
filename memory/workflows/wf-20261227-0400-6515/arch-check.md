# Arch check v3.3: merged verdict (2026-12-27)

**VERDICT: FAIL. 12 BLOCKING, 32 MINOR.**

Eight blockers are text fixes with a proposed wording (B1, B2, B4, B5, B7, B8, B11, B12). Four also need a boss decision (B3, B6, B9, B10). B5 has one point to confirm.

Paths are under `context/finadvisor/arch/`. `NN:line` = `deep-dive/NN-*.md`, `DL` = `decision-logs.md`, `dec` = `library/research/r6/decision-v3.3.md`.
Sources: `c1` = arch-check-1.md (contradictions, aabee45b6018340d8), `c2` = arch-check-2.md (K1-K6, ac49e3d86ebf206e8), `c3` = arch-check-3.md (walks, abde533d43163779a).
"Seen" = the reviewer opened the main quoted lines too. "Knowledge" = AWS or Terraform behaviour that nobody checked against documentation.

| Standard | Result | Why |
|---|---|---|
| K1 edge jobs, no user route to Kong | MET | 08:65-76, 06:85 |
| K2 how Kong is run | NOT MET | B4, B8 |
| K3 images | MET, with minors | 15:10-44; M12, M13, M14 |
| K4 rollback | NOT MET | B5, B6, B8 |
| K5 ECS or EKS | MET | ADR-068 |
| K6 everything as code | NOT MET | table 16.2 equals dec 11 (40 rows), but B3, B4, B6, B10 have no code path |
| Agrees with itself | NOT MET | B1, B2, B7 |
| Chat turn walk | NOT MET | B10, B11, B12 |
| Lost zone, timeout chains | MET | c3 walk 4 and chain table |

## BLOCKING

### B1. Checks call the public ALB, which accepts only CloudFront (c1 F1, c2 B5, c3 M2; seen)
- Evidence: 14:111 "`/readyz` 200 through the public ALB"; 14:92, 12:227, 08:213 `/llm` through the public ALB returns 404. Against 08:54 "from the CloudFront prefix list". 14:120 and 10:30 call the `/llm` test OPEN, so the files also disagree about it.
- Fix 14:111 Done: "ECS services stable; the `api` and `kong` target groups are healthy (target health API)."
- Fix 14:92, 12:227, 08:213 and 06:98: "Plan test: the public ALB has no Kong target and its default action is a fixed 404." This picks candidate 1 of 10:30; then close 10:30 and the TBD in 14:120.
- 09:144: "The path of `/readyz` in `80-smoke` is OPEN ([10](10-open-questions.md)); E7 decides."

### B2. Two stacks own the service task definitions (c1 F2, c3 M1; seen)
- Evidence: 14:55 `core` has "task definitions (except the drills)"; 16:27 "Task definitions, services, autoscaling | `terraform/app/`". The api needs the internal ALB name (06:129), which `app` makes. E7-T5 and E7-T8 would both define them.
- Fix 14:55, 14:88, 14:109: "job task definitions only (`migrate`, `seed`, ingest, `eval-probe`); service and drill task definitions are in `app`."
- Fix 16:27 path: "`terraform/app/` (services, drills), `terraform/core/` (job task definitions)".

### B3. `app` and `edge` need each other, and prod has no apply order (c2 B2, c3 B1; seen) - DECISION
- Evidence: 14:57 `edge` makes the Cognito app client and the public ALB listener rules; 14:111-112 `app` comes first. The api needs `COGNITO_APP_CLIENT_ID` (08:187) and missing config fails boot (06:126). `edge` needs the ALB that `app` makes. In prod, `infra-prod` applies `edge` and `deploy-prod` applies `app` (14:74); no text orders the two. `infra-prod` has no row in 14.5 or 14.5a.
- Effect: the demo api cannot start in `60-backend`; the first prod `edge` apply fails.
- Question 1: where do the ALBs, the listener rules and the app client go? Reviewer proposal, not checked by a checker: both ALBs, listeners and rules move to `core`; `edge` (CloudFront, app client) is applied second; `app` (services) third. This removes the cycle and fits `infra-prod` = `dns-prod`, `core`, `edge`, then `deploy-prod` = `app`. It changes 14:55-57, 14:91, 14:111-112, 14:132, 16:31, tickets E7-T5, T8, T9, T11, T21, T22, and the owner of the `origin.` and internal alias records in B4. Alternative (c3): listener rules in `app`, prod app client in `core`, demo in two applies.
- Question 2: which digest do the `core` job definitions take before any manifest exists? 16:63 says "every apply" reads the manifest. In the demo, `20-build-images` runs parallel with `30-infra` (14:87), so the digest is not known then either.
- After the decision: add the order to 14.4.1, and an `infra-prod` row to 14.5 and 14.5a.

### B4. No text says who makes the prod DNS records and certificate names (c2 B1, c3 M17; seen)
- Evidence: 16:32 and 14:74 say only "domain and certificates"; 15:67 "only then point DNS at prod"; 06:129 "`https://<internal ALB name>/llm`". dec 10c (E7-T22, E7-T23, NEW-D) has the answer; the arch does not.
- Fix (14.4.1, and 16:32): "`terraform/dns-prod/`: zone, ACM certificates for `origin.`, `app.` and the internal Kong name. `terraform/app/`: alias records for the internal name and `origin.` (ASSUMPTION). Only after the baseline deploy: CloudFront alias, `app.` record, WAF rate rule, Cognito callback." If B3 moves the ALBs to `core`, the two alias records move with them.

### B5. "One service per apply" cannot work with this manifest, and a partial failure has no rule (c2 B3, c3 B4; seen)
- Evidence: 16:63 the manifest holds "api and kong digests, SPA sha", is written only after the deploy passes, and "every apply" reads it. `api` and `worker` share one digest, so the api apply also changes the worker, against the order in 15:64-66. 16:65 "applies the last good manifest again" does not say if a healthy new `kong` goes back when `api` fails.
- Fix (16.3): "The manifest holds one digest each for `kong`, `api` and `worker`, and the SPA sha. `terraform/app/` has one image variable per service. A deploy overrides only the variable of the service it applies; services already done in this run keep the new value; the others keep the manifest value. When a step fails, the job applies the last good manifest to every service it changed, in rollback order, one per apply. The migration stays."
- Confirm: all changed services go back (c3 recommends it: only a whole manifest was tested).

### B6. No workflow does the rollbacks by hand (c2 B4; seen) - DECISION
- Evidence: 16:82 "the steps themselves are workflows and tasks". 14:82-100 lists none for an older manifest, SPA zip, index pointer in prod, or restore. `deploy-prod` takes only gate-passed digests (14:99). 14:156 says the demo has no in-place deploy, but dec 10c gives E7-T16 (demo) "rollback by manifest".
- Question: name, inputs, role and approval of the rollback path, and does it exist in the demo? Reviewer proposal: `deploy-prod` gets the input `manifest` (new, `current`, or an older version id) and `scope` (all or one service). `current` also covers a key rotation without a new image (c3 M11). Restore and index flip are run-tasks started by one `ops-prod` workflow (see B10).
- Then add it to 14.5, 14.5a and 16.2.

### B7. The IAM table forbids the eval run and does not name roles that jobs need (c3 B2, M5, M6; seen)
- Evidence: 08:89 `eval-rw` "write `evals/` ...; invoke nothing else". 14:113 runs `eval-run` as `eval-rw`, and 14:93 starts an `eval-probe` run-task and `ledger_export import`. Result: AccessDenied, no gate verdict.
- Also: 08:82-90 has no row for `plan-ro`, `prod-deploy`, `migrate`, `seed`, `eval-probe`, `schema-check` or the demo shared task. `seed` creates Cognito users (04:55), but no role has a `cognito-idp` grant.
- Fix 08:89: "`ecs:RunTask` and `ecs:DescribeTasks` for the `eval-probe` and ledger-import definitions of the env, `iam:PassRole` for their roles, read of their logs, env outputs and the smoke user; write `evals/` and the ledger export."
- Fix, new rows: "Each job family has its own task and execution role; only `migrate` and `seed` read the `fa_owner` password; `seed` has `cognito-idp:AdminCreateUser` and `AdminSetUserPassword` on the env pool." "Demo shared task role: the union of `api` and `worker`." "`prod-deploy`: apply `dns-prod`, `core`, `edge`, `app`; run the prod jobs; `iam:PassRole` for the named roles; demo ECR read; prod ECR push, sign and verify; state, manifest and SPA objects; CloudFront invalidation." "`plan-ro`: read only, plus state read."

### B8. A key rotation does not keep the old parameter, so rollback breaks (c3 B3; seen, effect is knowledge)
- Evidence: 08:97 "An old task definition ... still reads its old key"; 08:98 promises a 7-day window. No text keeps the old parameter in Terraform or the read grant for it (08:84 grants only the parameters named in the task definition). Knowledge: a renamed SSM parameter resource is destroyed and created again.
- Fix (08:97-98): "A rotation adds the `v2` parameter. `v1` stays in Terraform, and the execution role may read both, for the 7-day window. A second change then removes `v1`, and after it the old key is revoked. A leaked key skips the window. The same rule holds for the consumer key and for the ingest and eval sidecar keys."

### B9. The prod smoke test is promised but not defined (c2 B2, c3 B5; seen) - DECISION
- Evidence: DL:67 and 14:56 "post-deploy smoke test" covers what the demo cannot test; 15:67 needs it before DNS. 14:116 and 14:164 have no smoke step; no file gives its content, user or action. A Kong image with a broken key answers 4xx; the alarm counts target 5xx only (15:54).
- Proposed fix (15.6, 14:116, 14:164): "After `kong` and again after `api`, the job logs in as the smoke user of the smoke tenant, asks one fixed question through CloudFront and requires a `citation` and `done` without `degraded`. A failure fails the job (rule of B5)."
- Question: smoke tenant, its budget, its user, and the host name used before the `app.` cutover (the CloudFront default name, or a test alias).

### B10. Prod has no path to create tenants and `users` rows or to load the corpus (c3 B6; seen) - DECISION
- Evidence: 08:25-26 the api maps `sub` to a `users` row, else 401. 16:54 `cognito_user.py` makes only the Cognito user. 16:44 the seed is demo firms. 04:46 admin routes TBD. 14.5 has no prod ingest. Result: after a clean first deploy every turn is 401, or refuses on an empty index.
- Proposed fix (14.5, 14.4.1, 16.2): "Workflow `ops-prod` (approval, role `prod-deploy`) starts run-tasks: `tenant-create` (tenant, budget), `user-create` (Cognito user and `users` row together), `ingest` (public corpus). The first ingest runs before the DNS cutover."
- Question: part of the new ticket "ops scripts as code", or a new ticket? That ticket covers Cognito users only (dec 10c).

### B11. Resume needs a turn that goes on after the client disconnects; no text says so (c3 B7; seen)
- Evidence: 06:54-58 and 04:102-106 define a heartbeat from "the producer", and resume. 12:12 the pipeline is an `AsyncIterator[SseEvent]`; 04-1:15 and 09:118 only say that a turn settles after a disconnect. ADR-063 does not say it. A plain build cancels the turn with the response, so every resume ends as `UPSTREAM_INTERRUPTED`.
- Fix (12:46, turn rules): "The turn runs as its own task in the api process and writes to the Valkey stream. A client disconnect does not cancel it. It ends at `done`, `error` or `TURN_DEADLINE_S`, then saves and settles. On SIGTERM the process waits for running turns, up to the deadline."
- Keep 04:102 true: when Valkey is down, the live response still streams (so the response must not depend on reading Valkey). c3's own wording breaks this; do not use it.

### B12. A Kong or OpenAI outage charges tenants for calls that never happened (c3 B8; seen)
- Evidence: 09:120 "If ... `usage` is missing, add an `estimated` ledger row for the missing part, up to the amount". Every turn reserves at least $0.015 (09:116) before the embed call. $4 / $0.015 = about 266 turns empties a demo firm's month (ESTIMATE).
- Fix (09:120): "Estimate only when the provider may have billed. A call that did not reach the provider (connect error, 502/503/504 from the internal ALB before any byte, Kong 401, 404 or 429), or that the provider refused with 429, costs 0 and adds no row." Add the case to the E2-T11 tests (09:140). The dead-turn rule (09:123) stays.

## MINOR

| Id | Finding and evidence | Exact fix | Source |
|---|---|---|---|
| M1 | WAF rate rule without a profile: 08:71, 06:30, DL:201. Prod only in 11:68, 04:14 | "prod only: WAF 2,000 per 5 min per IP" | c1 F3, c2 M9 |
| M2 | 14:74 gives `deploy-prod` only `app`; 14:116 and 14:164 also give it the `core` job definitions | 14:74: "`deploy-prod` (`app`, and the `core` job definitions with a new digest)" | c1 F4, c3 M12 |
| M3 | DL:222 "last ticket of E7 or E8" against 14:41 and rules.md | "the last ticket of E8, after the production tickets" | c1 F5, c2 M18 |
| M4 | 14:32-36 CI job names differ from `ci.yml` and 16:18, 16:26 | Use `backend-static`, `backend-unit`, `backend-integration`, `trivy`, `pip-audit`, `gitleaks`, or say "row names are groups" | c1 F6 |
| M5 | ADR-071 Kong replicas and "minimum 2" have no profile (DL:170, 176); demo has 1 (14:56) | "Prod replicas: ..."; "In prod keep minimum 2 tasks ..." | c1 F7 |
| M6 | 11:95 and 04:37 let the demo emit `open_streams`; 09:21 says prod only | 11:95 "prod: `open_streams` drives api scaling"; 04:37 "(emitted in prod only)" | c1 F8 |
| M7 | Edge 413 and 404 bodies are "our error shape" with `request_id` (06:9, 06:24), but blocked requests have none (08:72) | 06:24 add: "These two bodies have no `request_id`." Boss confirms omit or empty | c1 F9 |
| M8 | Diagram 03-3 `.mmd:23` shows "HTTPS /v1/admin"; admin routes are TBD (06:21) | "HTTPS /v1"; render again | c1 F10 |
| M9 | CloudFront fallback (demo) cannot be reached: prefix list only (08:37, 08:54, 14:61) | 08:37 and 14:61: "Fallback only: the public ALB accepts the user addresses on 443 and has no secret-header rule." Boss confirms the source range | c1 F11, c2 M17 |
| M10 | Broken value pointers: 08:182 to 12.2 (no number there), 14:76 to architecture (no sizes there). Fuse has 3 values, one config key | 08:182 "16 KB (8.3 row 4)"; 14:76 link sizes to 07 7.0, cost to 02 2.5; name three fuse keys | c1 F12, c2 M9 |
| M11 | 02:116 says the `open_streams` metric is not priced; 02:101 prices 15 metrics | 02:116: delete "the `open_streams` metric and" | c1 F13 |
| M12 | Nothing proves to `deploy-prod` that a digest passed the gate (14:99, 13:98, 15:24); the certified sha for the SPA is not an input | "The report holds the image digests and the git sha; `deploy-prod` takes the run id of a green report." | c2 M14, c3 M9 |
| M13 | 15:25 no tool or trust policy for the signature check | "Tool and trust policy file: E8-T9 decides (UNCONFIRMED)" | c2 M13 |
| M14 | Weekly digest job (15:43): no workflow, role, scanner or fail rule | Name the workflow and role; "fails on a new HIGH or CRITICAL" (ASSUMPTION; boss confirms) | c2 M12 |
| M15 | 07:31 "delete by hand", against 16:10 | "fix Terraform or the allowlist, run `env-down` again; import a resource outside state, then destroy it" | c2 M1 |
| M16 | `bootstrap` and `github`: only the first apply has a path (16:22, 33, 52, 73; 14:84) | 16.4 steps 2 and 3: "first apply and each later change, from a laptop", or name a workflow. Boss picks | c2 M2 |
| M17 | No 16.2 row for: bootstrap bucket, log groups, ECR signing setup, weekly digest job, Resource Explorer index, cost tag `env` | Add them to the `bootstrap` and `core` rows; one new row for the weekly job | c2 M3 |
| M18 | X-Ray needs Transaction Search (09:12); no stack enables it, and 09:158 says demo only, though prod traces too | Add it to the `bootstrap` row, both accounts; correct 09:158 | c2 M4, c3 M18 |
| M19 | CloudFront log destination and retention are missing (08:74, 08:117) | Name both; add to the `edge` row. Boss or E7-T9 decides | c2 M5 |
| M20 | Kong upgrade rule of dec 3 is missing (only 11:70) | 06 6.5: "Upgrade: bump the base digest within 3.9.x, demo gate, rolling deploy. Rollback: previous manifest." | c2 M6 |
| M21 | Second consumer credential has no name and no removal time (08:99, 06:134, 12:181) | "`KONG_LLM_API_KEY_NEXT` (kong containers, optional). Remove the old one after the 7-day window." | c2 M7, c3 M10 |
| M22 | Sidecar `dependsOn` HEALTHY has no container health command (06:104) | "`kong health` (ASSUMPTION; E7-T7 tests it)" | c2 M8 |
| M23 | WAF managed rule groups are not named (04:14, 08:36). Knowledge: the AWS common set blocks bodies over 8 KB | Name the groups; "`SizeRestrictions_BODY` in count mode" | c2 M10, c3 M19 |
| M24 | Alarms that roll back have no threshold, period or missing-data rule (09:74-90). A dead worker sends no outbox age | "E8-T8 sets threshold and period (ESTIMATE); outbox age: missing data is breaching." Decide if `/llm` also counts `HTTPCode_ELB_5XX` | c2 M11, c3 M8 |
| M25 | Rollback drill (15:69, 14:210): no objects, environment or pass rule | "E8-T10 decides the objects and the pass rule", or list them | c2 M15 |
| M26 | Restore "switch" (15:56) has no code path | "E7-T24 defines the switch as code (import, apply)" | c2 M16 |
| M27 | The prod drift plan may need secret values behind the approval of the `prod` environment (16:66, 16:50; inference) | Say how Terraform holds the value (write-only or ignored), so `plan-ro` needs none | c2 M19 |
| M28 | "rolling deploy stable" (14:116) can be true after a rollback, and nothing keeps the old revision ACTIVE (knowledge). If the second part is true, automatic rollback fails and this is BLOCKING | "Pass only when the PRIMARY deployment is COMPLETED with the revision of this apply. `skip_destroy = true` on task definitions; prove both in E7-T16." | c3 M3, M4 |
| M29 | `schema-check` "daily" (16:42) has no trigger, role or alert; after an image rollback it would compare with the old fingerprint | "EventBridge schedule (ASSUMPTION); a failure goes to SNS. It stays on the image of the last migration." | c3 M7 |
| M30 | Demo sidecar fallback: Kong and api both use 8000 in one task (06:130, 08:54) | "In the fallback Kong listens on 8001; `KONG_LLM_BASE_URL=http://localhost:8001/llm`" | c3 M13 |
| M31 | Sweep check (a) may never be empty because of INACTIVE task definitions (14:139; knowledge) | "Ignore INACTIVE task definitions, or delete them" | c3 M15 |
| M32 | Request details missing: inbound `traceparent` is not stripped (09:14, 08:68-69); CloudFront header forwarding is not listed (09:44, 04:14); a POST retry while the turn runs has no reply (12:34); the header that carries the Kong key is TBD without an owner (06:98) | "The api drops inbound `traceparent`." "The `/v1/*` policy forwards `Authorization`, `Idempotency-Key`, `Last-Event-ID`, `CloudFront-Viewer-Address`." "While the turn runs, POST returns its resume stream." "E2-T2 sets the key header." | c3 M16, M17, M20; reviewer |

## Merge notes
- The checkers do not contradict each other on facts. c2 and c3 gave the public ALB check different severity; BLOCKING stands, because the check can never pass.
- c3 M5 and M6 (missing roles) went up into B7. c3 M14 (no manifest on the first apply) went into B3. c3 M11 went into B6.
- Not findings, already recorded as open: `/readyz` path (10:31), `STOPSIGNAL`, digest copy, the AWS provider after a rollback, the 25 min cap.
- Consistent everywhere: ports, timeouts, drain, rate limits, error codes, names, task sizes, costs, spend stops, retention, security groups, DB connections, deploy order, ADR status lines, links and anchors (list in c1).

## Not checked
- AWS, Terraform, Kong and uvicorn behaviour: no web, nothing run.
- Rendered PNG and SVG content; diagram 05-52 against 05.
- 05, 05-1, 12-1, 13 and older ADR bodies: searched by term, not read in full.
- The fix texts were not checked by a second agent. The proposals in B3 and B6 are the reviewer's own.
