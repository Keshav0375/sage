verdict: PASS
sha: 9f5e6bcd4a15480dc42640913bd8904839c6d080

`usage-details-unbounded` is closed. No single reply value can now stop a tenant or break the export. One extreme case is left as a note.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/src/llm_gateway/transport.py:148-160 (`_counts`; effect at budget.py `_close` and ledger_export.py parse_file total) | `prompt_tokens` and `completion_tokens` have no bound below int32, so enough extreme replies on turns that are open together still pass `numeric(12,6)` | Measured: 70 turns of one 5 USD tenant open together, each reply with all four counts 2147483647 (terra): 63 settle, 7 raise DBAPIError and stay open; after 6 min every reserve is None, also with limit 999999.999999; first export 0, second export 1, mtd 1. 63 turns: all settle, nothing stuck. Needs 64 such replies (terra) or 32 (gpt-6.2-sol) before the first settles, fewer turns if a turn has two such calls. Needs an upstream that reports about 2e9 tokens for a request of at most 1 MiB, so it is not the round 1 one-reply attack | none for this ticket; after E9-T1 `_counts` can also refuse `prompt_tokens` above the request bytes and `completion_tokens` above `max_completion_tokens` |

## Round 1 attack on 9f5e6bc (mock upstream, Postgres 17, moto S3, limit 5 USD)

| case | ledger row | used_usd after settle | reserve 6 min after a dead turn | export, export, mtd |
|---|---|---|---|---|
| cached_tokens 1e15 (json) | luna in=51 out=1200, 0.000606375, estimated | 0.000607, 0 open | ok; dead turn closed with estimate 0.014393625; used 0.030607 | 0, 0, 0 |
| cache_write_tokens 1e15 (json) | same | 0.000607, 0 open | same | 0, 0, 0 |
| both 1e15 (stream, terra) | in=68 out=1200, 0.006085, estimated | 0.006085, 0 open | ok; estimate 0.008915; used 0.036085 | 0, 0, 0 |

Export with the reservation still open also gave 0, 0, mtd 0. ("used 0.030607" includes the new reservation of 0.015.)

## Largest accepted reply (all four counts 2147483647)

| model | row cost USD | used_usd after one settle | after the dead turn | export, export, mtd | replies to pass 999999.999999 |
|---|---|---|---|---|---|
| gpt-6.1-terra | 15676.63062310 | 15676.630624 | closed, reserve works | 0, 0, 3 | 64th |
| gpt-6.2-sol (dearest, also the unpriced fallback) | 31353.26124620 | 31353.261247 | closed, reserve works | 0, 0, 3 | 32nd |

- One row fits `used_usd`, the 6 integer digits of an export line, 18 decimals (the row has at most 9) and the file total.
- The tenant limit stops sequential turns: after the first settle, reserve is refused for that month (measured). `mtd` exit 3 is the "real spend wins" rule of arch 9.5.
- The limit does not stop turns already open: 5 USD holds up to 333 reservations of 0.015. That is the note above. Whether the request limits allow 64 open turns of one tenant: not checked.

## Other reply values (json and stream, each: reserve, call, settle)

Every case settled with 0 reservations left; export, export, mtd afterwards: 0, 0, 0.

| reply | result |
|---|---|
| prompt or completion int32+1; prompt+cached+written 1e15; 4000-digit prompt | append fails, settle counts the whole reservation (0.015, estimated) |
| cached int32+1 or 5000 digits; 5000-digit prompt; prompt or completion float, bool, string, null | byte-bound estimate (about 0.0006). A 5000-digit number also makes `post_json` raise ValueError; the row is still written |
| cached or written float, bool, string, null; details list, int, string, null | read as 0 and priced normally at the input price (not an estimate); a wrong-typed written count loses only the 0.25x write surcharge |

## Checked and fine
- gitleaks `--log-opts=1bb3072..9f5e6bc` (1 commit) and `origin/master..HEAD` (3 commits): no leaks.
- The new diff is the bound plus tests; `tests/llm_gateway/test_transport_ledger.py`: 57 passed. No new log line, path or grant.
- `_counts` is the one reader of reply usage for the ledger, for both `post_json` and `stream`.
- `git status --porcelain` empty; container `t13-r2-sec-pg` removed.

## Not checked
- Import, grant and concurrency runs of round 1 -> excluded by the brief.
- Real Kong and OpenAI `usage` -> no paid or live calls (UNVERIFIED).
- Request limits against 64 open turns -> no Valkey in the probe.

Probe: research/probe/review-security/ (`run.sh`, `probe.py`, `probe.out`).

# Round 1 (1bb3072)

