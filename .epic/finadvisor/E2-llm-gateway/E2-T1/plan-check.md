# E2-T1 plan check (attempt 2)

verdict: PASS

The attempt 1 defect (`plan-missing-criterion`: `run.sh` could exit 0 when its checks did not run) is closed. Nothing was removed or loosened.

| check | result | evidence (file:line or command) |
|---|---|---|
| exit rule on `/bin/bash` 3.2.57 | ok | script built from the rule of plan.md:32 (`COMPLETED=0`, EXIT trap, INT/TERM `exit 2`): normal end 0; unbound variable (`$NOPE`, `$1` in a function, empty array) 2 although the trap saw `$?`=0; `false`, command not found, failed `$( )`, failed pipe, failed `checks \|\| exit 2`, `exit 2`, early `exit 0`, TERM, INT all 2. Old rule reproduced: `$?`-based trap sees 0 and exits 0 |
| the injected failure of step 7 works | ok | `sed 's/^COMPLETED=1$/: "$S_K1_UNBOUND"; COMPLETED=1/'` matches the last line only; mutated script exits 2 with `S_K1_UNBOUND: unbound variable`; if it matched nothing the run would exit 0 against an expected 2 |
| `bash` in step 6 and 7 is 3.2 | ok | `which -a bash` gives only `/bin/bash` |
| diff 1: criterion 1 | ok, tighter | adds the unbound-variable could-not-run path; keeps exit 0, 14 lines, no container or network, bad image exits 2 |
| diff 2: exit bullet in edit 5 | ok, tighter | replaces the `$?` rule; "a failed docker command is also could not run" still holds through "every other end is 2"; `INT`/`TERM` kept |
| diff 3: row 1 literal `ROW1_EVENTS = 4` | ok, tighter | research.md row 1 threshold 0.8 x (N-1) x 0.5; a literal N stops a received count lowering it (attempt 1 note) |
| diff 4: row 7 `ok` needs the small-body guard | ok, tighter | research.md row 7 "require 200 for the small body of the same shape" (attempt 1 note) |
| diff 5: step 7 | ok, tighter | adds `echo "exit $?"` with expected 0, the unbound run, the empty container and network check; the 3-line mutation, bad-image run, cleanup, `git status` and FAIL lines for the PR are unchanged |
| diff 6: decision line | ok | records why the flag replaces `$?`. No other difference: `diff -u history/attempt-1/plan.md plan.md` |
| criteria 1-5 have a test or reason | ok | plan.md:7-11 against the ticket's five acceptance criteria; no `after merge` |
| paths and symbols exist or are new | ok | worktree: `backend/scripts/spikes` holds only two other scripts, `docs/spikes` two notes; test module read; `check_no_litellm.sh`, `Makefile:41`, `worktree.py`, `gitleaks` present; python image pin `backend/Dockerfile:10`; worktree clean |
| callers | ok | `git grep -E 'test_spike_result_files\|test_s_k1\|_check_s_k1\|SPIKES_DIR\|_sections'`: hits only inside the test module; no shared symbol changes |
| change-together table | ok | no setting, job, top-level folder, dependency or table |
| arch match | ok | 06 6.5 routes, models, `preserve`, `upstream_path`, 1 MB, vault ref, 65,000 ms, retries 0, `response_buffering=false`; 12.4 cache fields; 12.15:49 shed ladder; `kong395` `schema.lua` default 8192 and `openai.lua` upstream_url branch and auth header |
| fallback literals | ok | plan.md "Decisions" against the ticket table, decision.md D4 and the E2-T1 lines |
| stale providers | ok | grep of plan.md for Anthropic, Voyage, Ollama: none |
| finadvisor-map rules, scope | ok | spike scripts, a note and one test; no product code, DB or settings; out of scope unchanged |
| commands run | not checked | `run.sh` and the new test do not exist yet |

## Fix
None.
