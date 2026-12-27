# Content rules v3.4 for ticket writers (scope, 2026-12-27)
N = memory/workflows/wf-20261227-1442-bb19. Binding: library/research/r6/decision-v3.4-build-first-demo-last.md with its addendum. The files already have the NEW keys (map: N/ticket-map.md). Use only new keys.

## Each code ticket in E2 to E8
1. Read the whole ticket. Find every criterion, build step and sentence that needs a deployed AWS environment, a real AWS account, or a real `gh workflow run` against AWS ("run link in the PR", "on a built env", "output in the PR", `aws ...` on real resources, a real apply).
2. Move each one: delete it from the ticket, put a test in its place that runs in CI, and write a row in your moves file. The test must catch the same defect as far as static proof can (plan JSON, stubbed `aws` CLI, moto, recorded response, workflow YAML test, compose integration). A criterion that a present test already covers: name that test in the row.
3. Keep every other requirement and every present test name. Do not shorten or weaken the ticket. Do not change the design.
4. Add the section `## Tests` directly before `## Acceptance criteria`, as a short list:
   - `Unit:` files, or `none` with the reason
   - `Integration:` files, or `none` with the reason
   - `Plan / workflow:` files, only where it applies
   - `Frontend:` vitest and Playwright files, only where it applies
   Every test file that the criteria name is in this list, and every file in this list is named in at least one criterion (with a test name). A ticket with no integration test gets one if the code touches Postgres, Valkey, Kong or S3; else the reason.
5. Description sentences such as "run it on a built env" go too. "Out of scope" gets one line: "live run: E9-Tx".
6. HUMAN tickets and spikes (E2-T1, E2-T4, E4-T1, E7-T1, E7-T2, E8-T1) also get `## Tests`: a test of the script, or `none` with the reason. Do not change the scope of E2-T1.
7. A mention of E9-T2 that means the smoke CODE (`scripts/smoke/smoke.py`, `login.py`, `questions.json`, the body of `80-smoke.yml`) must say E7-T21; a mention that means the live RUN stays E9-T2. In the same way: prod first-deploy run = E9-T7, rollback drill run = E9-T11.
8. Size S or M only. If a ticket is now larger than M, keep it and report it for replan.md.
9. Do not touch frontmatter except `size`, `arch_refs`, and `updated`. A `title` or `depends_on` change: only if this file or the brief says so; report it.
10. Tests of real layout (FinAdvisor master, read only): `backend/tests/unit/test_*.py`, `backend/tests/integration/test_*.py` (marker `integration`), `backend/tests/test_*.py`, `tests/ci/test_*.py` (stdlib unittest), `tests/infra/`, `tests/smoke/` (made by tickets), `tests/compose/check_compose.sh`. Frontend: `frontend/src/**/*.test.ts(x)`, `frontend/e2e/*.spec.ts`. Stay with names that tickets already use.
11. A real call with no AWS (real OpenAI through the local Kong, a public web source) may stay only in E2-T1, E2-T4, the connectors E4-T2..T6 (corpus load; CI uses committed fixtures), and E5. In every other ticket it moves to E9-T1 and a cassette or stub test replaces it.
12. Simple English, short sentences, active voice. No secret values.

## Where a live criterion goes
| Criterion | Goes to |
|---|---|
| Full local stack with real OpenAI | E9-T1 |
| bootstrap/github first apply, real apply of any demo stack, `env-up`, login on AWS, `80-smoke`, timings, destroy, sweep = 0, `cost-check`, free-plan facts | E9-T2 |
| X-Ray, Langfuse on the env, metrics, logs, dashboard, alarms, SNS, budgets, readyz on the env, drift, spend export and preflight on the env | E9-T3 |
| `eval-run`, `eval-probe`, judge or online scoring on the env, release gate, gold tables on real Athena | E9-T4 |
| `fail_at` auto destroy, forced bad image, `skip_destroy` proof, deploy by version id, `current`, key rotation, frontend alone / backend alone, previous frontend against the present api, reindex, erasure, TTL reaper | E9-T5 |
| Recording | E9-T6 |
| Any first apply or run in the prod account, promote, sign, baseline manifest, weekly-digest, ops-prod | E9-T7 |
| Domain, callback, HTTPS edge, WAF rate rule, prod smoke on `app.` | E9-T8 |
| Prod restore | E9-T9 |
| Prod load, task kill, Valkey failover, autoscaling | E9-T10 |
| Prod rollback, alarm rollback | E9-T11 |

## Moves file: N/moves-<part>.md
One table, one row for each moved criterion; keep the old text close to complete (numbers, commands, limits), because the E9 writers work from it:
`| M-<part>-<nn> | old key now (new number) | criterion (full text) | E9 ticket | test in its place (path::name) |`
Escape `|` in a cell as `\|`.

## Report (short)
Files changed, count of moves, tickets now larger than M, open points. No long text.
