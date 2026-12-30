# E2-T11 How the question text becomes passages S1..S6 and the citation payload

`B` = `/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T11/backend`.
Read, not run: I had no shell, so no SQL or test in this file was executed.

## Answer

Flow, with the sessions it needs:

1. Guard, no DB: reject a lone surrogate, then over 16 KB, then redact.
2. Session A: `Retriever.retrieve` (embed first, then SQL). Close it.
3. No session: `rerank_passages`, then `gate(..., similarity=top_similarity, floor=...)`.
4. Session B: one `source_meta` SQL for the kept passages. Close it.
5. Label `[:6]` as S1..S6, build the payload, find quote offsets with a shared normalizer.

Code changes outside `chat_pipeline`: `interfaces.py`, `retriever.py`, `gate.py`, `config.py`, a new small normalizer module, `test_gate.py`, `test_rerank.py`.

## (a) `embed_gen` and `top_similarity`

Today:
- `B/src/retrieval/retriever.py:42` `embedding <=> CAST(CAST(:embedding AS text) AS halfvec) AS distance` (cosine distance).
- It is lost at `:38-39`: the outer select of `dense` keeps only `row_number() ... AS r`.
- `:78-80` returns `chunk_id, doc_version, section_path, text, parent_id, rrf`.
- `:122-123` `gen, model_id = result.one()`; `gen` is not returned (`:148`).
- `B/src/retrieval/interfaces.py:32-36` `RetrievalResult` has `passages`, `degraded`, `extra="forbid"`, frozen.

Design:

```python
# interfaces.py
    embed_gen: int | None = None
    top_similarity: float | None = None  # 1 - smallest cosine distance of the dense leg
```

```python
# retriever.py
# _DENSE line 39 becomes:  row_number() OVER (ORDER BY distance, tenant_id, id) AS r, distance
_LEG = "tenant_id, id, parent_id, version_last_id, section_path, content, r"
union = " UNION ALL ".join(f"SELECT {_LEG} FROM {name}" for name in legs)   # line 95
# _MERGE final select gains:  , {distance} AS dense_distance
distance = "(SELECT CAST(min(distance) AS float8) FROM dense)" if dense else "CAST(NULL AS float8)"
```

```python
# retrieve(), replaces lines 147-148
passages, distance = [], None
for row in rows:
    data = dict(row._mapping)
    distance = data.pop("dense_distance")   # Passage is extra="forbid"
    passages.append(Passage(**data, retrieval_degraded=degraded))
return RetrievalResult(passages=passages, degraded=degraded, embed_gen=int(gen),
                       top_similarity=None if distance is None else 1.0 - distance)
```

