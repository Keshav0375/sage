verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

`usage-details-unbounded` is **closed**. No blocker or fix stands. Round 2 judged only 9f5e6bc (`transport.py` +5 -1, `test_transport_ledger.py` +25); round 1 judged the full diff at 1bb3072 (`history/attempt-6/review.md`), and its evidence is carried over below.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | `backend/src/llm_gateway/transport.py:148-153` (`_counts`) | `prompt_tokens` and `completion_tokens` have no bound except the int32 columns, so the sum of many extreme replies has none | One tenant, one month, all turns open before the first settles, each reply near 2147483647 tokens: the 64th (terra) or 32nd (sol) settle overflows `numeric(12,6)`. Measured with 70 turns: 7 stay open, every later `reserve` is None, the second `export` and `mtd` exit 1 | security, database |
| note | `transport.py:157` | cache writes being a part of the prompt is an ASSUMPTION | A provider that reports more writes than prompt tokens gets the byte-bound estimate: over-counts, never under | ai |
| note | `transport.py:289` | a present but out-of-range `usage` is logged as `ledger_usage_missing` | an operator cannot tell a bad count from a cut stream | ai |

**Why the first note is not a fix:** round 1 needed one bad reply. This needs 32 or more replies of about 2e9 tokens, each for a request of at most 1 MiB, on turns that are open together. After the first one settles, the tenant limit refuses every new turn. It fails closed. Whether the request limits allow that many open turns was not checked.

## The finding of round 1

| check | result on 9f5e6bc |
|---|---|
| `cached_tokens` 1e15, `cache_write_tokens` 1e15 (json), both (stream) | byte-bound `estimated` row (0.000606375 luna, 0.006085 terra); settle ok, 0 open |
| a `reserve` 6 min after a dead turn with that reply | accepted, dead turn closed: the tenant is not locked |
| `export`, second `export`, `mtd` | 0, 0, 0 |
| new tests | the 6 out-of-range cases are red with the old `transport.py`, green now; the 2 boundary cases (detail equal to the prompt) are green on both, as they should be |
| normal cached replies | same cost and same `estimated` flag as 1bb3072 on stream and `post_json`: no details, cached, written, both, sum above the prompt, each equal to the prompt, embeddings, and each `usage` of the cassettes and spike stubs |

No recorded reply breaks 0..prompt_tokens. All recorded ones are stubs, so real provider counts stay UNVERIFIED until E9-T1.

## Can another reply value still overflow `used_usd`, the row or an export line?

**One reply: no.** I read the code path and the probe outputs (`probe/review-security/probe.out`, `probe/review-db/r2.out`).

| value from the reply | outcome |
|---|---|
| all four counts 2147483647 | row of 15,676.63 USD (terra) or 31,353.26 USD (sol); fits `used_usd`, the 6 integer digits and the 18 decimals of an export line; settle and recompute ok; `mtd` exits 3 (real spend wins) |
| `prompt_tokens` or `completion_tokens` above int32 | the append fails, settle counts the whole reservation and closes the turn |
| `prompt_tokens` or `completion_tokens` as float, bool, string, null; a 5000-digit number | byte-bound estimate, settle ok |
| cached or written count of a wrong type, details not an object | read as 0 and priced at the input price; a lost write surcharge (0.25x) at most |

**Many replies: only in the extreme case of the first note.** The file total of an export (999,999.999999 over all tenants) has the same limit.

## Result per lens

| lens | round 2 | round 1 | main evidence |
|---|---|---|---|
| code | PASS, 0 notes | PASS, 6 notes | round 2: unit suite 1018 passed; ruff check, ruff format and mypy clean. Round 1: all 12 criteria met, `test_budget.py` + `test_ledger_export.py` 26 passed, more than 30 broken-rule copies each turned their test red |
| security | PASS, 1 note | FAIL, 1 fix, 3 notes | round 2: attack repeated on Postgres 17 and moto; gitleaks clean. Round 1: 22 hostile import cases exit 1 with 0 rows; every grant and policy of 0010 traced to the ticket or arch |
| database | PASS, 1 note | PASS, 3 notes | round 2: no migration, grant, policy or SQL changed; largest values measured with the shipped classes. Round 1: concurrency below |
| ai | PASS, 2 notes | PASS, 5 notes | round 2: price comparison of both commits, `tests/llm_gateway` 225 passed; the estimate equals the reserved worst case of the call. Round 1: 27 stub runs of the real pipeline |

**Concurrency (round 1, database).** `used_usd` was compared with ledger plus open reservations after each run: no difference, no deadlock, no open transaction left, never above the limit. Runs: reserve against settle, settle twice (one and two transports), dead-turn clean-up against a live settle, top_up against both (300 rounds each); 20 parallel reserves (100 rounds); last month closed while this month reserves (150); cancel at each await of `reserve` (18), `reserve` with dead turns (34), `top_up` (9) and `settle` (10); two processes, 3,200 turns; 208 imports against 1,800 live turns.

