# Tickets recheck E7, round 2 (independent checker, 2026-12-27)

**Verdict: PASS.** N1-N11 all FIXED. 0 BLOCKER, 0 MAJOR, 2 MINOR (new, both narrow restart windows in the key rotation). The writer file `tickets-fix.md` was present before the check.

`T7` = context/finadvisor/epic/E7-infra-and-delivery/tickets/ ; `A` = context/finadvisor/arch/deep-dive/.

## N1 to N11

| id | verdict | file:line, quote |
|---|---|---|
| N1 | FIXED | T7 E7-T21:32 "To roll back the consumer key: set `KONG_LLM_API_KEY_NEXT` to the new key and set `secret_current` back to `v1` in the same change"; A/06:135 "To roll back this secret, set `KONG_LLM_API_KEY_NEXT` to the new key and `secret_current` back to the old version in one change" |
| N2 | FIXED | T7 E7-T21:32 "after the 7-day rollback window remove `v1` and revoke the old key"; "(3) after the 7-day window, unset `KONG_LLM_API_KEY_NEXT`, remove `v1` and deploy" |
| N3 | FIXED | E2-T2:24 "When `KONG_LLM_API_KEY_NEXT` equals `KONG_LLM_API_KEY`, render no second credential (`test_render.py`)" |
| N4 | FIXED | T7 E7-T9:54 "When `DB_ADMIN_USER` is set and the login as `DB_USER` fails authentication, `migrate` connects as this admin and reads `pg_roles`" |
| N5 | FIXED | T7 E7-T6:26 "The instance has the database `finadvisor` (`db_name`, ASSUMPTION), owned by `fa_admin`"; E7-T6:35 outputs "the database name, the Athena workgroup name" |
| N6 | FIXED | T7 E7-T7:46 "`eval-probe`: no S3 grant"; A/08:91 "`eval-probe` has no S3 grant"; E8-T13:22 "`eval-probe`: no S3 grant"; E7-T9:50 keeps `PERSIST_BUCKET` |
| N7 | FIXED | T7 E7-T24:26 "Extend `test_container_env` with the environment and secrets of `index-flip`"; E7-T23:8 has `E7-T9`; E7-T24:8 has `E7-T15` |
| N8 | FIXED | T7 E7-T13:36 "Before `core`, delete all object versions of the data bucket and the log bucket"; E7-T16:31 "secret `TF_VAR`s get dummy values" |
| N9 | FIXED | T7 E7-T3:34 "(E7-T18 adds `tests/smoke`"; E7-T18:37 "The `iac` job also runs `pytest tests/smoke`" |
| N10 | FIXED | T7 E7-T22:31 "(`jobs migrate` and `schema-check` pass, the `api` health check fails)" |
| N11 | FIXED | E4-T3:23 "With `PERSIST_BUCKET` unset, skip the cache (compose, CI)"; T7 E7-T21:26 "`_deploy` passes `TF_VAR_rate_limit_user_per_min` to every `app` apply" |

## Consumer-key rotation and rollback, start to end

Kong accepts the key that api and worker send in every planned state. "old/new" are the key values; K = `KONG_LLM_API_KEY` version read, N = `KONG_LLM_API_KEY_NEXT`.

| state | Kong accepts | api/worker send |
|---|---|---|
| start | old | old |
| step 1 deployed (K=v1, N=new) | old, new | old |
| step 2 after `30-infra`, before `_deploy` | running tasks old, new; a restarted task reads old, old and renders one credential (E2-T2:24) | old (v1 revision) |
| step 2 deployed (K=v2, N=old) | new, old | new |
| step 3 after the 7-day window | new | new |
| rollback after step 2, before `_deploy` | running tasks new, old; a restarted task reads new, new = new | new |
| rollback deployed (K=v1, N=new) | old, new | old |

The three texts agree: E7-T21:32, A/06:135, A/08:108-109. A/08 has no rollback text, which is not a contradiction. The general secret rollback in E7-T21:32 (set `secret_current` back) is followed by the consumer-key exception; E7-T22:34 does not name a secret, and the runbook covers it.

No new contradiction found with the env, secret, role and bucket lists of E7-T6, T7, T9, T11, T13, T23, T24.

## First demo env-up (number order)
Works on paper. `core` (E7-T6) makes database `finadvisor` owned by `fa_admin` and outputs its name; `migrate` (E7-T9) gets `DB_NAME`, `DB_ADMIN_USER=fa_admin` and its password; the `fa_owner` login fails while the role is missing, the admin reads `pg_roles` and continues; `env-up` (E7-T13) runs after both. No step needs a higher-numbered ticket.

## New items (both MINOR)

**R1 (MINOR), T7 E7-T21:26 and :32.** "One `app` apply changes one service: it overrides only that image variable". A changed `secret_current` also changes the `api` task definition in the `kong` apply (inference from Terraform behaviour, not run; no ticket says `-target`). The forward path stays safe because the running `kong` tasks accept both keys. Only a step 2 `kong` task that restarts during that apply reads old, old while `api` already sends new. Exact fix, add to E7-T21 item 8 after step (3): "A new `secret_current` changes `api` and `kong` in the same `app` apply. This is safe while the running `kong` tasks accept both keys (step 1)."

**R2 (MINOR), T7 E7-T21:32 step 3.** `30-infra` deletes `KONG_LLM_API_KEY_NEXT` and `v1` before `kong` has a new revision; a `kong` task that restarts in between cannot read its secrets and does not start (inference, not run). Exact fix, add at the end of step (3): "Run `_deploy` right after `30-infra`: until then a restarted `kong` task cannot read the removed parameters."

## Scripts
`python3 check_plan.py` (no `--write`): exit 0. No FAIL line. The lines that do not start with `OK` are informational `hit ... [allowed]` (plan.md:74, 76, 91, 92, 251, 291) and `read this:` mentions in E2, E5, E6, E8 files.
`python3 links.py`: exit 0, "0 broken (170 files)".

## Not checked
No Kong, Terraform, ECS or RDS behaviour was run. E8 tickets other than the lines cited, GitHub and AWS are out of scope.
