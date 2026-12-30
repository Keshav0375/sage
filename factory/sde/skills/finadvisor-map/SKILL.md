---
name: finadvisor-map
description: "Map of FinAdvisor for SDE agents: where code, arch and tickets are, commands, binding rules, what is old in its CLAUDE.md, and the files that parallel tickets fight over. Every ticket agent loads it."
---

# FinAdvisor map

A compliance-aware RAG assistant for wealth advisors over public regulation text. Python 3.12,
FastAPI, SQLAlchemy async, PostgreSQL 17 + pgvector (RLS), Valkey, Kong 3.9.5 for model calls,
React (from E3), Terraform on AWS (from E7).

## Where things are

- Repo `/Users/keshav/Projects/FinAdvisor` (GitHub `Keshav0375/FinAdvisor`). Build branch `master`;
  `main` stays the default. You work only in `context/.runtime/sde/worktrees/<KEY>/`; read the base
  with `git -C <repo> show origin/master:<path>`.
- Arch (binding): `context/finadvisor/arch/`. Tickets: `context/finadvisor/epic/<folder>/tickets/`.
  Factory files: `.epic/finadvisor/<folder>/`.

| Need | Arch file (deep-dive/) |
|---|---|
| modules and containers | 04-components-and-responsibilities.md |
| tables, roles, RLS, SQL | 05-data-model-and-storage.md, 05-1-rls-indexes-versioning-and-deletion.md |
| HTTP, SSE, Kong routes, config keys | 06-interfaces-and-contracts.md |
| security, leak paths, secrets | 08-security-and-privacy.md |
| traces, logs, spend | 09-observability.md |
| versions and pins | 11-tech-stack.md |
| request flow, models, answer contract, guards | 12-ai-system.md |
| evals | 13-evaluation-and-llmops.md |
| CI, merge rules, workflows | 14-delivery-workflows.md |
| images, everything as code | 15-images-and-rollback.md, 16-everything-as-code.md |
| frontend | 17-frontend.md (look: arch/design-system.md, "Project rules") |

Code today: `backend/src/` (`api/ auth/ cache/ cells/ db/ observability/ pii/ retrieval/`,
`config.py`, `main.py`), `backend/migrations/`, `backend/tests/` (`unit/ integration/ helpers/`),
`tests/ci`, `tests/compose`. Later tickets add `llm_gateway`, `chat_pipeline`, `kong/`, `frontend/`,
`terraform/`. Check what exists before you assume it.

## Old text: the arch wins

`CLAUDE.md` in the repo still says Anthropic direct, no gateway, "ask the user". Now: OpenAI is the
only provider, every model call goes through Kong `/llm/*` (ADR-054, ADR-070), Anthropic, Voyage and
Ollama are removed (some merged code still has them until E2 replaces it). Never ask: decide from
evidence and record it.

## Commands (run through `worktree.py run <KEY> -- <cmd>`)

```
cd backend && poetry install --with dev
cd backend && poetry run ruff check . && poetry run ruff format --check . && poetry run mypy src/
make test-unit
make test-integration            # needs --slot integration
python3 -m unittest discover -s tests/ci -p 'test_*.py'
tests/compose/check_compose.sh
```

## Rules that fail a ticket

- `from __future__ import annotations`, full type hints, async only, Pydantic at boundaries,
  structlog, no `print`, no TODO (use a ticket key), no logic in routers.
- Every tunable is in `Settings` (`backend/src/config.py`) with an env key in `.env.example`.
- Tenant data is under FORCE RLS; no transaction is open during a model stream.
- No prompt, answer or personal data in logs or traces. No secret in git.
- PR title `[Fin-E2T05] <title>` (ship.py writes it). Green PRs squash-merge by themselves.

## Shared files (parallel tickets collide here)

`backend/src/config.py`, `.env.example`, `.env.integration`, `docker-compose.yml`,
`backend/tests/conftest.py` (`TEST_ENV`), `backend/tests/test_settings.py`,
`backend/tests/test_service_gate.py` (pins the integration test count per file),
`backend/pyproject.toml` + `poetry.lock`, `backend/migrations/versions/` (two new revisions make two
heads), `.github/workflows/*`, `tests/ci/*`, `tests/compose/check_compose.sh`, `docs/ci.md`,
`docs/repo-layout.md`.

## No accounts

A real OpenAI, AWS, Cognito or Langfuse key is not available to the factory. Use the demo values of
`.env.integration`, the stub upstream, replay cassettes (`backend/tests/helpers/`, `docs/testing.md`)
and moto. Write `UNVERIFIED` where only a stub proved it. No paid call, no AWS apply.