**Every path to `http.send` (round 1, ai).** There is one `send` in `_send`, with four uses in a chat turn.

| call | covered by | smallest margin found (USD) |
|---|---|---|
| embed, up to 3 attempts | the base 0.015 | 0.009098 |
| rerank | the base, plus a top_up of the excess | 0.000001 |
| answer, also with the longest history (932,627 bytes) | top_up of the worst case of that body | 0.000001 |
| answer retry | a second top_up of the same size | 0.000001 |

The margins hold if the provider bills at most one token per byte: UNVERIFIED until E9-T1.

## Dropped findings

Round 2: none dropped; the three notes above are real but do not fail the ticket.

Round 1, real but not failures of this ticket:

- `gateway.py:93`, no turn-ended guard before the retry: needs a `top_up` that swallows a cancel and returns True; it catches only `Exception` and then returns False.
- `transport.py` `_unbilled`, a forged 5xx header costs 0: the same upstream could report 1 token, so it gains nothing.
- `transport.py` `_counts`, one huge `prompt_tokens`: arch 9.5 says real spend wins, and the value fits the columns.
- `config.py:219`, `TURN_DEADLINE_S` above about 300 s lets a live turn be closed as dead: only over-counts, default is 60. `config.py:230`: not reachable at the default.
- `ledger_export.py:396`, a turn that settles with zero spend between export and import is charged its reservation: over-count, stated limit L3.
- `ledger_export.py:315`, a tenant with no ledger row is not exported: stated limit L1.
- `ledger_export.py:392`, one unknown tenant refuses the whole file: decided.
- `ledger_export.py:459`, only the error class is logged; the "no bucket" exit has no test: exit code 1 is right.
- `pipeline.py:588`, a rerank skipped for budget is not shown to the client: decided, no contract change.
- A second cancel on the very next await leaves one dead pooled connection: SQLAlchemy behaviour; no money lost.

## Follow-ups (real, but outside this ticket)

- **E2-T12:** the fallback calls `_top_up(fallback_request, fallback_body)`; False means retrieval only. Check `cancelling()` before that call and before the retry.
- **E4:** ingest reserves per batch (at most 2 min) with its own uuid and passes tenant, turn and month. Bound parent and history size: a body over 1 MiB gets a local 413 on every retry of that conversation. E4-T10: limits 4, 5 and 8 USD, fixed tenant ids, and an `fa_owner` policy on `tenants`, because today only a superuser can set `monthly_budget_usd`.
- **E5:** runner files use `LedgerRow` and `row_line`; bind the eval tenant, or rows are refused; judge and eval reserve for themselves; count skipped reranks.
- **E7:** `s3:ListBucket`, else the first `mtd` of a month exits 1; only the env-down role writes `ledger/`; keep the ALB `server` header on; decide on a `--month` option, because the tail of an ended month cannot be exported; export while the api serves loses later turns (L2); index `llm_ledger (tenant_id, month)` when the table is large.
- **E8:** alarms on `budget_reserve_failed`, `settle_failed` and `ledger_append_failed`; if wanted, a reason in `ledger_usage_missing`. The spend gauge as `fa_worker` sees one tenant per setting and needs a tenant list. A tenant made by `tenant-create` that a rebuild does not make again blocks the import. `tenant-create` needs the same owner policy as E4-T10.
- **E9-T1:** compare provider tokens with body bytes, hidden tokens included, and read real error headers. **New:** count `estimated` rows on normal replies (cache writes above the prompt). If the byte bound holds, `_counts` can also refuse `prompt_tokens` above the request bytes and `completion_tokens` above `max_completion_tokens`, which closes the first note.
- **E9-T3:** export and import on a real environment.

## Not checked

- Live Kong, ALB, OpenAI and S3; RDS; a frozen database (existing follow-up); two imports at once.
- The integration suite on 9f5e6bc, `check_compose.sh` and `check_image.sh`: for the test stage. Round 1 ran the two ticket integration files at 1bb3072.
- Request limits against 32 or more open turns of one tenant.
- No new stream case in the unit tests: stream and `post_json` share `_counts`, and the probe ran the stream path.
- Not mutated in round 1: criterion 1, `test_top_up`, `test_settle_twice`, and the zero-cost list one entry at a time.

Reports: `research/review-code.md`, `review-security.md`, `review-database.md`, `review-ai.md` (round 2 on top, round 1 below). The parts reported the worktree clean and their containers removed; I have no shell to confirm that. The code part left a temporary copy in the session scratchpad.
