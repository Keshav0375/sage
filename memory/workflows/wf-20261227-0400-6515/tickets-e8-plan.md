# Rules for the E8 ticket writers (planner part 2c, 2026-12-27)
Binding with ticket-content.md. Tickets: context/finadvisor/epic/E8-observability/tickets/. Repo paths come from arch 16.2.

## How to work
1. Per ticket: read the ticket, then the arch sections it links, then its rows in arch 16.2 and 15.5. Arch wins over every old ticket sentence.
2. Fix in place. Keep what is right; change only what is wrong or missing. No history words ("was", "now also", "v3.3 changes"). No re-plan notes in tickets.
3. Keep key, file name, folder, issue, branch, pr, status. Title and size may change. `updated: "2026-12-27"`.
4. A stub gets: Summary, Description (For, Why, Build list with file paths, Failure, Out of scope), Acceptance criteria. About 35 to 60 lines, like E8-T9.
5. Each criterion: Given/when/then plus a test id or a command. Real AWS checks say "run link in the PR".
6. Every ASSUMPTION or UNCONFIRMED that the arch gives to the ticket becomes a criterion that tests it.
7. arch_refs: anchors must exist; copy an anchor from an existing link or derive it from the heading. A dependency must have a lower number (or be in an earlier epic).
8. Quote the arch only with its present words. Simple English, short sentences.
9. Do not decide anything new. A gap or conflict goes in your reply, not in the ticket. Work over size M: list the split, add no number.
10. Do not touch epic.md (only its writer), arch/, other epics, plan.md, epic/README.md, GitHub, AWS, the FinAdvisor repo.

## Who builds what (so two tickets do not build the same thing)
| Thing | Ticket |
|---|---|
| `_deploy.yml`, `deploy-demo.yml`: inputs `env`, `manifest`, `scope`; order one service per apply; PRIMARY COMPLETED check; manifest and schema image file; rollback of changed services; forced bad image test in the demo; smoke hook with the demo user | E7-T18 (E8 only uses it) |
| job task definitions `migrate`, `seed`, ingest, `eval-probe`, `schema-check`, ledger jobs, `smoke-ledger-check` | E7-T8 |
| prod account: `bootstrap` with `profile=prod`: ECR repos and retention, repo policy for the copy, signing setup, Resource Explorer index, cost tag, Transaction Search, roles `plan-ro` and `prod-deploy`; prod part of the `drift` workflow | E8-T9 |
| `terraform/dns-prod/`: zone, 3 certificates | E8-T10 |
| prod `core`: VPC with 3 subnet types, NAT per zone, endpoints, security groups, RDS Multi-AZ, ElastiCache, SSM secrets as write-only arguments, prod task roles, EventBridge run role | E8-T11 |
| `infra-prod.yml` (`dns-prod`, `core`, `edge`; approval; no digest); alias records `origin.` and the internal Kong name, HTTPS on both ALBs in prod `core` | E8-T12 |
| prod `app`: 3 services, 2 zones, autoscaling on `open_streams`, scheduled floor | E8-T13 |
| 14 prod alarms, 15 metric names in prod, tier-cap alarm, Langfuse Core sampling | E8-T14 (the metric code itself: E8-T3) |
| prod promotion step in `_deploy` (`new`): copy by digest, compare, sign, verify, `prod-<sha>` tag | E8-T15 |
| `deploy-prod.yml` (approval, role `prod-deploy`, caller of `_deploy`), gate report check, expand-only check, alarm names for rollback, prod smoke check code path (tenant `smoke`), runbook | E8-T16 |
| `weekly-digest.yml` | E8-T17 |
| `ops-prod.yml` with `tenant-create`, `user-create`, `ingest`, `index-flip` (job from E7-T20); smoke tenant with a $5 budget and its user; first prod deploy steps 2 to 4 of 14.4.1 (scope `data`, ops, scope `all` = baseline manifest) | E8-T18 |
| cutover: `cutover` input of `infra-prod`, `app.` alias and record, Cognito callback; test of the WAF rate rule and of HTTPS to the origin | E8-T19 |
| `ops-prod` action `restore`, its IAM grants, the switch as code (import, apply), drill and runbook | E8-T20 |
| `langfuse_sync.py`, JSON files, `--check` weekly | E8-T21 |
| load test, checks of the fuse values and task sizes, 502 and keep-alive test, rollback drill (objects and pass rule) = launch gate | E8-T22 |
| `deploy/k8s/` and the kind CI job, outside the release path | E8-T23 |

## Facts that old text often gets wrong
- User path: CloudFront, public ALB, api. Then api or worker, internal ALB, Kong, OpenAI. No user and no CloudFront path reaches Kong.
- Prod stacks: `bootstrap`, `dns-prod`, `core`, `edge`, `jobs`, `app`. There is no `data` stack. ALBs, target groups, roles, security groups and log groups are in `core`.
- Demo 10 metrics and 4 alarms; prod 15 metric names and 14 alarms.
- Images are built once in the demo, promoted by digest. Terraform owns task definitions and services; no `ignore_changes`; `skip_destroy = true`.
- Manual rollback in prod is `deploy-prod` with a manifest version id, not an old sha.
- Valkey: container in the demo task, ElastiCache in prod. RDS is private, so checks on data run as `run-task`.
