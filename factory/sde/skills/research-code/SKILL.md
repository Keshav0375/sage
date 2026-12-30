---
name: research-code
description: How to read the FinAdvisor code for a ticket, find every place a change reaches, and report it with line-exact evidence.
---

# Research the code

## Which tree

- Read the ticket's worktree `context/.runtime/sde/worktrees/<KEY>` (from `origin/master`). Never
  read the local clone's files: they may be dirty.
- A research-part has no Bash: use Grep and Read in the worktree. Give git questions (`log`,
  `show origin/master:<path>`, grep on a ref) to `sde:reader`.
- Ask for `git log --oneline -15` first: earlier tickets of the epic may have moved what the ticket
  names.
- A path the ticket names that does not exist is either built by this ticket or by a dependency.
  Check `depends_on` and say which.

## Trace, do not guess

1. Start at the entry: `backend/src/main.py`, `backend/src/entrypoint.py`, the test that will prove
   the criterion.
2. For each function, class or setting to change, Grep its name over the whole worktree,
   including `backend/tests/`, `tests/`, `.github/`, `docker-compose.yml`, `scripts/`, `docs/`.
3. Read the tests of the module before the module: they state the contract.
4. A frozen contract (`backend/src/retrieval/interfaces.py`,
   `backend/src/retrieval/schema/passage.v1.json`) is changed only when the ticket says so
   (source: `context/finadvisor/arch/deep-dive/12-ai-system.md#121-components-and-interfaces`).

## Guards

These fail far from the change. Check each against the planned diff and list the hits.

| Guard | Fails when |
|---|---|
| `backend/tests/test_service_gate.py` | the number of integration tests per file changes |
| `backend/tests/test_settings.py` | `.env.example` has a key `config.py` does not read (compose host ports excepted) |
| `backend/tests/test_no_hardcoded_models.py` | a `claude-*` id appears outside `backend/src/config.py` (no other ids are matched) |
| `backend/tests/unit/test_retrieval_static.py` | SQL reads `chunks` without the two validity predicates |
| `backend/tests/test_migrations.py` | the migration chain or schema changes |
| `tests/ci/test_ci_workflow.py` | a job, pin or env of a workflow changes |
| `scripts/check_no_litellm.sh` | LiteLLM is named outside its allowlist |
| `scripts/check_no_skips.sh` | an integration run has a skip |
| `tests/compose/check_compose.sh` | compose services, env or probes change |

Policy and grant guards: `sde:code-database`. What to edit for a new setting: `sde:code-backend`.

## Known drift on master (arch wins)

Checked 2026-12-29; verify before relying on it.

- `backend/src/retrieval/embeddings.py` and `backend/src/retrieval/rerank.py` still call Voyage, and
  `backend/src/config.py` still holds `ANTHROPIC_*` and `VOYAGE_*`. E2-T5, E2-T6, E2-T8 and E2-T9
  replace them (source:
  `context/finadvisor/arch/deep-dive/10-open-questions.md#104-work-outside-arch-caused-by-v31`).
- `backend/src/retrieval/gate_thresholds.json` was fitted with the old reranker and is invalid for
  `gpt-6-luna` until refit (`context/finadvisor/arch/deep-dive/12-ai-system.md#1211-confidence-gate-d7`).
- `CLAUDE.md` still says Anthropic direct and "ask the user". See `sde:research-docs`.
- Open design points found after E1 have owner tickets:
  `context/finadvisor/arch/deep-dive/10-open-questions.md#103-open-after-e1`. If your ticket is an
  owner, the point is in scope.

## Report

For each fact: `path:line` and at most 3 quoted lines. Then "callers and tests to change" and
"not found" with the grep you ran. No advice without a location.
