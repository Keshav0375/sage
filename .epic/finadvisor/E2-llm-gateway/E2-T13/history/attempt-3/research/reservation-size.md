# E2-T13 D20: how does a turn's reservation cover its real worst case before each paid call?

Paths under `backend/` are in the worktree `context/.runtime/sde/worktrees/E2-T13`.

## Answer

H6 verdict: **holds, with one part refuted.**

- Holds: body bytes as input tokens is the bound (bytes / 3 is not), and the answer call needs a `top_up` of its full worst case before `turn.start("answering")`.
- Refuted: "0.015 covers embed + 1 rerank" is **not a guarantee**. It holds for a plain or redaction-grown 16 KB question with 2,048-byte chunks. It fails for a 16 KB question of control characters (0.024734) and for chunks over the break-even size. Nothing in the code bounds chunk size.
- Change from H6: the primitive is a module function `worst_case_usd(body)`, not an `LLMGateway` method, so no gateway fake changes.

### Formula

```
W(body) = (N x P_write(model) + M x P_out(model)) / 1,000,000
N = len(json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
M = body.get("max_completion_tokens", 0)      # embeddings: 0
```

`P_write` is the cache-write price, the dearest input price (`src/llm_gateway/prices.py:24-28`).

Limit: an upper bound only if (a) the model tokenizes by byte-level BPE, (b) the tokens the provider adds (chat template, schema rendering, any hidden prompt) are fewer than the body bytes that are not prompt text, (c) `prices.py` is current, (d) the provider honours `max_completion_tokens`.
Hard ceiling of any one call: the transport answers 413 above 1,048,576 bytes (`transport.py:25,293`), so an answer call is at most $1.3167.

### Numbers (measured with the real `build_body`, rerank and embed bodies)

Inputs: policy file **1,606 bytes**, response schema **508 bytes**, output cap 1200 (answer) and 1000 (rerank). `httpx` sent exactly the same byte count in every row. A chunk is 2,048 bytes (ASSUMPTION: 512 tokens x 4). History is 4 turns of user question + 4,800-byte answer (ASSUMPTION: 1200 tokens x 4).

Answer, `gpt-6.1-terra`: `(N x 1.25 + 1200 x 5.00)/1e6`; bytes/3 column: same with `ceil(N/3)`.

| Case | N bytes | USD, bytes | bytes/3 tokens | USD, bytes/3 |
|---|---|---|---|---|
| smallest (1 tiny passage, "q?") | 2,782 | 2,782x1.25+6000 = **0.009478** | 928 | 0.007160 |
| usual (6 passages, 58-byte question, no history) | 15,575 | 19,469+6000 = **0.025469** | 5,192 | 0.012490 |
| largest plain (4 turns of 16 KB, 16 KB question, 6 passages) | 116,889 | 146,111+6000 = **0.152111** | 38,963 | 0.054704 |
| largest, question grown by redaction (16,384 -> 39,784 bytes) | 233,889 | 292,361+6000 = **0.298361** | 77,963 | 0.103454 |
| largest, all control characters (6x in JSON) | 526,489 | 658,111+6000 = **0.664111** | 175,497 | 0.225371 |

Degrade, `gpt-6-luna` (`x0.125 + 600`): usual 0.002547, largest 0.015211, redacted 0.029836, control 0.066411.

Rerank, `gpt-6-luna`, 15 candidates: `(N x 0.125 + 1000 x 0.50)/1e6`. Embed, `text-embedding-3-small`: `N x 0.02/1e6`, 3 attempts.

| Question | rerank N | rerank, bytes | rerank, bytes/3 | embed N | 3 embeds, bytes | 3 embeds, bytes/3 | sum, bytes | left of 0.015 | break-even chunk bytes |
|---|---|---|---|---|---|---|---|---|---|
| usual | 32,021 | 0.004503 | 0.001834 | 123 | 0.000007 | 0.000002 | 0.004510 | +0.010490 | 7,642 |
| 16 KB | 48,347 | 0.006543 | 0.002515 | 16,449 | 0.000987 | 0.000329 | 0.007530 | +0.007470 | 6,031 |
| redacted | 71,747 | 0.009468 | 0.003490 | 39,849 | 0.002391 | 0.000797 | 0.011859 | +0.003141 | 3,723 |
| control chars | 146,651 | 0.018831 | 0.006611 | 98,369 | 0.005902 | 0.001967 | **0.024734** | **-0.009734** | none |

