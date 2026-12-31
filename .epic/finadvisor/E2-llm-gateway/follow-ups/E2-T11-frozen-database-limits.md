# Time limits for a frozen database outside the turn

- type: bug, epic: E2 or E7 (no owner yet). Human only: no. Evidence: E2-T11/review.md N8 and N9, E2-T11/execution.md.

Why: E2-T11 bounds the turn, but not everything around it.
Do:
- Give `dispose_engine` (`backend/src/db/session.py`) a limit of about 2 s, for example with `bounded`. With Postgres paused it did not return in 60 s, so docker kills the api at 75 s. No turn is lost.
- Bound the user lookup of `get_principal` (`backend/src/auth/principal.py`): a user who is not cached can hang before `open_turn` (read, not measured).
- Set asyncpg `command_timeout`, and decide on `pool_pre_ping`.
- `EmbedClient._request` and `retrieval/rerank.py` have the cancel shape that was fixed in `gateway.py` (seen with a stub only).
- Add tests for `pending.cancel()` in `sse.py`, and for the strong reference and `read_exception` of abandoned tasks.
- Add a unit test for a Valkey that connects and stays silent during `put` and the stream writer; today only `get` has one (E2-T11/review.md N13).
