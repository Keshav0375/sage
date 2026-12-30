# E2-T7 notes for later tickets

- type: story, epic: E2, human only: no (the E9 item needs a real OpenAI key). Evidence: E2-T7/review.md, E2-T7/research.md.

- E2-T13 (must do, spend truth):
  - Drain `KongTransport._writes` before `settle` sums the ledger, and at shutdown; add a public method for it. A row can land just after the call returns.
  - Add an estimate for calls that leave no row: no status (timeout, drop, cancel), stream calls included, or a `post_json` body cut or cancelled.
  - Bind `budget_month` as an ISO date string. A value that does not parse (also `tenant_id`, `turn_id`) drops the whole row; it is only logged. Test it, or write the row with NULL.
  - Cap pending writes below the pool size and bound a frozen database: 40 blocked writes took all 15 connections, and the 5 s limit did not free them.
  - `numeric(12,6)` in arch 05 5.3 rounds small embedding calls to 0; the column is plain `numeric`. Choose the rounding of `used_usd` and align the arch text.
- E2-T11: read the gateway stream to its end or close it (`contextlib.aclosing`) before settle, else the row does not exist yet.
- E2-T16: must land before the chat route reaches users: an unchecked `X-Request-Id` is stored in the ledger.
- Next edit of `transport.py` or its tests: handle `max_completion_tokens: null` (a reply without usage then gives no row); pin that ids are read at stream open, that `usage` on a chunk with choices is estimated, and `AT TIME ZONE 'UTC'` in the backfill.
- E9-T1: record the seven cassettes; check `cache_write_tokens` inside `prompt_tokens`, `choices: []` on the usage chunk, and bytes / 3 against real token counts (it is not a true upper bound).
