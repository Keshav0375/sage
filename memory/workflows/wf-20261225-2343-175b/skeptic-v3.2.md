# Skeptic check of decision-v3.2.md (2026-12-26)

**VERDICT: FAIL** (3 blocking, 13 minor). Line numbers are decision-v3.2.md unless a file is named.
Method: read the record, frame, 4 evidence files, the arch and ticket sections cited; script for cost, connections and the dependency graph
(/private/tmp/claude-501/s/103774033994/scratchpad/chk.py). No web page opened, no code run.

## Checks
1. Citations and arithmetic: HOLDS. Cost table, subtotals, totals and the bottleneck arithmetic reproduce. Cited price and limit lines say what is claimed (M1 one exception).
2. Money (D45): FAIL. B1, B2. Both suspected defects CONFIRMED.
3. Redis: isolation, fail-open and volatile-lru hold; M2-M4 (resume gap, client timeout, purge).
4. D44: FAIL. B3; M5.
5. Capacity: slots, zone-loss CPU and tier token limits reproduce; M6 (connections at max tasks).
6. Tickets: named existing tickets exist and are `todo`; 32 changed + 12 new counts right; no cycle; no E2 ticket depends on a later epic; E7-T11's closure gains only E2-T13 (no prod). M7-M9.
7. Frame and self-consistency: no frame breach found; M10-M13.

## Blocking

### B1. Nobody creates the `tenant_budget` row (lines 120-124)
- Wrong: line 121 is `UPDATE ... WHERE tenant_id AND month` and "No row back = passages only". No line of the record creates a row for a new month or tenant, or says where `limit_usd` comes from. The app role "may update only `used_usd`" (120), so the turn cannot create it. The only job named is a "nightly budget reset" (198, 203), which sets `used_usd`. As written, on the 1st of a month every tenant gets passages only.
- Evidence: `grep -n 'budget\|month' decision-v3.2.md` finds no insert or seed step (only export/import, 212).
- Smallest fix: store the limit per tenant (e.g. `tenants.monthly_budget_usd`); the worker creates this and next month's rows with `INSERT ... ON CONFLICT DO NOTHING` at start and daily (grant to `fa_worker`), seed/onboarding creates the first; add a month-rollover test to E2-T6. Do not add a second `SECURITY DEFINER` function: E4-T10 acceptance makes CI fail on one. E2 has no relay yet (E4-T7), so say what creates rows in E2.