Why a scalar subquery over `dense` and not a column grouped in `ranked`: the best vector hit can be cut by `LIMIT :candidates` (`:76`). `min`, not the row with `r = 1`, because the scan runs with `relaxed_order` (`:159`). A CTE referenced more than once is not folded into the parent (PostgreSQL 17 docs, https://www.postgresql.org/docs/17/queries-with.html: folding happens by default "if the parent query references the `WITH` query just once, but not if it references the `WITH` query more than once"). The inner `ORDER BY ... LIMIT` (`:46-47`) does not change, and the EXPLAIN check at `B/tests/integration/test_retrieval_sql.py:170-181` proves the HNSW index is still used.

`top_similarity` is `None` when: no vector (embed failed or model mismatch, `:120-127`), dense timeout (`:139-146`), or no passage at all.

Guards:
- `passage.v1.json` and `test_passage_schema.py` do not break: the field is on `RetrievalResult`; the test compares `Passage.model_json_schema()` only (`B/tests/unit/test_passage_schema.py:34`).
- `test_retrieval_static.py` does not break: no new read of `chunks` (`:12` regex, `:32` `reads >= 3`).

Test (no new test function, so `test_service_gate.py:44` stays 18): add to `test_retrieval_sql.py::test_as_of_hard_filter` `old.embed_gen == 2` and `old.top_similarity == approx(1.0)`; add to `::test_degrades_to_fts_only` `down.top_similarity is None` and `late.top_similarity is None`.

## (b) `gate`

Today, `B/src/retrieval/gate.py`:
- `:26-32` `GateDecision(answer: bool, reason: Literal["OK","LOW_CONFIDENCE","DEGRADED"], score, gap)`.
- `:70` `decide(passages, score_min, gap_min)`; `:72-73` empty refuses; `:75-78` no score answers `DEGRADED`; `:79-80` partly scored refuses.
- `:89-91` `gate(passages, config=None)`.

Callers: none in `src/`. `B/scripts/fit_gate.py:90,104` call `decide` (not `gate`). Tests: `test_gate.py`, `test_rerank.py:425-427`. `test_fit_gate.py:10` imports only `load_config`; `check_gate_committed.py:17` imports only `THRESHOLDS_PATH, load_config`.

Design (the no-score branch sits in `gate`, so `decide` does not change):

```python
# :30
reason: Literal["OK", "LOW_CONFIDENCE", "DEGRADED", "retrieval_only"]

def gate(passages: Sequence[Passage], config: GateConfig | None = None, *,
         similarity: float | None = None, floor: float | None = None) -> GateDecision:
    if passages and all(p.rerank_score is None for p in passages):
        if floor is None or similarity is None:
            return GateDecision(answer=False, reason="retrieval_only", score=None, gap=None)
        answer = similarity >= floor  # written so that NaN refuses
        return GateDecision(answer=answer, reason="DEGRADED" if answer else "LOW_CONFIDENCE",
                            score=None, gap=None)
    config = config or default_config()
    return decide(passages, config.GATE_SCORE_MIN, config.GATE_GAP_MIN)
```

Setting (`config.py` after `:144`): `similarity_floor: float | None = _env("SIMILARITY_FLOOR", default=None, ge=-1, le=1)`. Follow the `GATE_*` pattern: `# SIMILARITY_FLOOR=` commented at `.env.example:91`, `SIMILARITY_FLOOR:` after `docker-compose.yml:33`.

Must not change: `decide`, empty refuses, partly scored refuses, `GateConfig`, `load_config`, `gate_thresholds.json`, `fit_gate.py`.

What `test_gate.py` pins today: `:49-56` answer/refuse by score and gap; `:59-75` boundaries (NaN refuses, one passage has gap 0); `:78-81` empty refuses, **7 unscored answers `DEGRADED`**; `:84-97` partly scored refuses; `:100-188` file, env, release checks.

Breaks, with edit:
1. `test_gate.py:80-81` -> expect `GateDecision(answer=False, reason="retrieval_only", score=None, gap=None)`.
2. `test_rerank.py:427-428` (`test_gate_accepts_both_result_kinds`) -> expect `(False, "retrieval_only")`. **The ticket does not list this file.**

Test: `backend/tests/unit/test_gate.py::test_retrieval_only_branch` (floor None; similarity None; below; equal; above; NaN; partly scored with a floor still refuses).

## (c) `rerank_passages`

- `B/src/retrieval/rerank.py:102-107` `LunaRerankClient(transport: KongPost, settings)`; `async rerank(query: str, docs: list[str]) -> list[tuple[int, float]]`; raises `RerankUnavailable` (`:152`); no retry; `RERANK_TIMEOUT_MS` (`:135`).
- `:53-57` `RerankResult(passages, degraded)`.
- `:155-157` `async rerank_passages(query, passages, client, settings) -> RerankResult`.
- `:166-171` no score: `degraded=True`, `passages[:rerank_top_n]` in RRF order, each `rerank_score=None`, `retrieval_degraded=True`. One warning `retrieval_degraded reason=rerank_unavailable error=<status or class>`.
- `:173-175` success: best `rerank_top_n` of `passages[:rerank_candidates]`, all scored, `degraded=False`.

A partly scored result cannot come from this code: `_scores` returns `None` unless every candidate has a score (`:97-98`). Only a fake can make one, and `decide` refuses it. `CancelledError` and programming errors are not caught (`test_rerank.py:354`).

Pipeline use: `meta.retrieval_degraded = result.degraded or reranked.degraded`; `reranking.facts.scored` = count of non-None scores.

Trap: `RERANK_TOP_N` allows up to 100 (`config.py:140`), but labels stop at S6 and `GatewayRequest.passages` has `max_length=6` (`B/src/llm_gateway/types.py:59,75`). Use `kept[:6]` in the pipeline.

Test: `backend/tests/chat_pipeline/test_gate_branch.py::test_similarity_floor` (fake reranker with all-None scores). Add `test_retrieval_only.py::test_at_most_six_sources` (`RERANK_TOP_N=7`). Existing `test_rerank.py:322` pins the fallback.

## (d) Passages only, no paid call

```python
class _NoEmbed:  # budget refused: no paid call
    async def embed(self, texts: list[str]) -> list[list[float]]:
        raise EmbedUnavailable("budget refused")
```

`Retriever(session, _NoEmbed(), settings)`: `retriever.py:120-121` sets no vector -> `:144-146` `_read(dense=False, any_word=True)` -> `_ANY_WORD` OR words (`:56-58`), one leg so RRF `1/(rrf_k + r)` keeps the `ts_rank` order, `RETRIEVAL_CANDIDATE_LIMIT` rows. `degraded=True`, `top_similarity=None`.

Then skip rerank and call the same `gate`: all scores are None and similarity is None, so it returns `retrieval_only`. Empty result -> `LOW_CONFIDENCE` -> `refusal NO_FIRM_DOCUMENTATION`. No extra branch is needed. Take `passages[:min(settings.rerank_top_n, 6)]`.

A question with no words returns no rows (`test_retrieval_sql.py:252-253`).

Test: `backend/tests/chat_pipeline/test_retrieval_only.py::test_passages_only` (ticket). Retriever behaviour is already pinned by `test_retrieval_sql.py::test_or_words_without_vector`.

## (e) Transactions and errors

- The retriever never commits or closes. It uses the caller's session (`retriever.py:106-111`). The transaction autobegins at `:122` and **stays open after `retrieve` returns**. `_read` only rolls back its savepoint (`:155,166`).
- Embed runs at `:118`, before the first statement, so no transaction spans the embed call if the session is fresh.

So:

```python
async with app.state.db() as session:          # src/db/session.py:20
    scope_session(session, principal)          # src/auth/principal.py:139
    result = await Retriever(session, embedder, settings).retrieve(principal, question, as_of)
# closed: rolled back, connection back in the pool. Only now rerank and stream.
```

- Do not use `get_principal_session` (`principal.py:155-161`) in the chat route: it holds the session for the life of the request.
- A cache refetch needs its own session; it runs while retrieval is still on another one.
- On cache hit cancel the retrieval task and await it. `AsyncSession.__aexit__` shields `close()` (SQLAlchemy 2.0.49, `sqlalchemy/ext/asyncio/session.py:1069-1071`).

Both legs time out: dense raises 57014, caught at `:139-142`; the FTS read at `:146` raises `sqlalchemy.exc.DBAPIError` with `exc.orig.sqlstate == "57014"`, not caught (`test_retrieval_sql.py:289-302`). The same error comes when the only leg (no vector) times out. `EmbedDimMismatch` is also not caught.

Database down (SQLAlchemy 2.0.49, asyncpg 0.31.0):

| Case | What reaches the caller | Evidence |
|---|---|---|
| connect refused or timed out | raw `OSError` / `TimeoutError`, not wrapped | `dialects/postgresql/asyncpg.py:953-958` no translation; `engine/base.py:2395` wraps only dbapi `Error` |
| server refuses the login or is starting | raw `asyncpg.PostgresError` | same lines |
| connection lost in a statement | `DBAPIError` | `asyncpg.py:781-797`, `base.py:2278-2295` |
| pool exhausted | `sqlalchemy.exc.TimeoutError` (a `SQLAlchemyError`) | UNVERIFIED (library source not opened) |

Design: `DB_ERRORS = (SQLAlchemyError, OSError, asyncpg.PostgresError, asyncpg.InterfaceError)` -> `503 UNAVAILABLE` before the stream, `error UNAVAILABLE` after. Log `type(exc).__name__` only.

Two consequences:
- `status checking start` goes out before retrieval, so a retrieval timeout is always in-stream `error UNAVAILABLE`. A 503 can only come from work done before the response starts (seq 0 insert, conversation).
- `get_principal` reads the DB before the route runs (`principal.py:122,94`). With a cold principal cache and the DB down, the raw `OSError` goes to `main.py:151-163` and answers **500**, not 503. The API part must map it, or `test_db_down` must say which call fails.

Test: `backend/tests/integration/test_chat.py::test_db_down` (ticket); `test_retrieval_sql.py::test_both_legs_time_out` exists. `chat_pipeline/test_turn_limits.py::test_deadline_and_no_held_connection` pins zero checked-out connections during the stream.

## (f) `EmbedUnavailable`, surrogates, 16 KB

Raised: `B/src/retrieval/embeddings.py:137` (deadline), `:155` (documents), `:190` (`HTTP <n>` or a class name), `:193,199,205` (`unexpected response`). Caught: only `retriever.py:120`. The text "holds a status or a class name only" (`embeddings.py:5`). No cause is chained (raised outside `except`, or `from None`), so `type(exc.__cause__)` is None and the exception's own class name says nothing.

Design, `retriever.py:120-121`, same pattern as `rerank.py:168`:

```python
except EmbedUnavailable as exc:
    # The text is a status or a class name only (embeddings.py:5).
    log.warning("retrieval_degraded", reason="embed_unavailable", error=str(exc))
```

Test: extend `test_retrieval_sql.py::test_degrades_to_fts_only` with `capture_logs` (as `:278-286` does): `error == "down"`.

Lone surrogate, what fails today:
1. `retriever.py:115` removes only NUL.
2. Embed: httpx 0.28.1 `_content.py:177-179` `json_dumps(..., ensure_ascii=False).encode("utf-8")` raises `UnicodeEncodeError` -> caught at `embeddings.py:185-187` -> silent degrade.
3. FTS bind at `retriever.py:146` fails: asyncpg `DataError` (seen with plain asyncpg, `E2-T8/research/review-ai.md:9`). Its message holds up to 40 characters of the argument (`asyncpg/protocol/prepared_stmt.pyx:200-207`), so `hide_parameters=True` (`db/session.py:13`) does not hide the question. This is one more reason never to log `str(exc)`.

Refuse in stage 1, before redact, hash, cache key or embed:

```python
MAX_QUESTION_BYTES = 16_384  # safety limit, not a tunable
try:
    size = len(message.encode("utf-8"))
except UnicodeEncodeError:
    ...  # 422 INVALID_INPUT, fixed message (ASSUMPTION, see Decisions)
if size > MAX_QUESTION_BYTES:
    ...  # 413 INPUT_TOO_LONG
```

Do not put this in a Pydantic validator: FastAPI's default 422 body echoes the input (UNVERIFIED for this version; the envelope is wanted anyway).

16 KB and the stack limit: OR cast works to 14,531 lexemes and fails at 14,625; 16,384 bytes give at most about 12,288 (run in `E2-T8/research-check.md`). The cap holds. No other body limit exists in the repo yet (`retriever.py:55` names E2-T16), so this ticket's check is the only guard. Measure bytes, not characters. Not measured: whether an OR search of 12,000 words stays inside `RETRIEVAL_TIMEOUT_MS=400`; if not, it is a 503 path.

Test: `backend/tests/chat_pipeline/test_turn_limits.py::test_question_limits` (surrogate posted as raw JSON `"a\ud800"`; 16,384 bytes passes, 16,385 gives 413; no embed call in both refusals).

## (g) One SQL join for title, licence, document and version

Real names (`B/migrations/versions/0002_v3_schema.py`): `documents(tenant_id, id, title, licence_class)` `:60-74`, both NOT NULL `:65,69`; `document_versions(tenant_id, version_id, doc_id, valid_range, system_range, status)` `:75-93`; `chunks(tenant_id, id, document_id, version_last_id, valid_range, system_range)` `:97-131`.

Put it in `src/retrieval/retriever.py`, so the static guard covers it:

```sql
SELECT p.chunk_id, p.passage_version, c.document_id, d.title, d.licence_class,
       coalesce(v.version_id, p.passage_version) AS doc_version
FROM unnest(CAST(:chunk_ids AS uuid[]), CAST(:versions AS uuid[])) AS p(chunk_id, passage_version)
JOIN (
  SELECT tenant_id, id, version_last_id, document_id FROM chunks
  WHERE valid_range @> CAST(:as_of AS date) AND upper_inf(system_range)
) c ON c.id = p.chunk_id AND c.version_last_id = p.passage_version
JOIN documents d ON d.tenant_id = c.tenant_id AND d.id = c.document_id
LEFT JOIN document_versions v
  ON v.tenant_id = c.tenant_id AND v.doc_id = c.document_id
 AND v.valid_range @> CAST(:as_of AS date) AND upper_inf(v.system_range)
 AND v.status NOT IN ('ingesting', 'quarantined', 'erased')
```

```python
class SourceMeta(NamedTuple):
    document_id: UUID
    title: str
    licence_class: str
    doc_version: UUID   # valid on as_of, else the passage's

async def source_meta(session: AsyncSession, passages: Sequence[Passage], as_of: date
                      ) -> dict[tuple[UUID, UUID], SourceMeta]:  # key: (chunk_id, passage doc_version)
```

Traps:
- Keep the chunk predicates in the subquery, unaliased. `test_retrieval_static.py:13` matches the literal `upper_inf(system_range)`; `upper_inf(c.system_range)` fails it, and unaliased in a flat join it is ambiguous.
- The `status NOT IN` list mirrors the no-overlap constraint (`0002:90-92`); without it two versions can match.
- Ids are unique per tenant only (`retriever.py:3-4`), and `Passage` has no `tenant_id`. Matching the pair `(chunk_id, version_last_id)` narrows it; a deliberate same pair in own and public tenant is left to E6-T1 (`ambiguous_chunk`).
- A passage with no row (document hidden by RLS): drop it, do not send it.

RLS and grants for `fa_app` (`B/migrations/versions/0003_roles_rls.py`):
- Grant `:77-78` `GRANT SELECT ON chunks, documents, document_versions, ... TO fa_app, fa_eval`.
- Policies `:197-206` create `chunks_select_app`, `documents_select_app`, `document_versions_select_app`.
- `documents`, `chunks`: `acl_read` `:158` = own or public tenant AND `tier_required <= app.tier` AND `jurisdiction = ANY(app.jurisdictions)` (`:35-38`).
- `document_versions`: own or public AND the document visible (`:159-162`).
- The settings come from `scope_session`. No migration is needed.

Use of the result: `GatewayPassage(title=...)`, `citation.title`, `licence_class`, `doc_version`; `document_id` of cited chunks = `source_document_ids` for `put`; `deciding.facts.sources`. The `GatewayRequest` passage keeps the passage's `doc_version` (verifier input).

Test: `backend/tests/integration/test_chat.py::test_citation_version_on_as_of` and `::test_citation_fields_from_store`. Seed trap: the seeded version is valid 1990-1991 (`test_v3_schema.py:503-504`), so insert versions that cover `as_of`.

## (h) `refetch_cited_chunks`

`B/src/cache/answer_cache.py:159-161` `async def refetch_cited_chunks(session: AsyncSession, chunk_ids: Sequence[uuid.UUID], *, as_of: date) -> dict[uuid.UUID, CitedChunk] | None`. `CitedChunk(content: str, parent_id: uuid.UUID | None)` (`:46-48`). `None` = treat as a miss: any id hidden, not valid at `as_of` or superseded, or no id at all (`:170-171`). SQL `:31-35`. `get` fills `chunk_ids` from the stored citations (`:95-97,120`), so each stored citation needs a `chunk_id` string (`model_dump(mode="json")`).

Design: on a hit, open a scoped session, call it with `hit.chunk_ids`, close, then check every sentence has a citation and stream. `content` is the child's own text, not the parent text the model saw (`retriever.py:79`). The E2-T11 default hook does not compare text, so no second read is needed now.

Test: `backend/tests/integration/test_chat.py::test_cache_hit_replay` (add: a superseded cited chunk makes a miss). Existing calls: `test_answer_cache.py:222`.

## (i) Quote offsets

No code normalizes for matching today. `parser.py:93-96` only rejects surrogates and NUL; `cache/answer_cache.py:79` normalizes the question for the key; `scripts/spikes/s_l1.py:261-268` is spike code (whitespace and casefold).

Binding text: E6-T1 `:25` "Unicode NFKC, collapse whitespace, case-sensitive substring". E2-T11 AC also requires curly quotes to match. NFKC does not change U+2019 (https://util.unicode.org/UnicodeJsps/character.jsp?a=2019: `toNFKC` U+2019, `Decomposition_Type` None). So curly quotes need their own mapping.

New module `backend/src/textmatch.py` (neutral place: E6-T1 `guard_out` and `chat_pipeline` both import it, with no cycle):

```python
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

def normalize(text: str) -> tuple[str, list[int], list[int]]:
    """NFKC, straight quotes, single spaces; per output char the original [start, end)."""
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    i = 0
    while i < len(text):
        j = i + 1
        while j < len(text) and unicodedata.combining(text[j]):
            j += 1  # a base and its marks compose together
        for ch in unicodedata.normalize("NFKC", text[i:j]).translate(_QUOTES):
            ch = " " if ch.isspace() else ch
            if ch == " " and out and out[-1] == " ":
                continue
            out.append(ch)
            starts.append(i)
            ends.append(j)
        i = j
    return "".join(out), starts, ends

def locate(quote: str, passage: str) -> tuple[int, int] | None:
    needle = normalize(quote)[0].strip()
    if not needle:
        return None
    hay, starts, ends = normalize(passage)
    at = hay.find(needle)
    return None if at < 0 else (starts[at], ends[at + len(needle) - 1])
```

`cited_text = passage.text[start:end]`; both null when `locate` returns None. Both sides go through the same function, so a case where per-cluster NFKC differs from whole-string NFKC (Hangul jamo) can only give null offsets or the same match on both sides. Offsets are Python code points; JavaScript string indexes are UTF-16 units, so say so in the schema description (E3).

Test: `backend/tests/chat_pipeline/test_quote_offsets.py::test_offsets_map_back` (double spaces and newline, curly quotes, ligature `ﬁ`, `e` + U+0301, empty quote, absent quote). Plus ticket `test_chat.py::test_citation_fields_from_store`.

## (j) `RERANK_CANDIDATES` `ge=6`

`B/src/config.py:142` `gt=0` -> `ge=6`.

| Line | Value | Edit |
|---|---|---|
| `backend/tests/unit/test_rerank.py:107` and `:110` | sets `"3"`, asserts `first[:3]` | **breaks**: use `"6"` and `first[:6]` |
| `backend/tests/test_settings.py:324` | sets `"0"`, expects error | passes; change to `"5"` to pin the new bound |
| `backend/tests/test_settings.py:318,323` | default 15 | none |
| `.env.example:88` (comment `:87`) | 15 | add "at least 6" to the comment |
| `docker-compose.yml:31` | pass-through, no value | none |

Grep of the whole worktree for `RERANK_CANDIDATES|rerank_candidates` found only these plus `rerank.py:158,163`. `.env.integration`, workflows, `docs/` and `tests/` set no value.

Test: `test_settings.py::test_rerank_defaults`.

## Evidence

Paths and lines are cited in each section. Versions from `backend/poetry.lock`: SQLAlchemy 2.0.49, asyncpg 0.31.0, httpx 0.28.1. Library source read in the venv `~/Library/Caches/pypoetry/virtualenvs/finadvisor-backend-if0SgaXh-py3.12`.

## For the plan

Order:
1. `textmatch.py` + its test (no dependency).
2. `interfaces.py` + `retriever.py` (`top_similarity`, `embed_gen`, log line, `source_meta`).
3. `gate.py` + `test_gate.py` + `test_rerank.py:427-428`, in one commit.
4. `config.py` (`SIMILARITY_FLOOR`, `ge=6`), `.env.example`, `docker-compose.yml`, `test_rerank.py:107-110`, `test_settings.py`.
5. `chat_pipeline` stages on top.

Every existing test that breaks: `test_gate.py:80-81`, `test_rerank.py:427-428`, `test_rerank.py:107-110`. `test_passage_schema`, `test_retrieval_static`, `test_fit_gate` do not break. New integration tests move counts in `test_service_gate.py` `ADDED_INTEGRATION` (the design above adds none to the retrieval file).

## Decisions

Contradictions between ticket, arch and code, each with a proposal:

1. Ticket: "`decide` ... [does] not change", but the no-score answer is inside `decide` (`gate.py:75-78`). Put the branch in `gate`.
2. Ticket names only `test_gate.py`; `test_rerank.py:427-428` also pins `DEGRADED`. Edit it.
3. E2-T11 AC (curly quotes match) against E6-T1 (NFKC + whitespace only). Shared `textmatch.normalize` maps curly quotes too; E6-T1 reuses it (its tests still hold).
4. `RERANK_TOP_N` up to 100 against 6 labels. Slice `[:6]` in the pipeline; do not add `le=6` (`test_rerank.py:380` sets 7).
5. Model sees the parent's text (`retriever.py:79`), but 12.5 and E6-T1 check the quote against the re-read child chunk. A quote from parent-only text will be dropped. Not for E2-T11; file a follow-up for E6-T1 (re-read the parent, `CitedChunk.parent_id` gives the id).
6. No error code fits a lone surrogate (06 6.1 `:23`). ASSUMPTION: `422 INVALID_INPUT`, not retryable.
7. `503` on DB down against the principal lookup answering 500 (section e). Owner: API part.

## Unverified

- Nothing was executed: the SQL in (a) and (g), and `textmatch`.
- U+2018, U+201C, U+201D were not looked up; only U+2019.
- `sqlalchemy.exc.TimeoutError` on pool exhaustion: source not opened.
- asyncpg behaviour when a task is cancelled during a query.
- FastAPI/Pydantic handling of a surrogate in the JSON body before the route runs; the test must post raw JSON.
- OR search time for a 16 KB question against 400 ms.
