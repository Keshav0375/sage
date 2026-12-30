verdict: FAIL readme-outside-compose-misses-kong-key
sha: 22ef7edae6b25eacda476b88410e7bdd590b06e7

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | README.md:135 (commands 139-143) | "Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first" omits `KONG_LLM_API_KEY`. E2-T6 makes it required and rejects `REPLACE_ME` (backend/src/config.py:122, :233-250); .env.example:63 ships `REPLACE_ME`. The text came from origin/master (105f27f) and became false in the merge. | Followed exactly, `jobs migrate` exits 1: `{"errors": [{"field": "KONG_LLM_API_KEY", "type": "value_error"}], "event": "config_invalid"}`. The api cannot start either. With the key set to a demo value, `Settings()` loads. | Line 135: "fill `DB_*`, `FA_*_PASSWORD` and `KONG_LLM_API_KEY` first." |
| note | README.md:82 | "readiness: database and model ids" covers only the four chat ids (backend/src/model_lifecycle.py, `check_models`), not `EMBED_MODEL` or `RERANK_MODEL`. | A reader could think the Voyage ids are checked too. | Optional: "chat model ids". |

## Merge check
`git rev-parse HEAD`: `22ef7edae6b25eacda476b88410e7bdd590b06e7`

`git diff --stat 621d918 22ef7ed`:
```
 README.md             | 137 +++++++++++++++++++++++------
 docs/architecture.svg | 237 ++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 349 insertions(+), 25 deletions(-)
```
`git diff --stat 621d918 22ef7ed -- backend/src/llm_gateway backend/src/config.py backend/tests/llm_gateway kong`: empty. Gateway, prompt, config, tests and Kong are identical to 621d918.

## Vendor wording
`git grep -niE 'anthropic|claude|voyage|haiku|sonnet|opus' -- README.md docs/architecture.svg`: one hit.
- README.md:91 "Embeddings and rerank still call Voyage directly. E2-T8 and E2-T9 move them..." : not old wording. True of the code today (backend/src/retrieval/embeddings.py:61, rerank.py:12, config.py:165-170), and the two ticket titles replace Voyage.
- docs/architecture.svg: no hit. Its visible text was read: OpenAI models and Kong only.

## README sentences about model behaviour
"Planned" = under "Design", which README.md:9 calls the target.

| line | claim | judgement and proof |
|---|---|---|
| 5-7 | cited answers, both checked, refusal on weak evidence | planned: banner at :9-11 follows at once; main.py:114-116 mounts only the probes router |
| 9-11 | design is the target; E0 and E1 merged, E2 in progress, no chat endpoint | true: backend/src/api/probes.py:25, :105 are the only routes |
| 16, 22 | target picture; one fixed sequence, no agent loop | planned |
| 24-26 | user, limits, PII, injection, as-of | planned |
| 27-28 | budget, cache, embed; a hit is re-verified | planned: no caller of the cache outside backend/src/cache |
| 29-30 | hybrid search 30, rerank 15, keep 6 | planned (arch 12 stages 6-7) |
| 31-34 | evidence gate, JSON answer with quotes, verify, SSE | planned: no SSE or verifier code in backend/src |
| 36-37 | passages only when rerank or OpenAI is down | planned |
| 43 | OpenAI only provider; all calls through Kong; Kong holds the key | planned for "only" and "every call" (embed and rerank code is Voyage, stated at :91); today the compose api gets no `OPENAI_API_KEY` (docker-compose.yml `x-backend-env`) |
| 44 | terra answers, luna reranks and degrades, text-embedding-3-small, sol offline | planned; chat defaults true (config.py:123-126); embed and rerank today are voyage-4 and rerank-3-lite (config.py:170, :135) |
| 46-47 | time validity; Valkey holds cache, limits, resume stream | planned |
| 52 | Langfuse for model calls | planned: no langfuse plugin in kong/kong.yml.tmpl |
| 80 | `kong POST /llm/*` to OpenAI, holds the key, needs `apikey` | true: kong/kong.yml.tmpl routes with key-auth; upstream `https://api.openai.com` set in kong/entrypoint.sh |
| 82 | readyz checks database and model ids, cached, timeout | true: api/probes.py:66-80, :105-120 (see note) |
| 85-87 | auth, tenant sessions, search, rerank, gate, generations, cache merged, no route calls them | true: main.py:116 mounts probes only |
| 91 | embed and rerank code calls Voyage directly | true of the code (see above); E2-T8 and E2-T9 stated as planned |
| 92-93 | gateway in backend/src/llm_gateway, no route calls it, E2-T11 builds it | true: `git grep -nE 'LLMGateway\|llm_gateway\|KongTransport' -- backend/src ':!backend/src/llm_gateway'` prints nothing |
| 101-102 | Kong 3.9.5 without database; Langfuse off unless enabled | true: kong/Dockerfile FROM kong:3.9.5; config.py:184 |
| 110, 117-118 | fill the two keys; kong exits on `REPLACE_ME` | true: kong/entrypoint.sh `require_key` |
| 135 | outside compose fill `DB_*` and `FA_*_PASSWORD` | false: finding above |

No README sentence claims streaming, budget, citations or refusal works today outside the lines above.

## Checked and fine
- Gateway, prompt, config unchanged -> empty diff above.
- Worktree unchanged by this review -> `git status --short` empty; the boot probe ran from the scratchpad with a throwaway `.env`.

## Not checked
- Unchanged code: not reviewed again, as instructed.
- Tests, lint, compose, a running Kong, real OpenAI: not run.
- `make` targets, CI job list at :103 and the non-model setup text (migrations, ports, license): not verified.
- README links to the sage repository: not opened.
