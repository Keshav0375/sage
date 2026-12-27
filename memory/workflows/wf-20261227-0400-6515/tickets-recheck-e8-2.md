# Tickets recheck 2: the 13 open E8 and arch items (skeptic, 2026-12-27)

**Verdict: 12 FIXED, 1 NOT FIXED (N3, MAJOR). 0 BLOCKER, 1 MAJOR, 0 MINOR.**

`P` = /Users/keshav/Projects/sage/context/finadvisor ; `T8` = P/epic/E8-observability/tickets ; `T7` = P/epic/E7-infra-and-delivery/tickets ; `A` = P/arch/deep-dive. `T13` = T8/E8-T13-*.md and so on.

## 1. The 13 items

| id | verdict | evidence |
|---|---|---|
| N1 | FIXED | T13:22 "Reindex drill: get and put on `embeddings/*`. The erasure drill role keeps the grants of E7-T7 item 2" and "erasure drill (E7-T24) execution roles read `ERASURE_HASH_SALT`" |
| N2 | FIXED | T20:28 "Add the read of that parameter to the `user-create` execution role in `core`; run `infra-prod` before the job"; T20:40; T8/E8-T21:23 "`infra-prod` again (E8-T20 changed `core`)" |
| N3 | NOT FIXED (partial) | T23:29 "The new resource uses `for_each` over a one-element set" and "keeps `prevent_destroy`"; see below |
| N4 | FIXED | T25:25 "every user gets stub answers ... Announce a maintenance window ... `depends_on` the stub service" |
| M1 | FIXED | T13:23 "the values below, which cover what the prod `worker` needs for these commands" |
| M2 | FIXED | A/16:26 "E7-T6, E7-T7, E8-T12, E8-T13" |
| M3 | FIXED | A/04-components:72 "the other prefixes of the one env data bucket" |
| M4 | FIXED | A/08:103 "the smoke user password, the RDS master password and `ERASURE_HASH_SALT`" |
| M5 | FIXED | T23:24 `["src.erasure","replay","--since",<restore time>]`; T8/E8-T8:24 accepts `--since` |
| M6 | FIXED | T25:23 "(default `false`)", "(inbound from `kong`, outbound 443)" |
| M7 | FIXED | T8/E8-T12:32 "`password_wo` with `password_wo_version`", :33 "`passwords_wo`" (provider support of `passwords_wo` not checked) |
| M8 | FIXED | T13:8 has "E7-T23", "E8-T8", "E8-T11"; P/epic/plan.md:197 agrees |
| M9 | FIXED | T13:31 "`planned_values`, `resource_changes` ... never uploaded as an artifact"; no `ephemeral` in E7 or E8 tickets; no `eval-probe` S3 grant in T13:22, T7/E7-T7:46, A/08:91 |

## 2. The open item

### N3 MAJOR: the switch text does not keep the demo plan of `terraform/core/` unchanged
The `import` block is prod only, and no prod instance is destroyed (`removed` block, T23:29; criterion T23:45). But the new **resource** has a "one-element set" with no prod condition, in a stack the demo also applies. It also "keeps `prevent_destroy`", which takes only literal values (https://developer.hashicorp.com/terraform/language/meta-arguments/lifecycle: "only literal values can be used"). So either the demo gets the new address with `prevent_destroy` and the `core` destroy of `env-down` (T7/E7-T16:24) fails, or the prod resource is separate and an unconditional set adds an instance to the demo. T8/E8-T12:32 does not say that the prod instance is a separate resource.

Fix, T23:29, replace from "The new resource uses `for_each`" to "toset([])`." with:
"The new resource is prod only: the resource and the `import` block both use `for_each = var.profile == \"prod\" ? toset([\"main\"]) : toset([])`, and the `import` block is `to = <address>[each.key]`. `removed` names the old prod resource only; the demo instance block does not change."

Fix, T8/E8-T12 item 2, append:
"The prod instance is its own resource block, made only with `profile=prod`, because `prevent_destroy` takes only literal values and `env-down` must still destroy the demo instance."

Fix, T23:45, replace "and the demo plan of `terraform/core/` has no import" with "and the demo plan of `terraform/core/` has no import and is the same as before the switch PR".

## 3. Other questions
- **E8-T13 item 2 and role criterion against E7-T7 and E7-T24:** agree. Drill roles T13:22 = E7-T7:45,47. Salt readers T13:22 = E7-T24:26 and A/06:125. `fa_owner` readers: prod four (T13:22, T20:40, A/08:91); demo two (E7-T7:49,57), since the other two jobs are prod additions.
- **Env and secret lists, E8-T13, T15, T20:** agree with their criteria (T13:23 and T13:34-35; E8-T15 items 4 to 6 and its `test_env_and_secrets`; T20:28 and T20:40).
- **First prod deploy, E8-T18 to T22:** works in number order. `migrate`: login `fa_admin` (core output), `DB_ADMIN_PASSWORD` written and granted by E8-T13 before the E8-T14 apply, definition applied by E8-T18 `scope=data`. `user-create`: role from E8-T13, `fa_owner` exists after `migrate`, the `SMOKE_USER_PASSWORD` grant arrives with the second `infra-prod` (E8-T21 step 3). No E8-T18 to T22 criterion that I read needs a higher ticket.
- **E8-T23 switch text:** destroys no prod instance; demo plan not guaranteed unchanged (N3).

## 4. tickets-fix.md
- Finding rows: exactly 45, all `FIXED`, none open. Ids match tickets-check.md: 3 BLOCKER (I1, O1, O2), 15 MAJOR, 27 MINOR.
- Spot checks, line holds the fix: I14 E7-T3:32 (`-lock=false`); I12 E7-T9:35 (`command`); S8 E7-T13:31 ("E8-T10 fills it"); C8 E5-T13:36 (revert criterion); I3 E4-T9:41 (workgroup test); I9 E7-T7:59 (tagging API, no `psql`). Also O5 E2-T2:24 (`OPENAI_UPSTREAM_URL`).

## Not checked
GitHub; AWS; no Terraform run; E7 tickets beyond the lines cited; check_plan.py and links.py not run.
