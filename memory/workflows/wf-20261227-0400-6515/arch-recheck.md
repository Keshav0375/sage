# Arch recheck v3.3 (researcher:skeptic, independent, 2026-12-27)

**VERDICT (second check): PASS. 44 of 44 FIXED. 0 BLOCKING. 3 MINOR open (17, 19, 20). See "Second check" at the end.**

First check: FAIL. 42 FIXED, 2 NOT FIXED (B1, M31). 2 new BLOCKING. 18 MINOR.

Paths are under `context/finadvisor/arch/`. `NN:line` = `deep-dive/NN-*.md`. `DL` = `decision-logs.md`. Judged against `rules.md` third set where it replaces a fix text. The writers' files `arch-fix-a/b/c/d.md` were not read.

## 1. The 44 findings

| Id | Result | New text |
|---|---|---|
| B1 | **NOT FIXED** | Fixed at 14:103, 14:126, 14:139, 12:227, 08:223, 06:98, 10:30, 09:142. Left over: `architecture.md:70` "how the exposure test reaches the public ALB is open ([10])". 10:30 says CLOSED. Fix: delete that clause. |
| B2 | FIXED (by B3) | 14:56, 14:58, 14:59, 16:27 |
| B3 | FIXED | 14:51-59, 14:76, 14:99-102, 14:111, 14:131, 16:27, 16:30-33, DL:18, 08:54, decision-v3.3 section 12 item 6. New gap in the `jobs` input: N1 |
| B4 | FIXED | 14:77, 16:32, 16:35 |
| B5 | FIXED | 16:68-71, 15:66-68 |
| B6 | FIXED | 14:110-114, 14:183-191, 16:38 |
| B7 | FIXED | 08:91-98 |
| B8 | FIXED | 08:105-107, 06:134, DL ADR-071 key rotation |
| B9 | FIXED | 15:68, DL:104. New gap: N2 |
| B10 | FIXED | 14:79-85, 14:114, 16:56, 05:65, 05:72 |
| B11 | FIXED | 12:46 |
| B12 | FIXED | 09:122, 09:142 |
| M1 | FIXED | 08:71, 06:30, DL:210 |
| M2 | FIXED (by B3) | 14:76 |
| M3 | FIXED | DL:231, 14:42 |
| M4 | FIXED | 14:29 |
| M5 | FIXED | DL:179, DL:185 |
| M6 | FIXED | 11:95, 04:37 |
| M7 | FIXED | 06:14, 06:24 |
| M8 | FIXED | diagrams/03-3 `.mmd:23` and PNG |
| M9 | FIXED | 14:63, 08:36, 08:54, 08:192, 04:14 |
| M10 | FIXED | 08:191, 14:87, 08:190, 06:125, 12:175 |
| M11 | FIXED | 02:116 |
| M12 | FIXED | 15:26, 14:188, 13:98 |
| M13 | FIXED | 15:33 |
| M14 | FIXED | 15:44, 16:37, 08:96 |
| M15 | FIXED | 07:31 |
| M16 | FIXED | 14:95, 16.4 steps 2 and 3, DL ADR-077 |
| M17 | FIXED | 16:28, 16:34, 16:37 |
| M18 | FIXED | 16:34, 09:12, 09:160 |
| M19 | FIXED | 08:74, 16:33 |
| M20 | FIXED | 06:103 |
| M21 | FIXED | 06:128, 06:134, 08:107, 12:181 |
| M22 | FIXED | 06:104 |
| M23 | FIXED | 08:36, 04:14 |
| M24 | FIXED | 09:88-90, 15:55 |
| M25 | FIXED | 15:71, 14:237 |
| M26 | FIXED | 15:57, 14:208 |
| M27 | FIXED | 16:72 |
| M28 | FIXED | 14:191, 16:65, 16:71 |
| M29 | FIXED | 16:46, 14:213 (role and stack of the schedule: MINOR 11) |
| M30 | FIXED | 06:129-130, DL ADR-075 |
| M31 | **NOT FIXED** | `skip_destroy` (16:65) and deregister (14:151) are in. The finding is sweep check (a). 14:158 puts "(INACTIVE task definitions are ignored)" after check (b); (a) `GetResources` for `env=<env_id>` still must return empty. 16:59 and ADR-077 say sweep ignores them; the owner text does not. Fix 14:158: move the parenthesis to the end of (a). |
| M32 | FIXED | 09:14, 08:78, 04:14, 06:14, 12 stage 3, 06:98 |

## 2. Old statements

