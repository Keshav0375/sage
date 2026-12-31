verdict: FAIL cache-hit-verifier-input
sha: 1622d86b08928ace29048b39b1056befc4c14bb1

Paths below are relative to the worktree. No blocker: no unchecked model text reached a client, the cache or the resume stream under the default hooks, and no paid call happened before or without `reserve`.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/chat_pipeline/pipeline.py:498-523 | On a cache hit the verifier does not get what it gets live. `GatewayPassage.text` is the child chunk's `content`, while live it is the parent text (`retriever.py` `coalesce(parent.content, ranked.content)`). `doc_version` (passage and `CitationEvent`) is the stored `as_of` version, not the passage's; the ticket says "The verifier input keeps the passage's". The parent is never re-read (`CitedChunk.parent_id` is ignored), yet `cited_text`, a slice of the parent text, is sent from the cache. | Stub: passage = parent text "Parent intro says the cap is 10. Child: q one applies.", child = "Child: q one applies.", quote "the cap is 10". Live hook saw the parent text and passage version `aaaa...`; hit hook saw `'Child: q one applies.'` and version `13a091d4-...` (the `as_of` one). Events were equal under the default hook (`cit start=18`). A check of the quote against `retrieved` (E6-T1) would pass live and drop on the hit; the next row shows the result (`refusal UNVERIFIED`, 0 gateway calls). E6-T1's ticket does not mention parents, and the two follow-ups that research.md (line 321) assigns to the executor for exactly this are not in `follow-ups/`. | In `_lookup`, call `cited_chunks` again for the non-null `parent_id`s (same SQL; None = miss) and use the parent content as `text`; keep the passage's `doc_version` in the cached citation entry (strip it before `Citation.model_validate`) and use it for `retrieved` and `CitationEvent`. If deferred to E6-T1 instead, file the two follow-ups now. |
| note | backend/src/chat_pipeline/pipeline.py:538-541 | A stored sentence that fails the re-check is dropped like a live one; a hit never turns into a miss. | Hit + hook that fails every sentence: `meta, refusal UNVERIFIED, done refusal`, gateway not called, entry stays, so the same question is refused until the TTL ends. Only a stricter hook or the row above can cause it (research.md ASSUMPTION). | E6-T1: treat any failed stored sentence as a miss. |
| note | backend/src/chat_pipeline/pipeline.py:527,695 | `hit.payloads.__getitem__` needs the hook to return the same `CitationEvent` values it got; the live `payload_of` needs only `source`. | An E6 hook that returns an edited citation (e.g. normalised quote) would raise KeyError on a hit only: `error UNAVAILABLE`. Read, not run. | State in E6-T1: kept citations are a subset, unchanged. |
| note | backend/src/llm_gateway/parser.py (`_item`, unchanged) | A citation with a label that was not sent is removed before the hook, so `unknown_source` in `verify_sentence` cannot happen and the sentence is not counted as dropped if another citation is good. | Sent S1,S2; model cites S1 and S5: `delta0('Mix.') cit(q one) done stop`, no `verification: partial`, cached. S6 alone: `refusal UNVERIFIED`. S9: `error MALFORMED_OUTPUT`. E2-T6 design. | None here; E6-T1 should know. |
| note | backend/src/chat_pipeline/pipeline.py:635,650-653 | The message keeps `model = ANSWER_MODEL` after `degraded answer_model_unavailable`. | E2-T12 seam: a luna answer would be stored (and counted in history) as terra. Not reachable today. | E2-T12 sets `turn.model` on that event. |
| note | backend/src/chat_pipeline/pipeline.py:461-469 | A hit cancels the embed request in flight; the transport records the ledger only after a response, so that paid call has no row. | Hit with the embed reply delayed 0.2 s: Kong got `['embeddings']`, ledger rows `[]`. Cents-level at most (embedding only); the ticket orders the cancel. Same transport gap for any call cancelled before headers (E2-T7 code, not run for the answer call). | E2-T13: account for cancelled calls (record an estimated row). |
| note | backend/src/llm_gateway/budget.py:13,52-59 | The reserved amount (6,100 input tokens, ticket ASSUMPTION) is not the worst case: history (4 turns) and questions up to 16 KB are unbounded by it. | 4 history turns of 16 KB plus a 16 KB question: answer body 147,011 bytes, about 36k tokens, reserved `0.014725`. The retry top-up is computed from the body and is right. | E2-T13: size the reservation from the request, or cap history. |

