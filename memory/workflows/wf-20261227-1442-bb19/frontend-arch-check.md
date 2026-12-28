# Check of the frontend / workflows arch text (wf-20261227-1442-bb19, step frontend-arch)
Paths are under context/finadvisor/arch/. DD = deep-dive/. Result: **FAIL** (2 blocker, 7 fix, 8 note).
| # | Check | Result |
|---|---|---|
| 1 | Addenda are in the arch, no contradiction | FAIL (B1) |
| 2 | edits-cicd items once, none missing | PASS (all sections 1-6 present; "4 levels" rightly became 3; small double row, N3) |
| 3 | Files agree | FAIL (B1, B2, F1, F2, F7) |
| 4 | Facts match facts files | PASS with F6 |
| 5 | Merge rules work | FAIL (F3, F4, F5) |
| 6 | Deploy / index / eval separation | PASS (14.3.1 r7-8, 14.5 1e/2; env-up is the only joiner) |
| 7 | links.py | PASS: "0 broken (189 files)" |
Nesting (GitHub counts the top caller as level 1): env-up, deploy-prod or deploy-demo -> deploy-backend/-frontend -> _deploy = **3**. No called file calls another. DD/14:217 "3 levels" is right; "4" in edits-cicd is wrong. PASS.

## Blockers
**B1 The gate report rule stops env-up.** severity: blocker
- DD/17-frontend.md:204 "**Gate report.** Both deploys need a green one." and :194 step 1 "Check the gate report"; DD/14:163 `_deploy` "for `new`, the run id of a green gate report"; addendum 2 table "Needs a green gate report".
- DD/14:222 "The gate check is for prod. In `env-up` and `deploy-demo` there is no prod gate ... `new` takes the run id of an image build"; diagram main-15 and architecture-diagram.md:153 "production needs a green gate report".
- env-up deploys before any eval-run, so no report can exist. A builder who follows 17.11 makes env-up fail at the first deploy.
- Fix: 17:204 "In prod both deploys need a green one. env-up and deploy-demo have no gate (14.8)." 17:194 "1. Check the gate report (prod only), the contract ...". DD/14:163 "for `new`: in prod the run id of a green gate report, in the demo the run id of an image build". Record in ADR-079 that "green gate report" of addendum 2 means prod.
**B2 A frontend-only deploy of a new commit cannot be done.** severity: blocker
- DD/17:204 "the report of an older commit counts when `git diff` ... changes only files under `frontend/`".
- DD/14:222 "`new`: the run id of a green gate report; the job reads the image digests and git sha from its artifact"; DD/14:127 `_deploy` inputs are only `env`, `manifest`, `scope`; DD/15:20 "the certified sha for the SPA comes from the same report".
- So scope `spa` can only deploy the SPA of the report's sha: the older-report rule cannot work. Also no input names the new zip (DD/14:117 lists "zip sha", `_deploy` has none), and only `_build.yml` (workflow_call only, called by env-up) makes a zip.
- Fix: add input `frontend_sha` (scope `spa`/`all`; default = report sha) to `_deploy`, deploy-frontend.yml and deploy-prod; apply the 17.11 diff rule to it. DD/15:20 "... from the same report, or a later commit that changes only `frontend/` (17.11)". Say who builds the zip of such a commit: deploy-frontend.yml calls `_build.yml` (zip only, skipped if the zip exists) in the demo account; prod copies it.

## Fix
**F1 The contract check has no api git sha.** fix
- DD/17:92 "`git show <sha>:docs/contracts/openapi.json` ... the live ... contract"; :91 "The manifest names both".
- DD/16:72 "A manifest holds digests and the SPA sha only" (also :69).
- Fix: manifest field `api.git_sha` (16.3, both sentences), written by deploy-backend; 17.4 r4 "<sha> = `api.git_sha` or `spa.git_sha` of the manifest".
**F2 First deploy of an env has no manifest; not covered.** fix
- DD/14:213 "Each run deploys one side only and changes only its part of the manifest. The contract check ... runs first"; DD/17 step 5 "only the `spa` and `spa_previous` parts change"; DD/16:69 "`env-up` writes the first demo manifest after a green `_smoke.yml`".
- In env-up and first prod deploy there is no live side, no previous, nothing to roll back to. 15.6 covers only the backend rollback case.
- Fix (17.11): "With no manifest: the contract check compares only the two shas of this run (or is skipped for the side that is not live), no manifest part is written (env-up writes it, 16.3), and a failed frontend smoke only fails the job."
**F3 A transition window has no test check.** fix
- DD/14:56 "PR 1 moves the jobs ... with the same job names and adds the gates, so the present required checks still report."
- After PR 1 the moved jobs `need` `changes`; if `changes` fails they are skipped, which GitHub counts as passing or "may not block" (:54), and the gate is not yet required. Addendum 2 rule 3: never without the test checks.
- Fix: "In PR 1 the moved jobs have no `needs: changes` and always run. PR 2, after the gates are required, adds the path skip."
**F4 Path lists have holes.** fix
- DD/14:53 lists backend, frontend, kong, infra, security, compose. (a) No list for `eval-smoke.yml`, which must have a `changes` job. (b) `warehouse/dbt/` (in the fa-api image, DD/15:13) starts no tests. (c) The header compare test (DD/16:21) reads `terraform/edge/` and `frontend/deploy/`; no path list holds both. (d) No job runs `tests/load/*` tests (DD/16:62); `workflows` runs only tests/ci and tests/infra.
- Fix: add "eval-smoke = `backend/`, `prompts/`, `eval/`, `docs/contracts/`"; add `warehouse/` to backend; add `frontend/deploy/` to infra and put the compare test in `tests/infra`; add `tests/load` to `workflows` (or backend-unit).
**F5 Gates become required long before the code that holds the rules exists, with no listed manual step.** fix
- DD/14:55 "A gate becomes required after its workflow is on `master`" (E2-T2, E2-T3, E3-T1, E5-T1); "direct pushes blocked, administrators too" (:52).
- Only `terraform/github` (E7-T4) sets rules (DD/14:57); DD/16:5 "No console or hand change ... except the manual steps below", and 16.4 has none for this.
- Fix: add 16.4 step "Until E7-T4, add each new gate to the branch rules of `master` and `main` by `gh api` (command in the PR); E7-T4 imports the rules." Name it in 14.3.1 r4.
**F6 Two statements about GitHub are wrong or unsupported.** fix
- DD/14:48 "Reusable workflows are `workflow_call`, so each is also dispatchable alone." False, and against :58 (`_` files have only `workflow_call`; others add it to dispatch). Fix: "Files without `_` have `workflow_dispatch` and, where called, `workflow_call`; `_` files cannot be started by hand."
- DD/14:215 "because the caller and the called file must not share a group name" (flat, with link). github-facts 6: the doc says this for `cancel-in-progress: true`; without it UNCONFIRMED. Fix: add "(ASSUMPTION without cancel-in-progress)".
**F7 Wrong ticket for `_deploy`.** fix
- DD/14:213 "`_deploy` (D49, ... E8-T18) is the one reusable workflow". E8-T18 = "Add deploy-prod"; E7-T20 = "Add _deploy and deploy-demo" (epic files; DD/16:39 lists both).
- Fix: "E7-T20; prod use E8-T18". Same for the approval test if E7-T20 owns the job.

