# Rulings: remove Ollama (binding; decided by Keshav 2026-12-25)

Keshav: "remove all ollama things. we don't have resources for local LLMs at this point. stay only with OpenAI."
Base commit for every diff: c9e7d7c. Smallest complete edit; change nothing that Ollama does not touch.

1. Decision **D40**: OpenAI is the only model provider. Removed: Ollama, route `/llm/local`, gateway role `local`,
   `OLLAMA_ENABLED`, `OLLAMA_MODEL`, `OLLAMA_UPSTREAM_URL`, error `LOCAL_DISABLED`, the `ollama` ledger provider and
   price row, and the Ollama eval arm. D40 supersedes D32 and the Ollama parts of D29, D30, D33. Reason: no
   resources to host a local LLM. A second provider or local model later needs a new ADR.
2. Kong has exactly FIVE `/llm/*` routes: answer, degrade, aux, offline, embeddings. `/llm/offline` and
   `KONG_OFFLINE_ROUTE_ENABLED` stay ("local and the GitHub runner only" there means where Kong runs, not a local model).
   So the rendered kong.yml has 2 variants, not 4.
3. ADR-055: do NOT change its heading (tickets link to the anchor). Add a dated amendment "Amended 2026-12-25 (D40)"
   and remove Ollama from its live decision text and table; the Status line stays as history. Fix ADR-054, ADR-050 and
   other v3.1 amendments the same way. Older ADR bodies (before v3.1) are history: no edits.
   No heading in arch may change unless every arch_ref to it is fixed too.
4. `library/research/r5/decision-v3.1.md`: append D40; leave the rest as the dated record.
5. The outage behaviour is unchanged: `gpt-6.1-terra` -> `gpt-6-luna` -> retrieval-only.
6. Cross-vendor judge: still OPEN; Ollama is no longer a candidate. Decide no new vendor.
7. Keep what is not only for Ollama: the OpenAI-compatible adapter, `OPENAI_UPSTREAM_URL` (test stub), local compose Kong,
   `KONG_LLM_*`. Remove `extra_hosts: host.docker.internal` only if nothing else (for example the stub) uses it.
8. Ticket **E2-T7** (#377): delete its file. Its key is not used again. plan.md "Removed" note:
   "E2-T7 (local Ollama route) removed 2026-12-25 (D40)". Update every count, table, build order and epic list
   (99 tickets; E2 has 11). E2 order: T9, T10, T1, T2, T3, T11, T12, T8, T4, T5, T6.
   The Bedrock stub code does not exist in the FinAdvisor repo, so no removal task is lost.
9. Banned in live text after the edit: ollama, llm/local, role `local`, LOCAL_DISABLED, qwen, "local LLM", "local model".
   Permitted: a line that says it is removed, superseded or history, the ADR-055 heading and its anchor in links.
   Do not add "no Ollama" lines all over; delete the text.
10. Nothing in /Users/keshav/Projects/FinAdvisor changes. No GitHub write before step `publish`.
