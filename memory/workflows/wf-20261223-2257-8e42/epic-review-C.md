# Epic review C: retriever -> rerank -> gate -> answer cache, one principal, at 9fa3233

Result: the chain works for one principal. No tenant, tier, jurisdiction or as_of leak was seen. The risks are in what the E2 caller must do between the parts.

## How to run
- Script: `/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/chain.py`; env: `/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/env.sh`; runner: `/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/run.sh`; log: `/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/run.log` (scratchpad, can be cleared).
- DB: `docker run -d --name fa-e1-review-c -e POSTGRES_PASSWORD=admin-pass -e POSTGRES_USER=admin -e POSTGRES_DB=fa -p 127.0.0.1::5432 pgvector/pgvector:0.8.5-pg17`
- Command: `bash run.sh > run.log 2>&1` (exit 0; needs an empty database).
- Environment: Python 3.12 venv in `/private/tmp/claude-501/s/253091863168/scratchpad/e1-review-C/venv` (uv, only the needed packages, not the Poetry lock); PYTHONPATH=R/backend; log shows `src:` under R; PYTHONDONTWRITEBYTECODE=1; Voyage is an httpx MockTransport (vectors and rerank scores are made up); gate thresholds are the demo set (0.68 / 0.38).
- Migration ran as the superuser `admin` (0003 creates the roles), then `jobs migrate` again as fa_owner (no-op). Seed rows inserted as the superuser. Chain ran as fa_app, flips as fa_worker, index DDL as fa_owner. Principal came from `principal._load` + `scope_session`; JWT check and `get_principal` were not run.
- Gen-2 chunks were hand-inserted without parents (no builder exists in src).

## Cases
| case | expected | observed | verdict |
|---|---|---|---|
| a normal | answer, put, hit | 30 passages -> 6; gate OK score 0.95 gap 0.50; hit; refetch returns both cited chunks | OK |
| b weak | refuse | LOW_CONFIDENCE, score 0.30. status=refused writes nothing. status=complete stores a refusal; with no citations refetch returns None | OK (rule 4) |
| c embed down | degraded reaches caller | RetrievalResult.degraded=True and every Passage.retrieval_degraded=True, but RerankResult.degraded=False and gate reason is OK. Put stored it; after recovery the same key served it | PROBLEM (rules 1, 2) |
| c2 embed + rerank down | DEGRADED | both degraded flags True, gate answer=True reason DEGRADED (known) | OK, known |
| d rerank down | RRF order, no RRF-vs-threshold compare | first 6 of RRF order, rerank_score None, gate DEGRADED score None: no threshold compare. The degraded answer was cached | OK for the gate; cache: rule 2 |
| e tenant B | nothing of A | only BRAVO and PUBLIC rows; B misses with own key and with A's key; refetch of A's ids None | OK |
| f flip + epoch | new key, old not served | key changes on activate and on epoch bump; old answer not served | OK |
| f1 key inputs read before retrieve, then pointer+epoch move | old answer not under new key | stored under old key; new key misses | OK |
| f2 key inputs read at put time | - | answer from old passages stored under the NEW key, served, refetch passes | PROBLEM (rule 3) |
| f3 flip between key read and retrieve, then rollback | - | passages from gen 2 stored under the gen-1 key, served after rollback | PROBLEM, narrow (rule 3) |
| g tier 1, US+UK, as_of 2025-06-01 | miss | all keys differ, all miss | OK |
| h same chunk id in own and public | both cited rows told apart | 2 rows visible, refetch returns only the own-tenant one and reports success | PROBLEM, theoretical |

Same generation and epoch for retriever and cache? Not guaranteed by E1. The retriever reads only active_embed_gen, itself, and does not return it. The cache reads neither; the caller reads gen and epochs for `cache_key`. Nothing in E1 src reads corpus_epoch.

## Interface facts
- `Retriever.retrieve -> RetrievalResult(passages, degraded)`; `rerank_passages(query, result.passages, client, settings) -> RerankResult(passages, degraded)`; `gate(rr.passages) -> GateDecision(answer, reason, score, gap)`; cache takes a str key, answer, citations `[{"chunk_id": str}]`, document ids, status.
- Scores: `rrf` about 0.013 to 0.033 (two legs), about 0.016 FTS only; `rerank_score` 0..1 (None on fallback). The gate reads only rerank_score.
- Ids: `chunk_id` is the child; `parent_id` its parent; `text` is the parent's text. `refetch_cited_chunks` returns the CHILD's own content plus parent_id, so it differs from `Passage.text`.
- Count: 30 candidates -> 6. Six places held 3 distinct parents (known).
- `doc_version` is a version id (chunks.version_last_id), not a document id; it is not part of the key or the citation shape.

## Findings, worst first
1. **Rule for E2.** The key inputs must be read once, before retrieval, and the same values used for get and put. Reading them at put time stores an old-corpus answer under the new key and it passes the re-check (f2). Even read first, a flip before retrieval puts gen-2 passages under a gen-1 key, and rollback does not bump an epoch, so it is served afterwards (f3). E2 cannot detect this from the result: `backend/src/retrieval/retriever.py:109` reads the pointer and `:129` returns only passages and degraded. Key inputs: `backend/src/cache/answer_cache.py:58-72`; rollback: `backend/src/retrieval/generations.py:176-180`.
2. **Rule for E2.** Do not cache a degraded turn. `put` has no degraded input and writes any `complete` turn (`backend/src/cache/answer_cache.py:116-130`); the key has none (`:58-72`); a hit returns no flag. Seen for FTS-only (c) and rerank down (d): the weaker answer is served for up to 24 h after recovery, with no degraded signal.
3. **Rule for E2.** The caller's degraded state is `retrieval.degraded OR rerank.degraded`. With only embedding down, the gate says OK and `RerankResult.degraded` is False (`backend/src/retrieval/rerank.py:40-41`, `backend/src/retrieval/gate.py:75-78`, flag set at `backend/src/retrieval/retriever.py:128`). Gate reason DEGRADED means only "reranker down".
4. **Rule for E2.** A gate refusal must be put with status `refused` or not put at all. The cache trusts the status string (`backend/src/cache/answer_cache.py:130`); it does not know the gate decision.
5. **Rule for E2.** `put` needs `source_document_ids`, but `Passage` has no document id (`backend/src/retrieval/interfaces.py:19-31`). The script had to query `chunks.document_id` itself. These ids drive cache deletion on erasure, so a wrong list (for example version ids) would be silent.
6. **Rule for E2 (ticket text is stale).** `context/finadvisor/epic/E2-llm-gateway/tickets/E2-T4-answer-workflow-sse-mapper.md:21` says `retrieve -> list[Passage]` and lists parent expansion as a later stage. The code returns `RetrievalResult` and `text` is already the parent text.
7. **Wrong now in E1 code (low, theoretical).** `refetch_cited_chunks` keys rows by id only (`backend/src/cache/answer_cache.py:38-43,155`), but ids are unique per tenant only and the caller sees own + public. With a shared id, a cited public chunk is silently checked against the own-tenant text (h; the id was forced with UPDATE, random UUIDs will not collide by chance).

Not reported (known in HANDOFF): DEGRADED gate with no score check, several children of one parent, no history in key, FTS needs all words, public chunks follow the caller's generation.

## Not checked
Real Voyage (no key), real JWT path, statement timeouts, TTL expiry, ACL-version change, concurrency under load.

## git -C R status --short
```

```
(empty output: nothing changed; HEAD 9fa3233)
