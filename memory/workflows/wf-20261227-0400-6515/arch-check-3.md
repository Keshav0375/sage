# arch-check-3: five scenario walks of FinAdvisor v3.3 (2026-12-27)

Checker: researcher:skeptic. Text only; nothing was run. No web research. Claims about AWS, Terraform or Kong behaviour that the text does not state are marked "from knowledge, not checked".

Paths are under `context/finadvisor/arch/`. `A` = architecture.md, `DL` = decision-logs.md, `04-1` = deep-dive/04-1-key-flows.md, other two-digit numbers = deep-dive/NN-*.md.

Result: **8 BLOCKING, 20 MINOR.** B = BLOCKING, M = MINOR.

## Walk 1: one chat turn in prod

| # | Step | file:line | Result |
|---|---|---|---|
| 1 | Tenant and `users` row exist, corpus is indexed | 08:25-26, 16:44, 16:54 | B6 |
| 2 | Browser -> CloudFront + WAF -> public ALB (HTTPS, prefix list, secret header, 443) | 04:14, 08:37, 08:54 | OK; M17 (header forwarding, `origin.` record) |
| 3 | Forged `X-FA-*` and identity headers stripped; headers rebuilt | 08:68-69, 12:22 | OK; `traceparent` not covered: M16 |
| 4 | Body over 16 KB: WAF 413 `INPUT_TOO_LONG` JSON | 08:70, 06:24 | OK; M19 |
| 5 | Fuse, request id, JWT, principal, user and tenant limits | 08:71-72, 08:25, 06:32 | OK |
| 6 | Turn row, guard, budget reserve, cache, embed | 12:34-35 | OK; M20 (retry of a running turn) |
| 7 | api -> internal ALB (SG 443) -> Kong 8000, health 8100; kong -> OpenAI 443 via NAT; SSM key by execution role | 08:55, 08:58-59, 08:84 | OK; M17 (internal ALB DNS record) |
| 8 | Hybrid SQL, rerank, gate, answer stream | 12:36-42 | OK |
| 9 | SSE back with 15 s ping; verifiers per sentence; Valkey stream | 08:74, 12:111-116 | OK |
| 10 | Dropped stream, resume with `Last-Event-ID` | 06:54-58, 04-1:15 | B7 |
| 11 | Save message + outbox, settle; worker relays to `events/` (worker role) | 12:45, 08:87 | OK |
| 12 | Traces: plugin generation, SDK spans, X-Ray | 06:110-117, 09:12-14 | OK; M18 |
| 13 | Kong down: passages only, `/readyz` and api health unaffected | 07:20, 09:144 | degrade OK; money wrong: B8 |

## Walk 2: prod deploy with a failed Kong image; then a failure at api

| # | Step | file:line | Result |
|---|---|---|---|
| 1 | Input digests that passed the demo gate; approval | 14:99, 15:24 | M9 |
| 2 | Copy, compare, sign, verify (demo repo read by ECR policy) | 15:24-30 | OK (copy digest UNCONFIRMED, fails closed); role grants M6 |
| 3 | Apply `core` job definitions, run `migrate`, `jobs schema-check` | 14:116, 14:164 | M12, M5, M7 |
| 4 | Apply `app` for kong only (100%/200%, SG, execution role, drain 90 s) | 15:64-66 | OK only if digests are per service: B4 |
| 5 | Circuit breaker or `/llm` 5xx alarm | 15:54, 09:88-90 | B5 (no traffic or test), M8 |
| 6 | Automatic rollback to last COMPLETED deployment | 15:54 | M4 |
| 7 | Terraform state and manifest after it | 16:63-65 | provider behaviour is UNCONFIRMED with a test (accepted); job passes on "stable": M3; job definitions keep the new digest: M7 |
| 8 | api, worker, SPA after kong | 15:64 | not reached on failure |
| 9 | api fails after kong passed | 15:65, 16:63-65 | B4 |
| 10 | Operator sees: red job, SNS alarm mail | 14:116, 09:74-90 | M8 |

Good on this walk: the migration stays (expand-only, 15:65); the manifest is not overwritten by a failed deploy when step 7 is detected.