verdict: FAIL usage-details-unbounded
sha: 1bb30724670bffdda7a19878dfa3667e814a3d4f

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| fix | backend/src/llm_gateway/transport.py:155 (`_counts`; effect at budget.py:163 and ledger_export.py:52) | `cached_tokens` and `cache_write_tokens` of a reply are priced without any bound | Attack: the upstream answers 200 with `prompt_tokens` 100 and `cached_tokens` 1e15. Measured: a ledger row of 10000000.0000105 USD is written; `settle` raises DBAPIError (`used_usd` is numeric(12,6)); after 5 min every `reserve` of that tenant is None, in later months too, because the dead-turn close raises again first. The first `export` returns 0 and writes a row it cannot read back; the second `export` and `mtd` return 1. Control broken: arch 9.5 (dead turn is settled, export spans environments, spend of one bad call stays bounded). Fails closed (no free spend), but only a manual DB and bucket repair recovers. The line is older (E2-T7); the damage is new with this diff | in `_counts`: `if not (0 <= cached <= tokens_in and 0 <= written <= tokens_in): return None` (the call is then priced at its byte bound), plus one test case |
| note | backend/src/llm_gateway/transport.py:144 | a plausible-looking huge `prompt_tokens` is taken as it is | 2e9 on a 5 USD limit: `used_usd` 200.000001, the tenant gets passages only for the month. Arch 9.5 says real spend wins | none required; rejecting `prompt_tokens` above the request byte length is possible once E9-T1 has checked the bytes bound |
| note | backend/src/llm_gateway/transport.py:379 | 5xx is told apart by headers the upstream could send too | a 500 with `x-kong-response-latency`, or a 503 with `server: awselb/`, costs 0 (measured with a mock upstream). The same upstream can also report `prompt_tokens` 1 (0.000001 USD, measured), so it gains nothing extra. Whether real Kong passes these headers through: not checked | none now; E9-T1 reads the headers of a real proxied error |
| note | backend/src/llm_gateway/ledger_export.py:261 | the whole object is read into memory, no size cap | a bucket writer can run `import` or `mtd` out of memory; 33.5 MB, 100,000 rows imported in 2.5 s | E7: only the env-down role writes `ledger/` |

## What each hostile actor can achieve

- Hostile user: no spend above the limit, no other tenant's money, no refund found.
- Hostile ledger file (needs bucket write): a bad line imports nothing. A well-formed file can add ledger rows for any existing tenant (cost total up to 999999.999999 USD), which locks that tenant out and trips `mtd`; an empty object resets `mtd` to 0. It cannot lower a tenant's `used_usd` (no negative cost, `ON CONFLICT DO NOTHING`, no delete). The bucket is the trust boundary (E7 IAM).
- Misbehaving upstream: under-report spend (it is the source of `usage`), or the finding above.

## Attacks

| attack | path | outcome |
|---|---|---|
| question at REQUEST_MAX_BYTES | edge.py body count, pipeline.py:294 area, then top_up of `worst_case_usd(build_body)` at pipeline.py:675; rerank excess top-up before the rerank | reasoned: history and passages are inside the measured body; refused top-up gives passages only. Over Kong's 1 MiB: 413, nothing sent or filed |
| many parallel questions of one tenant | budget.py reserve: turn advisory lock, month row `FOR UPDATE`, limit check in a later statement | `test_parallel_reserves` and `test_top_up` passed here; no overshoot |
| repeated Idempotency-Key | pipeline.py:294 turn_id = uuid5(tenant:user:key), store.open_turn | reasoned: `resume`, no reserve, no call. A turn with ledger rows is also refused by `_INSERT_RESERVATION` |
| changed body, same key | store.open_turn request_hash | reasoned: 409 before any reserve |
| client disconnects at once, each time | pipeline.py `answer`: turn runs in its own task; `_run` settles in `finally` | reasoned (and `test_reserve_and_settle` disconnect case passed): the turn goes on and is charged. Cancelled embed (cache hit) stays filed with its bound and is estimated. No paid call whose cost is returned |
| tenant, turn, month from the request | principal only; turn_id derived; month from `this_month()`; `ChatRequest` has `extra="forbid"`; X-Request-Id accepted only as a canonical UUID (edge.py:29) | none of them can be set by the client; a key is namespaced by tenant and user |
| forged `x-kong-response-latency` / `server: awselb/` | transport.py:379 | cost 0, see note |
| usage zero, negative, wrong type, not an object | `_counts` returns None | byte-bound estimate (measured 0.000058) |
| usage 1e30 | ledger append fails (int column) | whole reservation counted (measured 0.020000) |
| usage negative `cached_tokens` | clamped to 0 in cost_usd | priced normally |
| usage huge `cached_tokens` | cost_usd | finding 1 |