## Each path that yields text
| path | verify hook | right or wrong |
|---|---|---|
| live answer (`_answering` -> `_release`) | runs on every sentence before `delta`/`citation` | right; model refusal channel and `sufficient=false` release nothing |
| cache hit (`_lookup` -> `_cached` -> `_release`) | runs on every stored sentence, after the chunk re-read under RLS; unreadable chunk = miss (probe: `cited_chunks` None -> full turn, 1 gateway call) | runs, as it must; its inputs are wrong (first row) |
| passages only, gate `retrieval_only` | not run | right: stored source text, no model text (ticket). No gateway call |
| passages only, `reserve` refused | not run | right: same; Kong calls `[]`, ledger `[]` |
| passages only, from the gateway | not run | right: `_passages_only` sends stored passages; the gateway sends no text in this mode |
| replay from Postgres (`store.replay`, `read_turn` fallback) | not run | right: rebuilds only events already released by `_release`, of `complete`/`refused` turns. It does not re-read chunks; the reader is the turn's owner |
| resume from Valkey (`read_turn`) | not run | right: the stream is written only by `emit`, after release. A gap, silence or lost stream goes to the Postgres replay, else a retryable error (existing `test_turn_stream.py` passed) |

## Checked and fine
- One way out: `git grep` for `api.openai.com|anthropic|voyage|OPENAI_API_KEY` in `backend/src` and a grep of the added lines for model ids: no hit.
- Adversarial output, real `LLMGateway` + `KongTransport` + parser over `MockTransport`:
  - no citation only, unknown label S6, 3 of 4 dropped, `done` with no sentence: `refusal UNVERIFIED`, message `refused`, no cache. In 3 of 4, the one good sentence was already sent (streaming design).
  - exactly half dropped: `done stop verification=partial`, no cache.
  - `sufficient=false` (with and without sentences): `refusal INSUFFICIENT_CONTEXT`. Model refusal channel: `refusal POLICY`.
  - cut at the token limit after one sentence: `done length partial`, no cache; with no sentence: `refusal UNVERIFIED`.
  - altered quote "The fee is 9999.": released, `start`/`cited_text` null, cached. Expected until E6-T1 (quote check is out of scope).
  - extra key, wrong key order, cut JSON: `error MALFORMED_OUTPUT`; a sentence released before the cut stays, message `interrupted`, no cache.
- NUL and lone surrogate (`\ud800`), in a sentence and in a quote, alone and after a good sentence, on real Postgres and Valkey (8 cases): `error MALFORMED_OUTPUT`; assistant row saved `failed` (alone) or `interrupted` with `'Alpha.'`; seq 0 `failed`, never `running`.
- Calls per path (Kong calls / budget):
  - live: embeddings, aux, answer / reserve, settle.
  - cache hit: embed started and cancelled, no rerank, no answer / reserve, settle.
  - rerank 429, floor unset: embeddings, aux / reserve, settle; passages only.
  - answer 500: embeddings, aux, answer, answer / reserve, one top_up, settle; `error UNAVAILABLE`.
  - refused reserve: none. With a cached entry: the cached answer, no embed.
  - `llm_egress_ack` false: none; no reserve, settle once (decision.md); `refusal POLICY`.
- Amounts by hand: 6100 x 1.25 + 1200 x 5.00 per million = 0.013625, + 0.0011 = `0.014725`, equals `turn_amount_usd`. Top-up for a 2,773-byte body: 925 tokens x 1.25 + 1200 x 5 = `0.00715625`, equals the recorded `top_up`.
- Cache key: changing question, tenant, tier, jurisdictions, acl_version, either epoch, as_of, embed_gen, prompt_version or model each changes the key. The public tenant row is readable under the `tenants_select` policy (`0003`), and `test_chat.py::test_cache_key_and_sources` passed.
- No cache write: history, other `embed_gen`, degraded retrieval, partial, `degraded` event, refusal, passages only, `length`, error.
- Gate: similarity None or floor None -> `retrieval_only`; equal -> `DEGRADED` (answers); below and NaN -> `LOW_CONFIDENCE`; partly scored -> `LOW_CONFIDENCE`.
- More than six passages: 9 in, S1..S6 in rerank order sent; refused reserve sends 6 passages only. Top passage with no `source_meta` row: dropped, labels restart at S1, no error.
- Request: system, history of 4 turns (roles alternate), then the sources and question; `as_of`, jurisdiction, `max_completion_tokens` 1200, `static_policy_v1`. History SQL takes complete model answers only (read; not run by me).
- Prompt file and cassettes unchanged; `prompt_version` is in the key. No rerank model or threshold change. `SSE_PING_S` 15, `TURN_DEADLINE_S` 60 match the ticket.
- `tests/chat_pipeline`, `tests/llm_gateway`, `test_gate.py`, `test_chat_route.py` on a `git archive` copy: 280 passed.
- Worktree `git status --porcelain` empty at the end. My compose project `fa-e2t11-rev-ai` (containers, volumes, network, migrate image) is removed.

## Not checked
- Model quality, latency, real OpenAI and Kong behaviour: no live or paid call. UNVERIFIED, stub only.
- The rest of `test_chat.py` and the full integration suite: I ran my probe and `test_cache_key_and_sources` only.
- A deadline cancel that lands inside the embed or rerank call while the connection close also fails (research.md line 321 says the cancel can be swallowed): not reproduced. That follow-up is also not filed.
- Code, security and database lenses: other parts.
