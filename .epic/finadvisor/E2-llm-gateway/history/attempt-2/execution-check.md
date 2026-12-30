verdict: FAIL plan-missing-criterion

Checked `execution.md` (re-plan after E2-T1), 2026-12-30. P = execution.md, D = decision.md, F = follow-ups/E2-T1-chat-routes.md.
Script: `python3 -I /private/tmp/claude-501/s/498598513722/scratchpad/chk.py`.

| check | result | evidence (file:line or command) |
|---|---|---|
| json block parses, one fence | ok | script: `json fences 1` |
| open tickets once each in `order` and `tickets` | ok | script: 15 open; E2-T1, E2-T3 `done`; order dupes 0, raw ticket keys 15 unique 15, both sets equal the open set |
| no cycle | ok | script: `no cycle` |
| no edge of a ticket file or epico lost, none added | ok | script: `lost edges {}`, `added edges {}` |
| "no dependency and no pair changes" | ok | script: no `diff vs attempt-1` and no `diff vs epico` line for any of the 15 |
| `not_together_with` symmetric | ok | script: `asymmetric []` |
| E2-T2 beside E2-T10 | ok, no shared file | `git diff --stat 122d042...HEAD` in the E2-T10 worktree (31 files, clean tree) against the E2-T2 ticket's list (`scripts/spikes/`, `tests/spikes/`, `docs/spikes/`): no overlap; D11/D12 add only `s_k1/` work |
| E2-T4 beside E2-T5 | ok | shared: `docs/ci.md`, `docs/repo-layout.md` (docs, not a reason). `tests/ci/test_ci_workflow.py` is edited by T5 only: T4 needs it to pass, and origin/master `:76-90` loops over the named `JOBS`, so a new job needs no edit. T4 has `ci-backend.yml`, pyproject, lock; T5 has `kong/`, compose, `ci-kong.yml`, `ci-compose.yml`, `ci-security.yml` |
| conflicts not missed | ok | script lists the pairs that can run together; no two add a migration, edit one workflow or create one module. T9, T14, T16, T17 beside T15 touch `x-backend-env` while T15 touches the `kong` service env: different blocks, same as the plan before the spike |
| spikes before what they change | ok | E2-T2 is an ancestor of T5, T6, T8, T9, T12 (json block); E2-T1 is merged (`git log origin/master`: 71110ce) |
| order | ok | T2 first, then T10 and the chain through T5 |
| F: route table, aux and offline, `ai-proxy` tests | ok | P:72,79; D:29,38 |
| F: size cap without `max_request_body_size` | ok | P:75; D:31 |
| F: kong-live.yml, T6 sends model, T15 tail buffer | ok | P:67,82,89; D:30,32,34 |
| F: exact path, headers only, clear-text key | ok | P:72,76; D:29 |
| F: `preserve` needs both body settings and a cap (embeddings) | ok | E2-T5 ticket (`ai-proxy` 1 MB, 1m buffer, `test_body_size`); P:75 |
| F: compression on chat and on embeddings usage | ok | P:74,91; D:31,39 |
| F: "E2-T5 and E2-T8: send `Accept-Encoding: gzip` and test it" | fail, T5 half missing | F:31-32 names both tickets; P:85 and D:33 give it to T8 only. `grep -nE 'gzip\|Encoding'` on P and D: no gzip line for T5. T5 ships the `preserve` route and `check_kong.sh` before T8 |
| F: paste the ADR-054 addendum into the sage decision log | fail, missing | F:19-20; `grep -rn "Addendum S-K1" context/finadvisor/arch` prints nothing; P, D11 and D12 do not mention it |

## Fix
P "E2-T5" list and D (D12, T5): E2-T5 must send `Accept-Encoding: gzip` on its `/llm/embeddings` calls and test a gzip reply from the stub in `check_kong.sh` (a `preserve` reply can otherwise come back cut, status 200).
The ADR-054 addendum of `docs/spikes/S-K1.md` must be pasted into `context/finadvisor/arch/decision-logs.md`, or P must name it as still open and who does it.

Note, not a defect: P:86 (the embeddings cap must let one document batch through) binds E2-T5 but stands only under E2-T8 and is not in D11/D12; put it in the T5 lines too.
