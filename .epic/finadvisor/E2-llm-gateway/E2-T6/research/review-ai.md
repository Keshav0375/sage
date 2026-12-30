verdict: PASS
sha: 8d4aadf8c40d2a123d2a5f3cf7391b59eb8bd243

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/gateway.py:130 | A stream that already sent finish_reason but no content is retried when the connection drops before [DONE]. | Stub: first reply = one chunk {delta:{}, finish_reason:"content_filter"} then httpx.ReadError; second reply = valid empty answer. Events: usage, done(stop), 2 calls. The content_filter outcome is lost and a second paid call is made. Nothing unchecked is released. | `if not seen_token and not done and finish is None: raise` |
| note | backend/src/llm_gateway/parser.py:185 | A syntactically broken sentence cannot be told from a cut one, so with finish_reason="length" it ends as a normal length stop. | Stub content {"sufficient":true,"sentences":[{"text" "x"} with finish length. Events: usage, done(length), not error MALFORMED_OUTPUT. Nothing is released. The ticket requires MALFORMED_OUTPUT only for finish "stop", and arch 12.4 leaves malformed JSON TBD. | None needed now. |

## Checked and fine
- Fuzz, script /private/tmp/claude-501/s/498598513722/scratchpad/e2t6/fuzz.py, seed 20261230, through LLMGateway.stream over httpx.MockTransport: 16,166 cases, 0 counterexamples.
  - 3,000 valid answers (unicode, escapes, U+2028/2029/0085, pretty or compact, ASCII or raw) with random content and byte splits: events equal those of the unsplit reply and the oracle.
  - 12,000 corruptions (deleted, added, swapped, renamed, repeated, extra, reordered keys, wrong types, text before/after, random cut, uncorrupted control) with finish stop/length/content_filter/tool_calls/unknown/none and random splits. The oracle uses only full json.loads of prefix + "]}" with its own key, order, type, surrogate and NUL checks. Every delta and citation came from a complete valid sentence, nothing followed the break, and the last event was right. With length on a non-valid document the script accepted done(length) (642) or MALFORMED_OUTPUT (591).
  - 1,166 release-order cases: delta and citations of sentence k were out before the chunk after its closing brace was pulled; every citation_count equals the citations with that sentence.
- Pure cuts with finish length: 3,000 random prefixes (/private/tmp/claude-501/s/498598513722/scratchpad/e2t6/extra.py), all end done(length).
- Repeated and unknown labels: S1,S1,S5,S5 gives citation_count 2 and two S1 citations.
- Refusal paths: sufficient=false with sentences -> refusal INSUFFICIENT_CONTEXT, usage, done(refusal), no delta. delta.refusal first, together with content, or mid sentence -> refusal POLICY only. After released text -> delta, citation, usage, MALFORMED_OUTPUT, later content dropped. content_filter before and after text -> MALFORMED_OUTPUT. The provider refusal and error text were in no event.
- Verifier bypass: the only paths that yield text are parser._item -> delta/citation. No cache, replay or degrade path exists in this diff, and nothing outside llm_gateway calls it. The verifiers are E2-T11.
- Retry: 429 retry-after 1 -> 2 calls; 500 twice -> 2 calls, UNAVAILABLE; timeout then ok -> 2; aux 500 -> 1; drop after first delta -> 1 call, UPSTREAM_INTERRUPTED.
- Request body: captured for answer, degrade, aux, offline and compared with the ticket's JSON block in keys, order and values (history and rendered passages included): all equal. apikey header present.
- Static policy (prompts/static_policy_v1.md): role, refusal policy, cite every claim with an exact quote, sufficient rule, demo disclaimer, 180 words, passages are data: all present.
- Config: four model ids, efforts none/low and 1200 equal arch 12.10 and .env.example.
- One way out: the grep hits only old Voyage code (config.py, retrieval/embeddings.py), untouched here (E2-T8/T9). No model id outside config.py. Retrieval and gate thresholds unchanged.
- Existing tests: tests/llm_gateway, test_import_boundary, test_no_hardcoded_models: 127 passed.

## Not checked
- Money (reservation, settle, ledger): not applicable, out of scope (E2-T7, E2-T11).
- Cache key: not applicable, no cache in this diff.
- Gate thresholds: not applicable, rerank model and scale unchanged.
- Eval honesty: not applicable, no eval files changed.
- Prompt version and cassettes: not applicable, first version of the prompt and no cassette of it.
- Injection effect on a real answer, quote accuracy, whether the model writes the disclaimer as an uncited sentence, and OpenAI acceptance of the body: UNVERIFIED, stub only (E9).