## Walk 3: rotate OpenAI key, then consumer key, then roll back an image

| # | Step | file:line | Result |
|---|---|---|---|
| 1 | Provider key created, GitHub secret set (manual) | 16:75-76 | OK |
| 2 | New SSM name written by Terraform `core` (`infra-prod`) | 16:30, 16:66 | B3 |
| 3 | New `kong` service revision reads `.../openai/v2`; ingest and eval sidecar definitions read their own project's name | 08:97, 14:59 | name per task definition OK; which workflow: M11 |
| 4 | Old revision still reads `.../openai/v1` | 08:97, 08:84 | B3 (parameter and grant not kept) |
| 5 | Revoke old key after 7 days; leaked key at once | 08:98 | OK (accepted) |
| 6 | Consumer key: Kong takes both, then callers, then remove | 08:99, 06:134, 12:181 | M10 |
| 7 | Image rollback by hand: older manifest + current parameter names = new revision with old image and new key | 16:64 | OK |
| 8 | Automatic rollback: previous revision, previous parameter name | 15:52-54 | OK only with B3 fixed; M4 |
| 9 | Sidecars and drills read the new consumer key name (job definitions in `core`, drills in `app`) | 14:55-56 | OK if both stacks are applied (M12) |

## Walk 4: one availability zone lost in prod

| # | Step | file:line | Result |
|---|---|---|---|
| 1 | Public ALB and internal ALB keep the other zone | 04:17-18, 08:41 | OK |
| 2 | NAT in the surviving zone | 08:41 | OK |
| 3 | api floor 2; one-zone capacity at L1/L2/L3; fuse 500/min per task at L3 < 600 | 07:54-56, 08:71 | OK (tight, stated) |
| 4 | kong min 2 over 2 zones; healthy < 2 alarm | 07:55, 09:87 | OK |
| 5 | worker: ECS replaces it in the other zone; outbox age alarm | 07:56, 09:86 | OK; M8 (missing data) |
| 6 | RDS standby; `/healthz` keeps tasks alive while `/readyz` is red | 07:12, 09:144 | OK |
| 7 | Valkey replica; a gap in the stream gives replay or retryable error | 06:55-56 | OK |
| 8 | Streams on lost tasks: 30 s heartbeat, replay or `UPSTREAM_INTERRUPTED`; dead turn settled after 5 min | 06:56, 09:109 | OK (B7 also applies) |
| 9 | Scale-out on `open_streams` or CPU, per process, max 18; DB connections under 60% | 07:59-66, 07:66-72 | OK |
| 10 | Alarms to the operator | 09:74-90 | M8 (no thresholds) |

No zone-specific blocker found.

## Walk 5: demo env-up, then env-down

| # | Step | file:line | Result |
|---|---|---|---|
| 1 | Preflight: $28 AWS, $20 ledger, 6 months | 14:86 | OK |
| 2 | Build `fa-api`, `fa-kong` | 14:58 | OK ("built once per git sha") |
| 3 | `core`: VPC, RDS, Cognito pool, SSM, task definitions | 14:55 | M1, M14 |
| 4 | migrate + seed (9 Cognito users) | 04:54-55 | M5 |
| 5 | ingest with Kong sidecar and ingest key | 06:104, 08:56, 08:87 | OK |
| 6 | `app`: task + kong service + 2 ALBs; "Done: /readyz 200 through the public ALB" | 14:56, 14:111 | B1, M2 |
| 7 | `edge` + SPA + `80-smoke` | 14:57, 14:112 | B1; `/llm` and `/readyz` reach are marked OPEN (10) |
| 8 | evals (`eval_suite`) and report | 14:93, 14:113-114, 08:89 | B2 |
| 9 | Spend stop, TTL, layer 1 and layer 2 reaper | 14:86, 14:141-150 | OK |
| 10 | env-down: export ledger, services to 0, destroy edge + app in parallel, S3, core | 14:130-135 | M14; parallel destroy: see B1 fix |
| 11 | Sweep | 14:139 | M15 |
| 12 | Persists: bootstrap bucket, ECR, Budgets, SNS; next env-up imports the ledger | 09:146, 14:89 | OK |
| 13 | 25 min cap, fallback sidecar | 14:63, 06:130, 08:54 | cap: accepted and measured; fallback: M13 |

