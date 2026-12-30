verdict: PASS
sha: 21e2ffbaae4a4d30b5d691beb22f292bedbd8d21
`git status --short`: clean (before and after the review).

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/ci/test_workflow_rules.py:84-89 | the new `continue-on-error`, `\|\|` and `if:` checks read comments too | probed on all three real files: a comment `# never use continue-on-error` anywhere, `# a \|\| b` in the gate block, or `# no other if: here` gives a problem. It fails closed with a clear message; no such comment exists today | strip comments first, if it ever bites |
| note | tests/ci/test_workflow_rules.py:86 | only `\|\|` is rejected, not a pipe | `ci_gate.py results \| true` gives `[]` (probed); under `bash -e` without pipefail `false \| true` exits 0 (run). Needs a deliberate edit; no ticket or arch rule names it | none needed |

## Attempt 1 finding: FIXED
`jobs()` is now `^  ([^ #\n][^:\n]*):.*\n` with quotes and spaces stripped (tests/ci/test_workflow_rules.py:63-67); tests/ci/test_branch_rules.py:19 imports it, so the second copy of the regex is gone.

Probe in a temp copy (scratchpad), a job added and left out of `needs`, on GOOD and on copies of all three real workflows:

| key | GOOD | ci-backend | ci-compose | ci-security |
|---|---|---|---|---|
| `extra: # c`, `extra:  #c` | caught | caught | caught | caught |
| `"extra":`, `'extra':`, `"extra": # c` | caught | caught | caught | caught |
| `extra:`, `extra :`, `extra: &a`, `Extra_1:` | caught | caught | caught | caught |

Inline `extra: {runs-on: x, steps: []}` on ci-backend: caught. actionlint accepts the ci-backend copy with the commented job (rc 0), so the sample is a real workflow. On the five real workflow files the old and new `jobs()` give identical results.

## New checks in `gate_problems`
Bad samples, run on GOOD and copies of the three real files. Every one was rejected on all four: `continue-on-error` on a job, on a gate step, quoted; `|| true`; `||` in a `run: |` block; job `if: false`; step `- if:`; `if:` after `run`; quoted `"if":`; flow `{if: false}`; `if: always()` replaced by `if: false` or `always() && false`.

No false failure: the three files as committed and GOOD give `[]`. Valid variants also give `[]`: comment on the gate key, comment before or inside the gate, `shell:` on the gate step, `|| true` or `if:` in another job. The only false failures are the comment wordings in the first note. `; true` passes, correctly: `bash -e` stops at the failed command first.

The new tests can fail: in temp copies, restoring the old regex gives 4 subtest failures, and disabling the `continue-on-error`, `||` or `if:` check each gives 1.

## Assertions removed or changed by 21e2ffb
| before | after | weaker? |
|---|---|---|
| `jobs()` regex `^  [A-Za-z0-9_-]+:[ \t]*\n` | any non-comment key at indent 2, anything after the colon | no: matches a superset; used by gate, basics, changes-name and unique-name rules |
| test_branch_rules own split on `\njobs:\n` plus the old regex, feeding `test_required_checks_are_job_ids` | `jobs()` from test_workflow_rules; `assertIn` and `assertNotRegex(name:)` unchanged | no: same results on the real files, sees more keys |
| `import re` in test_branch_rules | removed | not an assertion |

No assertion was deleted. Added: 4 job-key subtests and 3 hidden-failure subtests (test_workflow_rules.py:172-187).

## Tests
- `python3 -m unittest discover -s tests/ci -p "test_*.py"` (Python 3.14.8, no bytecode): `Ran 66 tests in 3.336s` `OK`.
- `worktree`: `pytest tests/unit/test_import_rules.py tests/test_check_no_litellm.py`: `7 passed in 0.22s`.

## Acceptance criteria
| # | path:line | state |
|---|---|---|
| 1 three files, no ci.yml | tests/ci/test_ci_workflow.py:62, :76; .github/workflows/ci-{backend,compose,security}.yml | met |
| 2 gate needs, path filter | gates ci-backend.yml:235, ci-compose.yml:51, ci-security.yml:110; test_workflow_rules.py:168, :192 | met |
| 3 gate results, changed paths | .github/scripts/ci_gate.py; test_workflow_rules.py:211, :242 | met |
| 4 basics, deploy rule | test_workflow_rules.py:331, :350 | met |
| 5 changes job name | test_workflow_rules.py:371 (samples only; no `changes` job in PR 1) | met |
| 6 unique names | test_workflow_rules.py:384 | met |
| 7 import borders | backend/tests/unit/test_import_rules.py:58, :64; ci-backend.yml:90 | met |
| 8 no path skip | tests/ci/test_ci_workflow.py:204 | met; `test_work_jobs_need_changes` is PR 2 (D1), owner step first |
| 9 branch rules | .github/scripts/branch_rules.py:17; tests/ci/test_branch_rules.py:113, :131, :150 | stub tests met; real run and GET output: owner step (D1) |
| 10 pg major, litellm | tests/ci/test_check_pg_major.py:148; backend/tests/test_check_no_litellm.py:51 | tests pass; `check_pg_major.sh` against PG17 runs in PR CI |

## Checked and fine
- Delta is tests only: `git diff --stat 4087419..HEAD` lists only tests/ci/test_branch_rules.py and tests/ci/test_workflow_rules.py. So the attempt 1 "Confirmed good" list (ci_gate.py, moved jobs, gates, branch_rules.py, docs) still holds for the unchanged files.
- `from test_workflow_rules import jobs` resolves under the CI command (ci-backend.yml:87 uses `discover -s tests/ci`) and imports no TestCase, so no test runs twice.
- branch_rules.py ran only through the suite's stub `gh`. No GitHub call, no edit in the worktree; all probes ran in scratchpad copies.

## Not checked
- No run on GitHub: check names, gate behaviour and the real PUT are proven only by the PR run and the owner step.
- `check_pg_major.sh` against a real PG17 server, mypy, the full unit and integration suites, compose, pip-audit, trivy, gitleaks: not run; the delta touches none of their inputs.
- `ruff` over tests/ci reports E501 line lengths under the backend config; CI lints only `backend/`, so it is not a gate. The format check on the two files did not run.