(Embed input over 8,192 tokens is refused by the model, arch 12.3, so the large embed rows are pure upper bounds.)

### Verdict on 0.015, and the least change

Embed alone always fits (max 0.0059). Rerank is the only call that can break the bound, and its real size is known only after retrieval. Least change: in `_reranking`, `top_up` **only the excess** of `rerank + 3 embeds` over 0.015. A normal turn makes no extra DB call and holds nothing extra; the four rows above give excess 0, 0, 0, 0.009734.

### Answer call: full worst case (chosen) against only the difference

"Difference" must be `W_answer + W_rerank + 3 W_embed - reserved`. The plain `W_answer - reserved` is wrong: embed and rerank have already used part of the 0.015.

| | held, full (chosen) | held, difference |
|---|---|---|
| usual question | 0.015 + 0.025469 = **0.040469** | 0.029979 (top_up 0.014979) |
| largest plain | 0.015 + 0.152111 = 0.167111 | 0.159642 |

**Chosen: full.** No amount has to be carried from `_reranking` to `_answering`, the pipeline need not know what the budget stored, and it stays right if `ANSWER_MAX_COMPLETION_TOKENS` raises the base. D20 allows "another method ... if it gives the same guarantee" (`decision.md`, D20); this one gives at least the same.

Effect:
- Normal question: one `top_up` of 0.0255, up to 0.0105 more held than "difference"; `settle` returns it. A dead or failed-settle turn is charged the held amount (arch 09 9.5 "over-counted, never lost"), so 0.040 instead of 0.030.
- $4 tenant, usual question: the model stops answering when `used_usd` is over $3.9595 (99.0% of the budget), against $3.9700 (99.25%). Room for 98 usual turns open at once, against 133. With a largest-plain request the line is $3.833 (95.8%).

### Why bytes >= tokens, and what it does not cover

OpenAI's BPE starts with one part per byte and only merges neighbours, so tokens <= bytes (tiktoken `_educational.py`, `parts = [bytes([b]) for b in input]`). JSON escaping only makes the body longer than the text the model reads, so the bound holds through both encodings of the rerank body.

Not covered by the tiktoken proof:
- Chat template tokens. The cookbook uses 3 per message plus reply priming, and warns it "may change from model to model". Here at most 10 messages (about 33 tokens) against about 650 wrapper bytes in the smallest body (2,782 - 1,606 - 508 - text).
- Schema and structured-output tokens. OpenAI: "Message structure, tools, schemas, images, and files can affect the full input count." The 508 schema bytes are counted in N; how the provider renders them is UNCONFIRMED.
- Any hidden provider prompt, and whether `gpt-6.x` / `gpt-6-luna` use byte-level BPE at all: UNCONFIRMED (check `usage.prompt_tokens <= N` in E9-T1).
- Output is bounded by the parameter, not by bytes: "An upper bound for the number of tokens that can be generated for a completion, including visible output tokens and" reasoning tokens.

### Edit points

`src/llm_gateway/meter.py`, after `cost_usd` (line 51), add (`import json`, `Any`):

```python
def worst_case_usd(body: dict[str, Any]) -> Decimal:
    """Upper bound of one call: a token is at least one byte, all input at the cache-write price."""
    size = len(json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode())
    return cost_usd("openai", body["model"], size, 0, size, body.get("max_completion_tokens", 0))
```

`src/llm_gateway/budget.py`, near line 16: `RESERVE_MIN_USD = Decimal("0.015")`; `reserve` (E2-T13) and the pipeline both use it.

`src/llm_gateway/gateway.py:102-117`: keep `_top_up(self, request, body) -> bool`; lines 105-113 become `return await self._budget.top_up(request.tenant_id, request.turn_id, worst_case_usd(body))`. Drop `import json` (line 7) and the `cost_usd` import (line 17).

`src/retrieval/rerank.py:114-134`: move the body into `def rerank_body(query: str, docs: list[str], settings: Settings) -> dict[str, Any]`; `rerank` calls it. `retrieval` gains no import.

`src/chat_pipeline/pipeline.py`, `_answering`: insert between line 652 (`turn.documents = ...`) and line 653 (`turn.start("answering")`):

```python
    amount = worst_case_usd(build_body(request, settings))
    if not await turn.deps.budget.top_up(principal.tenant_id, turn.turn_id, amount):
        turn.skip("answering", "verifying")
        _passages_only(turn, sources)
        return
```

`pipeline.py`, `_reranking`: insert between line 572 (`assert turn.question is not None`) and line 573 (`turn.start("reranking")`):

