# arch-check-2: does arch v3.3 answer K1 to K6? (2026-12-27)

Checker: researcher:skeptic. Paths below are under `context/finadvisor/arch/` unless they start with `decision` (= `library/research/r6/decision-v3.3.md`). Nothing was changed. No web research.

## K1 to K6

| K | Result | Evidence |
|---|---|---|
| K1 no user route to Kong, every edge job has an owner | MET (minor M9) | `architecture.md:28`; `deep-dive/08:65-76` (10 jobs, same owners in `decision-logs.md` ADR-070); `deep-dive/06:85` "it has no user route" |
| K2 how Kong is run and managed | NOT MET | `deep-dive/07:52-86`, `06:100-104`, `08:96-99` answer most. Missing: who creates the internal name record (B1), upgrade rule (M6) |
| K3 images | MET (minor M12, M13) | `deep-dive/15:10-44` |
| K4 rollback | NOT MET | the 9 objects and order are at `deep-dive/15:50-66`. Not buildable: B3, B4; first deploy: B1, B2 |
| K5 ECS or EKS with evidence | MET (minor M18) | `decision-logs.md` ADR-068: costs, dissent, flip triggers |
| K6 everything as code | NOT MET | `deep-dive/16:18-57` has the 40 rows of decision 11. DNS records and prod apply path are missing (B1, B2); more gaps M2 to M5 |

## Method results

1. **10 edge jobs:** all 10 present in `08:67-76`, one owner each, same as ADR-070 and decision section 2. No conflicting owner found. The "check" is thin for jobs 4, 6, 8 (M9) and unreachable for jobs 9, 10 (B5).
2. **No user route to Kong:** searched `/v1` and "kong + edge/public/user route" in all target files and diagrams. Every `/v1` path goes to the api. No finding against Kong. (`diagrams/14-142`, `main-*`, `big-picture.py` agree.)
3. **Kong:** service, sidecars, addresses, health, drain, config change, rate limit, rotation, failure are stated. Gaps: B1, M6, M7, M8.
4. **Images:** build, scan, promotion by digest, signing, retention, weekly job are stated. Gaps: M3, M12, M13.
5. **Rollback:** 9 of 9 objects with trigger, steps, time, cannot-undo; order and first deploy stated. Gaps: B2, B3, B4, M14, M15.
6. **deep-dive/16 against decision 11:** compared by script. 40 rows each; only differences are NEW-x keys written as "new ticket: title" (correct, rules 7). No empty cell that the decision does not also have. Vague cells: apply "first apply by hand" (M2). All "exists" paths are present in FinAdvisor at `2f68949` (CI runs `check_gate_committed.py` and `model_lifecycle`). Manual steps: 14 = 14, equal to the decision; not complete (M2, M4). Missing rows: B1, M3, M4, M5.
7. **What a builder guesses:** B1 to B4, M7 to M15.

## Findings

### BLOCKING