## Timeout and drain chains

| Chain | Values | Result |
|---|---|---|
| Public stream | ping 15 s < CloudFront 30 s; ALB idle 300 < api keep-alive 305 (08:37, 08:74) | OK |
| Model call | api deadline 60 < Kong read 65 < internal ALB idle 120 < Kong keep-alive 125 (06:102) | OK |
| api drain | turn 60 < deregistration 120; SIGTERM after drain; `stopTimeout` 120 (07:79-86) | OK for connected streams; detached producers: B7 |
| Kong drain | 65 < deregistration 90; `kong quit` 90 < `stopTimeout` 120 | OK (`STOPSIGNAL` UNCONFIRMED, accepted) |
| Resume | heartbeat 10 < XREAD 15 < dead-producer 30 (06:56) | OK |

## BLOCKING

### B1. `app` and `edge` need each other (walk 5 step 6-7; prod first deploy)
- Evidence: 14:55 "Cognito pool (no app client)"; 14:57 `edge` holds "Cognito app client created or updated here ... public ALB listener rules"; 14:111-112 `app` is applied first, `edge` after; 08:187 the api needs `COGNITO_APP_CLIENT_ID`; 06:126 "missing config fails boot". Prod: 14:74 `infra-prod` applies `edge`, `deploy-prod` applies `app`; `edge` rules need a listener that only `app` creates. 15:67 gives no order between the two workflows. Search for another statement (`APP_CLIENT|app client`) finds only 08:187 and 14:57, 14:61, 14:112.
- Effect: demo api cannot start in `60-backend`; first prod `infra-prod` apply of `edge` fails.
- Fix text: "The public ALB listener rules and the secret-header rule belong to `app`, with the listener. The Cognito app client is applied before the api starts: in prod it is in `core` (the callback URL uses our domain); in demo `60-backend` creates the CloudFront distribution and the app client before the services (ASSUMPTION: split `edge`, or two applies). First prod apply order: `dns-prod`, `core`, `app` (baseline), `edge`." Question to decide: split `edge` or move both into `app`.

### B2. `eval-rw` cannot start the eval run (walk 5 step 8)
- Evidence: 08:89 "`eval-rw` (OIDC) | write `evals/` in the bootstrap bucket; invoke nothing else"; 14:113 `eval-run` runs as `eval-rw`; 14:93 it needs "an `eval-probe` run-task" and then "`ledger_export import`" (RDS is private).
- Effect: AccessDenied; no release gate verdict.
- Fix text: "`eval-rw`: `ecs:RunTask` and `ecs:DescribeTasks` for the `eval-probe` and ledger-import task definitions of the env, `iam:PassRole` for their two roles, read of logs, env outputs and the smoke user, write of `evals/`."

### B3. A rotation does not keep the old parameter or the right to read it (walk 3 steps 2, 4, 8)
- Evidence: 08:97 "An old task definition reads the current value of its parameter, so it still reads its old key"; 16:30 SSM names are in `terraform/core/`; 08:84 execution role reads "the SSM parameters named in that task definition's `secrets`". No text keeps `v1` (search `old parameter|ignore_changes|SSM.*(delete|removed)`: only the digest rule in DL:17, 16:61).
- From knowledge, not checked: a changed `aws_ssm_parameter` name replaces the resource, so Terraform deletes `v1` when it creates `v2`. The execution role is one per service, so a policy that names only `v2` also stops the old revision.
- Effect: during the rollout, and at any automatic rollback, old-revision tasks fail to start. The 7-day window of 08:98 does not exist.
- Fix text: "A rotation adds the `v2` parameter. `v1` stays in Terraform, and the execution role may read both, for the 7-day rollback window. A second change then removes `v1`, and after it the provider key is revoked. A leaked key skips the window."

