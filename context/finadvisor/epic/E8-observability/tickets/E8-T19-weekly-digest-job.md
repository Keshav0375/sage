---
key: "E8-T19"
title: "Add the weekly-digest job: rescan images, check that digests exist"
type: "story"
epic: "E8"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E8-T9", "E8-T18"]
arch_refs: ["deep-dive/15-images-and-rollback.md#154-retention-and-weekly-check", "deep-dive/16-everything-as-code.md#162-what-is-code", "decision-logs.md#adr-073-images-are-built-once-promoted-by-digest-and-signed"]
issue: {"repo":"Keshav0375/FinAdvisor","number":504,"id":7315816875,"node_id":"I_kwDOSfd6OM8AAAABtA6Bqw","url":"https://github.com/Keshav0375/FinAdvisor/issues/504"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
A weekly job scans the deployed prod images again and fails when a digest that a rollback or a scale-out needs is missing.

## Description
For: prod profile. The demo works without this ticket. Why (15.4): "ECR has no protection for images in use". "**Weekly job:** workflow `weekly-digest`, scheduled, role `plan-ro` plus `ecr:StartImageScan` (ASSUMPTION). It scans the deployed digests again. It fails on a new HIGH or CRITICAL finding that has a fix, or if a digest of the last 3 task definition revisions is missing. It reports; it blocks nothing."

Build:
First step: find in the ECR scan findings API reference the field that tells that a fix exists, and the basic scan price on the ECR pricing page (UNCONFIRMED in 15.4). Write both in the docstring of the script. If basic scan has no such field, stop and report.

1. `.github/workflows/weekly-digest.yml` (file name ASSUMPTION): weekly `schedule` and `workflow_dispatch`, prod account only (ASSUMPTION: the demo is destroyed after use), role `plan-ro`, actions pinned by SHA. It must run without a reviewer approval.
2. `scripts/infra/weekly_digest.py`:
   - deployed digests = the images of the task definitions that the three services run now, and of the latest revision of each `jobs` family. Find images through the `jobs` definitions too, not only through services: after a `scope=data` deploy only the `jobs` definitions exist, and a service that does not exist is skipped;
   - for each: start a basic scan; if ECR refuses a second scan in the same period, read the last findings;
   - for each task definition family: every image of the last 3 revisions must exist in prod ECR;
   - fail on a HIGH or CRITICAL finding that has a fix (ASSUMPTION: "new" means every such finding in this scan), or on a missing digest. List family, revision, digest and finding in the job summary.
3. `ecr:StartImageScan` on the two prod repositories for `plan-ro` in `terraform/bootstrap/` (add it if E8-T9 did not).

Failure: a red job is the report. No deploy, service or image changes. With no prod task definition yet, the job passes and says so. A scan or AWS error makes the job red.

Out of scope: enhanced (Inspector) scan, automatic fix or redeploy, the retention rules (E8-T9), the demo registry. Live run: E9-T7.

## Tests
- Unit: `tests/infra/test_weekly_digest.py` (`test_workflow_shape`, `test_last_three_revisions`, `test_findings`, `test_scan_errors`, `test_empty_account`, `test_jobs_definitions_only`, `test_fix_field_and_price`), with stubbed and recorded responses.
- Integration: none. The job touches only ECR and ECS, no Postgres, Valkey, Kong or S3.

## Acceptance criteria
- [ ] Given `actionlint`, then it passes, the triggers are `schedule` and `workflow_dispatch`, the role is `plan-ro`, and no job waits for approval (`tests/infra/test_weekly_digest.py::test_workflow_shape`).
- [ ] Given stubbed AWS where a digest of revision N-2 is missing, then the script exits non-zero and names it; a missing digest of revision N-3 passes (`test_weekly_digest.py::test_last_three_revisions`).
- [ ] Given a HIGH finding with a fix, then exit non-zero; given MEDIUM findings or a HIGH without a fix, exit 0 (`test_weekly_digest.py::test_findings`).
- [ ] Given a scan that ECR refuses because of the scan limit, then the last findings are used; another error exits non-zero (`test_weekly_digest.py::test_scan_errors`).
- [ ] Given no task definition, then exit 0 with a message (`test_weekly_digest.py::test_empty_account`).
- [ ] Given recorded ECR and ECS responses where only the `jobs` task definitions exist and no service exists, then the script finds both images through them and reads the findings of both (`tests/infra/test_weekly_digest.py::test_jobs_definitions_only`).
- [ ] Given a recorded findings response in the API reference shape, then the script reads the fix field that its docstring names, and the docstring has the basic scan price with its page (`tests/infra/test_weekly_digest.py::test_fix_field_and_price`).
