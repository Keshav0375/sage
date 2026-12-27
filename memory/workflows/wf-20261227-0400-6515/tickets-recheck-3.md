# Tickets recheck 3: E8-N3, E7-R1, E7-R2

Paths are under context/finadvisor/epic/. Terraform behaviour is judged from the text and from docs knowledge; nothing was run.

## Verdicts

| Item | Verdict | Remaining finding |
|---|---|---|
| E8-N3 (was MAJOR) | FIXED | 3 new MINOR, below |
| E7-R1 (MINOR) | FIXED | none |
| E7-R2 (MINOR) | FIXED | none |

Open: BLOCKER 0, MAJOR 0, MINOR 3.

## E8-N3: FIXED
- E8-observability/tickets/E8-T23-restore-drill.md:29: "The new resource is prod only: the resource and the `import` block both use `for_each = var.profile == \"prod\" ? toset([\"main\"]) : toset([])`, and the `import` block is `to = <address>[each.key]`. `removed` names the old prod resource only; the demo instance block does not change."
- E8-observability/tickets/E8-T12-terraform-prod-data.md:32: "The prod instance is its own resource block, made only with `profile=prod`, because `prevent_destroy` takes only literal values and `env-down` must still destroy the demo instance."
- E8-T23:45: "the demo plan of `terraform/core/` has no import and is the same as before the switch PR".

The two tickets agree with each other. They agree with the demo use: E7-T6:26 keeps `deletion_protection=false`, and E7-T16:24 destroys `core` with that instance. In the demo the prod resource and the import have zero instances, so `prevent_destroy` does not stop `env-down`, and `removed` finds nothing in demo state. The design (import with `for_each`, `removed` on the old block, which must be deleted from config) should work.

### MINOR 1: the demo block is not said to be demo only
E8-T12:32 gates only the prod block ("made only with `profile=prod`"). E7-T6:26 builds the demo instance with no condition. If the builder leaves it so, a prod plan creates both instances. "A local value picks the instance of the profile" implies one per profile but does not say it.
Fix, E8-T12:32: add "The demo instance block is made only with `profile=demo`."

### MINOR 2: no acceptance criterion in E8-T12 for the split
E8-T12:41-42 check the demo test and the prod RDS values. None says the prod plan has exactly one `aws_db_instance`. `prevent_destroy` does not show in plan JSON.
Fix, E8-T12:42: add "there is exactly one `aws_db_instance`".

### MINOR 3: dangling reference in E8-T23
E8-T23:29: "the prod side of that local value". E8-T23 names no local value before this; it is defined in E8-T12:32.
Fix: "the prod side of the instance local value (E8-T12)".

## E7-R1: FIXED
E7-infra-and-delivery/tickets/E7-T21-release-and-rollback.md:32, item 8, after step (3): "A new `secret_current` changes `api` and `kong` in the same `app` apply. This is safe while the running `kong` tasks accept both keys (step 1)." This is the text asked for. It also holds for the key rollback in the same line (Kong accepts both keys there).

## E7-R2: FIXED
E7-T21:32, end of step (3): "Run `_deploy` right after `30-infra`: until then a restarted `kong` task cannot read the removed parameters." This is the text asked for.

## Scripts (no --write)
- `python3 check_plan.py`: exit 0, no FAIL line.
- `python3 links.py`: exit 0, "0 broken (170 files)".

## Not graded, not checked
- Outside the three items, not verified: the restore call in E8-T23:23 names no Multi-AZ option, so the switch apply must change it; if that change waits for the maintenance window, "`drift` shows 0 changes" (E8-T23:47) could fail.
- No Terraform, ECS or RDS behaviour was run.
