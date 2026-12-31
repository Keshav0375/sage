verdict: PASS

Attempt 2. The diff against `history/attempt-1/plan.md` is two lines (plan.md:12, plan.md:93). The worktree is clean at `eac206a`, so attempt 1's code evidence still applies. No project test was run (no code yet).

## Acceptance criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | breaker opens, probes, success closes, window, 429 | ok (rechecked `test_half_open_probe`; other three tests carried over) | plan.md:12, :85, :113; trace below |
| 2 | terra 500,500 then luna; open breaker skips terra | ok, carried over | attempt 1; plan lines unchanged |
| 3 | both fail; drop after delta | ok, carried over | attempt 1 |
| 4 | 101st raises Busy; freed or cancelled slot | ok, carried over | attempt 1 |
| 5 | Busy to SSE error | ok, carried over | attempt 1 |
| 6 | shed ladder | ok, carried over (the store line changed, see below) | attempt 1; plan.md:93 |
| 7 | recovery | ok, carried over (the store line changed, see below) | attempt 1; plan.md:93 |
| 8 | top_up False | ok, carried over | attempt 1 |
| 9 | transport error twice | ok, carried over | attempt 1 |
| 10 | real transport against stub Kong | ok, carried over | attempt 1 |

## `test_half_open_probe` traced

`python3 -I` model of the breaker and retry of plan.md:85 and :113. Numbers are `/llm/answer` requests per turn: four terra-500 turns, then 29.9 s, the 30 s probe (200), and two terra-500 turns.

| Code | Result | Test |
|---|---|---|
| probe success closes and clears | `[2,2,1,0]`, 0, 1, **2, 2** | green |
| probe success only given back (never closes) | `[2,2,1,0]`, 0, 1, **1, 0** | red: the failing probe reopens, `blocked` stops the retry |

The finding of attempt 1 is closed.

## Wait expression (plan.md:93)

`now + wait if wait is not None else None`, run with `now = 100.0`:

| wait | until | Meaning |
|---|---|---|
| None | None | no end time; the 10 s test call applies; no TypeError |
| 0.0 | 100.0 | a real end time, already due: `level()` drops it at once (`clock() >= until`, plan.md) |
| 5.0 | 105.0 | level ends 5 s later |

The old form turned an end time of exactly 0.0 (`now = 0`, `wait = 0`) into None; the new one does not. No listed test relies on that.

## Other checks

| check | result | evidence |
|---|---|---|
| diff touches nothing else | ok | `diff history/attempt-1/plan.md plan.md` |
| matches research design | ok | research.md:75-77 (probe success closes and clears; give-back only on cancel, 429, other 4xx) |
| paths, callers, change together, arch, providers, map rules, scope, commands | ok, carried over | attempt 1; the diff adds no path, symbol, key or command |

## Fix
None.