| id | Claim or gap | Evidence | Fix text, or question |
|---|---|---|---|
| B1 | No file says who creates the prod DNS records or which host names get certificates: the internal Kong/ALB name (`KONG_LLM_BASE_URL`), `origin.` (public ALB behind CloudFront), `app.` (cutover). Searched `origin.` as a host name, `alias`, `app.` record, `Route 53`: only cost and sweep lines | `deep-dive/16:32` "Domain, certificates \| `terraform/dns-prod/`"; `14:74` "domain and certificates live in `terraform/dns-prod/`"; `15:67` "only then point DNS at prod"; `06:129` "`https://<internal ALB name>/llm`" | The decision has it (10c, E7-T22, E7-T23, NEW-D). Add to 14.4.1 and a 16.2 row: "`terraform/dns-prod/`: zone and ACM certificates for `origin.`, `app.` and the internal Kong name. `terraform/app/`: alias records for the internal name and `origin.` (ASSUMPTION). Cutover after the baseline deploy, only: CloudFront alias, `app.` record, WAF rate rule, Cognito callback." |
| B2 | Prod apply order is not defined and `infra-prod` has no contract. `edge` needs the public ALB that `app` creates, but `infra-prod` applies `dns-prod`, `core`, `edge` and `deploy-prod` applies `app`. `core` also holds job task definitions that need a digest before any manifest exists. The "smoke test" of the first prod deploy has no content or place | `14:74` "`infra-prod` (`dns-prod`, `core`, `edge` ...) and `deploy-prod` (`app`)"; `14:112` edge = "public ALB listener rules", Needs "backend"; `14:82-100` and `14:106-118` have no `infra-prod` row; `15:67` "pass `/readyz` and a smoke test"; `14:56` "prod covers these with the post-deploy smoke test" (not defined anywhere) | Question (decision gives no order): first prod build = `infra-prod` (`dns-prod`, `core`), `deploy-prod` baseline (`app`), `infra-prod` (`edge`), smoke, DNS cutover? Which image does the first `core` apply use? What does the prod smoke test check, in which job, with which user? Add the answer as a 14.5 row and a 14.5a row |
| B3 | "One service per apply" cannot be done as written. The manifest holds one `api` digest, `api` and `worker` share that image and one `app` stack, and the order is `api` then `worker`. During a deploy the new digest is not yet in the manifest, yet "every apply" reads the digests from it | `16:63` "release manifest (api and kong digests, SPA sha) ... Every apply and the scheduled plan read the digests from it"; `15:64-66` "Order: migration, `kong`, `api`, `worker`, SPA ... one service per apply" | Proposed, boss to confirm: "The manifest holds `kong`, `api` and `worker` digests and the SPA sha. `terraform/app/` has one image variable per service. `deploy-prod` overrides only the variable of the service it applies; the others keep the manifest value." |
| B4 | No workflow does the by-hand rollbacks: older manifest, SPA zip, index pointer, PITR. `deploy-prod` takes only digests that passed the demo gate. Demo has "no in-place deploy", but E7-T16 (decision 10c) is "rollback by manifest" | `16:82` "the steps themselves are workflows and tasks"; `14:99` `deploy-prod` input = "digests that passed the demo release gate"; `14:82-100` no rollback workflow or input; `14:156` "no in-place deploy"; searched `14` and `15` for a rollback workflow: none | Question: name, inputs (manifest version, service, object), role and approval of the rollback workflow; does it exist in demo, or only prod? Then add it to 14.5, 14.5a and a 16.2 row |
| B5 | A done check cannot pass. The public ALB accepts only the CloudFront prefix list, and at the backend step CloudFront and the listener rules do not exist yet. Related checks call `/llm/*` through the public ALB, and `/readyz` is described three ways | `14:111` "`/readyz` 200 through the public ALB"; `08:54` inbound "from the CloudFront prefix list"; `14:92` "`/llm/*` through the public ALB returns 404" against `14:120` "TBD ... how the test reaches it is open"; `09:144` `/readyz` "through CloudFront" against `10:31` CloudFront forwards only `/v1/*` | `14:111`: "both target groups healthy and the ECS services stable". Replace the public-ALB `/llm/*` checks (`14:92`, `12:12.13`, `08:213`) with "plan test: the public ALB has no Kong target and defaults to 404". `/readyz` through CloudFront stays OPEN, E7 decides (`10:31`) |

### MINOR

