# Re-plan the chat routes after S-K1 row 2

- type: story, epic: E2, human only: no
- from: E2-T1, `docs/spikes/S-K1.md` (stub upstream; OpenAI behaviour UNVERIFIED)

## Why
`ai-proxy` `llm/v1/chat` does not keep the JSON key order of `response_format`; arch 12.4 needs `sufficient` first.
Recorded fallback: plain Kong service + `request-transformer` that adds the key (D4). `ai-proxy` `route_type: preserve`
also passed every measured point. The re-plan chooses.

## Tickets to change
- E2-T5: route table (`/llm/answer`, `/llm/degrade`; `/llm/aux` and `/llm/offline` use the same route type), its
  `ai-proxy` tests, and a size cap on `/llm/embeddings` (and on the chat routes) that does not rely on
  `max_request_body_size`. No cap option was measured.
- E2-T2: `kong-live.yml` must use the chosen chat route.
- E2-T6: the model is not pinned by D4; `preserve` refuses another model only in a small body. The gateway must send
  the model itself.
- E2-T15: keep the tail buffer in `body_filter`; a plain or `preserve` route forwards the upstream chunks.

## ADR-054 addendum
Paste `## ADR-054 addendum` of `docs/spikes/S-K1.md` into the sage decision log.