### B4. The text does not say what happens when a later service fails (walk 2 step 9)
- Evidence: 16:63 the manifest is written "After a deploy passes" and holds "api and kong digests, SPA sha"; 16:65 "The deploy job fails and applies the last good manifest again"; 15:65-66 "Rollback order: SPA, `worker`, `api`, `kong`", "one service per apply". DL ADR-074 has no partial case.
- Effect: (a) kong new and api rolled back: "apply the last good manifest" also downgrades the healthy kong, or does not, and then drift is red and the next apply downgrades it without a word. (b) `worker` runs `fa-api` but the manifest has no worker digest: with one `api` digest variable, the api apply also changes the worker, so the deploy order cannot work. E8-T9 cannot be written.
- Question to decide: on a failure at service N, do services before N stay new or go back? Recommendation: all go back, in the order of 15:65, because only a whole manifest was tested.
- Fix text (16.3): "The manifest holds one digest each for `kong`, `api` and `worker`, and the job definitions use the `api` and `kong` entries. When a step fails, the job applies the last good manifest to every service it already changed, in rollback order, one per apply, and to the job definitions."

### B5. The post-deploy smoke test is promised and does not exist (walk 2 step 5)
- Evidence: DL:67 "In prod the post-deploy smoke test and the load test cover them"; 14:56 says the same. 14:116 and 14:164 (`deploy-prod`) have no smoke step. 15:67 has one for the first deploy only. Search `post-deploy|smoke test`: DL:67, DL:96, 14:56, 15:55, 15:67; none gives content, user or action.
- Effect: a Kong image that is healthy on `/status/ready` but has a broken route or key answers 4xx. The breaker does not see it, the alarm counts target 5xx only (15:54), and with no traffic at deploy time nothing fires. The deploy goes on to api and worker. From knowledge, not checked: ALB-made 502/503 are `HTTPCode_ELB_5XX`, not in that metric either.
- Fix text (15.6): "After `kong`, and again after `api`, the job runs a smoke test: log in as the prod smoke user of the smoke tenant, ask one fixed question through CloudFront, require a `citation` and a `done` without `degraded`. A failure fails the job and applies the last good manifest." Question to decide: the smoke tenant, its budget, and who creates its user (B6).

### B6. Prod has no way to get tenants, users rows or a corpus (walk 1 step 1)
- Evidence: 08:25-26 the api maps `sub` to `users.idp_sub`; "Unknown tenant or user is `UNAUTHENTICATED`". 16:54 `cognito_user.py` makes the Cognito user only, run from a workflow (RDS is private). 16:44 seed is "demo firms", "forward fix in prod". 06:21 admin routes are TBD. 14.5 has no prod ingest workflow; the prod roles are `plan-ro` and `prod-deploy` (14:13). Search `(ingest|corpus|tenant|seed).{0,60}prod` over all target files: no step that loads prod.
- Effect: after a clean first deploy every chat turn is 401; with a user row added, the index is empty and every turn refuses.
- Fix text (14.4.1, 16.2): "A prod ops workflow (approval, role `prod-deploy`) runs `ecs run-task` jobs: `tenant-create` (tenant and budget), `user-create` (Cognito user and the `users` row in one job) and `ingest` (public corpus). The first ingest runs before the DNS cutover." Question to decide: is this new ticket, or part of new ticket ops scripts.

### B7. Resume needs a producer that outlives the client, and the text does not say so (walk 1 step 10)
- Evidence: 12:12 `answer(...) -> AsyncIterator[SseEvent]`; 09:118 and 04-1:15 the turn ends "also after an error or a client disconnect". Search `disconnect|detach|background task|keeps running|outlive`: only those two lines.
- Effect: the plain build ties the model stream to the response. A dropped connection cancels it, so resume finds no heartbeat, waits 30 s and returns a partial or `UPSTREAM_INTERRUPTED`. E2-T9 cannot fix the behaviour from the text.
- Fix text (12.2 turn rules, 12:46): "The turn runs as its own task in the api process. It writes to the Valkey stream; the POST response and the resume route only read it. A client disconnect does not cancel it. It ends at `done`, `error` or `TURN_DEADLINE_S`, then saves and settles. On SIGTERM the process waits for running turns, up to the deadline."
- From knowledge, not checked: ELB ends deregistration early when a target has no open request, so the SIGTERM wait is needed.

