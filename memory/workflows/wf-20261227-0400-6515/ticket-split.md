# Ticket splits (boss decision, 2026-12-27). Applied once, in one pass, after the content step
A ticket is one pull request. "Before" = key after ticket-map.md. The parts take the next places; everything after moves up.

| Before | Part a | Part b |
|---|---|---|
| E5-T10 | ladder A0 to A3 and exploratory arms (keeps #issue) | C1 per-tenant exact-scan check, C3 run, C5 arm (new) |
| E7-T6 | network, RDS, buckets, Cognito, SSM, cluster (keeps #issue) | all IAM roles, security groups and log groups of `core` (new) |
| E7-T9 | both ALBs, listeners and rules in `core` (new) | the `app` stack with the services (keeps #issue) |
| E7-T11 | the env-up workflows (keeps #issue) | Cognito demo users and the release manifest (new) |
| E7-T18 | `_deploy`, `deploy-demo` and rollback (keeps #issue) | the smoke check step and the live rollback drill (new) |
| E8-T9 | prod account and roles | destroy guard and drift |
| E8-T11 | network and data | secrets, roles, jobs and the `schema-check` schedule |
| E8-T18 | ops jobs and the `ops-prod` workflow | the first prod deploy (runbook and real run) |
| E8-T22 | load test | rollback drill (launch gate) |

Not split: E7-T10 (only if S-A1 fails), E8-T12.
Dependencies: each other ticket depends on the part that it needs, not on both by default. Part b depends on part a, except where the content says otherwise.
Result: 121 + 9 = 130 tickets.
If the content of a pair fits one PR after the final text, do not split it; say so.

## Small edits in the same pass
- E7-T3: `eval-rw` reads only `envs/*/env-report.json`, never `*.tfstate`; add a policy test. The ticket that writes `env-report.json` puts the outputs in it that `eval-run` needs, with no secret (arch 08 8.3).
- E4-T2, E4-T9, E4-T10 and every other ticket: the command in the image is `python -m src.ingest` (same for `src.erasure` and others: use the module path that works with `/app/src`; check `backend/Dockerfile` read only).
- E8-T4 and E8-T6 cite E7-T18 with its old meaning: correct. E8-T16 must agree with `_deploy` in arch 14.8.
- E5-T12: add the dependency on E5-T11 (`COPY prompts/`). Use the frontmatter lists of tickets-e2-e6.md, tickets-e7.md, tickets-e8.md, and the frontmatter itself, to regenerate plan.md.
- E7-T11: use the command names of E7-T8 and E4 (`jobs seed`, `jobs ingest` / `src.ingest`), not `migrate-seed` or `ingest-index` as commands. E7-T7 owns the Kong timeouts, the 6,000 per minute limit and the `/llm` access-log whitelist.
- E4-T8, E6-T5, and the ingest ticket that needs it: after a `release` the next ingest run indexes the version without the scan; after a `reject` no run does (arch 08 8.6).

## Boss answers, second round (keys below are FINAL keys)
- `schema-check` schedule: owner E8-T13 (schedule, failure rule, test). Remove it from E8-T16.
- Erasure drill (E7-T24): tenant and `doc_key` are repo constants that point to one synthetic firm document set apart for the drill (arch 14.5 row 4). E4-T10 adds that document; no golden question uses it.
- `env-report.json` fields: the list in E7-T13 is accepted; E7-T19 reads only these.
- The nine splits stay, also if a part is small.

## Boss answers on tickets-check.md (final keys)
All findings are accepted with the reviewer's fix text. I read the FinAdvisor repo (master, 2026-12-27):
- I1: migration 0003 runs "as a superuser, or as the database owner with CREATEROLE (the RDS admin ...)"; "Afterwards fa_owner owns every table and can run `jobs migrate` itself". So the reviewer's fix is right: admin only when the role `fa_owner` does not exist. `Settings` reads `DB_USER` and `DB_PASSWORD`; `DB_ADMIN_USER` and `DB_ADMIN_PASSWORD` are new optional settings, only for `jobs migrate`. The admin must also be able to create the `vector` extension.
- C1: confirmed. `ci.yml` runs only `python -m unittest discover -s tests/ci` in `backend-static`; nothing runs `tests/infra`. The `iac` job installs pytest itself.
- I3: `config.py` has `PERSIST_BUCKET` and no other bucket. `BRONZE_BUCKET` stays the name of the one env data bucket.
- C2: the runtime stage copies `src`, `db`, `alembic.ini`, `migrations`; no `scripts`. Confirmed.
- O11: the setting is `ENV_PROFILE` (`dev`, `demo`, `prod`).
Arch lines that a fix needs may change with it (05 5.3, 5.4 and 5.6, 06 6.6, 08 8.3, 13, 14, 16), as short edits.
