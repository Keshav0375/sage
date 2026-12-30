# Make `kong-gate` a required check (owner)

- type: story, epic: E2, human only: yes (changes live branch protection)
- from: E2-T5 criterion 11, D3. PR 539.

`kong-gate` is in the list in `.github/scripts/branch_rules.py`; the script was not run. It is the same single run as
`E2-T3-run-branch-rules.md`: from an up-to-date `master` clone, `python3 .github/scripts/branch_rules.py`, then read the
protection of `master` and `main` with `gh api` and paste it in PR 539.
After it, a PR into `main` needs `ci-kong.yml` in its merge result.
