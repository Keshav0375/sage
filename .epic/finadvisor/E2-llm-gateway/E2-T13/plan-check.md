# E2-T13 plan check, attempt 4

```
verdict: PASS
```

`P` = E2-T13/plan.md, `R` = E2-T13/research.md, `W` = context/.runtime/sde/worktrees/E2-T13 (HEAD e477289, clean).

| check | result | evidence |
|---|---|---|
| every acceptance criterion has a test | ok | P:11-22 against the ticket's 12 boxes |
| every tested rule of R is mapped to a test | ok | script over R rule tables and P:45-81: 212 rows, 30 NO TEST, 0 tested rows unmapped, 0 NO TEST rows mapped; each row maps to the test R names |
| every row of "Edits to plan.md attempt 3" is in P | ok | Z, K, CR, BI, CAP P:147-153; LS W1 P:170; FT, PR, DT, SR, SC, UM P:175-188; R20 P:205; T1, T2, T3, T5, T6, T8, T9 P:217-234. None missing |
| "Data" values of R written into the steps | ok | P:175-188, P:217-234 read against R "Data" |
| nothing lost against attempt 3 | ok | `diff history/attempt-4/plan.md plan.md`: test names only added (2); each removed line has a fuller replacement; T5 cases 2, 4a, 4b, 4c kept |
| plan contradicts R or ticket | ok | departures from the ticket wording are R decisions 2, 6 and D20, recorded in decision.md:114-121 |
| no `after merge` dodge | ok | none marked |
| paths and symbols | ok | `ls`/`grep` in W: test_lifespan.py:41, test_chat.py:199,214, session.py:13, migration head 0009, probe 0010 file, scripts of "Commands" |
| callers | ok | `grep -rln AlwaysAllowBudget`: budget.py, main.py and the 10 test files of P:245; `_top_up` gateway.py:94,102; `_writes` test_transport_ledger.py:260,266, support.py:251 |
| change-together table | ok | P:108-111, P:238-248 |
| arch match | ok | 09 9.5 and ADR-062 read; departures as above |
| stale providers, scope | ok | none added |
| R's numbers and SQL, P1-P5 code texts | not checked | settled by research-check; not re-run |
| tests run | not checked | no code exists yet |

## The four defects of try 3

| defect | state | plan line |
|---|---|---|
| 1 settle `ceil` untested | closed | P:186: two rows of 0.0000002 give 0.000001 (no ceil 0, per-row ceil 0.000002); recompute 0.000003 |
| 2 `public` in the export visit set | closed | P:222 (E15): public open turn, no ledger row in any month, not in the old object |
| 3 reservation half of `known` | closed | P:218 (I6): T0 with no ledger row, import into the same database, then real row and settle |
| 4 old real row dropped by export | closed | P:227 (E20, E21), P:228 (E22) |

## Fix
none
