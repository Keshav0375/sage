FAIL

# Recheck A1: E2, E3, arch 17.13 (attempt 1)

All accepted findings: 36 closed, 0 open, 0 wrong. New defects: 1 fix, 1 nit. FAIL is only because of N1.
Paths: E2-Tn = `context/finadvisor/epic/E2-llm-gateway/tickets/E2-Tn-*.md`; E3-Tn = `.../E3-spa/tickets/E3-Tn-*.md`.

## Accepted findings

| # | source | finding | verdict | file:line now |
|---|---|---|---|---|
| 1 | part-E2 | E2-T4 depends on E2-T2 | closed | E2-T4:8 |
| 2 | part-E2 | E2-T10 depends on E2-T2 | closed | E2-T10:8 |
| 3 | part-E2 (a) | ci-kong jobs `kong-config`, `kong-integration` | closed | E2-T4:50 |
| 4 | part-E2 (b) | test_ci_workflow asserts both jobs | closed | E2-T4:52 |
| 5 | part-E2 (c) | `check_kong.sh [config\|http]` | closed | E2-T4:59 |
| 6 | part-E2 (d) | CI-green list | closed | E2-T4:83 |
| 7 | part-E2 (e) | job `kong-plugin` | closed | E2-T15:50 |
| 8 | part-E2 (f) | `kong-plugin` criterion | closed | E2-T15:74 |
| 9 | part-E2 | unique job names, sentence and criterion | closed | E2-T2:58, :73 |
| 10 | part-E2 | user and assistant rows, stage 7 and criterion | closed | E2-T11:68, :124 |
| 11 | part-E2 | E2-T17 pipeline bullet | closed | E2-T17:57 |
| 12 | part-E2 / part-E9 | E2-T13 live run E9-T3 | closed | E2-T13:62 |
| 13 | part-E9 ruling | E2-T14 live run none, alarm E8-T16 | closed | E2-T14:38 |
| 14 | part-E9 ruling | E2-T16 live run none | closed | E2-T16:39 |
| 15 | part-E2 | E2-T17 live run E9-T6, E9-T4 | closed | E2-T17:60 |
| 16 | part-E2 / D12 | timings owner E9-T4 | closed | E2 epic.md:92 |
| 17 | part-E2 | exit criteria: E2-T4, E2-T3 exceptions | closed | E2 epic.md:74 |
| 18 | part-E2 nit | kong path rule ASSUMPTION | closed | E2-T4:50 |
| 19 | part-E7a | E2-T2 constant: E7-T3 | closed | E2-T2:45 |
| 20 | ruling E3.1 | mock login on localhost:9100, env file, `cognito.domain`, criterion (fixed port is intended) | closed | E3-T12:32, :33, :49 |
| 21 | ruling E3.1 | arch 17.13 | closed | 17-frontend.md:237 |
| 22 | part-E3 | `.int.test.tsx` names; E3-T10 clause removed | closed | E3-T5:37; E3-T6:33; E3-T7:43; E3-T8:32; E3-T9:38; E3-T10:40; E3-T11:45 (no `integration.test` left) |
| 23 | part-E3 | 204 routes have no response model | closed | E3-T2:32, :61 |
| 24 | part-E3 | mock login CORS | closed | E3-T2:51 (see N2) |
| 25 | part-E3 / ruling E3.2 | `MOCK_LOGIN_TENANT_ID`, `MOCK_LOGIN_SUB` | closed | E3-T12:32 |
| 26 | part-E3 | new Idempotency-Key after an HTTP error | closed | E3-T7:34, :53 |
| 27 | part-E3 | "(deploy, E7)" is now E7-T13 (E7-T13 has the maps rule) | closed | E3-T11:40 |
| 28 | part-E3 | "(infra)" is now E8-T3 (E8-T3 has the query) | closed | E3-T11:40 |
| 29 | part-E3 | `apiFetch` owner is E3-T5 | closed | E3-T2:47, :53; E3-T4:44 |
| 30 | part-E3 nit | "If E3-T2 ..." sentences removed | closed | E3-T5:29, :31 |
| 31 | part-E3 nit | E3-T11 depends on E3-T9; web-vitals 6.2.3 | closed | E3-T11:8, :33 |
| 32 | part-E3 nit | `--side frontend` added by this ticket; `/callback` | closed | E3-T1:45, :63 |
| 33 | part-E3 nit | E3 epic depends on E0, E1, E2 | closed | E3 epic.md:8 |
| 34 | part-E4-E6 ruling | six licence classes and the two strings | closed | E3-T9:32, :51 |
| 35 | ruling 19:25 point 2 | `E2E_QUESTION`, skip `no_script_injection` | closed | E3-T13:29 |
| 36 | part-E9 ruling | E3-T11 live run none | closed | E3-T11:41 |

