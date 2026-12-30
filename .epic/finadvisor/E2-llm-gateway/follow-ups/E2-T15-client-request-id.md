# Accept only a UUID as the client's X-Request-Id

- type: story, epic: E2 (E2-T16, which owns `X-Request-Id` in the api). Human only: no
- from: E2-T15/review.md note 1

Why: a client's `X-Request-Id` such as `what.is.my.fee` passes the header pattern, so it reaches Langfuse metadata and the ledger.
Do: in `backend/src/observability/logging.py:42` keep the client id only when it parses as a UUID, else make a new one; test both.
