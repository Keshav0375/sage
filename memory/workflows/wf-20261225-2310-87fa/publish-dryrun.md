# Publish dry run (no GitHub write)

Rendered bodies: /var/folders/8z/r4v8k6hx6tn67tv_3b1_68k80000gn/T/publish-v31-ata7dh9v

## Render rule
Title: ticket `[Fin-E{n}T{XX}] <title>`, epic `[E{n}] <title>`.
Body: file body after the frontmatter, stripped (epics: `## Re-plan ...` sections dropped); `## Architecture` list `- [ref](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/ref)`; tickets `## Depends on` `- #N [KEY]` or `- None`; epics `## Tickets` `- [ ] #N [KEY] title` in file-name order; then `---` and `Plan file: [path](url)`.
Compared after line-ending and trailing-space normalization.

## Counts
- skip: already equal to the file: 12
- total rows: 12
- render(old) verdicts: same 0, renderer 0, git 0, person 12

## Live title or body differs from render(old file)
### E2 #355: person -> skip
```diff
@@ -2 +2 @@
-Lane L-GATEWAY: every model call goes api -> Kong `/llm/*` -> OpenAI (or a local Ollama). One in-process `llm_gateway` (`LLMGateway.stream(GatewayRequest)`) returns a cited answer from a strict JSON contract, with a breaker, a `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, a USD 25 monthly hard stop and a spend ledger. `POST /v1/chat` streams it over the SSE contract the SPA builds to. Only the Kong container holds the OpenAI key.
+Lane L-GATEWAY: every model call goes api -> Kong `/llm/*` -> OpenAI. One in-process `llm_gateway` (`LLMGateway.stream(GatewayRequest)`) returns a cited answer from a strict JSON contract, with a breaker, a `gpt-6.1-terra` to `gpt-6-luna` to retrieval-only ladder, a USD 25 monthly hard stop and a spend ledger. `POST /v1/chat` streams it over the SSE contract the SPA builds to. Only the Kong container holds the OpenAI key.
@@ -5 +5 @@
-Twelve tickets, in build order. `master` stays green after each one.
+Eleven tickets, in build order. `master` stays green after each one.
@@ -7 +7 @@
-- E2-T10: the `kong/` service with six protected `/llm/*` routes, in compose and CI.
+- E2-T10: the `kong/` service with five protected `/llm/*` routes, in compose and CI.
@@ -14 +13,0 @@
-- E2-T7: local Ollama route `/llm/local`, off by default; removes the Bedrock stub from the plan.
@@ -33 +32 @@
-- ADR-055: OpenAI models plus local Ollama, replacing the Anthropic and Voyage providers.
+- ADR-055: OpenAI models, replacing the Anthropic and Voyage providers.
@@ -39 +38 @@
-- [ ] `bash tests/kong/check_kong.sh` passes: 401 without `apikey`, 403 outside the allow list, optional routes 404 when off, one upstream request on a 500, and all rendered variants pass `kong config parse` (T10).
+- [ ] `bash tests/kong/check_kong.sh` passes: 401 without `apikey`, 403 outside the allow list, the offline route 404 when off, one upstream request on a 500, and all rendered variants pass `kong config parse` (T10).
@@ -46 +44,0 @@
-- [ ] `pytest tests/llm_gateway/test_local.py` passes: `/llm/local` is off by default and keeps the same answer contract (T7).
@@ -74,3 +71,0 @@
-- [ ] #474 [E2-T10] Add Kong model egress routes /llm/* to the compose stack
-- [ ] #475 [E2-T11] Replace Voyage embeddings with OpenAI embeddings through Kong
-- [ ] #476 [E2-T12] Replace Voyage rerank with luna scoring through Kong
@@ -82 +76,0 @@
-- [ ] #377 [E2-T7] Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false
@@ -84,0 +79,3 @@
+- [ ] #474 [E2-T10] Add Kong model egress routes /llm/* to the compose stack
+- [ ] #475 [E2-T11] Replace Voyage embeddings with OpenAI embeddings through Kong
+- [ ] #476 [E2-T12] Replace Voyage rerank with luna scoring through Kong
```
### E2-T10 #474: person -> skip
```diff
@@ -2 +2 @@
-`docker compose up` runs a Kong that serves six protected `/llm/*` model routes and is the only container that holds the OpenAI key.
+`docker compose up` runs a Kong that serves five protected `/llm/*` model routes and is the only container that holds the OpenAI key.
@@ -5 +5 @@
-Arch 6.5: every route has `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`; "Kong retries = 0 on `/llm/*`"; "the OpenAI key lives only in Kong"; `kong.yml` is a template in git, the entrypoint renders the optional routes and the consumer key from env; "CI runs `kong config parse` on every rendered variant". Read `docs/spikes/S-K1.md` (E2-T9) first and apply its recorded results and fallbacks (for example the embeddings route).
+Arch 6.5: every route has `key-auth`, `ip-restriction`, `rate-limiting`, `ai-proxy`; "Kong retries = 0 on `/llm/*`"; "the OpenAI key lives only in Kong"; `kong.yml` is a template in git, the entrypoint renders the optional route and the consumer key from env; "CI runs `kong config parse` on every rendered variant". Read `docs/spikes/S-K1.md` (E2-T9) first and apply its recorded results and fallbacks (for example the embeddings route).
@@ -10 +10 @@
-- `kong/entrypoint.sh`: POSIX sh. Renders the template, removes the offline and local blocks when their flag is not `true`, adds `upstream_url` from `OPENAI_UPSTREAM_URL` when set (ASSUMPTION: test stub only, never set in AWS), then starts Kong. `entrypoint.sh render <file>` only writes the config. Exits non-zero with the variable name (never the value) when `OPENAI_API_KEY` or `KONG_LLM_API_KEY` is blank or `REPLACE_ME`, when a key holds characters outside `[A-Za-z0-9._-]`, or when `OLLAMA_ENABLED=true` without `OLLAMA_MODEL`.
+- `kong/entrypoint.sh`: POSIX sh. Renders the template, removes the offline block when its flag is not `true`, adds `upstream_url` from `OPENAI_UPSTREAM_URL` when set (ASSUMPTION: test stub only, never set in AWS), then starts Kong. `entrypoint.sh render <file>` only writes the config. Exits non-zero with the variable name (never the value) when `OPENAI_API_KEY` or `KONG_LLM_API_KEY` is blank or `REPLACE_ME`, or when a key holds characters outside `[A-Za-z0-9._-]`.
@@ -18 +17,0 @@
-| `/llm/local` | `OLLAMA_MODEL` | same, `upstream_url=OLLAMA_UPSTREAM_URL`, no provider key | `OLLAMA_ENABLED=true` |
@@ -22 +21 @@
-- `docker-compose.yml`: service `kong` (`build: ./kong`), port `127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000` (the api uses 8000), healthcheck `kong health`, `extra_hosts: host.docker.internal:host-gateway`. Its env (not in `x-backend-env`): `OPENAI_API_KEY` and `KONG_LLM_API_KEY` (both `:?` required), `KONG_OFFLINE_ROUTE_ENABLED` and `OLLAMA_ENABLED` (default `false`), `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL` (`http://host.docker.internal:11434/v1/chat/completions`), `OPENAI_UPSTREAM_URL`, `KONG_LLM_ALLOW_CIDRS` (ASSUMPTION; compose default `127.0.0.1/32,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`, entrypoint default `127.0.0.1/32`), `KONG_LLM_RATE_LIMIT_PER_MINUTE` (value TBD in arch; 600 is a placeholder that E2-T1 replaces), `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`. Set `EMBED_MODEL: text-embedding-3-small` as a literal here: the api's `EMBED_MODEL` still names the old model until E2-T11, which changes this line to read the shared variable. Remove both `ANTHROPIC_*` lines from `x-backend-env`.
+- `docker-compose.yml`: service `kong` (`build: ./kong`), port `127.0.0.1:${KONG_LLM_HOST_PORT:-8100}:8000` (the api uses 8000), healthcheck `kong health`. Its env (not in `x-backend-env`): `OPENAI_API_KEY` and `KONG_LLM_API_KEY` (both `:?` required), `KONG_OFFLINE_ROUTE_ENABLED` (default `false`), `OPENAI_UPSTREAM_URL`, `KONG_LLM_ALLOW_CIDRS` (ASSUMPTION; compose default `127.0.0.1/32,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16`, entrypoint default `127.0.0.1/32`), `KONG_LLM_RATE_LIMIT_PER_MINUTE` (value TBD in arch; 600 is a placeholder that E2-T1 replaces), `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`. Set `EMBED_MODEL: text-embedding-3-small` as a literal here: the api's `EMBED_MODEL` still names the old model until E2-T11, which changes this line to read the shared variable. Remove both `ANTHROPIC_*` lines from `x-backend-env`.
@@ -42 +41 @@
-- `tests/kong/check_kong.sh`: builds the image, runs `kong config parse` on all four flag combinations, then starts `kong` and the stub and checks the HTTP cases.
+- `tests/kong/check_kong.sh`: builds the image, runs `kong config parse` with the flag false and true, then starts `kong` and the stub and checks the HTTP cases.
@@ -48 +47 @@
-- [ ] Same script: with both flags false `/llm/offline` and `/llm/local` return 404, with each flag true the route answers; `kong config parse` passes on all four rendered variants.
+- [ ] Same script: with `KONG_OFFLINE_ROUTE_ENABLED=false` `/llm/offline` returns 404, with it `true` the route answers; `kong config parse` passes on both rendered variants.
@@ -50 +49 @@
-- [ ] `python -m unittest tests/kong/test_render.py`: six routes as in the table, every service `retries: 0`, the four plugins on each, no OpenAI key value in the rendered file, and a non-zero exit for a blank key.
+- [ ] `python -m unittest tests/kong/test_render.py`: five routes as in the table, every service `retries: 0`, the four plugins on each, no OpenAI key value in the rendered file, and a non-zero exit for a blank key.
```
### E2-T2 #375: person -> skip
```diff
@@ -5 +5 @@
-This is the interface freeze (D26) other work builds on. Every model call goes api -> Kong -> provider (12.1). The `kong/` service and the six `/llm/*` routes exist from E2-T10. Nothing calls the gateway yet; E2-T4 builds it at runtime. Read `docs/spikes/S-K1.md` (E2-T9: what passes through Kong, how `ai-proxy` treats `model`) and `docs/spikes/S-L1.md` (E2-T1) first: where they differ from the request below, the spikes win.
+This is the interface freeze (D26) other work builds on. Every model call goes api -> Kong -> provider (12.1). The `kong/` service and the five `/llm/*` routes exist from E2-T10. Nothing calls the gateway yet; E2-T4 builds it at runtime. Read `docs/spikes/S-K1.md` (E2-T9: what passes through Kong, how `ai-proxy` treats `model`) and `docs/spikes/S-L1.md` (E2-T1) first: where they differ from the request below, the spikes win.
@@ -10 +10 @@
-- `GatewayRequest`: `request_id`, `tenant_id`, `role` (`answer|degrade|aux|offline|local|embeddings`), `model`, `system`, `messages` (list of `{role: user|assistant, content}`), `passages` (at most 6), `question`, `as_of` (date), `max_completion_tokens` (default 1200), `response_schema` (default: the schema below), `stream` (always true), `prompt_version`. One more field, `jurisdiction: str`, ASSUMPTION: the user message of 12.4 needs it and 12.1 does not list it.
+- `GatewayRequest`: `request_id`, `tenant_id`, `role` (`answer|degrade|aux|offline|embeddings`), `model`, `system`, `messages` (list of `{role: user|assistant, content}`), `passages` (at most 6), `question`, `as_of` (date), `max_completion_tokens` (default 1200), `response_schema` (default: the schema below), `stream` (always true), `prompt_version`. One more field, `jurisdiction: str`, ASSUMPTION: the user message of 12.4 needs it and 12.1 does not list it.
@@ -44 +44 @@
-**Config (`backend/src/config.py`).** Add `KONG_LLM_BASE_URL` (default `http://localhost:8000/llm`), `KONG_LLM_API_KEY` (required, checked like other secrets), `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, `LLM_REASONING_EFFORT=none`, `OFFLINE_REASONING_EFFORT=low`, `ANSWER_MAX_COMPLETION_TOKENS=1200`. The URL check must allow plain http to host `kong` for `KONG_LLM_BASE_URL` only. `LIFECYCLE_TABLE` lists the three chat ids with no retirement date; the source URL becomes `https://platform.openai.com/docs/deprecations` (ASSUMPTION). `src/model_lifecycle.py` checks `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL` (not Ollama tags).
+**Config (`backend/src/config.py`).** Add `KONG_LLM_BASE_URL` (default `http://localhost:8000/llm`), `KONG_LLM_API_KEY` (required, checked like other secrets), `ANSWER_MODEL=gpt-6.1-terra`, `DEGRADE_MODEL=gpt-6-luna`, `AUX_MODEL=gpt-6-luna`, `OFFLINE_MODEL=gpt-6.2-sol`, `LLM_REASONING_EFFORT=none`, `OFFLINE_REASONING_EFFORT=low`, `ANSWER_MAX_COMPLETION_TOKENS=1200`. The URL check must allow plain http to host `kong` for `KONG_LLM_BASE_URL` only. `LIFECYCLE_TABLE` lists the three chat ids with no retirement date; the source URL becomes `https://platform.openai.com/docs/deprecations` (ASSUMPTION). `src/model_lifecycle.py` checks `ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `OFFLINE_MODEL`.
@@ -55 +55 @@
-Out of scope: ledger and cost (E2-T3); workflow, SSE and verifiers (E2-T4, E6); breaker, degrade, concurrency (E2-T5); local Ollama (E2-T7); `X-FA-*` headers and `traceparent` (E2-T8 adds them); embed and rerank clients (E2-T11, E2-T12).
+Out of scope: ledger and cost (E2-T3); workflow, SSE and verifiers (E2-T4, E6); breaker, degrade, concurrency (E2-T5); `X-FA-*` headers and `traceparent` (E2-T8 adds them); embed and rerank clients (E2-T11, E2-T12).
```
### E2-T3 #382: person -> skip
```diff
@@ -15 +14,0 @@
-| any Ollama tag (role `local`) | 0 | 0 | 0 |
@@ -21 +20 @@
-**Table (exists, no migration):** `llm_ledger(id uuid, ts timestamptz default now(), provider text, model text, tokens_in int, tokens_out int, cost_usd numeric, request_id text)`. There is no `kind`, tenant or cache column. `id` is a new `uuid4`. Only `fa_app` may insert, which is the api's role. `provider` is `openai`, or `ollama` for role `local`. `model` is the model in the request body (not the dated name in the response).
+**Table (exists, no migration):** `llm_ledger(id uuid, ts timestamptz default now(), provider text, model text, tokens_in int, tokens_out int, cost_usd numeric, request_id text)`. There is no `kind`, tenant or cache column. `id` is a new `uuid4`. Only `fa_app` may insert, which is the api's role. `provider` is `openai`. `model` is the model in the request body (not the dated name in the response).
@@ -38 +37 @@
-- [ ] On `gpt-6.1-terra`, 6,100 input tokens of which 1,800 cached, plus 800 output, cost 0.00839 USD; each row of the table above is checked, Ollama is 0 (`backend/tests/llm_gateway/test_prices.py::test_answered_request_cost`, `::test_every_model`).
+- [ ] On `gpt-6.1-terra`, 6,100 input tokens of which 1,800 cached, plus 800 output, cost 0.00839 USD; each row of the table above is checked (`backend/tests/llm_gateway/test_prices.py::test_answered_request_cost`, `::test_every_model`).
```
### E2-T5 #376: person -> skip
```diff
@@ -5 +5 @@
-Retry, breaker, degrade and concurrency live in `llm_gateway`; Kong retries are 0 on `/llm/*`. E2-T2 made `backend/src/llm_gateway/` with the one pre-first-token retry in `gateway.py`; E2-T3 the ledger in `transport.py`. All of this ticket applies to requests with role `answer` (ASSUMPTION: `local`, `offline`, `embeddings` and `aux` are not on the answer path).
+Retry, breaker, degrade and concurrency live in `llm_gateway`; Kong retries are 0 on `/llm/*`. E2-T2 made `backend/src/llm_gateway/` with the one pre-first-token retry in `gateway.py`; E2-T3 the ledger in `transport.py`. All of this ticket applies to requests with role `answer` (ASSUMPTION: `offline`, `embeddings` and `aux` are not on the answer path).
@@ -29 +29 @@
-Out of scope: the $25 stop (E2-T6), the 6 requests/min user limit (Kong edge, E7-T15), Ollama as a fallback (never).
+Out of scope: the $25 stop (E2-T6), the 6 requests/min user limit (Kong edge, E7-T15).
```
### E2-T6 #383: person -> skip
```diff
@@ -10,2 +10,2 @@
-- `KongTransport.stream` and `post_json` call `check()` before any HTTP for every role except `local` ($0). So at the stop: no embed (full-text only), no rerank (RRF order), no answer call. ASSUMPTION: no paid call at all, embed and rerank included (reading of 12.3 "live calls" and D24).
-- `LLMGateway.stream` calls `check()` first, before the concurrency slot and the breaker (12.2 stage 9), except for role `local`, and turns `BudgetExceeded` into `degraded(reason="retrieval_only")`, `done(stop_reason="retrieval_only")`; no `delta`, no retry, no breaker count. E2-T4 sends the passages.
+- `KongTransport.stream` and `post_json` call `check()` before any HTTP for every role. So at the stop: no embed (full-text only), no rerank (RRF order), no answer call. ASSUMPTION: no paid call at all, embed and rerank included (reading of 12.3 "live calls" and D24).
+- `LLMGateway.stream` calls `check()` first, before the concurrency slot and the breaker (12.2 stage 9) and turns `BudgetExceeded` into `degraded(reason="retrieval_only")`, `done(stop_reason="retrieval_only")`; no `delta`, no retry, no breaker count. E2-T4 sends the passages.
@@ -34 +34 @@
-- [ ] At the stop, `embed` raises `EmbedUnavailable`, `rerank_passages` returns RRF order degraded, and a `local` call still goes out (`test_budget.py::test_paid_roles_blocked`).
+- [ ] At the stop, `embed` raises `EmbedUnavailable` and `rerank_passages` returns RRF order degraded (`test_budget.py::test_paid_roles_blocked`).
```
### E2-T8 #378: person -> skip
```diff
@@ -23 +23 @@
-- `kong/kong.yml.tmpl`: enable it on all six `/llm/*` routes (also the optional ones); `tests/kong/test_render.py` now expects five plugins per route. Prices $/1M in / cached / out (12.3): terra 1.00 / 0.05 / 5.00; luna 0.10 / 0.01 / 0.50; sol 2.00 / 0.10 / 10.00; embeddings 0.02 in; local 0. They duplicate the ledger price table; the ledger wins.
+- `kong/kong.yml.tmpl`: enable it on all five `/llm/*` routes (also the optional one); `tests/kong/test_render.py` now expects five plugins per route. Prices $/1M in / cached / out (12.3): terra 1.00 / 0.05 / 5.00; luna 0.10 / 0.01 / 0.50; sol 2.00 / 0.10 / 10.00; embeddings 0.02 in. They duplicate the ledger price table; the ledger wins.
```
### E2-T9 #473: person -> skip
```diff
@@ -5 +5 @@
-All model calls will go from the app through Kong routes `/llm/*` to OpenAI or a local Ollama. Arch 6.5: "`ai-proxy` in 3.9 fixes one model per plugin and has no embeddings route type (`llm/v1/embeddings` needs 3.11), so each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key)". The behaviour was read from Kong source at 3.9.1 and never run on 3.9.5. This ticket is the model part of spike S-K1. The edge part (browser routes, edge SSE, edge plugins) is a later ticket, E7-T2, which adds to the same note.
+All model calls will go from the app through Kong routes `/llm/*` to OpenAI. Arch 6.5: "`ai-proxy` in 3.9 fixes one model per plugin and has no embeddings route type (`llm/v1/embeddings` needs 3.11), so each route has one model, and embeddings use `preserve` (UNCONFIRMED; fallback: a plain Kong service with `request-transformer` that adds the key)". The behaviour was read from Kong source at 3.9.1 and never run on 3.9.5. This ticket is the model part of spike S-K1. The edge part (browser routes, edge SSE, edge plugins) is a later ticket, E7-T2, which adds to the same note.
@@ -11 +11 @@
-- `backend/scripts/spikes/s_k1/kong.yml` (new): DB-less config with one chat route, one Ollama-style route and one embeddings route.
+- `backend/scripts/spikes/s_k1/kong.yml` (new): DB-less config with one chat route and one embeddings route.
@@ -27 +26,0 @@
-| Ollama through `upstream_url` (`provider: openai`, no auth block) | request reaches the stub at the given URL with no `Authorization` header | TBD (report to the boss) |
@@ -30 +29 @@
-| `upstream_url` also redirects the `openai` provider, chat and `preserve` (test stubs depend on it) | stub receives both | TBD (report to the boss) |
+| `upstream_url` (the `OPENAI_UPSTREAM_URL` test stub) redirects the `openai` provider, chat and `preserve` | stub receives both | TBD (report to the boss) |
@@ -39,2 +38,2 @@
-- [ ] Given docker and no OpenAI key, when `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` runs, then it prints one PASS or FAIL per table row (13 rows), leaves no container, and exits non-zero only if a check could not run.
-- [ ] Given the note, then `## Model egress` has all 13 rows with a result (PASS, FAIL or a recorded value) and a fallback cell, and `## ADR-054 addendum` exists (`backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row`, added by this ticket).
+- [ ] Given docker and no OpenAI key, when `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh` runs, then it prints one PASS or FAIL per table row (12 rows), leaves no container, and exits non-zero only if a check could not run.
+- [ ] Given the note, then `## Model egress` has all 12 rows with a result (PASS, FAIL or a recorded value) and a fallback cell, and `## ADR-054 addendum` exists (`backend/tests/spikes/test_spike_result_files.py::test_s_k1_has_every_row`, added by this ticket).
```
### E5-T10 #416: person -> skip
```diff
@@ -8 +8 @@
-- Exploratory arms in the same harness (rerank off / 15 / 30 candidates; Ollama as answer model, local; contextual vs prefix; structured lookup vs table chunks; `AGENTIC_FOLLOWUP`); each declares its own metric before running; a guard makes it impossible for an exploratory arm result to change a default (the report marks them `exploratory: true` and the defaults-writer ignores them).
+- Exploratory arms in the same harness (rerank off / 15 / 30 candidates; contextual vs prefix; structured lookup vs table chunks; `AGENTIC_FOLLOWUP`); each declares its own metric before running; a guard makes it impossible for an exploratory arm result to change a default (the report marks them `exploratory: true` and the defaults-writer ignores them).
```
### E7-T15 #43: person -> skip
```diff
@@ -28 +28 @@
-- [ ] Given every rendered variant of `kong.yml` (offline and local flags on and off), then the existing CI job `kong-config` runs `kong config parse` on each and passes.
+- [ ] Given every rendered variant of `kong.yml` (offline flag on and off), then the existing CI job `kong-config` runs `kong config parse` on each and passes.
```
### E7-T5 #367: person -> skip
```diff
@@ -18 +18 @@
-   - `kong` `secrets`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `OLLAMA_ENABLED=false`.
+   - `kong` `secrets`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`.
@@ -32 +32 @@
-- [ ] Given the plan JSON, then `OPENAI_API_KEY` appears only in `kong` containers, each `kong` container has the four `secrets` of item 7 with `KONG_OFFLINE_ROUTE_ENABLED=false` and `OLLAMA_ENABLED=false`, and each sidecar's job has `KONG_LLM_API_KEY` from the same parameter and `KONG_LLM_BASE_URL=http://localhost:8000/llm` (`test_core_plan.py::test_runtask_secret_split`).
+- [ ] Given the plan JSON, then `OPENAI_API_KEY` appears only in `kong` containers, each `kong` container has the four `secrets` of item 7 with `KONG_OFFLINE_ROUTE_ENABLED=false`, and each sidecar's job has `KONG_LLM_API_KEY` from the same parameter and `KONG_LLM_BASE_URL=http://localhost:8000/llm` (`test_core_plan.py::test_runtask_secret_split`).
```
### E7-T6 #368: person -> skip
```diff
@@ -9 +9 @@
-   - `kong` `secrets`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`, `OLLAMA_ENABLED=false`.
+   - `kong` `secrets`: `OPENAI_API_KEY`, `KONG_LLM_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. Environment: `LANGFUSE_HOST`, `KONG_OFFLINE_ROUTE_ENABLED=false`.
@@ -21 +21 @@
-- [ ] Given the plan JSON, then only `kong` has `OPENAI_API_KEY`; `api` and `worker` have `KONG_LLM_API_KEY` and no `OPENAI_API_KEY`; `kong` has `KONG_OFFLINE_ROUTE_ENABLED=false` and `OLLAMA_ENABLED=false`; `api` has a health check that calls `/readyz` (`test_app_plan.py::test_secret_split`, `::test_api_readyz_healthcheck`).
+- [ ] Given the plan JSON, then only `kong` has `OPENAI_API_KEY`; `api` and `worker` have `KONG_LLM_API_KEY` and no `OPENAI_API_KEY`; `kong` has `KONG_OFFLINE_ROUTE_ENABLED=false`; `api` has a health check that calls `/readyz` (`test_app_plan.py::test_secret_split`, `::test_api_readyz_healthcheck`).
```

## Size/Estimate changes (file size c9e7d7c -> now; Status never sent)
None.

Existing issues not on the board: none

## Sensitive-text scan (ruling 9)
No hit in 12 titles and bodies.

## All rows
| Key | Issue | State | Verdict | Action | New title |
|---|---|---|---|---|---|
| E2 | 355 | OPEN | person | skip already equal to the file | [E2] LLM gateway and answer workflow |
| E2-T10 | 474 | OPEN | person | skip already equal to the file | [Fin-E2T10] Add Kong model egress routes /llm/* to the compose stack |
| E2-T2 | 375 | OPEN | person | skip already equal to the file | [Fin-E2T02] llm_gateway v0: frozen types and OpenAI adapter through Kong |
| E2-T3 | 382 | OPEN | person | skip already equal to the file | [Fin-E2T03] Cost meter, llm_ledger appends and OpenAI replay cassettes |
| E2-T5 | 376 | OPEN | person | skip already equal to the file | [Fin-E2T05] Circuit breaker, terra to luna to retrieval-only, concurrency slot |
| E2-T6 | 383 | OPEN | person | skip already equal to the file | [Fin-E2T06] Stop paid model calls at $25 a month and export the ledger |
| E2-T8 | 378 | OPEN | person | skip already equal to the file | [Fin-E2T08] Add the langfuse-tracer Kong plugin for one generation per model call |
| E2-T9 | 473 | OPEN | person | skip already equal to the file | [Fin-E2T09] Spike S-K1: Kong 3.9.5 model egress without a licence |
| E5-T10 | 416 | OPEN | person | skip already equal to the file | [Fin-E5T10] Run the retrieval ladder A0-A3 with paired stats |
| E7-T15 | 43 | OPEN | person | skip already equal to the file | [Fin-E7T15] Kong edge routes and plugins in the DB-less kong.yml |
| E7-T5 | 367 | OPEN | person | skip already equal to the file | [Fin-E7T05] Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM |
| E7-T6 | 368 | OPEN | person | skip already equal to the file | [Fin-E7T06] Terraform app: one ECS service, kong/api/worker task, ALB |
