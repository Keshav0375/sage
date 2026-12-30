verdict: PASS

Script for the parse, graph and overlap rows: `python3 -I /private/tmp/claude-501/s/121156556202/scratchpad/chk.py` (file sets per ticket were typed in by hand from the 17 ticket files and decision.md D6). TK = tickets/E2-TK-*.md.

| check | result | evidence (file:line or command) |
|---|---|---|
| json parses, exactly one fence | ok | chk.py: 1 json fence, 1 fence of any kind; execution.md "Engine input" |
| open tickets once each in `order` and `tickets` | ok | chk.py: 17 open, 17 in order, 0 duplicates, both sets equal the ticket files; facts.json: all `todo`, issues OPEN, `open_prs: []` |
| no cycle | ok | chk.py transitive closure over `depends_on` |
| no ticket-file or epico edge lost | ok | chk.py: each `depends_on` equals the frontmatter and facts.json; no epico `extra_depends_on` is missing |
| `not_together_with` symmetric, matches epico | ok | chk.py: no asymmetry, no difference from epico.md json block |
| `not_together_with` justified | ok | each pair's named files are in both tickets (T5:39,50 with T10; T6:156-157 with T4/T10; T11 pin with T4; T8:39 and KONG_ONLY_KEYS with T15; T12 chat.py/pipeline.py "add the mapping there" with T14/T17; T13 settle change to KongTransport with T12/T15). T7/T10 test files come from decision.md D6 |
| spikes before what they change | ok | chk.py: T1 is an ancestor of T5,6,7,8,9,12,15; T2 of T5,6,8,9,12 |
| no two of T7, T8, T10, T13, T17 together | ok | chk.py, all 10 pairs: excluded T7-T10, T8-T10, T13-T17; the other 7 ordered by `depends_on` |
| conflicts not missed (21 pairs can run together) | ok | no pair adds two revisions or edits the same workflow, compose service or new module; every shared file is listed in the next rows |
| overlap T4/T5: `tests/ci/test_ci_workflow.py` | ok, not real, not blocking | T5:54 edits it. T4 does not: T4 "Tests" only says the present file still passes, and its new tests are test_coverage_gate.py and test_epic_flow.py. On origin/master dbd52461 `test_every_job_is_present` (test_ci_workflow.py:51-53) checks a subset, so the new `backend-coverage` job does not break it. Even an optional T4 assertion would be a separate hunk |
| overlap T4/T5: `docs/ci.md`, `docs/repo-layout.md` | ok, not blocking | T4 and T5 each add their own lines |
| overlap T4/T9: `backend/pyproject.toml` (not named in the plan) | ok, not blocking | T9 "Delete": removes the Voyage comment only, no dependency change (origin/master pyproject.toml:24), so poetry.lock is untouched by T9. T4 adds `diff-cover` and `[tool.coverage]` |
| overlap T15 with T9, T10, T14, T16: `docker-compose.yml`, `config.py`, `.env.example`, `test_settings.py` | ok, not blocking | T15 changes only the `kong` service env and the LANGFUSE_HOST rule; the others change `x-backend-env` or add `valkey`, and their own keys (epico.md "May run together") |
| other pairs that can run together | ok | chk.py: no shared file |
| order: spikes first, then longest chain | ok | T1 first; T2 is ahead of every other ticket that becomes ready with it; T17 chain before T13 and T12 |
| arch sections | not checked | the ordering checks rest on the ticket files; the arch documents were not opened |

Notes, no change required:
- execution.md "Decisions" says T4 and T5 "both may edit" test_ci_workflow.py; by the ticket text only T5 does.
- execution.md says starting T10 early "adds no time". Not proven: if T10 still runs when T2 ends, T5 (critical path) waits for it. The plan is still valid.

## Fix
none
