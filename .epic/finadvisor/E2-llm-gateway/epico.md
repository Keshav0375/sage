# E2 LLM gateway: epic analysis

Base: `origin/master` `dbd52461`. Local `master` is older (`2f689497`), so read only `origin/master`.
Evidence names: `T5:39` = line 39 of the ticket file; `N-T5` = `research/epico-E2-T5.md` (reader notes); `arch 12` = `context/finadvisor/arch/deep-dive/12-...`. D1 to D16 are in `decision.md`.

## Ready

Yes. E0 and E1 are done and merged; all 17 tickets are `todo` with open issues and no PR (`facts.json`). No ticket contradicts the arch as a whole. Every gap below has a recorded decision or a demo value.

## Tickets

- **Done:** none.
- **Half done:** none. Six old local branches with E2 names (`chore/E2-T1-spike-x-rl-key...`, `feat/E2-T3-stub-chat-api...` and others) come from the old GCP plan and hold nothing for these tickets; there is no E2 branch on the remote (N-T1).
- **Open:** E2-T1 to E2-T17. None of the new modules exists on master: no `kong/`, `tests/kong/` (N-T5), `backend/src/llm_gateway/` (N-T6), `backend/src/chat_pipeline/`, `backend/src/api/chat.py`, `docs/contracts/` (N-T11), no Valkey (N-T10).

## Unclear

| Ticket | What is unclear | Evidence | Decision |
|---|---|---|---|
| T1 | The fallback when Kong `ai-proxy` fails is "TBD (report to the boss)" | ticket T1 | D4: plain Kong route that adds the key |
| T2 | No OpenAI key, so no real latency or quality number; the spike rule reads "not measured" as FAIL | sde:spike; epic.md:90 | D5: `UNVERIFIED`, build the arch defaults |
| T3 | Asks for two PRs with a branch-rule change between them; the factory lands one PR per ticket | T3:22-24, T3:76; `ship.py` | D1: ship PR 1 only |
| T4 | Its text assumes the `changes` job that only PR 2 of T3 adds | T4:20 | D2: no `needs: changes` unless `backend-gate` is already required |
| T5 | `kong-gate` must be required on the branches: a GitHub setting | arch 16.4 step 15 | D3: owner step |
| T11 | "The last 4 turns" needs an order, but `messages` has no time or sequence column until T17 | T11:66; `test_v3_schema.py:113-128`; T17:51 | D7: order by `messages.id`, a ULID from `src/ids.py` |
| T11 | Which SSE library, and how `SSE_PING_S` is applied | `fastapi/sse.py:222`, `_PING_INTERVAL` is private | D8 |
| T13 | A budget of 0 by default turns every chat test into passages only | ticket T13; epic.md:85 | D9: tests set a budget |
| T16 | Body limit is `UNCONFIRMED` with FastAPI | T16:33 | D10: add Starlette's `RequestBodyLimitMiddleware` |

## Stale

- T3: arch 14.3 still says "one workflow, `ci.yml`"; ADR-079 and the ticket win (T3:20).
- T6: says E2-T5 "has already done" part of the clean-up. True only after T5 merges; the dependency exists.
- T13: removing `LLM_MONTHLY_HARD_STOP_USD` and `PREFLIGHT_LEDGER_MAX_USD` has nothing to remove (N-T12). Not a failure.
- T7, T13, T17 add a migration but do not name every test that pins the head `0005`: `backend/tests/test_migrations.py:36`, `tests/compose/check_compose.sh:114,117`, `backend/tests/docker/check_image.sh:139-140`. T8:51 and T10:51,57 name them. All five must also update `test_v3_schema.py` (columns `:191-199`, defaults `:328-345`). See D6.
- T7: `month NOT NULL` breaks the ledger insert in `test_leak_matrix.py:134-140`, which the ticket does not name. See D6.
- Older ADR text loses to newer text, and the tickets are right: ADR-056 "30 candidates, 700 ms" is now 15 and 1,500 ms (ADR-060, ADR-061, arch 12.2; T9); ADR-054 `ip-restriction` is gone (ADR-070; T5); the ADR-064 fuse moved from Kong to the api (T16).
- The repo `CLAUDE.md` still says "Anthropic direct, no gateway". The arch wins.
- Not stale: the Kong limit of 600 in T2 and T5. The AWS value 6000 belongs to E7-T8 and E7-T11.

## Missing dependencies

