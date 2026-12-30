# Re-plan the chat routes after S-K1 row 2

- type: story, epic: E2, human only: no
- from: E2-T1, `docs/spikes/S-K1.md` (stub upstream; OpenAI behaviour UNVERIFIED)

## Why
`ai-proxy` `llm/v1/chat` does not keep the JSON key order of `response_format`; arch 12.4 needs `sufficient` first.
Recorded fallback: plain Kong service + `request-transformer` that adds the key (D4). `ai-proxy` `route_type: preserve`
also passed, except that it holds the stream back for a body Kong cannot read (below). The re-plan chooses.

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

## Found in review 2 (stub upstream, `E2-T1/review.md` and its history)
- `preserve` holds the whole stream back, with status 200 and no error, when Kong cannot read the request body (over
  about 1.31 MB with both body settings; from 12000 bytes with neither). D4 streams at every size. If `preserve` is
  chosen it needs both settings and a real size cap in front of it.
- Compression: with a gzip upstream the usage plugin logs nothing on `preserve` (Kong always asks for gzip), and on D4
  only when the caller asks for gzip. D4 may set `Accept-Encoding: identity` with `request-transformer` (not run).
- `preserve`, gzip upstream, caller that does not ask for gzip: a non-streamed reply (also embeddings) comes back cut,
  status 200. E2-T5 and E2-T8: send `Accept-Encoding: gzip` and test it.
- D4 with a prefix path forwards sub-paths with Kong's key; arch 6.5 wants 404, so use an exact path.
- On D4 keep `request-transformer` on headers only: a body change would re-encode the JSON.
- D4 holds the key in clear text in the config that the container renders at start: keep that file out of git, logs and
  the image.
