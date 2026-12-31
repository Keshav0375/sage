# E2-T13 notes for later tickets

- type: story, epic: E2 to E9, human only: no. Evidence: E2-T13/review.md, E2-T13/research.md, E2-T13/acceptance.md.

- E2-T12:
  - The fallback calls `await self._top_up(fallback_request, fallback_body)` in `gateway.py`; False (also on a database error) means retrieval only. `worst_case_usd(body)` is in `meter.py`: body bytes as input tokens plus the full output limit. Check `cancelling()` before that call and before the retry.
  - `KongTransport` files each call before it is sent and clears it when its ledger row commits or its cost is known to be 0. A fallback call must go through it. The zero list is OpenAI and Kong only: check it for the new provider. `_ESTIMATE` writes `provider='openai'`.
  - The migration head is `0010`. A test that posts to `/v1/chat` and needs an answer sets `monthly_budget_usd` (`allow_egress` in `test_chat.py` does).
  - Next edit of the files, open since T7, T8 and T9: `AT TIME ZONE 'UTC'` in the ledger backfill has no real test (removing it stays green); `EMBED_DIM` accepts more than 1024; no accept test for an https `COGNITO_JWKS_URL`.
- E4: ingest reserves per batch (at most 2 min, the clean-up closes a turn after 5 min) with its own uuid, and passes tenant, turn and month. A body over 1 MiB gets a local 413 on each retry of that conversation: bound parent and history size.
- E4-T10: limits 4, 5 and 8 USD. Today only a superuser can set `monthly_budget_usd` (FORCE RLS hides the row from `fa_owner`): add an owner policy on `tenants`. Fixed tenant ids, else an import after a rebuild fails.
- E5: runner files reuse `LedgerRow` and `row_line` of `ledger_export.py`. Bind the eval tenant, else rows are refused. Judge and eval reserve for themselves. Count reranks skipped for budget.
- E7 (T17 and IAM):
  - `s3:ListBucket`, else a missing object looks like 403 and the first `mtd` of a month exits 1. Only the env-down role writes `ledger/`. Keep the ALB `server` header on: 5xx pricing reads it.
  - Stop the api before the export: spend after the export snapshot is lost, also of turns that were open at the time.
  - Decide on a `--month` option: the tail of an ended month cannot be exported. Index `llm_ledger (tenant_id, month)` when the table is large.
- E8: alarms on `budget_reserve_failed`, `settle_failed`, `ledger_append_failed`. The spend gauge as `fa_worker` sees one tenant per setting and needs a tenant list. `tenant-create` needs the owner policy of E4-T10.
- E9-T1: compare provider tokens with body bytes, hidden tokens included (the reservation is a true bound only if a token is at least one byte), and read real error headers. Count `estimated` rows on normal replies.
- E9-T3: export and import on a real environment.
- Known limits, all closed-fail or over-count except the last two: a new reserve of a turn that settled with zero spend is accepted; a turn that settles with zero spend between export and import is charged its reservation; an ALB 502 after a Kong task dies in mid-call costs 0; a tenant whose first turn is open and has no ledger row is not exported.
- Arch (sage change after the run): 05 5.3 (`llm_ledger.cost_usd` is plain `numeric`; the per-turn round-up), 05 5.4 (`fa_eval` inserts ledger rows for the eval tenant only), 09 9.5 (turn lock, byte bound, estimate is the smaller of rest and open bounds).