## Import parser on hostile lines
Run through `ledger_export.main import` against Postgres and moto, each file = one good line + the hostile one.

| case | exit | rows inserted |
|---|---|---|
| tokens 1e30; 6000-digit integer; cost 9999999, -1, 1e9; NaN; repeated key | 1 | 0 |
| `[` x 200000; `{"a":` x 100000 | 1 (RecursionError) | 0 |
| NUL in `model`; raw NUL byte; lone surrogate; invalid UTF-8 | 1 | 0 |
| tenant id not in this database | 1 (LedgerImportRefused) | 0 |
| extra key `question`; line `{}`; blank line | 1 | 0 |
| 100,000 good rows, 33.5 MB | 0 | 100000 |

Another existing tenant's id: reasoned, it is imported (an import covers all tenants by design).

## Grants and policies of 0010 (read from pg_policies and has_*_privilege)

| item | asked by |
|---|---|
| `tenant_budget`: SELECT, INSERT, UPDATE to fa_app, fa_worker, fa_eval; no DELETE | ticket Migration bullet 3; arch 05 5.4 rows fa_app, fa_worker, fa_eval |
| `budget_reservation`: SELECT, INSERT, UPDATE, DELETE to the three | same |
| `*_app`, `*_worker`, `*_eval` tenant policies, ENABLE + FORCE | ticket bullet 3; arch 05 line 70 |
| `*_eval_pin` RESTRICTIVE, all commands, eval tenant | ticket bullet 3 ("writes included"); arch 05 row fa_eval |
| fa_worker column SELECT `tenants.monthly_budget_usd` | ticket bullet 1; arch 05 row fa_worker |
| fa_worker `llm_ledger` SELECT, INSERT and `llm_ledger_read_worker`, `llm_ledger_insert_worker` (true) | ticket bullet 4; arch 05 line 70 |
| fa_eval `llm_ledger` INSERT and `llm_ledger_insert_eval` (eval tenant only) | ticket bullet 4; decision.md E2-T13 (fa_eval eval only) |

No wider grant found. No runtime role can update `monthly_budget_usd`, or update or delete `llm_ledger`.

## Checked and fine
- Secrets: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact`: 2 commits, no leaks. New env key `PREFLIGHT_LEDGER_MAX_USD` in `.env.example` and compose holds no secret; test fixtures use moto `testing` values and demo DB values.
- New log lines and exceptions (`budget_reserve_failed`, `budget_top_up_failed`, `ledger_*`, `LedgerFileInvalid`, `LedgerImportRefused`): class names, field names, line numbers, counts only; the probe output of every hostile case showed no value, key, password or bucket data.
- Exported row: the 12 ticket keys; no question or passage text; `request_id` is a UUID.
- No paid call without a reservation: embed is `_NoEmbed` when refused; rerank is skipped; answer and retry need `top_up`.
- Cross tenant: every budget statement runs under `app.tenant_id` and also filters by tenant; `_SPENT`, `_TENANT_ROWS`, `_SETTLE` filter tenant under the open ledger policy.
- Tests run here: test_budget.py, test_ledger_export.py, test_transport_ledger.py, test_budget_calls.py: 78 passed, 2 failed (`test_chat_over_budget`, `test_reserve_db_error`: VALKEY_URL rejected by my probe environment, not a code result).
- Worktree `git status --porcelain`: empty. My container `t13-rev-sec-pg` removed.

## Not checked
- `test_chat_over_budget`, `test_reserve_db_error` -> my environment had no valid VALKEY_URL; no Valkey started.
- Real Kong, real ALB and provider headers and `usage` -> no paid or live calls (UNVERIFIED; the header split rests on research.md and its Kong measurements).
- Bytes-per-token upper bound against hidden provider tokens -> E9-T1.
- pip-audit, trivy -> lock file and Dockerfiles unchanged.

## Pieces for later tickets
- T12: any retry or fallback call must `top_up` first, as `LLMGateway._top_up` does.
- E4: ingest and online judge need their own reserve, settle and `tenant_id`/`turn_id` on the transport, else their calls are untracked.
- E5: bind the eval tenant, or `fa_eval` ledger rows are refused.
- E7 IAM and bucket: only the ledger jobs write `ledger/`, default encryption, versioning, `s3:ListBucket`; keep the ALB `server` header on.
- E8: alarm on `budget_reserve_failed`, `settle_failed`, `ledger_append_failed`.
- E9: read real error headers and real `usage`.
