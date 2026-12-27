# E7 ticket content (step tickets, attempt 2)

Writers: W1 a260b166ce0ff329b, W2 a291f754d62e3f0cc, W3 a41381dc3bb57c29e. Cross-ticket fix and checker fix round: ab04d2938608e4e69.
links.py after the fix round: 0 broken (161 files), run a5da5e9c38fcb5f7f.

| key | what changed |
|---|---|
| E7-T1 | criteria are commands; fallback from 14.4 spelled out |
| E7-T2 | layer-2 reaper quote fixed; criteria are commands |
| E7-T3 | rewritten: ECR retention, immutable tags, role grants, Resource Explorer, cost tag, Transaction Search, state in the bucket; re-check fix |
| E7-T4 | stub written in full (rulesets, environments, drift) |
| E7-T5 | pgvector 0.8.1 image, actionlint, trivy and checkov SARIF |
| E7-T6 | rewritten: no task definitions; all roles, security groups, log groups; versioned secret names; seed role gets the Cognito actions. Fix round: keeps E4-T9 warehouse.tf (A1), index-flip family (F8), 3-day log retention (F13) |
| E7-T7 | rewritten: internal fa-kong service; edge routes removed |
| E7-T8 | written in full: jobs stack. Fix round: env and secret lists (F1), ingest entryPoint and seed command (F3), ENV_ID (F14); re-check fix |
| E7-T9 | rewritten: both ALBs in core, demo app stack with api and kong. Fix round: env lists (F1), ENV_ID (F14), read-only root and kong volumes (F17) |
| E7-T10 | rewritten: CloudFront, /v1/* only, WAF, logs, Cognito client with admin password auth, S-A1 fallback. Fix round: Cognito domain (F2), 3 WAF rules with both managed groups (F9) |
| E7-T11 | rewritten: stack order, $28 stop, jobs in 40, images.json, manifest, demo users, passwords from Terraform. Fix round: build from repo root and firms ingest (A2), env lists, VITE_COGNITO_DOMAIN, `jobs seed`, eval user row |
| E7-T12 | written in full: jobs schema-check, fingerprint, step after migrate |
| E7-T13 | both services and ALBs, app+jobs destroy, deregistration, auto env-down only after a good preflight (F4); re-check fix |
| E7-T14 | access log added; request-id check left to E2-T14 |
| E7-T15 | arch 14.5 row 1g checks; /readyz path settled; honeytoken positive control (F10) |
| E7-T16 | jobs definitions; report holds sha and digests; report.yml (F6); runner builds fa-kong (F12); re-check fix |
| E7-T17 | layer 2 stops all services, deletes all ALBs and RDS |
| E7-T18 | rewritten: _deploy and deploy-demo, order, smoke check, rollback, proofs, runbook. Fix round: SPA zip per sha (F5), failure tests (F11); re-check fix |
| E7-T19 | only VACUUM moved outside erase_subject() |
| E7-T20 | rewritten: index-flip in jobs, drills in app, owner steps; extends test_job_set; three `jobs` commands (F7) |
| epic.md | re-plan section removed; scope, ADRs, exit criteria match 14.10; T18 title |

## Frontmatter changes

No frontmatter change in the fix round.

- E7-T7 title -> "Make fa-kong a service image: status 8100 and graceful stop"
- E7-T9 title -> "Add both ALBs to core and the app stack with api and kong services"
- E7-T11 depends_on [T10, T8] -> [E7-T10, E7-T8, E4-T10]
- E7-T18 title "Release and rollback: tagged release, task-definition rollback" -> "Add _deploy and deploy-demo with per-object rollback"; size S -> M; depends_on [T11, T12, T16] -> [T11, T12, T13, T15, T16]
- arch_refs: T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16, T17, T18, T20, epic.md

## Open

- E4-T2, E4-T9 and E4-T10 write `python -m ingest`; in the fa-api image the module is `src.ingest`.

Arch
- deep-dive/05-data-model-and-storage (part 1):83 says `owner_sql` runs as fa_owner; the IAM table in 08 lets only migrate, seed, tenant-create, user-create read that password. T20 runs it as a `migrate` command override.
- deep-dive/04-components-and-responsibilities.md:29: dead anchor to 06 section 6.5 (`...-edge-only-d22-r4`).

Tickets
- Outside E7, not edited: plan.md:173 needs T18's new title, size, deps; E8-T4:44 and E8-T6:34 cite "E7-T18 run" with an old meaning; E8-T16 still has inputs `sha`, `eval_run_id` and its own rollout, against 14.8 `_deploy`.
- check_plan.py "critical path row" and publish-diff are stale, and E8 plan-table mismatches are listed (W1).
- Env lists come from config.py plus planned keys; E1-E6 may add required settings.

Proposed splits (no number added)
- T6: network, data, SSM / IAM roles, security groups, log groups.
- T9: ALBs in core / app stack.
- T10: only if S-A1 fails (api serving the SPA is product code).
- T11: workflows / Cognito users and manifest.
- T18: _deploy and rollback / smoke check and live drills.

Assumptions marked in the tickets
- T8: task size 1 vCPU / 2 GB; schema-check logs in as fa_app.
- DB_STATEMENT_TIMEOUT_MS 5000 for services, 30000 for jobs.
- Corpus `full` = every E4 source + firms; `skeleton` = s2 + firms.
- report.yml S3 path envs/<env_id>/report/.
- One extra eval-tenant Cognito user (05:100 says 9 users).

Not checked: nothing was run against Terraform, Kong, AWS or GitHub.
