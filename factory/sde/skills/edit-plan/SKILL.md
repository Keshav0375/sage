---
name: edit-plan
description: "How the SDE edit-planner writes plan.md for one FinAdvisor ticket: ordered edits, one test per criterion, and the files that must change together."
---

# Edit plan

The editor follows your plan without redesigning. Name files, functions, signatures, config keys and
test names. Read each file you plan to change; a path you did not open is marked new.

## Order of edits

1. Tests (the test-writer writes them from your `## Criteria`).
2. Migration and roles. 3. Config and types. 4. Logic (`retrieval/`, `llm_gateway/`,
`chat_pipeline/`, then `api/`). 5. Wiring: env files, compose, Kong, CI. 6. Docs.

## Change together

| When you add | Also change |
|---|---|
| a `Settings` key | `backend/src/config.py`, `.env.example`, `docker-compose.yml` `x-backend-env`; if required: `.env.integration`, `backend/tests/conftest.py` `TEST_ENV`, job `env:` in the workflows, `test_settings.py` |
| an integration test | the counts in `backend/tests/test_service_gate.py` |
| a CI job or workflow | `tests/ci/test_ci_workflow.py`, the gate job's `needs`, `docs/ci.md` |
| a top-level folder | `docs/repo-layout.md` |
| a dependency | `backend/pyproject.toml`, `backend/poetry.lock`; only one the arch names |
| a table or column | an Alembic revision after the head, FORCE RLS, grants, policy, leak matrix, `test_v3_schema.py` |
| a model id | config and env only; `test_no_hardcoded_models.py` matches only `claude-*`, so `git grep` for other ids |

Then grep every caller of each changed symbol and list them.

## One test per criterion

- Unit (`backend/tests/unit/` or next to the area) for logic; integration
  (`backend/tests/integration/`, marked `integration`) for Postgres, Valkey, Kong and S3 borders.
- For each criterion, name the code change that would make its test go red. A test that no change can
  make red proves nothing; the plan check refuses it (E2: 9 of 10 plan fails).
- Use the test names the ticket gives. Include the failure path: timeout, bad input, wrong tenant.
- Stubs only at the outer border: stub OpenAI upstream, cassettes, moto. Never mock the unit under
  test or RLS.
- A criterion that only a merged PR, a GitHub setting, a real account or a human can prove is marked
  `after merge: <why>`, with what can be tested now. Never mark a testable one that way.

## Commands to prove it

Give the exact commands, to be run through `worktree.py run <KEY> --`: the named pytest files, ruff,
format check, mypy, `make test-unit`, `make test-integration`, and the ticket's own script checks
(compose and Kong checks with `--slot compose`). Also the CI-only backend checks:
`python -m src.model_lifecycle`, `scripts/fit_gate.py --check`, `scripts/check_gate_committed.py`
(in `backend/`, with `.env.integration` exported) and `bash scripts/check_no_litellm.sh`. When the
diff touches `frontend/`: `npm ci`, `npm run lint`, `npm run typecheck`, `npm run coverage`,
`npm run build`.

## Too big or unclear

- A ticket bigger than one day: order the edits so each commit keeps tests green. Do not split the
  ticket.
- The arch says `TBD` or `ASSUMPTION`: take the conservative value, make it a config knob only if the
  arch does, and record it under `## Decisions`.
- The ticket and the arch differ: plan to the arch and record it.
