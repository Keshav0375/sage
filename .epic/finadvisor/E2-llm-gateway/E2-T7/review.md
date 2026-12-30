verdict: PASS
sha: f364af575964e6480a1cd5a08f2f843267bd0208

No blocker or fix stands. In every run, a full 2xx reply gave exactly one row, except notes 1 to 3. No code in `backend/src` builds a `KongTransport` or `Ledger` yet, so no live path has the effects below today.

| # | severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|---|
| 1 | note | backend/src/llm_gateway/transport.py:225-227 | an id or month that does not parse drops the whole row, not only that field | `budget_month="2026-11"` or a `datetime`, or `tenant_id="abc"`, bound, then a paid `post_json`: 0 rows, `ledger_append_failed` with `ValueError` (run by three parts). The principal binds a valid UUID; nothing binds `budget_month` yet | code, security, database |
| 2 | note | backend/src/llm_gateway/transport.py:206 | `max_completion_tokens: null` is not handled, only a missing key | 2xx without `usage` and the key set to null: `int(None)`, `TypeError`, 0 rows (run). `GatewayRequest` needs an int above 0 (types.py:78), so no caller sends it | code |
| 3 | note | backend/src/llm_gateway/transport.py:178-183 | a write still pending at process shutdown is lost with no log | slow ledger, process ends: 0 rows (run). `decision.md` gives the drain to E2-T13 | code |
| 4 | note | backend/src/llm_gateway/transport.py:217 | the 5 s limit does not end a write when the database is frozen | `docker pause` on Postgres: 5 writes still held their connections at 90 s, until unpause (run). Callers still waited only about 0.1 s. "Up to 5 s" in `decision.md` is wrong for this case | security |
| 5 | note | backend/src/llm_gateway/transport.py:180 | no cap on pending writes, and they share the request pool | `llm_ledger` locked, 40 writes: all 15 connections taken, another query waited 4.94 s (run) | security |
| 6 | note | backend/src/llm_gateway/transport.py:42 | `request_id` can be the unchecked `X-Request-Id` header (logging.py:42) | a 9,020 character value was stored in the ledger (run). No route calls the gateway today; E2-T16 checks the header | security |
| 7 | note | backend/src/llm_gateway/transport.py:88 | `usage` on a chunk with non-empty `choices` is not read | caller gets usage 100/20, ledger gets an estimate 364/1200: over-count, as the ticket words it. No test pins it (mutation survives) | code, ai |
| 8 | note | backend/src/llm_gateway/transport.py:129 | no test pins that the ids are read when the stream opens | the mutation "read at close" survives; the shipped code is right | code |
| 9 | note | backend/tests/integration/test_llm_ledger.py:98 | the backfill test does not pin `AT TIME ZONE 'UTC'` | with it removed from 0007 the file still passes, because the test server runs in UTC (run). The shipped SQL is right in two other time zones | database |
| 10 | note | backend/migrations/versions/0007_llm_ledger_columns.py:18,30 | ACCESS EXCLUSIVE lock for the whole migration, no `lock_timeout`; a downgrade loses `month` and `estimated` | 300,000 rows took 1.07 s. After down and up, a row with reservation month 2026-11 came back as 2026-12 | database |

Why 1, 2, 4 and 5 are notes: each needs a caller or a live path that does not exist in this diff. The ticket also says any append error is caught and logged, and the call succeeds.

## Results per review skill
| skill | verdict | report | main evidence |
|---|---|---|---|
| sde:review-code | PASS | research/review-code.md | 217 tests passed; ruff, format and mypy clean; 14 mutations, 12 caught; rows counted on each path |
| sde:review-security | PASS | research/review-security.md | gitleaks clean on 2 commits; logs captured in 6 cases, including a real SQLAlchemy error |
| sde:review-ai | PASS | research/review-ai.md | costs match hand calculation; 24 stream cases give the same events as origin/master, byte for byte; 183 gateway tests passed with `REPLAY_STRICT=1` |
| sde:review-database | PASS | research/review-database.md | Postgres 17, `fa_owner` and `fa_app`; test files 2, 6, 29, 22 and 7 passed |

sde:handoff was used for the helper briefs; it has no review lens.

## The questions of the goal
| question | answer |
|---|---|
| paid call not recorded | notes 1 to 3; also a cancel before the headers, or a timeout or cancel before the full `post_json` body: 0 rows, already decided and given to E2-T13 |
| recorded twice | none found; two rows only when there were two 2xx responses (a retry after a drop) |
| priced too low | measured `usage`: none found. Estimated rows: bytes / 3 can be too low on dense text; the ticket sets this formula, check in E9-T1 |
| ledger error or slow database | no call failed; the caller waits at most about 0.1 s. Shared pool: note 5 |
| text in logs | none; only the class name of an error is logged |
| backfill as `fa_owner` | 6 rows on both sides of UTC month edges are right in 2 time zones. Without NO FORCE the update matches 0 rows and the migration fails. An error in the middle rolls everything back, FORCE included |
| append as `fa_app` | all columns read back; UPDATE, DELETE and TRUNCATE refused; 0.0000002 USD is stored exactly |

## How confirmed
The reviewer read `prices.py`, `meter.py`, `transport.py`, `gateway.py`, `openai_adapter.py`, `logging.py`, migration 0007, both ledger test files and the head pins, and checked each note against its line. The branch ref is f364af5. The reviewer has no shell: test runs, probes and `git status` (clean in all four reports) are the parts' own.

## Dropped findings
- `cost_usd` is plain `numeric`, arch 05 5.3 says `numeric(12,6)` (database): not a defect here. The ticket says `numeric`, the column is from 0002, and (12,6) would store a small embeddings call as 0. Kept as a follow-up.
- The row is written only when the stream is read to the end or closed (ai): this is the design, and closing early was tested. Kept as a follow-up.
- Cassettes are not proven against live OpenAI (ai): the ticket asks for hand-made files marked UNVERIFIED, and they are.
- `EMBED_MODEL` still defaults to `voyage-4`, which would be billed at sol rates (ai): old code, over-counts only, and E2-T8 changes it.

## Not checked
- `check_compose.sh` and `check_image.sh` were not run; only their head pins were read.
- The combined coverage gate, the full unit suite and the full integration suite were not run in this review.
- Upgrade as an RDS admin that is not a superuser; real RDS, Kong and OpenAI.
- origin/master was not fetched, so the diff is against the local ref.
- The security part ran its probes on its own `postgres:16` container with a hand-made table. A hook blocked its `docker rm -f`; it then removed the container with `docker stop` (started with `--rm`).

## Follow-ups (real, but outside this ticket)
- E2-T13: bind `budget_month` as an ISO date and test it, or write the row with NULL when a value does not parse (note 1).
- E2-T13: drain pending writes at shutdown and before settle; cap them below the pool size and bound a frozen database (notes 3 to 5). An asyncpg `command_timeout` is an idea, not tried.
- E2-T13: `numeric(12,6)` rounds small calls to 0; choose the rounding of `used_usd` and align arch 05 5.3.
- E2-T11: read the gateway stream to its end or close it before settle, else the row does not exist yet.
- E2-T16: must land before the chat route reaches users (note 6).
- Any later edit of these files: handle null in transport.py:206 and add the three missing test pins (notes 2, 7, 8, 9).
- E9-T1: compare bytes / 3 and the place of `usage` in the stream with real replies.
