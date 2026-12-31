# E2-T13 research check, attempt 2 (second pass)

```
verdict: PASS
```

The three failures of the first pass are fixed. Every money rule has a row, no row has equal right and
broken values, the changed NO TEST reasons are true, no false fact found. Worktree HEAD e477289.
Four test texts need one more line each (below); the planner must copy them.

## The three fixes

| claim or check | result | evidence |
|---|---|---|
| I6, new T2 data (B has a last-month NULL-turn row) | true | first pass, Postgres: T0 in the file, 0.004 / 0.019. Python emulation now: same, uuid5 row absent / present |
| new T2 data keeps the other T2 rows red | true | emulation of export, import, settle: right A .015/.004, B .015, I7 .005; I5 .015; I7 .004; M4 .019; M9 NOT NULL (A and B); M11 0. L10 uses its own tenant |
| I10 broken value | true | `tenant_budget` FK fails at recompute, both exit 1, rows stay in the broken one (first pass, measured) |
| L12 new row | true | DT2: without `month =` D1's close locks all of D's month rows and waits on the held one; "D1 gone" True / False (read) |
| S16 NO TEST | true | a uuid5 key clashes only if the synthetic row sits beside the open reservation; I6 (import) and R16 (reserve) exclude it |
| E25 NO TEST | true (default key) | SUM >= amount means ledger rows exist, so the ledger half knows the turn; a key holds synthetic rows of one month only |
| I17 NO TEST | true | the reserve or settle that made the turn known set that month |

## Carried over and re-run

| claim or check | result | evidence |
|---|---|---|
| diff against attempt 1 | 12 removed or changed lines, the same harmless ones as in the first pass | `diff history/attempt-3/research.md research.md` |
| N1 to N7 | all present | grep |
| code facts, paths, callers, arch quotes, SQL numbers (SR, TU, ST, DT1, UM, T1, T9) | hold | first pass; text and HEAD unchanged |
| T5: E12, E15 to E24 in one database and one old object | right code: all pass; each break turns its own check red (E17 also E12; E18, E22 also E24; E20 also E22); E25 nothing, as stated | throwaway Python emulation, not Postgres |
| entry logic X18 to X25 | each break red in K, CR or Z | emulation |
| X31 | all started at once, L .5, drain .75: 0 pending / 3 pending | emulation with asyncio |
| X1 to X17, X26 to X30, X32 to X36, W1 | red with the plan's test texts plus the Edits table, or true NO TEST (X2, X13, X36) | read; `prices.py:24-29` (embed output 0, terra and luna write price above input) |
| E1 to E11, E13, E14, E26 to E30 | red or true NO TEST (E6, E30); E26 needs note 1 | read |
| P1 to P8, D1 to D12 | red or true NO TEST (D5, D9); D6 sizes .0247 / .0188 / .0208 agree with P3 | read |
| no rule without a row | none found. The export's reservation read has no tenant-filter row of its own: same RLS reason as M14 | ticket rules, 13 statements, P5 algorithm |

## Gaps, not failures (exact fix for the plan)

1. **E26, T6 (most important).** No data says what the other writer puts. With opaque bytes (`b"theirs"`)
   the read-after-database break exits 1 through E29 and T6 stays green. Fix: the writer puts one valid
   12-key ledger line that differs from the old object.
2. **X29, LS.** Name the `call_later` delay: 0.5 s (under `SHUTDOWN_DRAIN_S` 1.0, over the time an exit
   without drain takes).
3. **W1.** `transport` is a local of `main.py`: assert `chat.budget._transport is chat.gateway._transport`.
4. **X35, K.** The row says "K: 100", but plan 4 K and the Edits table add no such case. Add one K body with
   `max_completion_tokens: 100`. (UM and `test_post_json_without_usage_is_estimated[aux_body_limit]`
   already go red for "ignore it", so nothing is unproved.)

Minor, not money: X26 "other turn returns at once" needs `asyncio.timeout(0.5)` around
`drain(other, limit_s=5)`; "a refused rerank writes no cache entry" has no assert (add `cache_key` to R20).

## Missing

Nothing.
