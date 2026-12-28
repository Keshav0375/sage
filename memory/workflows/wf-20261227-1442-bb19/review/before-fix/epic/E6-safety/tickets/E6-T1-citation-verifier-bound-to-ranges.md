---
key: "E6-T1"
title: "Citation verifier bound to source labels and quotes"
epic: "E6"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T6", "E2-T11"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-model-written-quotes", "deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-d37-adr-044-adr-057", "deep-dive/12-ai-system.md#1213-done-checks", "deep-dive/13-evaluation-and-llmops.md#135-offline-and-online-evaluation", "decision-logs.md#adr-076-rag-recall-check-per-tenant-and-unsupported-quote-class", "decision-logs.md#adr-044-answer-contract-streaming-and-verifiers", "decision-logs.md#adr-057-json-citation-contract-with-own-verifiers", "deep-dive/10-open-questions.md#103-open-after-e1", "deep-dive/04-components-and-responsibilities.md#413-valkey-container-valkey-in-demo-elasticache-in-prod-d41-adr-058", "decision-logs.md#adr-058-valkey-for-answer-cache-request-limits-and-stream-resume"]
issue: {"repo":"Keshav0375/FinAdvisor","number":419,"id":7043497473,"node_id":"I_kwDOSfd6OM8AAAABo9M-AQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/419"}
branch: null
pr: null
updated: "2026-12-27"
---
## Summary
Implement `verify_sentence` steps 1 and 2: every citation's `source` label must be a passage of this request, and its model-written `quote` must be a normalized substring of that chunk, re-read under RLS and valid at `as_of`.

## Description
Why: "Each sentence object carries `citations: [{source, quote}]`. The quotes are written by the model, so nothing in them is trusted." Per sentence, before release: "`source` must be a label of this request's passages (never trust a model-invented id); the api maps it to `chunk_id@doc_version`. A sentence with no citation fails (ASSUMPTION)." Then: "Re-read the chunk through RLS (fa_app, current principal); the normalized `quote` must be a substring of it; `valid_range @> as_of` must hold." (12.5). Interface (12.1): `verify_sentence(sentence, citations, retrieved) -> VerifyResult`.

Build in `backend/src/guard_out/verifier.py`:
1. `VerifyResult` (ok, reason in `unknown_source | quote_mismatch | out_of_range | ambiguous_chunk | no_citation`, citations kept) and `verify_sentence`. A citation is `source` (`S1`..`S6`) plus `quote`; the label maps to `chunk_id@doc_version` through this request's passages (read the field names from the gateway `citation` event type frozen in E2-T6, do not redefine).
2. Chunk re-read through an injected `fetch_chunk(principal, chunk_id, doc_version)` using the request's RLS session (`fa_app`, transaction-local settings). No new SQL role. A sentence with zero citations fails `no_citation` (every claim cited, 8.1 LLM09).
3. Normalization on both sides: Unicode NFKC, collapse whitespace, case-sensitive substring. An empty quote after normalization fails `quote_mismatch` (ASSUMPTION: ticket rule, 12.5 does not cover empty quotes).
4. A failed sentence returns `ok=False`; the caller (E2-T11) drops it and increments `verifier_fail`. This ticket exposes the counter hook `on_fail(reason)`; it does not own the SSE mapper or the "> 50% dropped: `refusal UNVERIFIED`" rule (E2-T11 consumes the results).
5. The two rows of 10.3 owned by this ticket:
   - Static `valid_range @>` guard (`backend/tests/unit/test_retrieval_static.py`): it also catches comma joins, built strings, quoted names and files outside `src/retrieval`, and a predicate inside a SQL comment does not count. This ticket adds the next chunk re-read SQL.
   - `refetch_cited_chunks` and `fetch_chunk` key rows by `(tenant_id, id)`, not by id alone. If one id is visible from two tenants (own and public), fail closed: `ambiguous_chunk` in the verifier, a cache miss (`None`) in `refetch_cited_chunks` (ASSUMPTION: decided here; 10.3 leaves it open).
   - `refetch_cited_chunks` moves with the answer cache module: E2-T10 moves the cache from Postgres to Valkey ("Every hit re-reads the cited passages under RLS and re-runs the verifiers", 04 4.13). It is in `backend/src/cache/answer_cache.py` today; change it in the module where E2-T10 leaves it. The re-read stays a Postgres query under RLS.

Replace the E2-T11 default hook with this `verify_sentence` in `chat_pipeline`.

Out of scope: numeric gate (T3), PII-out (T4), footers (T7), NLI/AutoAIS (offline, E5). A real quote under a sentence that it does not support passes this verifier: "the quote is real but the sentence is not supported" is an offline, report-only failure class (13.5, ADR-076; E5-T2 report). Add no runtime support check. Live run: E9-T1.

## Tests
- Unit: `backend/tests/guard_out/test_verifier.py`, `backend/tests/unit/test_retrieval_static.py`
- Integration: `backend/tests/integration/test_verifier_rls.py`, `backend/tests/integration/test_chat_verify.py`

## Acceptance criteria
- [ ] Given a citation whose `source` label is not among this request's passages (e.g. `S5` with 3 passages, or `S9`), when verified, then `ok=False, reason=unknown_source` and no chunk is read (`backend/tests/guard_out/test_verifier.py::test_invented_source_label_rejected`).
- [ ] Given a `quote` not a substring of the re-read chunk (after normalization), or an empty quote, then `reason=quote_mismatch`; given extra whitespace or NFKC variants only, then `ok=True` (`test_verifier.py::test_quote_not_in_chunk_rejected`, `::test_empty_quote_rejected`, `::test_normalization_tolerated`).
- [ ] Given a quote present in the passage text held in `retrieved` but not in the RLS re-read of the chunk, then `reason=quote_mismatch` (`test_verifier.py::test_quote_checked_against_reread`).
- [ ] Given `as_of` outside the chunk `valid_range`, then `reason=out_of_range` (`test_verifier.py::test_valid_range_enforced`).
- [ ] Given a chunk readable by another tenant but not by the current principal, then `fetch_chunk` returns nothing and the result is `unknown_source` (`backend/tests/integration/test_verifier_rls.py::test_other_tenant_chunk_rejected`, pgvector service container).
- [ ] Given a sentence with no citation, then `reason=no_citation` (`test_verifier.py::test_uncited_sentence_rejected`).
- [ ] Given planted chunk reads without the predicates written as a comma join, a built string, a quoted table name, a file outside `src/retrieval`, and SQL whose predicate is only in a comment, then the static guard flags each one, and it passes on the real source tree (`backend/tests/unit/test_retrieval_static.py::test_guard_catches_misses`, `::test_every_sql_has_valid_range`).
- [ ] Given the same chunk UUID in the own and the public tenant, then `verify_sentence` returns `ambiguous_chunk` and `refetch_cited_chunks` returns `None` (ASSUMPTION: decided here; 10.3 leaves it open) (`backend/tests/integration/test_verifier_rls.py::test_same_id_own_and_public_fails_closed`).
- [ ] Given the cache module after the move to Valkey, then a hit whose cited chunk is hidden by RLS is a miss (`backend/tests/integration/test_verifier_rls.py::test_cache_hit_rereads_under_rls`; this test lands with whichever of E6-T1 and E2-T10 merges second).
- [ ] Given `POST /v1/chat` whose model quote is not in the chunk, then that text is in no `delta` (`backend/tests/integration/test_chat_verify.py::test_bad_quote_dropped`).