```python
    settings = turn.deps.settings
    docs = [p.text for p in passages[: settings.rerank_candidates]]
    embed = {"model": settings.embed_model, "input": [turn.question], "dimensions": settings.embed_dim}
    excess = (
        worst_case_usd(rerank_body(turn.question, docs, settings))
        + settings.embed_max_attempts * worst_case_usd(embed)
        - RESERVE_MIN_USD
    )
    if excess > 0 and not await turn.deps.budget.top_up(
        turn.principal.tenant_id, turn.turn_id, excess
    ):
        turn.cache_key = None
        turn.skip("reranking")
        return passages, False
```

`_reserve` (lines 450-457) does not change: `turn_amount_usd` = 0.014725 and `reserve` stores `max(it, 0.015)`.

Contract for the new `Budget.top_up` (budget.py part): a database error returns False and never raises, as for `reserve`.

### What a refused top_up shows

Answer refused (no error, the same look as a refused reserve):

`status` checking, searching, reranking (start, done) -> `meta` -> `status` deciding start, done (`answer: true`, sources) -> `status` answering **skipped** (`duration_ms` 0) -> `status` verifying **skipped** -> `degraded {"reason": "retrieval_only"}` -> (`delta`, `citation`) per passage, at most 6, the stored passage text -> `done {"finish_reason": "retrieval_only"}`.

The message is saved `complete` with `model` NULL, so it is left out of history (`store.py:62`); it is not cached (`_passages_only` clears `cache_key`); `settle` charges what embed and rerank cost.

Rerank excess refused: `status` reranking **skipped**, then `meta`, `deciding`; unscored passages go to the gate, so with `SIMILARITY_FLOOR` unset the same passages-only tail follows (`gate.py:97-99`). With the floor set and met, the answer call asks for its own `top_up`.

`docs/contracts/sse-events.json` already allows all of it: `status.state` has `skipped`, `degraded.reason` and `done.finish_reason` have `retrieval_only`. No contract change. No answering `start` is sent, which matches "a stage that never ran sends one `skipped` and no `start`" (`decision.md`, E2-T11 research).

A refused **retry** stays as today: `error UNAVAILABLE` (`test_retry_top_up.py:48-52`).

### Interface for E2-T12

In `gateway.py`, the method that exists, signature unchanged:

```python
async def _top_up(self, request: GatewayRequest, body: dict[str, Any]) -> bool
```

```python
fallback = request.model_copy(update={"role": "degrade", "model": self._settings.degrade_model})
body = build_body(fallback, self._settings)
if not await self._top_up(fallback, body):
    yield DegradedEvent(reason="retrieval_only")
    yield DoneEvent(stop_reason="retrieval_only")
    return
```

The amount is luna's full worst case, as the E2-T12 ticket asks ("input tokens at the cache-write price plus `max_completion_tokens` at the output price"). The pipeline already turns those two events into passages only (`pipeline.py:683-688`).

## Evidence

