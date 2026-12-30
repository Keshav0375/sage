verdict: PASS

Stage `plan`, attempt 1. Worktree at 38894fe, `git status` clean. `plan.md:N` = this folder; `W/` = `context/.runtime/sde/worktrees/E2-T4/`.

| check | result | evidence (file:line or command) |
|---|---|---|
| criterion 1 (three gate tests) | ok | plan.md:7,27-29; the statement counts give 52.38% per suite, 79.59% and 93.18% as stated (by hand, tests not run) |
| criterion 2 (PR log, measured value) | ok | plan.md:8-11,159-171,178,186-191. The log exists only after the PR's CI run. The PR body is fixed (factory/sde/templates/pr_body.md), so the value is carried by docs/ci.md in the diff and by the commit message (decision.md:47) |
| criterion 3 (ten entries, 525 last) | ok | plan.md:33,78; W/.github/scripts/epic_flow.py:20 has nine today |
| criterion 4 (Ticket type) | ok | plan.md:34,83-89: spike, bug, story, none, set value, epic are all asserted |
| criterion 5 (gate needs the job) | ok | plan.md:14,171; W/tests/ci/test_workflow_rules.py `gate_problems` wants a one-line `needs` of all jobs; the tuple edit is at W/tests/ci/test_ci_workflow.py:97 |
| `after merge` not used to dodge | ok | only criterion 2's CI log; plan.md:9,226-232 proves the script locally on real data |
| every research pin has a place | ok | research.md:88-188 against plan.md steps 1-12 and "Also touched"; `git ls-remote --tags` gives cf430e03... for upload-artifact v7.0.2 and 9000827c... for download-artifact v8.0.2 |
| paths and symbols | ok | W/.github/workflows/ci-backend.yml:121,239,247; epic_flow.py:34-46,101-107,149-153; docs/ci.md:19-20,35; docs/repo-layout.md:18,21; backend/scripts/coverage_gate.sh and tests/unit/test_coverage_gate.py are new |
| callers | ok | grep `ORDER|set_status|ticket_moves|epic_flow`: only epic_flow.py, epic-flow.yml:30, tests/ci/test_epic_flow.py. grep `ci-backend|backend-gate|--cov`: tests/ci, check_pg_major.sh, check_no_litellm.sh, docs; none needs a further edit |
| change together | ok | plan.md:199-205: pyproject with lock, job with gate `needs`, docs/ci.md, test_ci_workflow tuple; no integration test, table or setting added |
| arch match | ok | 14-delivery-workflows.md:33 (job `backend-coverage`, 80 / 90, ASSUMPTION, gate `backend-gate`), :50-59 rules 3 and 7; no `changes` job follows D2 (decision.md:8) over rule 2 and ticket line 26 |
| stale providers | ok | no provider added |
| finadvisor-map rules (RLS, knobs, log text, transaction over stream) | ok | the plan touches no DB, log or stream code |
| scope | ok | plan.md:246-251; the two extra tests cover guards of the script |
| commands | ok | factory/sde/scripts/worktree.py exists; Makefile:41-62 `test-unit`/`test-integration` take `PYTEST`; ci-security.yml audit line and tool versions match plan.md:218-221 (commands not run) |
| gate: no exit 0 with a missing data file | ok | plan.md:62-66: `set -e`, both files named; research/gate-short.md:55 (exit 1, one or both missing) |
| gate: no exit 0 below 80 | ok | plan.md:48-49,65; `precision = 2`; research/coverage-behaviour.md:21 |
| gate: no exit 0 with unmeasured changed src lines | ok | plan.md:68-74; research/gate-short.md:49,63-64 fail closed; `include_namespace_packages`. Script not run by me |
| workflow: no silent pass | ok | plan.md:133,171: a skipped or failed `backend-coverage` fails the gate, as there is no `changes` job (W/.github/scripts/ci_gate.py `results`); on a PR `BASE_REF` is passed, with `fetch-depth: 0` |
| Ticket type: never over a set value, never on an epic | ok | plan.md:86-87; `ORDER` with 525 covers all ten board epics (research.md:54, live read not repeated); non-issue items are dropped by `if i["content"]` |

## Fix
none
