# E2-T1 plan check

verdict: FAIL plan-missing-criterion

One defect, in the exit status of `run.sh` (criterion 1). Everything else checked is ok. No rerun of research is needed.

| check | result | evidence (file:line or command) |
|---|---|---|
| criterion 1 (14 lines, no container, exit status) | **fail** | plan.md:32 prescribes "`cleanup` reads `$?` first and exits 0 or 2 only" with `set -euo pipefail` on `/bin/bash` 3.2 (plan.md:30). Run on `/bin/bash` 3.2.57: a script with that trap and an unbound variable (`$NOPE`, `$1`, empty array) prints `trap saw 0` and exits **0**. So a run that could not run its checks reports success. `false` and command-not-found do exit 2. The could-not-run test (plan.md:7, bad image tag) takes an explicit `exit 2` and cannot see this |
| criteria 2, 3, 4, 5 have a test or reason | ok | plan.md:8-11 against ticket :62-65; test name `test_s_k1_has_every_row` as in the ticket; "by hand" for run.sh matches ticket :58 |
| `after merge` used to dodge | ok | not used |
| 14 ticket rows, each with a pass rule that can fail | ok | research.md:44-59 rows 1-14 against ticket :37-50; rows 9, 10, 11 also proved red by the mutation run (plan.md:45-54); row 14 rule added at plan.md:40 |
| false PASS guards | ok | research.md:42-59: stub record required, exact values, records cleared, control for row 2, identity test for row 5, defaults-only start for row 6, random value for row 13; plan.md:34-35 (missing item is FAIL, literals in checks.py) |
| note claims no more than run.sh measured | ok | plan.md:56-60 (written after the run, only printed values, no probe or source claims) |
| fallback literals | ok | plan.md:89-97 against ticket :42-45 (backticks of rows 6 and 9 kept), decision.md D4 and the two E2-T1 lines for rows 8 and 13 |
| paths and symbols exist or are new | ok | `ls backend/scripts/spikes docs/spikes`; test module read; `scripts/check_no_litellm.sh`, `Makefile:41`, `factory/sde/scripts/worktree.py`, `gitleaks` present |
| callers | ok | `git grep "test_spike_result_files\|test_s_k1\|_check_s_k1"` in the worktree: no hit that calls the module; the plan changes no shared symbol |
| change-together table | ok | no setting, job, folder at top level, dependency or table; new test is a unit test, so no service-gate count |
| arch match | ok | 06 6.5 route paths, models, `preserve`, `upstream_path`, 1 MB, vault ref, 65,000 ms, retries 0, `response_buffering` against research.md:88-139; 12.4 fields; 12.15 shed ladder; ADR-054 read |
| Kong source claims accepted | ok (spot check) | `kong395/kong/llm/drivers/openai.lua` upstream_url branch and auth header; `llm/plugin/shared-filters/normalize-request.lua` preserve skip and model check; `plugins/ai-proxy/schema.lua` default 8192. Other rows are predictions that run.sh decides |
| stale providers | ok | none added |
| finadvisor-map rules | ok | no RLS, DB or product code; stub has no print, note has no key |
| scope | ok | 1500000-byte embeddings post (plan.md:39) is detail only and declared at plan.md:98; out of scope respected |
| commands | ok, not run | commands exist; `run.sh` and the new test do not exist yet; CI-only checks left to CI with a reason (plan.md:80) |

Not defects, for the editor: in row 1 the event count N must be a literal (a received count of 1 makes the threshold 0); in row 7 the small-body 200 guard of research.md:52 belongs in `ok`, since the 1 MB request alone does not show that the defaults measurement worked.

## Fix
- plan.md edit 5, `cleanup`: `$?` cannot be trusted on bash 3.2; it must exit 0 only when a completion flag, set as the last statement after the `main` checks returned 0, is set, and exit 2 in every other case (including `$?` = 0). Step 7 or criterion 1 should prove it once, for example with an unbound variable injected into the mutation copy giving exit 2.
