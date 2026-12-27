# Skeptic report: decision-v3.3.md (attempt 3, 2026-12-27)

Verdict: not ready. 10 BLOCKING, 17 MINOR, 1 ruling in doubt.

Keys: `dec` = `context/finadvisor/library/research/r6/decision-v3.3.md`; `T/` = `context/finadvisor/epic/<epic>/tickets/`; `A/` = `context/finadvisor/arch/`; `FA/` = `/Users/keshav/Projects/FinAdvisor/`.

## BLOCKING

### B1. Circular dependency: prod certificate and internal DNS name
- Evidence: dec:372 (E7-T22: "internal ALB with HTTPS"), dec:373 (E7-T23 gets "internal name and certificate", new dep E8-T9), dec:413. T/E7-T23 has `depends_on ["E7-T9","E7-T22"]` and builds `dns-prod` and ACM. T/E7-T22 item 5 makes `certificate_arn` required. T/E8-T9 (the first real deploy) depends on E7-T22.
- So E7-T22 and E8-T9 need a certificate and name that only E7-T23 creates, and E7-T23 waits for E8-T9. The declared `depends_on` graph is acyclic; the cycle is in the content.
- Fix: split E7-T23. New ticket before E7-T22: `terraform/dns-prod/` (zone, ACM certificates for `origin.`, `app.` and the internal Kong name, DNS validation). E7-T22 depends on it. E7-T23 keeps only the CloudFront alias, the `app.` record, the WAF rate rule and the Cognito callback ("DNS cutover after the baseline deploy").

### B2. No way to apply prod `core`, `edge`, `dns-prod` as code (K6)
- Evidence: dec:431-436 give "Apply" as `30-infra`, `60-backend`, `70-frontend`. T/E7-T10 makes every one of these jobs refuse the prod account. T/E8-T9 item 5 applies only `app`. dec:468-482 lists no manual apply for these stacks.
- Also: the migrate task definition is in `core` (T/E7-T5, T/E7-T10 item 8). `run-task` cannot override the image, so deploy-prod would migrate with the old image unless it applies `core` too.
- Fix: add ticket "`.github/workflows/infra-prod.yml`": plan, `prod` environment approval, apply of `dns-prod`, `core`, `edge` with role `prod-deploy`. E8-T9 applies the `core` job definitions with the new digest before it runs `migrate`. Add both to the section 11 "Apply" column.

### B3. `open_streams` is measured per process, not per task
- Evidence: dec:147 ("open_streams per task", target 40). T/E7-T22 item 2 sets `API_WORKERS` = vCPU count, so a 2 vCPU task runs 2 processes. T/E8-T3 emits EMF from the process to stdout with dimension `env_id` only. A CloudWatch `Average` then averages over process samples: with 2 workers the policy scales at about 80 streams per task, not 40.
- The same applies to the fuse: dec:80 "api in-process counter ... per minute per task" becomes 2x per task.
- Fix in dec section 4 and E8-T3/E7-T22: each process emits its own count and the target is per process (= per-task target / `API_WORKERS`), or use metric math `SUM / RunningTaskCount`. In section 2 job 5 and NEW-A: per-process limit = per-task limit / `API_WORKERS`. Add a test with `API_WORKERS=2`.

### B4. A central Kong hits the `/llm` loop guard (600 a minute per replica)
- Evidence: dec:113 ("`local`, per replica, loop guard only"). T/E2-T2 line 23 and 66: per route, `limit_by: consumer`, default 600. There is one consumer. No AWS ticket (E7-T8, E7-T22) sets `KONG_LLM_RATE_LIMIT_PER_MINUTE`.
- Today each task has its own Kong (L3: 3,000 calls a minute / 12 = 250 per route). v3.3 has about 3 replicas: 1,000 per route per replica at L3, 1,500 with the minimum of 2. Load test at 1.5x: 2,250. Kong answers 429 on answer, rerank and embeddings.
- T/E2-T3 line 60 may raise the default after a live spike, but nothing guarantees it.
- Fix: E7-T7 and E7-T22 set `KONG_LLM_RATE_LIMIT_PER_MINUTE=6000` (ESTIMATE) on the `kong` service, with a plan test. E8-T10 pass criteria: no `/llm` 429 from Kong.

