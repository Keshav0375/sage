workflow: wf-20261225-2310-87fa  step: arch  attempt: 1
model: sonnet  effort: medium
goal: The FinAdvisor arch names OpenAI as the only model provider; Ollama is gone.

The decision is made; this is an edit. Read first, it is binding: /Users/keshav/Projects/sage/memory/workflows/wf-20261225-2310-87fa/rulings.md (rulings 1-7, 9, 10 are yours; ruling 8 on tickets belongs to another agent).

Edit only:
- /Users/keshav/Projects/sage/context/finadvisor/arch/ (deep-dive/ included), EXCEPT architecture-diagram.md: do not touch it, a separate step replaces that whole file
- /Users/keshav/Projects/sage/context/finadvisor/library/research/r5/decision-v3.1.md (append D40 only)

Steps:
1. In those paths run: grep -rniE 'ollama|llm/local|LOCAL_DISABLED|qwen|local llm|local model|role .?local|six routes|exactly six' . Read each file around each hit. Also grep for indirect traces: 'host.docker.internal', '11434', 'extra_hosts', '\blocal\b' near a role or route, 'four variants|4 variants|every variant', '\bsix\b', 'D32', '\boll\b|OLL'.
2. Delete the text so every sentence, list and table still reads correctly. Do not add "no Ollama" remarks around the docs. Where text cites D30/D32 for a provider statement, make it cite D40 where D40 now carries the decision.
3. Mermaid in deep-dive/ (03; the participant label in 04-1): remove the node, ALL its edges, and any class/style line for it. If the diagrams number their edges or use linkStyle indexes, keep them right.
4. decision-logs.md: in ADR-055 keep the heading and the Status line exactly. Add a paragraph "**Amended 2026-12-25 (D40).**" that states: OpenAI is the only model provider; what is removed (ruling 1); the reason; decided-by Keshav 2026-12-25; D40 supersedes D32 and the Ollama parts of D29, D30, D33; a second provider or local model needs a new ADR. Remove Ollama from its live context, decision text, table, consequences. Fix ADR-054 (five routes, drop the /llm/local row, spike text), ADR-050 and other v3.1 (2026-12-24) amendments the same way. ADR bodies older than v3.1 are history: no edits. Follow how the file already records amendments, the index row at the top included.
5. Route count is FIVE everywhere: answer, degrade, aux, offline, embeddings. Rendered kong.yml variants: 2 (KONG_OFFLINE_ROUTE_ENABLED only). Keep /llm/offline, KONG_OFFLINE_ROUTE_ENABLED, OPENAI_UPSTREAM_URL, KONG_LLM_*, the OpenAI-compatible adapter, compose Kong.
6. The cross-vendor judge stays OPEN with no candidate named in place of Ollama. Outage behaviour stays terra -> luna -> retrieval-only.
7. state.md: update the live lines and record D40 in one line in its existing style.
8. Change no heading. Change nothing that Ollama does not touch. No reformatting.

limits: another agent edits /Users/keshav/Projects/sage/context/finadvisor/epic/ now: do not touch it. No git commit, no git checkout/stash/restore, no GitHub write, nothing in /Users/keshav/Projects/FinAdvisor.
done-when: the step 1 grep (ignoring architecture-diagram.md) returns only permitted lines (ruling 9); `git -C /Users/keshav/Projects/sage diff c9e7d7c -- context/finadvisor/arch context/finadvisor/library` shows no unrelated change and no changed heading.
reply: files changed, every remaining grep hit with why it is permitted, anything you were unsure of.