| Searched | Result |
|---|---|
| Stack list `core, app, edge` | none |
| app before edge | none |
| Task definitions in `core` | none (14:56 says "No task definition") |
| Listener rules or ALBs in `edge` or `app` | none |
| "no in-place deploy" | none (14:175 names `deploy-demo` as the only one) |
| `/readyz` or `/llm` called through the public ALB | none. Related leftover: `architecture.md:70` (B1) |
| `rate_limit_per_min` | none |
| WAF rate rule without "prod only" | none in current text (DL:333 is an older ADR body, amended at DL:343) |
| DNS cutover that turns on the WAF | none (14:85, DL:103 say the opposite) |
| Manifest with other content | none |

## 3. Walks

### (a) First demo env-up

| Step | Text | Inputs and role | Gap |
|---|---|---|---|
| bootstrap from laptop | 14:95, 16.4 step 2 | Keshav | none |
| 10-preflight | 14:97 | env-admin (14:124) | MINOR 10 (role scope) |
| 20-build-images | 14:98 | git sha; ECR from bootstrap | none |
| 30-infra: `core`, `edge` | 14:56-57, 14:99 | GitHub secrets (16:72); `edge` reads the secret header and ALB of `core` | none |
| 40: apply `jobs` | 14:58, 14:100 | image digests exist; **schema image does not exist** | **N1** |
| 40: migrate, seed, ledger import | 14:100, 08:91-92 | task roles from `core` | MINOR 1 |
| 50-ingest-index | 14:101 | sidecar key from SSM | none |
| 60-backend: `app` | 14:59, 14:102, 14:126 | digests, `core`, app client from `edge` | none |
| 70-frontend, 80-smoke | 14:102-103, 14:127 | app client id, SPA bucket | `/readyz` path stays OPEN (recorded) |
| first demo manifest | 14:96, 16:67 | bootstrap bucket | none |

### (b) First prod deploy

| Step | Text | Inputs and role | Gap |
|---|---|---|---|
| `infra-prod`: `dns-prod`, `core`, `edge` | 14:81, 14:111, 14:131 | prod-deploy (08:97) | MINOR 7 (delegation) |
| `deploy-prod` scope `data` | 14:82, 14:188 | run id of a green report; digests copied, signed (15:30-37) | **N1**; MINOR 8, 4 |
| `ops-prod` tenant-create, user-create, ingest | 14:83, 14:114, 05:65, 05:72, 08:93 | `jobs` exists; prod-deploy | none |
| `deploy-prod` scope `all` | 14:84, 15:65, 16:67 | all digests from the report | MINOR 15, 16 |
| smoke check | 15:68 | smoke user, SSM password, CloudFront default domain; **ledger row cannot be read** | **N2**; MINOR 18 |
| baseline manifest | 14:84, 16:67 | prod-deploy writes it (08:97) | none |
| cutover | 14:85 | `infra-prod` again | MINOR 5, 6 |

### (c) api deploy fails after a good kong

| Step | Text | Gap |
|---|---|---|
| `jobs`, migrate (schema file written), schema-check | 15:65, 16:69 | N1 |
| `kong` apply, smoke check with old api | 15:65, 15:68 | N2 |
| `api` apply fails: breaker, alarm or smoke | 14:191, 16:71, 15:68 | none |
| job reads the last manifest | 16:67; prod-deploy may (08:97) | none |
| apply old manifest: worker (if changed), api, kong, then `jobs` | 15:66, 16:68, 16:71 | none; old revisions stay ACTIVE (16:65) |
| `migrate`, `schema-check` stay new | 16:69, 15:66 | consistent |

### (d) Key rotation, then rollback by hand in 7 days

| Step | Text | Gap |
|---|---|---|
| add `v2` parameter, `v1` stays, execution role reads both | 08:106, DL ADR-071 | MINOR 12 (workflow not named) |
| `_deploy` `current`, `jobs` then kong, api, worker | 14:188, 15:65 | MINOR 12 (two commits for the consumer key) |
| Kong accepts both consumer keys | 06:134, 08:107 | none |
| `_deploy` with a version id | 14:188, 16:70 | manifest holds no secret names, so current parameter names are used; MINOR 13 |
| secret rollback: revert the name in git, apply | 16:70, 15:62 | works while `v1` exists (7 days) |
| after 7 days remove `v1`, then revoke | 08:106 | none |

## New BLOCKING

**N1. The schema image has no value in a forward run or a first run.** 14:58 makes "the schema image" an input of `jobs`, applied before `migrate`. 16:69 says `migrate` "stay[s] on the image of the last migration", read from `releases/<env>-schema.json`, written only after `migrate` passes. On the first `env-up` and the first prod deploy the file does not exist. In a later `new` run, a builder who reads the file runs `migrate` on the old image, and the new migration is not applied.
Fix (add to 16:69): "In a `new` run, and when the file does not exist (`env-up` too), the schema image is the new `fa-api` digest. `current` and a version id read the file."

