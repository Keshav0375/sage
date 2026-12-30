# Make the three CI gates required (owner runs branch_rules.py)

- type: story, epic: E2, human only: yes (changes live branch protection with the owner's `gh` login)
- from: E2-T3, decision D1, criterion 9 (live half), arch 16.4 step 15

## Why
E2-T3 merged the split and the gates. `master` still requires the 8 old job names and `main` has no protection.

## What to do
1. Check that `backend-gate`, `security-gate` and `compose-gate` ran green on the E2-T3 PR.
2. From an up-to-date `master` clone: `python3 .github/scripts/branch_rules.py`
3. Save its output and `gh api repos/Keshav0375/FinAdvisor/branches/{master,main}/protection` for PR 2. Expect `enforce_admins` true, the gates in `contexts`, and `app_id` 15368 on the three gates.
4. Open PRs then update from `master`.

## Watch out
- After this, direct pushes to `master` and `main` are rejected, also for administrators.
- A PR into `main` can merge only if it brings the three new workflow files. A PR from `master` does.
- The weekly security scan stays inactive until `ci-security.yml` is on `main`, the default branch.
- The PUT was tested only with a stubbed `gh`. The way back is the old protection JSON in a comment on PR 534 (E2-T3).
