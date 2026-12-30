PASS

verdict: PASS
sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861

`readme-env-setup-missing-kong-key`: CLOSED. No new finding that fails.

| severity | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | README.md:82 | "model ids" in the readiness line means the four chat ids, not `EMBED_MODEL` or `RERANK_MODEL` (carried over, unchanged) | input: a wrong `EMBED_MODEL` or `RERANK_MODEL`; a reader may expect `/readyz` to report it, and it does not check those ids | optional: say "chat model ids" |

## git

`git rev-parse HEAD` gives `940ce3cc90b5716af4840d1a8cd2d2a1313e2861`. `git status --short` is empty.

`git diff 22ef7ed 940ce3c`:

```diff
diff --git a/README.md b/README.md
index 777e060..11378ab 100644
--- a/README.md
+++ b/README.md
@@ -132,8 +132,9 @@ or first dump the data with the old `pgvector/pgvector:0.8.5-pg16` image.
 ## Entrypoints and migrations
 
 Outside compose, the settings come from the environment or from `backend/.env`, not from the `.env` in
-the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first. `migrate`
-uses the admin login of that file. The api refuses that login, so give it `fa_app`.
+the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*`, `FA_*_PASSWORD` and
+`KONG_LLM_API_KEY` first. `migrate` uses the admin login of that file. The api refuses that login, so
+give it `fa_app`.
 
 ```bash
 cd backend && poetry install --with dev
```

`git diff --stat 621d918 940ce3c -- backend kong docker-compose.yml .env.example`: empty output. So the gateway, prompt, parser, model settings and Kong routes are the files that passed at 621d918.

## The finding: closed

| setting | required or rejects REPLACE_ME | left unfilled in .env.example | host run (README.md:134-135) | compose (README.md:108) |
|---|---|---|---|---|
| `DB_USER` | required, backend/src/config.py:92 | .env.example:12 | `DB_*` | `DB_*` |
| `DB_PASSWORD` | required, config.py:93; rejects, config.py:233-250 | .env.example:13 | `DB_*` | `DB_*` |
| `FA_*_PASSWORD` (4) | rejects, config.py:233-250 (needed by migrate) | .env.example:16-19 | named | named |
| `KONG_LLM_API_KEY` | required, config.py:122; rejects, config.py:233-250 | .env.example:63 | named | named |
| `OPENAI_API_KEY` | not a Settings key; kong requires it, docker-compose.yml:141, kong/entrypoint.sh:32 | .env.example:62 | not needed | named |

The other required keys are already filled: `DB_HOST`, `DB_NAME`, `DB_POOL_SIZE`, `DB_STATEMENT_TIMEOUT_MS` (.env.example:9, 11, 20, 21). `VOYAGE_API_KEY` and `PERSIST_BUCKET` read REPLACE_ME as unset (config.py:253-259). The `LANGFUSE_*` keys are needed only when enabled (config.py:301-312).

Run through `worktree.py run E2-T6` with a clean environment and a filled copy of `.env.example` in the scratchpad:

```
README keys (DB_*, FA_*_PASSWORD, KONG_LLM_API_KEY): loads
without KONG_LLM_API_KEY: ['KONG_LLM_API_KEY']
required: ['DB_HOST', 'DB_NAME', 'DB_USER', 'DB_PASSWORD', 'DB_POOL_SIZE', 'DB_STATEMENT_TIMEOUT_MS', 'KONG_LLM_API_KEY']
```

## Checked and fine

| check | evidence |
|---|---|
| README.md:41-52 | lies in the "Design" section (target); not judged against today's code. The chat ids agree with config.py:123-126 and the embed id with docker-compose.yml:151 |
| README.md:80-82 kong and api routes | only `~/llm/*` POST routes with key-auth on `apikey` (kong/kong.yml.tmpl); only kong gets `OPENAI_API_KEY` (docker-compose.yml:141, not in `x-backend-env`); the api includes only the probes router (backend/src/main.py) |
| README.md:85-87 no api route calls the parts | probes is the one router; main.py builds no retriever or gateway |
| README.md:91 Voyage | backend/src/retrieval/embeddings.py:45-84 posts to `VOYAGE_BASE_URL` (config.py:166); E2-T8 and E2-T9 are the OpenAI-through-Kong tickets |
| README.md:92-93 gateway | `LLMGateway` is in backend/src/llm_gateway/gateway.py:47 and nothing outside the package imports it; the E2-T11 ticket builds it in lifespan |
| README.md:107-118 compose | the fill list covers every `:?` variable that .env.example leaves REPLACE_ME (docker-compose.yml:13-16, 76-78, 141-142, 167-172, 185); `kong` exits on a REPLACE_ME key and on characters outside `[A-Za-z0-9._-]` (kong/entrypoint.sh:24-35) |
| README.md:132-145 host run | Settings loads with the named keys; `migrate` and `api` subcommands exist (backend/src/entrypoint.py); shell `DB_USER`/`DB_PASSWORD` override the file |

## Not checked

| check | why |
|---|---|
| Code at 621d918 (verifier, parser, prompt, retry, money probes) | unchanged; passed in history/attempt-4/review.md |
| `docker compose up` and a live `jobs migrate` | not run; the finding is at settings load, which was run |
| Calls to OpenAI or Voyage | no paid or live call; UNVERIFIED |