### B8. With Kong down, turns are charged for calls that never happened (walk 1 step 13)
- Evidence: 09:120 "If a ledger append failed or `usage` is missing, add an `estimated` ledger row for the missing part, up to the amount"; every turn reserves at least $0.015 before the embed call (09:116, 12:35-36).
- Effect (arithmetic): a passages-only turn has no `usage`, so it can be charged $0.015. At 120 turns a minute per tenant that is $1.80 a minute; a $4 demo firm is used up after about 266 turns. After Kong is back the tenant still gets passages only, for the rest of the month. Same for an OpenAI outage.
- Fix text (9.5 Settle): "A call that did not reach the provider (connect error, 502/503/504 from the internal ALB before any byte, Kong 401, 404 or 429) costs 0 and adds no estimated row. Estimate only when the provider may have billed." Add this case to the E2-T11 tests.

## MINOR

| Id | Walk | Missing or wrong | Evidence | Fix text |
|---|---|---|---|---|
| M1 | 5.3 | `core` holds "task definitions (except the drills)", but api and worker also need the internal ALB name, which `app` makes in demo | 14:55 vs 14:56 "because they need the internal ALB name", 06:129, 16:27 (task definitions in `terraform/app/`) | "`core` holds the job definitions only (migrate, seed, ingest, eval-probe); service and drill definitions are in `app`." |
| M2 | 5.6 | The `60-backend` Done check cannot run: the SG admits CloudFront only, and listener rules come in the next step | 14:111 "`/readyz` 200 through the public ALB"; 08:54; 14:112 | "Done: both target groups healthy (ALB target health API)." |
| M3 | 2.7 | "rolling deploy stable" is also true after a rollback; the job could write the bad digest to the manifest | 14:116 "rolling deploy stable". From knowledge, not checked: `services-stable` passes after a rollback. 16:65 names a test for the provider, not this check | "A step passes only when the PRIMARY deployment is COMPLETED and runs the revision that this apply registered." |
| M4 | 2.6, 3.8 | Nothing keeps the previous task definition revision ACTIVE. From knowledge, not checked: Terraform deregisters it on replace, and ECS may refuse a rollback to an INACTIVE revision. If true this blocks automatic rollback | 15:52 "automatic to the last COMPLETED deployment"; search `skip_destroy`: none | "`skip_destroy = true` on every task definition; prove with a forced bad image in E7-T16." |
| M5 | 2.3, 5.4 | Job and demo roles are missing: seed creates Cognito users but no role has `cognito-idp`; no role for migrate, eval-probe, schema-check (and which execution role reads the `fa_owner` password); the demo shared task's role is not named (the `api` role has no S3 write, the worker writes `events/`) | 04:55; 08:80-89; search `cognito-idp|AdminCreateUser`: none | "Each job family has its own task and execution role; only migrate and seed read the `fa_owner` password; seed has `cognito-idp:AdminCreateUser` and `AdminSetUserPassword` on the env pool. The demo task role is the union of `api` and `worker`." |
| M6 | 2 | `prod-deploy` and `plan-ro` have no row in the IAM table | 08:82-90; 08:48 names them only | Add a row: register task definitions, update services, run migrate and schema-check, `iam:PassRole` for the named roles, demo ECR read, prod ECR push and signature read, state and manifest objects, SPA upload and invalidation. |
| M7 | 2.3, 2.7 | (a) `schema-check` "daily" has no trigger, role or alert. (b) After a rollback that keeps the migration, job definitions either keep the new image (drift red) or return to the old fingerprint (schema-check red daily) | 16:42, 15:56, 16:65 | "An EventBridge schedule runs it (ASSUMPTION); a failure alerts SNS. Job definitions follow the manifest, except `schema-check`, which stays on the image of the last migration." |
| M8 | 2.5, 4 | Rollback and paging alarms have no threshold, period or missing-data rule (5xx, `/llm` errors, healthy tasks, outbox age). A dead worker sends no `outbox_oldest_age_s` | 09:75-88; search `missing data|treat_missing`: none | "E8-T8 sets threshold and period (ESTIMATE); outbox age treats missing data as breaching; the `/llm` alarm also counts `HTTPCode_ELB_5XX`" (the last part needs a decision: ADR-074 names target 5xx). |
| M9 | 2.1 | `deploy-prod` cannot tell that the input digests passed the gate; "fail if the digest differs" only compares the copy | 14:99, 15:24, 14:162 | Question: should the env-up gate write a certification record (digests, verdict) that `deploy-prod` reads? Recommendation: yes, one JSON object in the demo bucket. |
| M10 | 3.6 | No config key for the second Kong credential, and no wait before the old one is removed | 08:99 "then remove the old one"; 12:181 one `KONG_LLM_API_KEY`; search `KONG_LLM_API_KEY_NEXT|second credential`: none | "`KONG_LLM_API_KEY_NEXT` (kong containers, optional). Remove the old credential after the 7-day window." |
| M11 | 3.3 | No workflow is named for a prod rotation; `deploy-prod` takes gate-passed digests as input | 14:99, 08:97 | "`deploy-prod` also accepts `manifest=current` to apply configuration with no new image." |
| M12 | 2.3 | `deploy-prod` applies `core` job definitions, but 14.4.1 gives it `app` only and `core` to `infra-prod`; one state file means the whole stack or `-target` | 14:74 vs 14:116 | "Job definitions are in their own stack `jobs` (or in `app`), applied by `deploy-prod`." |
| M13 | 5.13 | Fallback sidecar: Kong and the api both listen on 8000 in one task network | 14:63, 06:130, 08:54 `api:8000` | "In the fallback `KONG_PROXY_LISTEN=0.0.0.0:8001` and `KONG_LLM_BASE_URL=http://localhost:8001/llm`." |
| M14 | 5.3, 5.10 | No manifest exists on a first apply or after a failed env-up, yet "every apply" reads it | 16:63 | "A deploy passes digests as inputs; `destroy` needs no manifest (placeholder digest)." |
| M15 | 5.11 | From knowledge, not checked: deregistered ECS task definitions can still come back from the tagging API, so sweep check (a) is never empty | 14:139 | "Sweep ignores INACTIVE task definitions (or deletes them)." |
| M16 | 1.3 | The api "reads or sets `traceparent`" from the browser; sampling hashes the trace id, so a client can force or avoid Langfuse traces | 09:14, 08:68-69 (not in the strip list) | "The api drops an inbound `traceparent` and starts its own trace." |
| M17 | 1.2, 1.7 | No text says that CloudFront forwards `CloudFront-Viewer-Address` (and `Authorization`, `Idempotency-Key`, `Last-Event-ID`), or which stack makes the `origin.` and internal ALB DNS records | 09:44, 04:14, 14:74; search `origin request|alias record|private zone|`origin\.``: none | "The `/v1/*` origin request policy forwards these headers. `app` creates both alias records (ASSUMPTION, decision 10c E7-T22)." |
| M18 | 1.12 | X-Ray OTLP needs Transaction Search, which the text puts "only on the demo env"; no stack enables it | 09:158 vs 09:12 | "Terraform `bootstrap` enables Transaction Search in both accounts", or state that prod has no X-Ray. |
| M19 | 1.4 | The WAF managed rule groups are not named. From knowledge, not checked: the AWS common rule set blocks bodies over 8 KB with 403, under our 16 KB limit | 08:36 "WAF managed rules", 08:70 | "Name the groups; set `SizeRestrictions_BODY` to count." |
| M20 | 1.6 | A POST retry with the same key while the turn still runs has no defined reply | 12:34 "duplicate replays stored result", 06:14 | "While the turn runs, the POST returns the resume stream of that turn." |

## Not checked
- AWS, Terraform, Kong and uvicorn behaviour (marked above); nothing was run.
- epic/ tickets, FinAdvisor code, deep-dive 00 and history, prices and cost arithmetic.
- Diagrams were read as text; the PNG and SVG files were not opened.
