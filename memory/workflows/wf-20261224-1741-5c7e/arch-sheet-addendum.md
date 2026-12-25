# Addendum to arch-sheet.md (boss rulings, 2026-12-25)

Binding. Wins over arch-sheet.md where they differ.

1. Accepted as written in the sheet: templated `kong.yml` with the two route flags; 1 MB body limit on `/llm/*` (keep the mark ASSUMPTION); `OFFLINE_REASONING_EFFORT=low` for `gpt-6.2-sol` (the models page lists no `none` for it).
2. `X-FA-*` headers are accepted with two rules: Kong strips `X-FA-*` from inbound edge (`/v1/*`) traffic, so a browser cannot forge them; `langfuse-tracer` removes them before the call goes upstream, so OpenAI never gets them. State both in 08, in 12 where the plugin is described, and in ADR-054.
3. Ollama as cross-vendor judge is NOT decided. It is only an open candidate, listed in `10-open-questions.md`. In every other file (13 first): the vendor of the cross-vendor audit is open, with a link to 10. This replaces the "Cross-vendor audit" line in sheet section 8.
4. Record two risks in `10-open-questions.md` and `02-quality-attributes.md` (other files may repeat them only with the same numbers):
   - Full answer p95 < 8 s is at risk with about 800 output tokens: about 124 tok/s needed (ESTIMATE). S-L1 measures it.
   - Luna rerank at 2 QPS sustained needs about 18k x 120 = 2.2M tokens/min (ESTIMATE). This is above the Build tier limit of 2,000,000 TPM (https://platform.openai.com/docs/models/gpt-6-luna, read 2026-12-24). Fewer candidates or a higher tier fixes it. Which tier the account has stays UNCONFIRMED (S-L1).