None to add. The ticket files already hold every needed edge, directly or through another ticket, and none is wrong. The json block copies them as `depends_on`. Checked:

- T11 uses the ledger and cassettes of T7 and the embed client of T8: both come through T9.
- T12 uses the ledger of T7: through T11.
- T15 uses `ci_gate.py` and `test_workflow_rules.py` of T3 (through T5) and the gateway of T6 (through T7).
- T14, T16 and T17 use `backend/src/api/chat.py` of T11: direct.

There is no cycle: each `depends_on` points to an earlier level.

## Same-file conflicts

Pairs with no dependency between them that must not run together:

| Pair | Files |
|---|---|
| T4, T6 | `.github/workflows/ci-backend.yml` (T4:22, T6:68), `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T10 | `.github/workflows/ci-backend.yml` (T10:29), `backend/pyproject.toml`, `backend/poetry.lock` |
| T4, T11 | `backend/pyproject.toml`, `backend/poetry.lock` |
| T5, T10 | `docker-compose.yml`, `tests/compose/check_compose.sh` |
| T6, T10 | `docker-compose.yml`, `.github/workflows/ci-backend.yml`, `backend/pyproject.toml`, `backend/poetry.lock` |
| T7, T10 | `backend/migrations/versions/`, `backend/tests/integration/test_leak_matrix.py`, `test_v3_schema.py` |
| T8, T10 | `backend/migrations/versions/`, `docker-compose.yml`, `test_v3_schema.py` |
| T9, T10 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T8, T15 | `docker-compose.yml` (`kong` env), `backend/tests/test_settings.py` (`KONG_ONLY_KEYS`) |
| T11, T15 | `backend/src/llm_gateway/gateway.py` |
| T12, T15 | `backend/src/llm_gateway/gateway.py`, `transport.py` |
| T13, T15 | `backend/src/llm_gateway/transport.py` |
| T12, T13 | `backend/src/llm_gateway/transport.py`, `docker-compose.yml`, `backend/src/config.py` |
| T12, T14 | `backend/src/api/chat.py`, `docker-compose.yml` |
| T12, T16 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T12, T17 | `backend/src/chat_pipeline/pipeline.py` |
| T13, T14 | `docker-compose.yml`, `backend/tests/integration/test_chat.py` |
| T13, T16 | `docker-compose.yml` (`x-backend-env`), `backend/src/config.py` |
| T13, T17 | `backend/migrations/versions/`, `test_v3_schema.py` |

May run together, because they share only small separate edits: T4 with T5 (`docs/ci.md`, `docs/repo-layout.md`; T5 does not edit `ci-backend.yml`); T9, T10, T14, T16 with T15 (`docker-compose.yml` in other blocks, `config.py`, `.env.example`); T17 with T15.

Migrations are made by T7, T8, T10, T13 and T17. Head is `0005`; each takes the next free number when it starts, so only one of them runs at a time.

A possible order: T1 and T3; T2 and T10; T4 and T5; T6; T7; T8; T9 and T15; T11; then T14, T16, T17, with T12 and T13 each alone. T10 is best early: it cannot run beside T4 to T9 (T4, T5, T6, T7, T8, T9).

## Spikes

Both spikes are already ancestors of every ticket they can change (plan.md section 7).

| Spike | Can change | What may change | Fallback |
|---|---|---|---|
| T1 (S-K1, Kong egress) | T5, T6, T7, T8, T9, T12, T15 | route form, body size and key reference (T5); passed fields and `model` (T6); cache-write tokens (T7); embeddings route (T8); `response_format` (T9); `x-ratelimit-*` headers (T12); plugin loading and usage in `body_filter` (T15) | D4 |
| T2 (S-L1 latency, S-E1 embeddings) | T5, T6, T8, T9, T12 | rate limit (T5), schema form and quote length (T6), 350 ms embed limit (T8), a second rerank call at 700 ms (T9), limits (T12) | D5: a stub result changes nothing |

T1 can be measured in full against a stub upstream: it tests Kong, not OpenAI. Re-plan after T1 if any chat-route check fails.

## Risk and areas

Values are in the json block. High risk: T3, T4 (CI gates); T5 (the only holder of the OpenAI key); T6 (frozen interface); T7, T13 (money, migration); T8, T10, T17 (migration, RLS); T11 (SSE contract); T15 (question text could leak to Langfuse; CI gate); T16 (edge security). T11 is the largest ticket, with about 27 criteria: give it the most review time. No ticket has the `frontend` area, so there is no Playwright stage.

## Missing keys

| Missing | Stand-in | What stays UNVERIFIED |
|---|---|---|
| OpenAI key | stub upstreams `s_k1/stub_openai.py` and `tests/kong/stub_openai.py`; hand-made cassettes; `OPENAI_API_KEY=demo-openai-api-key`, `KONG_LLM_API_KEY=demo-kong-llm-key` (T5:40) | real latency, quality and price fields (E9) |
| Langfuse account | `tests/kong/stub_langfuse.py` | the live view of a trace |
| AWS S3 for the ledger export | moto (already a dev dependency, N-T12) | a live export |
| Cognito | the existing test keys and principals | a live login |
| Human-labelled gate set | the demo gate set, still labelled demo (epic.md:82) | real gate fit (E5-T10) |
| GitHub branch rules | none; owner step for T3 and T5 (arch 16.4 step 15) | epic.md:75, "gates are required" |

`kong:3.9.5` is not in the local Docker cache (only `3.9.4`), so T1 must be able to pull it (N-T1).

## Done proof

Commands on master, from the exit criteria in `epic.md:75-90`; they are listed in the json block. The branch-rule line passes only after the owner step.

```json
{
  "epic_ready": true,
  "reason": "",
  "tickets": {
    "E2-T1": {
      "area": ["infra", "ai"],
      "risk": "low",
      "depends_on": [],
      "extra_depends_on": [],
      "not_together_with": [],
      "unclear": "Fallback is TBD in the ticket. Decision D4: if the ai-proxy chat route fails, use a plain Kong route that adds the key, record it in the ADR-054 addendum text and re-plan.",
      "demo_inputs": ["s_k1/stub_openai.py instead of OpenAI", "OPENAI_API_KEY=demo-openai-api-key"]
    },
    "E2-T2": {
      "area": ["ai", "infra"],
      "risk": "low",
      "depends_on": ["E2-T1"],
      "extra_depends_on": [],
      "not_together_with": [],
      "unclear": "No OpenAI key, so no live number. Decision D5: mark each number UNVERIFIED, give no PASS verdict, and later tickets build the arch defaults.",
      "demo_inputs": ["stub upstream instead of OpenAI", "OPENAI_API_KEY=demo-openai-api-key"]
    },
    "E2-T3": {
      "area": ["infra", "backend"],
      "risk": "high",
      "depends_on": [],
      "extra_depends_on": [],
      "not_together_with": [],
      "unclear": "The ticket asks for two PRs with a branch-rule change between them. Decision D1: ship PR 1 only (split and gates, no path skip); the branch rules are an owner step and the path skip is a follow-up.",
      "demo_inputs": ["GitHub branch rules: owner step, command in the PR"]
    },
    "E2-T4": {
      "area": ["infra", "backend"],
      "risk": "high",
      "depends_on": ["E2-T3"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T6", "E2-T10", "E2-T11"],
      "unclear": "The text assumes a changes job that T3 does not ship. Decision D2: backend-coverage always runs unless backend-gate is already required on master.",
      "demo_inputs": []
    },
    "E2-T5": {
      "area": ["infra", "backend"],
      "risk": "high",
      "depends_on": ["E2-T1", "E2-T2", "E2-T3"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T10"],
      "unclear": "Making kong-gate required is a GitHub setting. Decision D3: owner step. The rate limit default is 600.",
      "demo_inputs": ["OPENAI_API_KEY=demo-openai-api-key", "KONG_LLM_API_KEY=demo-kong-llm-key", "tests/kong/stub_openai.py", "GitHub branch rules: owner step, command in the PR"]
    },
    "E2-T6": {
      "area": ["ai", "backend"],
      "risk": "high",
      "depends_on": ["E2-T2", "E2-T5"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T4", "E2-T10"],
      "unclear": "",
      "demo_inputs": ["KONG_LLM_API_KEY=demo-kong-llm-key", "hand-made OpenAI response samples"]
    },
    "E2-T7": {
      "area": ["ai", "database"],
      "risk": "high",
      "depends_on": ["E2-T6"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T10"],
      "unclear": "The ticket does not name every test its migration breaks. Decision D6 lists them.",
      "demo_inputs": ["hand-made cassettes"]
    },
    "E2-T8": {
      "area": ["ai", "database", "backend"],
      "risk": "high",
      "depends_on": ["E2-T7"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T10", "E2-T15"],
      "unclear": "",
      "demo_inputs": ["hand-made embedding cassettes", "tests/kong/stub_openai.py"]
    },
    "E2-T9": {
      "area": ["ai", "backend"],
      "risk": "low",
      "depends_on": ["E2-T8"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T10"],
      "unclear": "The second rerank call depends on a live measurement. Decision D5: build one rerank call.",
      "demo_inputs": ["hand-made rerank cassettes", "demo gate set, still labelled demo"]
    },
    "E2-T10": {
      "area": ["infra", "backend", "database"],
      "risk": "high",
      "depends_on": ["E2-T3"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T4", "E2-T5", "E2-T6", "E2-T7", "E2-T8", "E2-T9"],
      "unclear": "",
      "demo_inputs": []
    },
    "E2-T11": {
      "area": ["ai", "backend", "database"],
      "risk": "high",
      "depends_on": ["E2-T6", "E2-T9", "E2-T10"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T4", "E2-T15"],
      "unclear": "messages has no order column for the last 4 turns. Decision D7: write message ids with src/ids.py and order by messages.id. Decision D8 covers the SSE library and the ping.",
      "demo_inputs": ["hand-made answer cassettes"]
    },
    "E2-T12": {
      "area": ["ai", "backend"],
      "risk": "low",
      "depends_on": ["E2-T6", "E2-T11"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T13", "E2-T14", "E2-T15", "E2-T16", "E2-T17"],
      "unclear": "",
      "demo_inputs": ["tests/kong/stub_openai.py for 429 and 5xx answers"]
    },
    "E2-T13": {
      "area": ["database", "ai", "backend"],
      "risk": "high",
      "depends_on": ["E2-T7", "E2-T11", "E2-T8", "E2-T9"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T12", "E2-T14", "E2-T15", "E2-T16", "E2-T17"],
      "unclear": "A default budget of 0 turns existing chat tests into passages only. Decision D9: every test that posts to /v1/chat sets a budget. D6 lists the head pins to move.",
      "demo_inputs": ["moto for the S3 export bucket"]
    },
    "E2-T14": {
      "area": ["backend"],
      "risk": "low",
      "depends_on": ["E2-T11", "E2-T10"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T12", "E2-T13"],
      "unclear": "",
      "demo_inputs": []
    },
    "E2-T15": {
      "area": ["infra", "observability", "ai"],
      "risk": "high",
      "depends_on": ["E2-T5", "E2-T7"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T8", "E2-T11", "E2-T12", "E2-T13"],
      "unclear": "",
      "demo_inputs": ["tests/kong/stub_langfuse.py", "tests/kong/stub_openai.py"]
    },
    "E2-T16": {
      "area": ["backend"],
      "risk": "high",
      "depends_on": ["E2-T11", "E2-T14"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T12", "E2-T13"],
      "unclear": "The body limit is UNCONFIRMED with FastAPI. Decision D10: add Starlette RequestBodyLimitMiddleware and test it with a chunked body; else count bytes.",
      "demo_inputs": []
    },
    "E2-T17": {
      "area": ["backend", "database"],
      "risk": "high",
      "depends_on": ["E2-T11", "E2-T16"],
      "extra_depends_on": [],
      "not_together_with": ["E2-T12", "E2-T13"],
      "unclear": "The ticket names only test_migrations.py. Decision D6 lists the other head pins to move.",
      "demo_inputs": []
    }
  },
  "done_proof": [
    "python3 -m unittest discover -s tests/ci -p 'test_*.py'",
    "bash tests/kong/check_kong.sh",
    "tests/compose/check_compose.sh",
    "bash tests/kong/check_langfuse_tracer.sh",
    "make test-unit",
    "make test-integration",
    "cd backend && poetry run pytest tests/llm_gateway tests/chat_pipeline tests/unit/test_embed.py tests/unit/test_rerank.py tests/unit/test_edge.py tests/test_entrypoint.py",
    "cd backend && poetry run python scripts/fit_gate.py --check && poetry run python scripts/check_gate_committed.py",
    "bash backend/scripts/spikes/s_k1/run.sh",
    "cd backend && poetry run pytest tests/spikes",
    "ls docs/spikes/S-K1.md docs/spikes/S-L1.md docs/spikes/S-E1.md",
    "gh api repos/Keshav0375/FinAdvisor/branches/master/protection"
  ]
}
```