**N2. The smoke check needs "a new ledger row", and no path reads it.** 15:68 and DL:104. RDS is private (08:44), the api has no ledger route (06:6.1), and no job in 14:58 checks a row. The runner cannot reach the database, so the builder must design the path. This runs on every prod deploy.
Fix (add to 15:68): "The job checks the row with a read-only run-task from `jobs`, by `turn_id`, as `fa_app` (ASSUMPTION)." Add that job to the list at 14:58.

## MINOR

| # | Where | Gap | Minimal fix |
|---|---|---|---|
| 1 | 05:63, 05:72 | `seed` runs "in the `migrate` run-task"; 14:58 and 08:91-92 give `seed` its own definition and Cognito role. In the `migrate` task it has no Cognito grant | "in the `seed` run-task" |
| 2 | 14:151 | Reason for the parallel destroy of `edge` is backwards: `app` reads the client id from `edge` (14:57). Marked ASSUMPTION | "`app` takes the client id as a value that destroy does not need" |
| 3 | 14:58, 14:149 | `env-down` exports ledger rows from a private RDS; only "ledger import" is a job | "ledger export and import" |
| 4 | 14:189, 16:67 | Not said if a `data` or one-service run writes a manifest | "A `data` run writes no manifest." |
| 5 | 14:77, 14:85, 16:32 | No stack owns the `app.` record | "`edge` holds the `app.` record" |
| 6 | 14:111 vs 14:85 | `infra-prod` has no inputs; cutover needs a variable | give `infra-prod` the input `cutover` |
| 7 | 14:77, 16.4 step 9 | `dns-prod` makes the zone and validates certificates; delegation must come between | step 9: "delegate after the zone exists, before validation ends" |
| 8 | 14:128 vs 14:188 | `_deploy` reads the report "artifact"; `eval-run` outputs list only S3 | add "report as a GitHub artifact" |
| 9 | 10:31 vs 09:142 | 10 says `80-smoke` calls `/readyz` through CloudFront; 09.6 says OPEN | "the path is open" |
| 10 | 08:98 | `env-admin` is scoped to `env=<id>` tags, but writes state, manifest and images in bootstrap resources | name bootstrap bucket and ECR push |
| 11 | 16:46, 14:213 | The EventBridge schedule of `schema-check` has no stack and no role | "in `jobs`, with its own run role" |
| 12 | 08:105-107, 16:68 | Rotation names no workflow. "One service per apply" holds for image variables only; a secret name change hits all services in one apply | "`infra-prod`, then `_deploy` `current`; consumer key in two commits: Kong first" |
| 13 | 15:66, 16:70 | Order of a rollback by hand (version id) is not said | "in rollback order" |
| 14 | 06:134 | Secret rollback of the consumer key: a full revert removes `NEXT` from Kong while api still sends the new key | "Revert the callers only; Kong keeps both" |
| 15 | 14:84, 15:32 | The second `new` run copies the same immutable tags again | "skip a digest that prod already has" |
| 16 | 16:67-68 vs 15:68 | With no manifest, the first `app` apply gets all three digests, so all services start at once, but 15.6 says no api exists after `kong` | "the first apply makes all three; the check runs once, after it" |
| 17 | diagrams 14-142, main-12 | Rollback shows breaker or alarm only; a failed smoke check and the other changed services are missing | add to the label |
| 18 | 15:68, 08:97 | "login method of `80-smoke`" is not named; an admin auth call needs a grant `prod-deploy` lacks | name the method and grant |

## 4. PNG check

| PNG | Against text |
|---|---|
| 03-3 | matches (`HTTPS /v1`, Kong internal only) |
| 14-142 | matches 15.6 order; MINOR 17 |
| main-05 | matches demo: public ALB, one task, internal ALB, kong, job with sidecar |
| main-10 | matches 15.6 order and smoke checks |
| main-12 | matches images, promotion, manifest; MINOR 17 |
| main-13 | matches 16.2 folders (`core` has load balancers; `app`, `jobs`, `edge`) |

## 5. Links and size

- Script: copy of `memory/workflows/wf-20261225-2343-175b/links.py`, limited to `arch/**/*.md`, with counters (scratchpad `links_arch.py`).
- 798 relative links, of them 368 with an anchor and 27 images. **0 broken.**
- Deep-dive files over 250 lines: none, except 00-as-built-baseline (552, exempt). Largest: 14 (245), 12 (243).