| id | Claim or gap | Evidence | Fix text, or question |
|---|---|---|---|
| M1 | A hand change is prescribed, against K6 | `07:31` "delete by hand, add to Terraform" against `16:10` "no console exception" | "fix the Terraform or the sweep list, then run `env-down` again. A resource outside state is imported, then destroyed" |
| M2 | `bootstrap` and `github`: only the first apply has a path. Later changes (ECR retention, budgets, OIDC roles, rulesets) have none | `16:22,33,52` "first apply by hand"; `16:73` step 2 "once"; `14:84` `bootstrap` "verifies drift with `plan` only" | Question: who applies later changes? If a laptop: manual steps 2 and 3 say "first apply and each later change" |
| M3 | No 16.2 row (or no mention in a row) for: the bootstrap bucket (state, manifests, tombstones, caches), log groups, ECR signing configuration, weekly digest job, Resource Explorer index, cost allocation tag `env` | `16:22-33` lists ECR and budgets for `bootstrap`, no bucket; `14:54`, `09:44` log groups; `15:25`, `15:43`; `14:139` "Resource Explorer search", "grouped by tag `env`" | Add the items to the `terraform/bootstrap/` and `core` rows; add a row for the weekly job (`.github/workflows/`, new) |
| M4 | X-Ray Transaction Search is required and is an account setting. No path, no manual step; prod is unclear | `09:12` "requires X-Ray Transaction Search"; `09:158` "Transaction Search only on the demo env" (prod also traces) | Add it to the `terraform/bootstrap/` row for both accounts (or as a manual step); correct `09:158` |
| M5 | CloudFront access logs are the second layer of job 8, but no destination, fields or retention | `08:74` "CloudFront logging v2 field selection"; searched "logging v2", "field selection": only `08:74`, `08:117` | Question: destination and retention; then add it to the `edge` row |
| M6 | Kong upgrade rule of decision section 3 is missing (K2 asks for upgrade) | searched "upgrade", "3.9.x", "bump": only `11:70` "bump from 3.9.4" | Add to 06 6.5: "Upgrade: bump the base digest within 3.9.x, pass the demo gate, rolling deploy. Rollback: the previous manifest." |
| M7 | Second consumer credential has no env or parameter name | `08:99`, `06:134` "two credentials"; searched `KEY_NEXT`: none; decision 10c E2-T2 names `KONG_LLM_API_KEY_NEXT` | Add "optional `KONG_LLM_API_KEY_NEXT`" to 6.6 (`kong`) and 8.4 |
| M8 | Sidecar `dependsOn` HEALTHY needs a container health check; no command is stated | `06:104`; `06:103` only states the ALB check | Name it, for example `kong health` (ASSUMPTION) |
| M9 | Edge job details: api body value not stated (points to 12.2, which has no number); fuse has 3 values but one config key; no done check for jobs 4, 6, 8; WAF rate rule not marked prod only in the owners table | `08:182` "value in 12.2"; `12:35` "size cap"; `08:71`; `08:207-215`; `04:14`, `11:68` say prod | Write "16 KB" in 8.11; name the fuse keys; add done checks (413 over 16 KB, request id echoed, log whitelist); `08:71`: "prod: WAF 2,000 per 5 min per IP" |
| M10 | Demo WAF has "3 rules"; the two besides 16 KB are never named | `04:14` "demo: 1 ACL, 3 rules"; `08:36` "WAF managed rules"; searched `AWSManaged`: none | Name the rule groups, or say E7-T9 picks them and that they must not block bodies under 16 KB |
| M11 | The `/llm` error alarm rolls back Kong but has no threshold or period | `09:88`, `15:54`; E8-T8 (v3.2) lists 12 alarms without it | Add "threshold and period (ASSUMPTION)", or name E8-T10 as the place to set it |
| M12 | Weekly job: no workflow, account role or scan method; no rule for new findings. `prod-deploy` needs approval, `plan-ro` is read only | `15:43` "scan the deployed digests again"; `08:48` roles | Question: which workflow and role, Trivy or ECR scan, which severity fails |
| M13 | Signature check has no verifier tool or trust policy file | `15:25` "the deploy job verifies the signature" | Name the tool and file (ASSUMPTION), or mark "E8-T9 decides" |
| M14 | Nothing lets `deploy-prod` know a digest passed the gate (the report has the git sha, not digests); it also needs the certified sha to build the prod SPA, which is not an input | `14:99`; `13:98` report fields; `15:14` "built per environment from the certified sha" | Add image digests to the eval report; `deploy-prod` input = the run id of a green report (gives sha and digests) |
| M15 | Rollback drill: no list of objects, environment or pass rule | `15:69`, `14:210` | Question: which of the 9 objects, in prod or demo, pass rule; or "E8-T10 decides" |
| M16 | PITR "switch" to the new instance has no code path (the instance is outside Terraform state) | `15:56` "new instance, erasure replay, switch" | "E7-T24 defines the switch as code (import and apply); no console step" |
| M17 | CloudFront fallback (demo) cannot work with the ALB rule "prefix list only" | `14:61` ALB HTTPS fallback; `08:37` "Both: security group allows only the CloudFront ... prefix list" | Add to `08:37`: "Fallback only: 443 open to the internet, no secret header, `/llm/*` has no target" (ASSUMPTION; boss to confirm) |
| M18 | ADR-069 contradicts the boss answer | `decision-logs.md:222` "last ticket of E7 or E8"; rules.md: last of E8; `14:41` says E8 | "It is the last ticket of E8" |
| M19 | Inference: the scheduled prod plan needs secret values that live in the `prod` GitHub environment, which needs approval | `16:66`, `16:50` "plan sees names, not rotated values" | Say how Terraform holds prod secret values (write-only or ignored value) so the drift plan needs none |

## Claim verdicts (load-bearing, inside the arch and repo only)

- HOLDS: 40-row table equals decision 11 (script diff).
- HOLDS: "exists" paths (FinAdvisor `2f68949`).
- HOLDS: no user route to Kong (search of target files).
- WRONG: "the steps themselves are workflows and tasks" for rollback and restore (`16:82`): no such workflow is listed (B4).
- WRONG: "no console or hand change except the manual steps" is complete (`16:8`): see `07:31`, M2, M4.
- UNSUPPORTED (not checked, out of scope): AWS, Kong, ECR behaviour and prices.

## Hidden assumptions

- One Terraform `app` stack can change one service at a time (B3).
- `edge` can be applied in prod without an `app` stack (B2).
- A GitHub runner can call the public ALB (B5).

## Most dangerous problem

The prod delivery path (apply order, per-service deploy, rollback workflow, DNS) is not defined, so the E7-T16, NEW-E and E8-T9 tickets would have to invent it (B1 to B4).

## Not checked

`deep-dive/04-2` (superseded v2 blocks) and 05, 05-1, 12 beyond searches and the parts read; rendered PNG/SVG against their sources; older ADRs' amendment paragraphs beyond 053 to 066 search hits; `arch/state.md`; `arch-check-1.md` (not read, to stay independent); tickets only to test whether a value is already stated.