### B5. uvicorn keep-alive is shorter than the ALB idle time
- Evidence: dec:82 ("public ALB idle 300 s"), dec:55-59 (the ALB now targets the api directly). FA/backend/src/entrypoint.py:70 runs `uvicorn.run(...)` with no `timeout_keep_alive` (default 5 s). r6/delivery-facts.md section 1 says keep-alive 5 s "must exceed ALB idle"; the decision dropped it. Result: intermittent 502 (inference from that source).
- Same class on the second leg: internal ALB idle 120 s (dec:106) against Kong's nginx client keep-alive (nginx default 75 s; Kong 3.9.5 value not checked).
- Fix: NEW-A sets `timeout_keep_alive=305` in `run_api`. E7-T7 sets `KONG_NGINX_HTTP_KEEPALIVE_TIMEOUT=125s`. Add both to the section 3 and section 2 tables.

### B6. The layer-2 TTL reaper is not in the change list
- Evidence: dec:399 ("No change found: ... E7-T15"). T/E7-T15: the Lambda "sets the ECS service desired count to 0 and deletes the ALB and RDS instance". v3.3 has two services and two ALBs. The `kong` service and the internal ALB stay up and bill after a reap. ADR-052 names one of each.
- Fix: add E7-T15 to "Changed": set all ECS services of the env to 0 and delete all ALBs by the `env` tag; test with two of each. Name ADR-052 (reaper, and "$0.14 per hour" becomes about $0.19) in ADR-075. Changed count becomes 27.

### B7. Drain 90 s contradicts ADR-063 (120 s), and the contradiction is not named
- Evidence: dec:110 and dec:151 (deregistration 90 s). dec:158 says "Keeps ADR-063 (resume, drain)". A/decision-logs.md ADR-063: "The drain time and the stop timeout are 120 s." T/E7-T8 line 27 and T/E7-T22 item 3 test `deregistration_delay=120`; A/deep-dive/14 14.8 says drain 120 s.
- Fix: keep 120 s for the `api` target group (no ticket changes). Use 90 s only for Kong and say so in dec:151. If 90 s is wanted for the api, amend ADR-063 in ADR-072 and change E7-T8, E7-T22 and DD 07 and 14.

### B8. Two of the rollback triggers in section 6 have no ticket, and one has no metric
- Evidence: dec:193 (worker: outbox-age alarm), dec:194 (Kong: "`/llm` error alarm"). T/E8-T9 item 5 wires only `fa-api-5xx` and `fa-ttft-p95`. dec:378-379 add the alarms but do not wire them to the `kong` or `worker` deployment. No metric for `/llm` errors exists (dec:376 adds only `open_streams`).
- Fix: define `/llm` errors = internal ALB `HTTPCode_Target_5XX_Count` for the kong target group. E8-T8 creates it; E8-T9 sets `deployment_configuration.alarms` for `kong` (that alarm) and `worker` (outbox age), with plan tests.

### B9. "Everything as code" table misses items (K6, "all database logic, everything")
- Evidence: dec:420-455. Not present: (a) `FA/warehouse/dbt/`, Athena workgroup, Glue (T/E4-T9, database logic); (b) the TTL reaper Lambda and its EventBridge schedule (T/E7-T15); (c) `scripts/infra/`, `infra/accounts.json`, `infra/sweep-allowlist.json` (T/E7-T10, T11); (d) Cognito users (ADR-042 "admin-created users"): seed code or manual step; (e) Langfuse project objects (datasets, score configs, model prices) or a manual step; (f) `tests/load/` stub (T/E8-T10).
- Fix: add one row each (path, "new", tool, CI check, apply, drift, rollback, ticket). Where no code path exists (prod Cognito users, Langfuse settings), add it to 11.2.

