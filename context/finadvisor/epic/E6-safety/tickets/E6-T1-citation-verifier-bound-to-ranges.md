---
key: "E6-T1"
title: "Citation verifier bound to citation ranges"
epic: "E6"
repo: "FinAdvisor"
size: "M"
status: "todo"
depends_on: ["E2-T2"]
arch_refs: ["deep-dive/12-ai-system.md#125-verifiers-bound-to-citation-ranges", "deep-dive/12-ai-system.md#121-components-and-interfaces", "deep-dive/12-ai-system.md#124-answer-call-citations-and-structured-output-d3-adr-044", "deep-dive/12-ai-system.md#1213-done-checks", "decision-logs.md#adr-044"]
issue: {"repo":"Keshav0375/FinAdvisor","number":419,"id":7043497473,"node_id":"I_kwDOSfd6OM8AAAABo9M-AQ","url":"https://github.com/Keshav0375/FinAdvisor/issues/419"}
branch: null
pr: null
updated: "2026-12-15"
---
## Summary
Implement `verify_sentence` steps 1 and 2: every citation must name a chunk of this request's retrieved set, whose RLS re-read contains the normalized `cited_text` and whose `valid_range` contains `as_of`.

## Description
Why: "Each streamed `citations_delta` of type `search_result_location` yields source, block range and `cited_text`. Per sentence, before release: 1. Parse `chunk_id@doc_version` from `source`; it must be in this request's retrieved set (never trust a model-invented id). 2. Re-read the chunk through RLS (fa_app, current principal); normalized `cited_text` must be a substring of it; `valid_range @> as_of` must hold." (12.5). Interface (12.1): `verify_sentence(sentence, citations, retrieved) -> VerifyResult`.

Build in `backend/src/guard_out/verifier.py`:
1. `VerifyResult` (ok, reason in `unknown_chunk | text_mismatch | out_of_range | no_citation`, citations kept) and `verify_sentence`. Source format `fa://chunk/<chunk_id>@<doc_version>` (12.4); field names of the citation event are those frozen in E2-T2 (UNCONFIRMED until spike S-C1; read them from the gateway `citation` event type, do not redefine).
2. Chunk re-read through an injected `fetch_chunk(principal, chunk_id, doc_version)` using the request's RLS session (`fa_app`, transaction-local settings). No new SQL role. A sentence with zero citations fails `no_citation` (every claim cited, 8.1 LLM09), except the standing disclaimer sentence.
3. Normalization: Unicode NFKC, collapse whitespace, case-sensitive substring.
4. A failed sentence returns `ok=False`; the caller (E2-T4) drops it and increments `verifier_fail`. This ticket exposes the counter hook `on_fail(reason)`; it does not own the SSE mapper or the "> 50% dropped: `refusal UNVERIFIED`" rule (E2-T4 consumes the results).

Out of scope: numeric gate (T3), PII-out (T4), footers (T7), NLI/AutoAIS (offline, E5).

From E1: the static `valid_range @>` guard (`backend/tests/unit/test_retrieval_static.py`) misses comma joins, built strings, quoted names, predicates that sit only in a comment, and files outside `src/retrieval` (this ticket adds the next chunk re-read SQL). `refetch_cited_chunks` (`backend/src/cache/answer_cache.py`) keys chunks by id only, so the same UUID in the own and the public tenant would check the wrong row (theoretical).

## Acceptance criteria
- [ ] Given a citation whose chunk id is not in the retrieved set, when verified, then `ok=False, reason=unknown_chunk` (`backend/tests/guard_out/test_verifier.py::test_invented_chunk_id_rejected`).
- [ ] Given a `cited_text` not a substring of the re-read chunk (after normalization), then `reason=text_mismatch`; given extra whitespace or NFKC variants only, then `ok=True` (`test_verifier.py::test_cited_text_not_in_chunk_rejected`, `::test_normalization_tolerated`).
- [ ] Given `as_of` outside the chunk `valid_range`, then `reason=out_of_range` (`test_verifier.py::test_valid_range_enforced`).
- [ ] Given a chunk readable by another tenant but not by the current principal, then `fetch_chunk` returns nothing and the result is `unknown_chunk` (`backend/tests/integration/test_verifier_rls.py::test_other_tenant_chunk_rejected`, pgvector service container).
- [ ] Given a sentence with no citation, then `reason=no_citation` (`test_verifier.py::test_uncited_sentence_rejected`).