- `src/llm_gateway/gateway.py:109-110`: "shortcut: bytes / 3 as in transport.py, not a true bound; check in E9-T1." / `tokens = (len(encoded) + 2) // 3`.
- `src/llm_gateway/budget.py:15-16,49-59`: `TURN_INPUT_TOKENS = 6100`, `RERANK_COST_USD = Decimal("0.0011")`; embed is not in the amount.
- `src/chat_pipeline/pipeline.py:408-413`: reserve runs before retrieval, so passage bytes are unknown at reserve.
- `src/retrieval/rerank.py:114-134`: rerank body; candidates are a JSON string inside the JSON body.
- `src/retrieval/retriever.py:82`: `coalesce(parent.content, ranked.content) AS text` (a passage may be the parent chunk).
- `migrations/versions/0002_v3_schema.py:107`: `content text NOT NULL`, no length check. No ingest code exists yet.
- `context/finadvisor/arch/deep-dive/05-data-model-and-storage.md:36`: "chunk <= 512 tokens (D12)". E4-T2 AC: "every chunk has <= 512 tokens". A token count is not a byte bound.
- `src/config.py:213` `REQUEST_MAX_BYTES` 16384; `src/pii/fallback.py:24-42` replaces matches with longer labels (measured 2.43x for `a@b.co `).
- arch `deep-dive/09-observability.md#95-spend-control`: "No paid call without a reservation." "`:r` = the larger of $0.015 and the worst case computed for this request." "If the top-up is refused, that extra call is skipped."
- `backend/tests/chat_pipeline/test_steps.py:171-194`: existing rows with the same skipped tail.
- Probe: `E2-T13/research/probe/size/{measure.py,run.sh,measure.out}` (run with the FinAdvisor clone's venv and `PYTHONPATH` on the worktree; dummy env; no network).
- https://github.com/openai/tiktoken/blob/main/tiktoken/_educational.py (Context7 `/openai/tiktoken`, read 2026-12-31)
- https://developers.openai.com/cookbook/examples/how_to_count_tokens_with_tiktoken (read 2026-12-31): `tokens_per_message = 3`; "Note that the exact way that tokens are counted from messages may change from model to model."
- https://help.openai.com/en/articles/4936856-understanding-counting-tokens (read 2026-12-31)
- https://developers.openai.com/api/reference/cli/resources/chat/index.md (read 2026-12-31): `max_completion_tokens`.

## For the plan

Files: `llm_gateway/meter.py`, `llm_gateway/budget.py`, `llm_gateway/gateway.py`, `retrieval/rerank.py`, `chat_pipeline/pipeline.py` (imports `build_body`, `worst_case_usd`, `RESERVE_MIN_USD`, `rerank_body`).

Merged tests that change:

| File:line | Now | New |
|---|---|---|
| `tests/llm_gateway/test_retry_top_up.py:59` | `tokens = (len(sent[0].content) + 2) // 3` | `tokens = len(sent[0].content)` |
| `tests/chat_pipeline/support.py:375-390` `FakeBudget` | `top_up` always True, amount not kept | flag to refuse `top_up`; keep the amounts |
| `tests/chat_pipeline/test_steps.py:150-215` `ROWS` | no row for it | add "answer top_up refused": `ran("checking","searching","reranking")`, `meta`, `ran("deciding")`, answering skipped, verifying skipped, `*PASSAGES_ONLY_TAIL`; `deciding` facts `answer` is True |

Unchanged: `test_budget.py:18` (0.014725), `test_budget_calls.py` (checks membership and order of `reserve`, not the full call list), `FakeGateway` and its subclasses.

New tests: answer top_up amount equals `worst_case_usd` of the body sent to Kong; a 16 KB control-character question with 15 large passages asks a rerank excess, and refused means no rerank request.

Traps:
- D9 limits: a chat test with a real budget needs room for 0.015 + the answer worst case (about 0.04), or it gets passages only.
- `top_up` must get the body that is sent. Build it with `build_body` from the same `request` object given to `stream`.
- Removing `AlwaysAllowBudget` (ticket) touches many tests (`tests/llm_gateway/support.py:261-265`, `test_retry_top_up.py:22`, `test_budget.py:9-29`); that is the budget part's list, not D20's.
- `transport.py:232-234` still writes the `estimated` ledger row at bytes / 3. After settle that row, not the reservation, is what the tenant pays, so an interrupted stream can be under-counted. It is not the reservation (outside D20). Recommended in the same PR: `tokens_in = len(request.content)`, and `tests/llm_gateway/test_transport_ledger.py:109-111` `bound()` returns `len(sent.content)`. That row then equals the amount topped up.

## Decisions

1. Bound: body bytes as input tokens at the cache-write price plus the output cap, one function for answer, retry, rerank, embed and fallback.
2. Answer call: `top_up` the full worst case in `_answering`; the 0.015 base pays embed and rerank.
3. Rerank: `top_up` only the excess over 0.015, so normal turns are unchanged. Rejected: a bigger flat base (no constant is safe without a chunk byte limit); a `CHECK` on chunk bytes plus rejecting control characters (changes the E4 ingest contract).
4. The pipeline calls `budget.top_up`, not a new gateway method.

## Unverified

- Tokenizer of `gpt-6.1-terra`, `gpt-6-luna`, `text-embedding-3-small` as served, and hidden or schema tokens: not measured (no OpenAI key).
- Chunk size 2,048 bytes and history answer 4,800 bytes are assumptions. The code does not need them: it measures the real bytes. Only the table does.
- The embed-always-fits claim holds while `REQUEST_MAX_BYTES` is at most about 40,000 (6 bytes per input byte, 3 attempts). The `_reranking` check counts embeds, but no check runs before the embed itself.
- Nothing was run beyond the measurement script; the proposed code is not tested.
- Side effect: a first probe attempt (`poetry run`) created an empty `backend/.venv` in the worktree. It is git-ignored (`.gitignore:17`) and was not removed.
