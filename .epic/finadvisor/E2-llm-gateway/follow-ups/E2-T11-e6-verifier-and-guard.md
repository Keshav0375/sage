# E6-T1 and E6-T2: what the chat pipeline gives the hooks

- type: story, epic: E6 (E6-T1, E6-T2). Human only: no. Evidence: E2-T11/review.md N2, E2-T11/research.md (end of Decisions).

- E6-T1, must do: on a cache hit the verifier gets the child text and the `as_of` version of the document; live it gets the parent text and the passage's version. Re-read the parent, and store the passage's `doc_version` in the cache entry, before a stricter verifier runs.
- E6-T1: treat a stored sentence that fails as a cache miss. Today it gives `refusal UNVERIFIED` until the cache entry expires.
- E6-T1: the kept citations must be the same objects the hook got; the pipeline looks them up by value. `src/textmatch.py` already normalizes quotes; reuse it.
- E6-T1: a sentence with one good and one unknown label stays today, because the parser drops the unknown citation first.
- E6-T2: the hook is `check_input(text, request_as_of) -> GuardResult`; `error` is sent as an SSE `error`. The 16 KB limit is the literal `MAX_MESSAGE_BYTES`; bind it to the setting `request_max_bytes` (or in E2-T16).
- Both change only `ChatDeps.make_verifier` and `ChatDeps.check_input` in the lifespan.