### B2. The nightly reset overwrites reservations and can erase spend (line 123, with 121 and 203)
- Wrong: line 123 "A nightly job sets `used_usd` from the ledger". Ledger rows are written only at settle (123), so reservations of running turns are not in it. Setting the value removes them, and new turns can reserve that room again. A settle that adjusts by (actual - r) then subtracts `r` a second time. The settle formula is not written at all. A settle committing while the job runs can also be lost (the SUM uses the statement's old snapshot).
- Process death between reserve and settle: the reservation stays (safe, over-counts) until the reset, which finds no ledger row and removes it although OpenAI may have billed. The only repair is E4-T7 "marks dead turns interrupted with an `estimated` ledger row" (203): an E4 ticket, no detection time, no ordering against the reset, not in D45.
- Size: small per night off-peak (open turns x $0.015; about $9 across all tenants if it ran at the L3 peak of 615 turns), but the guard is not the invariant D45 claims.
- Also: E2-T6's export row is "exactly id, ts, provider, model, tokens_in, tokens_out, cost_usd, request_id" (E2-T6 ticket, Export). Neither line 195 nor 198 adds `tenant_id`/`turn_id`/`estimated` to it. In a rebuilt demo env the imported rows cannot be summed per tenant, so the reset would drop earlier spend and reopen the $25 stop.
- Smallest fix: a `reservation(turn_id, tenant_id, month, amount, created_at)` row written in the reserve transaction and deleted at settle; settle = `used_usd += actual - amount`; a sweep turns reservations older than 5 min into `estimated` ledger rows; reset = SUM(ledger) + SUM(open reservations) after `SELECT ... FOR UPDATE` of the budget row. Add the new columns to the export row.

### B3. D44 makes the 99.5% full-answer target unreachable on the record's own thresholds (lines 9, 24, 135, 181)
- Wrong: D44 turns every missing rerank score into passages only, and a rerank is one call, no retry, 700 ms timeout (135; E2-T12 "One call, no retry"). The latency budget allows p95 < 700 ms (arch 12.2 stage 7; E2-T1 pass threshold; line 234 revisit rule "over 700 ms at p95"). A rerank that just passes times out on up to 5% of turns: full answers 95%, ten times the 0.5% allowance for all causes. Line 181's "floor should win most of it back" is unmeasured and waits for E5.
- Smallest fix: require rerank timeout + error rate <= 0.3% (p99.7, not p95) in E2-T1 and E5-T10, with a named fallback if it fails (longer timeout or one hedged second call), or lower the full-answer target and say so to Keshav.

## Minor
- M1 (99) "CPU target 50% [C16]": C16 (aws-compute-edge.md:16) is about several metrics, not 50%. Label ESTIMATE.
- M2 (65, 69) Failover or eviction loses stream entries; a live producer's next XADD recreates the key, so a resume reads on past a hole and can end with `done` and sentences missing. Fix: the reader requires consecutive `seq`; on a gap replay the saved message or return a retryable error.
- M3 (68) "Client timeout 50 ms" also covers the blocking XREAD unless excepted (heartbeat is every 10 s).
- M4 (71) Purge: not said that the outbox row stays unpublished until the delete succeeds, nor how the 2-minute repeat survives a worker restart.
- M5 (133) Shedding at "< 20% remaining" skips rerank, so D44 stops all full answers while luna still has capacity; with no calls there are no new headers. State recovery from `x-ratelimit-reset-tokens`. Also the floor behaviour (refuse/degraded) has no build ticket: E5-T10 only fits it, and the E2-T4 row (196) does not list the gate change for "no score = passages only".
- M6 (101) Confirmed arithmetic: 1,080 during a deploy is for 12 tasks. At max 18: 810, and 1,620 during a 200% deploy, against ~1,700 (nominal 1,802), above the record's own 60% trigger and before jobs and reserved slots. Fix: state it; cap the pool (10/process = 1,080) or use a larger class.
- M7 (224, 226, 227) E7-T20 depends on E8-T4 and E8-T9 on E7-T18, so E7 and E8 interleave although plan.md builds lanes strictly in number order. Tell the planner.
- M8 (210) "a turn works with Valkey stopped": stopping one container of a Fargate task needs ECS Exec or similar (unverified). Test this in compose.
- M9 (196) E2-T4 ticket still says "Cache format (existing columns, no migration)"; the row must also say it is rewritten for Valkey.
- M10 (220) "Separate AWS account" without saying it must be on the Paid plan; a Free plan account closes and loses data [C78-C79].
- M11 (38, 100, 237) 400 GB at L3 assumes 90-day retention, but the message part stays off until a lawyer answers. Say storage autoscaling is on.
- M12 (142) 1,988 h and 4,100 h imply a 12 h peak window; line 7 says 10 h. State the floor window.
- M13 (124) Demo `platform` budget row and `llm_ledger.tenant_id` for ingest/evals: no platform tenant id or `fa_worker` grant is stated.

## Hidden assumptions
Luna stays under 700 ms far beyond p95; OpenAI passes rate headers through Kong (flagged); the nightly job runs when nothing is in flight; a demo env lives through a night; 200 ms CPU per turn and both Presidio processes fit in 4 GB (flagged unmeasured).

**Most dangerous problem:** the budget design as written has no way to start a month and then overwrites its own reservations.

## Not checked
Source web pages behind the evidence files (only the evidence lines); the Valkey memory "need" figures (41/408/2,040 MB, no arithmetic shown, unverified); Langfuse 12 units per turn; FinAdvisor code; GitHub issues and board; diagrams; the arch file list in section 5; proposals A and B; XADD/XREAD behaviour against a real Valkey.

## Recheck 2 (2026-12-26)
**PASS**: no BLOCKING item remains; 7 new minor points. Lines are the current decision-v3.2.md. No record, arch, ticket or code edited.

1. Old findings, all FIXED:
- B1 121,124 (row made at reserve; limit on tenants) | B2 122-131 (no reset; reservation rows; 3 export columns) | B3 145, 183
- M1 100 | M2 70 | M3 68 | M4 72 | M5 143, 207 | M6 102 (540 / 1,080, 64%) | M7 241 | M8 221 | M9 207 | M10 231 | M11 101 | M12 100 | M13 132-133

2. Budgets (hand walk; scratchpad/sim.py models the rules in Python, not Postgres). "Holds" = used_usd = settled + open.
- Parallel reserves: holds; row lock serialises, 10 of 20 admitted at a $0.15 limit. Settle twice: holds. Late settle after dead-turn: holds.
- Death before reserve: nothing. After reserve or mid-stream: reservation stays until the tenant's next reserve, then an estimate: holds, over-counts.
- Death before settle commit: rolls back, swept later. After commit: done. Failed ledger append: holds.
- Midnight at month end: holds (131: the turn's month; a re-reserve must lock that month's row). Ingest batch of 2 min or less: holds.
- Import with open turns: BREAKS, over-count only (N1). Spend past the limit: none found beyond N3.
- Grants: fa_app, fa_worker, fa_eval can write budget rows as line 121/132 state, with gaps N2 and N4. tenants SELECT is own + public (migration 0003), enough for reserve.

3. Rerank: consistent (24, 145, 183, 192, 207, 211, 245). p95 < 700 ms target and 1,500 ms timeout do not clash; the ladder (143) keeps rerank and recovers. Real p99.7 unmeasured.
4. Redis: gap rule, 15 s XREAD timeout and purge rule correct. One gap: N5.
5. Sections 5/6 agree with section 3. 32 changed, 12 new. chk2.py applies E4-T7 += E2-T4, E2-T13; E2-T4 += E2-T13; E4-T10 += E4-T7: no cycle over 111 tickets, no E2 ticket depends on a later epic (closure too), E7-T11 gains only E2-T13 (no prod).

New minor:
- N1 (131) Ledger rows of an open turn are counted in SUM(ledger) and again in its reservation; after settle the excess stays (sim: 1800 vs 900). The import also runs in a live env (E5-T11). Fix: SUM(ledger of that month, turn_id with no open reservation) + SUM(open reservations).
- N2 (121, 132) llm_ledger: "RLS on all" but no policy stated. Keep today's read/insert policy `true` (0003) or say how export (run as fa_app, E7-T8) reads all tenants; a tenant-only policy would export partly. fa_app cannot list other tenants. Also name SELECT on the two budget tables, and llm_ledger INSERT + SELECT for fa_worker (0003 gives it none).
- N3 (128-130) An interrupted stream is ledgered at an upper bound (body bytes / 3, E2-T3) that may exceed the reservation; used_usd can then pass the limit by that excess. Export before env-down also omits open reservations (small under-count, against "never lost", 130).
- N4 (131) Runner spend-file rows (E5-T3 sink, same row format) must now carry tenant_id = eval and a turn_id; no section 6 row says so for E5-T3.
- N5 (69) After 30 s of silence, check for a saved message before UPSTREAM_INTERRUPTED; a lost `done` entry otherwise makes the client pay for the turn again.
- N6 (132) "Longest turn ~30 s" is an estimate with no enforced turn deadline stated; a live turn swept at 5 min would be ledgered twice (over-count).
- N7 (133) UNVERIFIED: whether `eval` $2 covers a full eval run (E5-T11: 400 answers, about $3.75 at $0.0094 if all land on `eval`; which tenant they run as was not checked).

Not checked: web sources, real Postgres/RLS or Valkey behaviour, diagrams, arch section 5 file list, ticket statuses again, GitHub.

## Recheck 3 (2026-12-26)
**PASS**: R1, R2a-c and N1-N6 are fixed; no blocking error found. Lines are the current decision-v3.2.md.
- R1 FIXED 135, 218: $12 + $5 + $8 = $25; one run's 400 answers ($3.75) fit and a full budget aborts the run.
- R2a FIXED 218 | R2b FIXED 131 | R2c FIXED 131-132 (tenant set per transaction; ledger read policy stated).
- N1 FIXED 131 | N2 FIXED 132 | N3 FIXED 128, 133 | N4 FIXED 133, 218 | N5 FIXED 69 | N6 FIXED 126, 209.
- Import (read, not executed): settle or sweep takes the same row lock, and an open turn counts once; same file twice gives the same total.

Minor:
- m1 (135) A second full run in one month may not fit $8: 2 x $3.75 + $1.6 ladder = $9.1 before judge and golden-gen spend. It aborts loudly. Judge cost is not recomputed (arch 13 says ~$4.2 for answers at old text, judge extra); say "one run a month, else raise `eval` and lower a firm".
- m2 (132) "Keeps today's policy": 0003 names roles (read: fa_app, fa_eval; insert: fa_app). fa_worker and fa_eval need new policies as well as grants under FORCE RLS; E5-T11 already says so for fa_eval insert.
- m3 (211) The E2-T6 row does not say the $25 global-stop criteria (`test_hard_stop_at_25`, `LLM_MONTHLY_HARD_STOP_USD`, `test_chat_at_hard_stop`) are replaced; D45 (186) implies it. Planner should replace them.
- m4 (131) "Month" of a ledger row (by `ts`) and of a turn (by reservation) differ for a turn crossing midnight at month end; an import can move that cost by one month.
- m5 E7-T8 preflight still fails env-up at $20 total ledger while the tenant limits sum to $25.
Not checked: real Postgres/RLS, judge cost, web sources, diagrams, GitHub.