## Notes
- N1 diagrams/14-142-pipeline-overview.mmd: env-up -> eval-run always; index and the two deploys are missing; eval is optional in env-up. Add "(optional)" or leave.
- N2 main-15.png is taller than wide (edits asked for wide); it shows only "Merge to master", not `main`. main-14 matches the text.
- N3 DD/16:41 row "CI/CD workflows (`ci.yml`, ...)" repeats the rows "PR check workflows" and "Deploy and operate workflows" and does not say `ci.yml` goes away (E2-T2).
- N4 DD/17 17.2: the backend import check names no ticket ("the ticket that adds it"); name it (E2-T2, job backend-static).
- N5 DD/14:216 "E8-T18 tests it" (approval asked two times) is a live test in a code ticket; v3.4 rule 4 moves live proof to E9 (E9-T7).
- N6 DD/17 17.4/17.11: after a frontend rollback, what `spa_previous` holds is not said (it would be the bad version, which the next backend deploy must still support).
- N7 DD/17 17.14: coverage limits are not marked ASSUMPTION there (DD/14:33 does).
- N8 Scope `all` is two `_deploy` calls; `queue: max` does not keep order (github-facts 6), so another run can come between backend and frontend. The contract check still guards each.

## Not checked
No web reads (facts files used; no fact was in doubt enough). Ticket bodies not read, only titles. PNGs other than main-14 and main-15 not opened.

## Recheck (after the fix round)
Verdict: **PASS** (0 blocker, 0 fix, 3 new notes). links.py: "0 broken (189 files)".
| Item | Result | Evidence (DD/ = deep-dive/) |
|---|---|---|
| B1 gate report prod only | PASS | DD/17:194, :206; DD/14:163, :222; ADR-079 Decision |
| B2 `frontend_sha` | PASS | DD/14:117, :125, :127-128, :224; DD/15:20; DD/17:206-207 (says who builds the zip) |
| F1 `api.git_sha` | PASS | DD/16:69, :72; DD/17:92 |
| F2 first deploy | PASS (note R2) | DD/17:202; DD/16:69 |
| F3 move of `ci.yml` | PASS | DD/14:56 |
| F4 path lists | PASS | DD/14:36, :53; DD/16:21 |
| F5 manual step | PASS | DD/14:55; DD/16 step 15 |
| F6 dispatch and concurrency text | PASS (note R1) | DD/14:48, :215 |
| F7 `_deploy` ticket | PASS | DD/14:213 |
| N3 16.2 CI/CD row | PASS | DD/16:41 |
| N4 import check ticket | PASS | DD/17:55 |
| N5 approval test | PASS | DD/14:216 "seen in E9-T7" |
| N6 `spa_previous` | PASS | DD/17:200 "is empty" |
| N7 coverage ASSUMPTION | PASS | DD/17:252 |
| ADR-079 | PASS | agrees with DD/14 and DD/17 |
Public repo: DD/14:57 is conditional ("on a private repository ... checks which kind"), so it is not wrong. The "Open points" line in frontend-arch.md still treats this as open.
New notes (none blocks tickets):
- R1 DD/14:48 "Files without `_` have `workflow_dispatch`": not true for the present `pr-ticket.yml` (no dispatch trigger; "no change"). Fix: "The deploy, indexing, evaluation and environment files have `workflow_dispatch`".
- R2 DD/17:202 "With no manifest": in the first prod `all` run the backend has written its part before the frontend starts, so a manifest exists with no `spa` part. Fix: "With no manifest, or no `spa` part".
- R3 DD/16:69: say that `api.git_sha` changes only when `api` is applied (not on a `kong`-only or `worker`-only deploy).
- For E7-T13/E7-T20: a prod run that builds the zip with the demo role (DD/17:207, marked ASSUMPTION) needs a demo OIDC trust that accepts that run; test it.
N1, N2 and N8 stay as notes. Not checked: tickets (planners), web sources.