## Hidden assumptions

- A GitHub runner can check database facts of a private RDS (N2).
- The last-migration image already exists when `jobs` is first applied (N1).
- One image variable per service gives "one service per apply" for every kind of change (MINOR 12).

## Not checked

- No AWS, Terraform, Kong or ECS behaviour (no web, nothing run).
- PNGs outside the six named; SVG `big-picture`.
- Older ADR bodies, 05-1, 04-2, 13 and 11: searched by term, not read in full.
- Ticket numbers in the text were not compared with the epic files.

## Second check

Scope: B1, M31, N1, N2, MINOR 1-16 and 18, and the walk steps that they touch. `arch-fix-e.md` was not read.

### Changed places

| Id | Result | Text |
|---|---|---|
| B1 | FIXED | `architecture.md:70`: the "is open" clause is gone |
| M31 | FIXED | 14:158: the INACTIVE exception is on check (a) |
| N1 | FIXED | 16:69 (side effect: MINOR 20) |
| N2 | FIXED | 15:68, 14:58 (`jobs`), 08:91 (role), 05:66 (`fa_app`) |
| MINOR 1 | FIXED | 05:65, 05:72, 14:100 |
| MINOR 2 | FIXED | 14:151 |
| MINOR 3 | FIXED | 14:58, 08:91 |
| MINOR 4 | FIXED | 14:189, 16:67 |
| MINOR 5 | FIXED | 14:77 |
| MINOR 6 | FIXED | 14:111, 14:85 |
| MINOR 7 | FIXED | 16:86 |
| MINOR 8 | FIXED | 14:128 |
| MINOR 9 | FIXED | 10:31 |
| MINOR 10 | FIXED | 08:98 |
| MINOR 11 | FIXED | 14:213, 16:46 (side effect: MINOR 19) |
| MINOR 12 | FIXED | 08:108 |
| MINOR 13 | FIXED | 16:70 |
| MINOR 14 | FIXED | 06:134 |
| MINOR 15 | FIXED | 15:25 |
| MINOR 16 | FIXED | 14:84, 15:68 |
| MINOR 17 | OPEN (left on purpose) | diagrams 14-142, main-12 |
| MINOR 18 | FIXED (owner E8-T9) | 15:68 |

### Walks, touched steps only

| Case | Steps | Result |
|---|---|---|
| Schema image, first run | no file, so `jobs` gets the new `fa-api` digest (16:69), then `migrate`, then `seed` (14:100), then the file is written | holds, demo and prod `data` run |
| Schema image, `new` | new digest to `jobs`, `migrate` applies the new revisions, file written (15:65, 16:69) | holds |
| Schema image, `current` and version id | read the file (16:69) | holds |
| Failed `api` deploy | `migrate` passed, file holds the new digest; `api`, `kong`, then `jobs` go back, `migrate` stays new (15:66, 16:69) | holds. Failed `migrate`: MINOR 20 |
| Smoke ledger check | definition in `jobs` (14:58), own task and execution role in `core` (08:82, 08:91), `fa_app` reads `llm_ledger` (05:66, 05:70), SG jobs to RDS (08:59), started by `prod-deploy` (08:97) or `env-admin`; `turn_id` comes from the SSE `meta` event (06 6.2) | holds |
| First `app` apply | all three digests from the report (16:67), all services made, one smoke check after it (14:84, 15:68) | holds |
| Key rotation | `infra-prod` adds `v2`, then `_deploy current`; Kong accepts both first (08:108); secret rollback reverts callers only (06:134); version id runs in rollback order (16:70) | holds |

No new contradiction between 14, 15, 16, 08, 05, 06 and ADR-074 that stops a builder.

### New MINOR

| # | Where | Gap | Minimal fix |
|---|---|---|---|
| 19 | 14:213, 16:46 vs 14:56 | The run role of the `schema-check` schedule is in `jobs`; 14:56 keeps roles in `core` so that a deploy role needs only `iam:PassRole`; 08 8.3 has no row for it | "its run role is in `core`", and one row in 08 |
| 20 | 16:69 vs 15:66 | "In a `new` run ... the new `fa-api` digest" also covers the rollback of a run where `migrate` failed; 15:66 says `migrate` stays on the image of the last migration | add "if `migrate` fails, the rollback reads the file" |

### Links and size

798 relative links (369 with an anchor, 27 images), **0 broken**. No deep-dive file over 250 lines except 00-as-built-baseline (552, exempt); largest 14 (245), 12 (243), 08 (226).

Not checked: AWS, Terraform and ECS behaviour (nothing run); files and findings outside this scope were not read again.