### B10. No drift check for the database schema, roles, grants or RLS
- Evidence: dec:446 ("none for the full schema (gap)"), dec:490. K6 (frame.md) requires "how drift is found" for each item. FA/backend/migrations/env.py:14 has `target_metadata = None`, so `alembic check` cannot work.
- Fix: new job `jobs schema-check` in `fa-api`: read the catalogs (columns, `pg_get_indexdef`, `pg_policies`, role flags, grants, `alembic_version`), compare with a committed fingerprint file that CI regenerates from the migrations on empty PG17 and diffs. Run it as a daily `run-task` in prod and after migrate. Add to NEW-B (or a new E7 ticket) and to dec:446-447.

## MINOR

| Id | Defect | Evidence | Exact fix |
|---|---|---|---|
| m1 | Section 1 platform costs ($214 / $357 / $552) do not match section 9 ($222.85 / $395.03 / $714.26). Section 9's L3 value is above the EKS $635, because the EKS row leaves out LCU and NAT data. Also "platform difference is at most about 10%" is wrong: R1 and dec:292 say platform **cost**; the difference at L1 is $77 = 3.4% | dec:25, dec:31, dec:270, dec:292 | dec:25: "platform lines without LCU, NAT data and jobs, so both sides compare". dec:31: "The whole platform is at most about 10% of the L1 bill; the difference to EKS about 3%" |
| m2 | ADR-053's amendment says Kong serves "the plain edge proxy". dec:48 and dec:182 say "Keeps ADR-053" | A/decision-logs.md ADR-053; dec:48, 342 | ADR-070: "amends ADR-053 (no edge proxy in the walking skeleton)" |
| m3 | The 16 KB rule is a third WAF rule. Demo WAF is 2 rules, so about +$1 a month = +$0.22 per 160 h: $30.08, over the $30 envelope. L1-L3 miss $1. E7-T9 tests "2 rules" and E7-T23 "3 rules" | dec:223-225; T/E7-T9 line 31; T/E7-T23 AC 4; A/deep-dive/04 4.1 | Add +$1 in section 9 and $0.22 in section 7. Change list: E7-T9 tests 3 rules, E7-T23 tests 4. Or state the envelope as "about $30" with the overrun |
| m4 | $22 preflight stop against a $29.9 month is left open and no ticket changes it (writers' point: real, fail-safe) | dec:226, dec:491; T/E7-T10 item 2 | Set the stop to $28 ($30 less one 10 h session at about $1.9). Add it to the E7-T10 row, DD 14 14.5 and 14.9 |
| m5 | `KONG_URL` against `KONG_LLM_BASE_URL` (writers' point: one name is needed). Tickets and tests use `KONG_LLM_BASE_URL` with the `/llm` path; a second name leaves the api on `localhost` in prod | dec:102, 308, 318, 488; T/E2-T4 line 86; T/E7-T8 line 24 | Keep `KONG_LLM_BASE_URL` = `https://<internal name>/llm` (demo `http://`). Replace `KONG_URL` everywhere |
| m6 | Status port 8007 conflicts with the tickets' 8100 (E2-T2 tests `127.0.0.1:8100/status`). The 65,000 ms read/write timeout is assigned to no ticket. The demo internal ALB port is not named | dec:106, 109, 362; T/E2-T2 lines 22, 69; T/E7-T8 line 22 | E7-T7 row: "`KONG_STATUS_LISTEN=0.0.0.0:8100` in AWS; read/write timeout 65,000". Replace 8007 in sections 3 and 2. Demo listener HTTP :80 |
| m7 | NEW-A repeats work: `: ping` 15 s is in E2-T9; `X-Request-Id` exists. The two existing middlewares are `BaseHTTPMiddleware`, which R4 rejects, and no row says to replace them | FA/backend/src/observability/logging.py:40-48; FA/backend/src/main.py:109-110; T/E2-T9 line 56; dec:87, 389 | NEW-A: "replace `RequestContextMiddleware` and `request_logging_middleware` with plain ASGI; validate the client `X-Request-Id`". Drop the ping (keep a test) |
| m8 | Public ALB default is 404 here; E7-T8 tests a fixed 403 | dec:76; T/E7-T8 line 38 | Add "default 403 becomes 404" to the E7-T8 row, or keep 403 in job 1 |
| m9 | Job 8 omits the client IP hash of the current whitelist, and behind CloudFront + ALB the api sees the ALB address | dec:83; T/E7-T7 item 5 | Job 8 and E7-T12: take the IP from `CloudFront-Viewer-Address` (forwarded by E7-T9) and hash it |
| m10 | Consumer-key rotation needs two credentials; `kong.yml.tmpl` renders one and no ticket changes it | dec:119; T/E2-T2 line 23 | E2-T2: optional `KONG_LLM_API_KEY_NEXT` as a second credential, with a test |
| m11 | Section 11 paths marked "exists" are wrong or partly new: `tests/integration/test_leak_matrix.py`, `test_rls_roles.py`, `tests/test_migrations.py` are under `backend/`; `/readyz` `rls_forced` and `roles` do not exist; `actionlint` is not in `ci.yml` | dec:439, 446, 447; FA/backend/src/api/probes.py; FA/.github/workflows/ci.yml | Prefix `backend/`; mark the two `/readyz` checks "new (E8-T7)" and actionlint "new" |
| m12 | `fa-kong` is never scanned by Trivy in CI. The existing job scans the api image; ECR basic scan covers OS packages only | dec:173, 423; FA/.github/workflows/ci.yml trivy job | E2-T2: build `kong/` and `trivy image` it in the `trivy` job |
| m13 | Dependencies and the "no change" list: E5-T10 (C1) needs E4-T10 (firms) and nobody builds the 30% superseded rows; NEW-C has `worker` but no E4-T7; NEW-B's prod drift plan cannot run before E7-T20; E5-T11 says "localhost Kong"; E8-T10 still says "Kong fuse 429" and its stub needs an egress rule from the Kong service | dec:359, 390, 391, 380, 399; T/E5-T11 line 21; T/E8-T10 lines 23-28 | Add E4-T10 to E5-T10 and the superseded-row fixture to its text; add E4-T7 to NEW-C; E7-T20 extends the drift workflow; add E5-T11 to "Changed"; E8-T10: "api fuse 429", `kong` SG egress to the stub |
| m14 | Prod secrets "put by hand" contradicts E7-T21 item 4, which writes them from GitHub `prod` environment secrets; the change row does not mention it. The break-glass console change contradicts binding K6 ("no console or hand change") | dec:464, 473, 484; T/E7-T21 item 4; frame.md K6 | Pick E7-T21's way (GitHub `prod` secrets) or add "E7-T21 item 4 removed" to its row. Delete dec:484 or ask Keshav for the exception |
| m15 | Rollback does not fit 11.1: "redeploy the old revision" by hand breaks Terraform ownership; a manifest holds digests only, so SSM names do not roll back with it; one apply of an older manifest cannot do the reverse order | dec:192, 199, 203, 459-462 | Section 6: manual rollback = apply an older manifest; secret rollback = revert the parameter name in git and apply; the workflow changes one service per apply |
| m16 | The SPA takes Cognito settings at build time (`VITE_*`), so the demo zip cannot serve prod. Where the prod zips for rollback live is not said | dec:170, 195; T/E3-T2 line 25 | Section 5: "the SPA is built per environment from the certified sha; prod keeps `releases/spa/<sha>.zip` in its persist bucket". Add to the E8-T9 row |
| m17 | Eval paths split, `eval/` and `backend/evals/` (writers' point: real, cosmetic). Also the Service Connect rejection omits that the 15 s timeout can be set to 0 | dec:452, 489, 105; r6/delivery-facts.md section 2 | E6-T6: move to `eval/guards/`. dec:105: "15 s default (0 turns it off); no `run-task`" |

## Rulings in doubt

### R8: target 40 streams (20 on 1 vCPU)
- At L3, 615 / 40 = 15.4, so 16 tasks, while v3.2 sizing and the section 9 cost use a peak of 12 (dec:145, 156, 293).
- At 40 streams a 2 vCPU task runs 40 / 12.3 = 3.25 q/s x 0.2 s = 0.65 vCPU = 33% CPU (ESTIMATE). So streams, not CPU, would drive scale-out, far below the 50% CPU target and the 200 model slots of 2 processes (A/deep-dive/12: 100 per process).
- Suggested: 60 per 2 vCPU task and 30 per 1 vCPU task (the stream count at 50% CPU). Then 615 / 60 = 11 tasks and section 9 stands. The load test still sets the value. If R8 stays, add about $70 to L3 in the dec:258 and dec:279 rows, not only in a note.

## The writers' five points
| Point | Judgement |
|---|---|
| `KONG_URL` naming | real, MINOR (m5) |
| $22 stop against $29.9 | real, MINOR (m4); $22 is reached after about 118 h (recomputed) |
| 16 api tasks at L3, not 12 | real; R8 in doubt, and B3 makes the metric itself wrong |
| split eval paths | real, MINOR (m17) |
| no schema drift check | real, BLOCKING (B10) |

## Checked and held
- Section 9 arithmetic: every line, subtotal, total and change recomputes (differences of at most $0.03 from rounding). Demo $29.86, $0.187 an hour, extra tasks $69.5 are right.
- R6: DD 07 lines 18-19 support "passages only for every question"; the OR-word search is planned in E2-T6 and not in the code.
- R1-R15 and K1-K5 are each addressed in the text; gaps are the findings above. K6 is not fully met (B2, B9, B10, m14).
- Declared `depends_on` with the new edges and the section 10d order: no cycle and no order fault in E2-E8 (script run). The E7-T2 removal and its one dependant are right. Changed count 26, added 3, removed 1.

## Not checked
- No web research. AWS, Kong and ECR behaviour was checked only against the r6 fact files, which mark many items UNCONFIRMED. B4, B5 and m3 rest on repo and ticket text plus inference; none was run.
- Arch diagrams, the 8.6 anchor list beyond a grep, DD 02, 03, 06, 09, 11, 13 edit ranges in 10a, and line-by-line reading of all "no change" tickets (only searched; E7-T3, E7-T6, E8-T4, E8-T6 only partly read).
- proposal-P1 and P2 were not re-read, so "strongest case against" was not compared with P2 section 9. `adoption.md` was only spot-checked (82% holds).
- `rag-on-aws.md` sources, the OpenAI cost rows of v3.2, AWS service quotas (Fargate vCPU for a new account), and whether GitHub state matches the tickets.

## Resolution (arch-writer, attempt 3)

| Id | Fixed where (decision-v3.3 section) |
|---|---|
| B1 | 10c NEW-D, E7-T22, E7-T23; 10d; 11 domain row |
| B2 | 10c NEW-E, E8-T9; 10d; 11 Apply column |
| B3 | 2 job 5; 4; 10c NEW-A, E8-T3, E7-T22 |
| B4 | 3 table; 10c E7-T7, E7-T22, E8-T10 |
| B5 | 2 SG table; 3 table; 10c NEW-A, E7-T7 |
| B6 | 7 ADRs; 10b ADR-075; 10c E7-T15 (changed count 29) |
| B7 | 4 (api 120 s, Kong 90 s) |
| B8 | 6 table; 10c E8-T8, E8-T9 |
| B9 | 11 new rows; 11.2 steps 14, 15 |
| B10 | 10c NEW-F, E8-T9; 10d; 11 schema and RLS rows |
| m1 | 1 |
| m2 | 1 ADRs; 10b ADR-070 |
| m3 | 7; 9 tables; 10c E7-T9, E7-T23 |
| m4 | 7; 10a DD 14; 10c E7-T10 |
| m5 | 3; 10a |
| m6 | 2; 3; 10c E7-T7, E7-T8 |
| m7 | 10c NEW-A |
| m8 | 10c E7-T8 |
| m9 | 10c E7-T9, E7-T12 |
| m10 | 10c E2-T2 |
| m11 | 11 rows |
| m12 | 5; 10c E2-T2 |
| m13 | 10c E5-T10, E5-T11, E7-T20, E8-T10, NEW-C; 10d |
| m14 | 11.1; 11.2 step 4; break-glass line deleted |
| m15 | 6; 11.1 |
| m16 | 5; 10c E8-T9 |
| m17 | 10c E6-T6; 11 eval row. Section 3 "Not used" Service Connect text |
| R8 | Open (ruling unchanged); 9 L3 cost includes 16 tasks |
