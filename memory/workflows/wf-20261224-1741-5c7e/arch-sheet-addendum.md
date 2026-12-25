# Addendum to arch-sheet.md (boss rulings, 2026-12-25)

Binding. Wins over arch-sheet.md where they differ.

1. Accepted as written in the sheet: templated `kong.yml` with the two route flags; 1 MB body limit on `/llm/*` (keep the mark ASSUMPTION); `OFFLINE_REASONING_EFFORT=low` for `gpt-6.2-sol` (the models page lists no `none` for it).
2. `X-FA-*` headers are accepted with two rules: Kong strips `X-FA-*` from inbound edge (`/v1/*`) traffic, so a browser cannot forge them; `langfuse-tracer` removes them before the call goes upstream, so OpenAI never gets them. State both in 08, in 12 where the plugin is described, and in ADR-054.
3. Ollama as cross-vendor judge is NOT decided. It is only an open candidate, listed in `10-open-questions.md`. In every other file (13 first): the vendor of the cross-vendor audit is open, with a link to 10. This replaces the "Cross-vendor audit" line in sheet section 8.
4. Record two risks in `10-open-questions.md` and `02-quality-attributes.md` (other files may repeat them only with the same numbers):
   - Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s needed (ESTIMATE). S-L1 measures it.
   - Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).

## Designer rulings on the skeptic's findings (arch-check.md attempt 1)

F1. The `worker` container calls a model for one purpose: the sampled online judge (13.5). It uses the `llm_gateway` code over localhost Kong and gets `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY`, never a provider key. It makes no model call for ingest or relay. `/llm/*` callers are: api, worker, jobs.
F2. Judge routes: luna on `/llm/aux`, terra on `/llm/answer`, sol on `/llm/offline`. Not "(aux call)".
F3. `llm_gateway` picks the Kong route from the ROLE (answer, degrade, aux, offline, local, embeddings), not from the model, because luna serves two routes. `GatewayRequest` gets a field `role`. This replaces "picks the route from the model" in sheet section 5.
F3b. Embed and rerank clients send through the `llm_gateway` transport, so `llm_gateway` writes their spend to `llm_ledger` (D34).
F4. In `eval-run` and `golden-gen`, sol calls (judge calibration, golden-gen) and all other judge calls go through the Kong container that the GitHub runner starts, with `KONG_OFFLINE_ROUTE_ENABLED=true` (ASSUMPTION). The `eval-probe` run-task sidecar serves only retrieval, rerank and answer calls and keeps the flag `false`, so `/llm/offline` never exists inside AWS. The runner's Kong gets `OPENAI_API_KEY` from GitHub environment secrets; PR CI jobs do not get it.
F5. How the `/llm/answer` exposure test reaches an ALB that accepts only the CloudFront prefix list is open: list it in 10. Candidates: assert the ALB listener rules and security group in CI, or send the test through CloudFront and check that it never reaches Kong.
F6. Diagram: the rerank answer goes OpenAI -> Kong -> api.
F7. ADR-016 gets a dated note: superseded in part by ADR-050, ADR-055, ADR-056; the prefix is by `gpt-6-luna`, no Batch.
F8. Edge routes also list `GET /healthz` and `GET /readyz` -> api.
