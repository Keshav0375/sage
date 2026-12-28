---
key: "E8-T17"
title: "Promote images to prod: copy by digest, compare, sign, verify"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E7-T19", "E7-T21", "E8-T9"]
arch_refs: ["deep-dive/15-images-and-rollback.md#153-promotion-and-signing", "deep-dive/15-images-and-rollback.md#151-images", "deep-dive/14-delivery-workflows.md#148-release-and-rollback", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed"]
issue: {"repo":"Keshav0375/FinAdvisor","number":502,"id":7315815441,"node_id":"I_kwDOSfd6OM8AAAABtA58EQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/502"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A prod deploy with `manifest=new` copies the two images that passed the demo release gate to prod ECR, checks that the digests are the same, and deploys them only with a good signature.

## Description
For: prod profile. The demo works without this ticket. Why (ADR-073): "Build once. Tags are immutable (`sha-<git>`); deploy by `repo@sha256`." "At `deploy-prod`, copy the digest that passed the demo release gate to prod ECR. Fail if the prod digest differs; a copy that keeps the digest is UNCONFIRMED, so the check fails closed. The prod registry signs it and the deploy job verifies the signature."

Build a promotion step in `.github/workflows/_deploy.yml` (built by E7-T21). It runs only when `env` is prod and `manifest` is `new`, after the gate check (E8-T18) and before the first apply.
1. `scripts/infra/promote_images.py`: input = the git sha and the `fa-api` and `fa-kong` digests of the green gate report (E7-T19). For each image:
   - if prod ECR already has the digest, do not copy it;
   - else copy it from demo ECR (never build it again);
   - read the digest in prod ECR; exit non-zero if it differs from the report;
   - add the tag `prod-<git sha>` (it keeps the image in the retention set: prod keeps the last 30 `prod-*`);
   - verify the signature; exit non-zero if it is missing or wrong.
2. Signing is ECR managed signing on the prod registry (set up by E8-T9). This ticket decides the copy tool (crane or ECR copy, UNCONFIRMED), the verify tool and the trust policy file (UNCONFIRMED). Put the trust policy under `infra/` and write the choice in `docs/runbooks/deploy-prod.md`. Pin the tools by version and checksum.
3. The step passes the prod `repo@sha256` values to the applies. The job uses the role `prod-deploy` (demo ECR read; prod ECR push, sign and verify). The read access to the demo repositories is an ECR repository policy in Terraform (ASSUMPTION; built by E8-T9).

No ECR replication rule. ECS does not check signatures, so no task definition is registered by hand (K6).

Failure: any failed copy, compare or verify stops the run before the `jobs` apply. Nothing in prod changes except images in ECR. A rerun is safe.

Out of scope: the repositories, retention, repository policy and signing setup (E8-T9), the gate report check (E8-T18), the SPA build (E8-T18), the weekly scan (E8-T19). Live run: E9-T7.

## Tests
- Unit: none. The script tests are under Plan / workflow.
- Integration: none. The code touches ECR only; a stubbed registry and a stubbed verify tool stand in.
- Plan / workflow: `tests/infra/test_promote.py`

## Acceptance criteria
- [ ] Given a stubbed registry that has one of the two digests, then only the other is copied and both get `prod-<sha>` (`tests/infra/test_promote.py::test_skip_present`).
- [ ] Given a prod digest that differs from the report after the copy, then the script exits non-zero and verifies and deploys nothing (`test_promote.py::test_digest_mismatch_fails`).
- [ ] Given a missing signature or one of another signer, then the script exits non-zero; with a good signature it exits 0 (`test_promote.py::test_signature`).
- [ ] Given `_deploy.yml`, then the step runs only for prod with `new`, comes before the first `terraform apply`, and no step in it runs `docker build` (`tests/infra/test_promote.py::test_workflow_order`); `actionlint` passes.
- [ ] Given the trust policy file under `infra/`, then it names only the prod signer and the two repos `fa-api` and `fa-kong`, and it rejects an unsigned image; given a stubbed verify tool that reports no signature for `fa-unsigned-test`, the script exits non-zero (`tests/infra/test_promote.py::test_unsigned_image_fails`).
- [ ] Given the tag `prod-<sha>` already points to the same digest, when the step runs again, then it succeeds (`tests/infra/test_promote.py::test_rerun`).
