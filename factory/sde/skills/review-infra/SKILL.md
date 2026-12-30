---
name: review-infra
description: How to review FinAdvisor Terraform, workflow, image, compose and Kong changes without applying anything.
---

# Review: infrastructure

Rules: `sde:code-infra`. Never `terraform apply` or `destroy`, never an AWS write.

## Run what applies

| Changed | Commands (in the worktree) |
|---|---|
| `terraform/<stack>` (built by E7-T3) | `terraform -chdir=terraform/<stack> fmt -check`, `init -backend=false`, `validate`; `tflint`; `checkov -d terraform/<stack>`; `terraform test` where `tests/` exists |
| Terraform plan rules | `python -m pytest tests/infra` (built by E7-T3; needs its setup) |
| `.github/` | `python3 -m unittest discover -s tests/ci -p "test_*.py"`; `actionlint` |
| compose, images | `docker compose config -q`; `bash tests/compose/check_compose.sh` (through `worktree.py run <KEY> --slot compose --`) |
| `kong/` (built by E2-T5) | `python -m unittest tests/kong/test_render.py`; `bash tests/kong/check_kong.sh` |

A missing tool is "not run: <tool>", never a pass.

## Probes

| Check | How | Evidence |
|---|---|---|
| Cost | new resource type against the demo free plan and the arch list | resource and its monthly price source |
| Destroy | each new resource is removed by env-down and found by sweep: tags, no deletion protection in demo, versioned objects | the orphan |
| Prod guard | destroy tools refuse the prod account id | the path that does not |
| IAM | wildcard action or resource, trust without repo and environment `sub` | statement |
| Network | ingress wider than the security-group chain | rule |
| Secrets | value in plain env, output, state without need, or log | line |
| Gate jobs | new job missing from the gate's `needs`; `paths` filter; `continue-on-error`, `\|\| true` | workflow line |
| Required checks | renamed job or gate without the ruleset change | old and new name |
| Pins | action, image, binary without SHA, digest or checksum | line |
| Drift | a value set by two owners (workflow and Terraform) | both places |
| Rollback | how the previous digest or config returns | the step that cannot |

## Severity

blocker: public data store, secret exposed, long-lived key, a resource that bills after
destroy, a gate that can pass red. fix: missing plan test, tag, timeout or pin.

## Evidence

Command and its output line, or the plan JSON key. Behaviour only AWS can show is UNVERIFIED;
name the ticket that proves it (E9-T2, E9-T5).

## Not a finding

- Demo choices the arch states: single-AZ `db.t4g.micro`, no backups, public subnets without
  NAT, one shared task for api and worker, HTTP on the internal ALB.
- A checkov skip with a written reason that matches the arch.
- A resource or drift check the arch marks "new" and gives to a later ticket.
- No Kubernetes, Helm or blue/green in the release path (ADR-069, ADR-066).