Also checked: `check_kong.sh` with no argument still does both (E2-T4:59), so the E2 epic exit line and the E2-T4 and T15 criteria hold. plan.md parts of rows 1, 2 and 31 belong to the boss. The E2-T2 file rename is REJECTED.

## New defects

### N1 (fix) E3-T12:32: the fixed 9100 publish on `api` breaks `check_compose.sh`
The fixed port is intended; this is its effect. The `api` service publishes `127.0.0.1:9100:9100` with or without the profile. `FinAdvisor/tests/compose/check_compose.sh:119-128` starts a second project `${PROJECT}-other` while the first is still up, and changes only the `*_HOST_PORT` variables. The second `api` cannot bind 9100 ("port is already allocated"), so `second project failed to start`. That fails `compose-gate` in E3-T12 and every later `check_compose.sh` criterion.

The port can stay 9100 if only `local-auth` runs publish it (this changes the text of ruling E3.1, so the boss decides):
- E3-T12:32 old: "The `api` service publishes `127.0.0.1:9100:9100`; nothing listens there without the profile."
  new: "Only the override file `docker-compose.local-auth.yml` adds the publish `127.0.0.1:9100:9100` to the `api` service (`docker-compose.yml` does not have it). Every `local-auth` run uses `-f docker-compose.yml -f docker-compose.local-auth.yml --profile local-auth`, so two stacks without the profile still run side by side (`tests/compose/check_compose.sh`)."
- 17-frontend.md:237 old: "listens on port 9100, which `api` publishes on `127.0.0.1`."
  new: "listens on port 9100, which the override file `docker-compose.local-auth.yml` publishes on `127.0.0.1` for the `api` container."
- E9-T1 step 4 (other checker's files) then needs the two `-f` flags.

### N2 (nit) E3-T2: the new CORS requirement has no named test
The browser specs (`login.spec.ts`) would catch it only later, in E3-T13.
- E3-T2:67 old: "`::test_drop_then_resume_from_last_event_id` and `::test_mock_login_token_verifies_with_jwks` pass"
  new: "`::test_drop_then_resume_from_last_event_id`, `::test_mock_login_token_verifies_with_jwks` and `::test_token_and_revoke_answer_cors` pass"

## Old defect, not made by the corrections
- E2-T17:36 wants "a question before its answer", but E2-T11 now (and E2-T17 before) writes both rows of a turn together, and `created_at DEFAULT now()` (E2-T17:50) gives equal times in one transaction. A tie-break (for example `role`) is not stated. E2-T11 also reads "the last 4 turns" before E2-T17 adds `messages.created_at`.

## Not checked
- E4, E5, E6, arch 08, E7 to E9 files (only the lines my cross-references point to). plan.md, epic/README.md, ticket-renumber.md.
- Whether later deploy or env workflows would repeat a job name and fail `test_job_names_unique` (their tickets were not read for this).
- `check_plan.py`, `links.py`, and no run of compose or tests: N1 comes from reading the script.
