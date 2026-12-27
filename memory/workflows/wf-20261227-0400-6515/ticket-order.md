# Ticket order and numbers for v3.3 (boss decision, 2026-12-27)

Rules: `plugins/boss/skills/layout/SKILL.md`, "Update epics and tickets". This file wins over decision-v3.3.md 10c and 10d. "Old" = the key in the files today.

## Epics
- E2 to E6 keep their place. E7 = the demo on AWS only. E8 = observability, then production, then Kubernetes.
- All production-only tickets move from E7 to E8. Reason: E7-T22 needs E8-T3 and E7-T23 needs the prod deploy; a ticket must not depend on a later epic.
- E8 title: "Observability and production". Keep the folder name `E8-observability` (links). E7 and E8 `epic.md` get new goal, scope and exit criteria.

## Order
| Epic | Order (old keys; NEW-x = new ticket) |
|---|---|
| E2 | T1 to T13 as now, then NEW-A = T14 |
| E3, E4, E5, E6 | as now |
| E7 | T1, T3, T4, NEW-B, T6, T5, T7, T8, T9, T10, NEW-F, T11, T12, T13, T14, T15, T16, T17, T18. T2 is removed (its `X-FA-*` strip test goes to NEW-A) |
| E8 | T1 to T7 as now; then production: E7-T19, E7-T20, NEW-D, E7-T21, NEW-E, E7-T22, E8-T8, E8-T9 (split, see below), NEW-H, E7-T23, E7-T24, NEW-G, E8-T10; last NEW-C (Kubernetes; nothing depends on it) |

If a dependency contradicts this order, move the smallest number of tickets, and report it. Do not drop a true dependency to keep the order.

## New tickets
NEW-A to NEW-G: decision-v3.3.md 10c. Changes and additions:
- **NEW-H:** `.github/workflows/ops-prod.yml` with the actions `tenant-create`, `user-create` (Cognito user and `users` row together), `ingest`; tenant `smoke` and its user; first public corpus. After it, NEW-G keeps only `langfuse_sync.py` and what NEW-H does not do; if that is small, merge the rest and say so.
- **E8-T9 split** (each part fits one PR): (a) promote images: copy digest, compare, sign, verify; (b) prod use of `_deploy`: approval, order, breaker and alarms, manifest, smoke check; (c) `weekly-digest` job. (b) needs (a), NEW-E, NEW-F and E7-T16 (which makes the reusable `_deploy` and `deploy-demo`).
- The new stack `jobs` (rules.md, third set): in old E7-T5 if it fits, else its own ticket directly after E7-T7.
- Any other ticket that is size L is split; the parts take the next places.

## Fixed numbers
E0 and E1 (done), E2-T1 (#473, in progress).

## The map
One table in `epic/ticket-renumber.md`, dated 2026-12-27 v3.3, below the first one: key before, key after, issue, title. The tools read the FIRST table to compare with commit 3e3459d, so join both maps in the tools, and keep the first table as it is.
