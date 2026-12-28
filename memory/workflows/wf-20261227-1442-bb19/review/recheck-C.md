PASS after corrections (boss:reviewer, 2026-12-28, own grep): D1 closed at E8-T13:22, :38 and arch 08:92; D2 closed at E8-T20:31, :54. The checker's original report (a8556cf5ca2f9e8b4) follows unchanged.
FAIL

# Recheck C: text corrections of recheck-A and recheck-B

Rows: 24 checked, 24 closed, 0 open, 0 wrong. Check 2 found 2 contradictions (fix). No blocker.
Paths are relative to context/finadvisor/. E = epic/<epic folder>/tickets (ticket id stands for its file).

## 1. Rows

| row | state | present text at |
|---|---|---|
| A-W1 | closed | E5 epic.md:38 |
| A-N1 (ruling: override file) | closed | E3-T12:32; arch/deep-dive/17-frontend.md:237; E9-T1:29 |
| A-F1 | closed | E4-T10:21, :39 |
| A-N2 | closed | E3-T2:67 |
| A-N3 | closed | E6-T4:37 |
| A-N4 | closed | arch/deep-dive/08-security-and-privacy.md:167 |
| A-N5 | closed | E4-T10:45 |
| A-N6 | closed | E5-T12:43 |
| B-F1 (listed edits) | closed | E8-T9:8, :29, :45; E9-T7:29 (but see D2) |
| B-F2 (binding text) | closed | E9-T10:28 |
| B-F3 (listed edits) | closed | E7-T7:44, :62 (but see D1) |
| B-n1 | closed | arch/deep-dive/16-everything-as-code.md:73 |
| B-n2 | closed | arch/decision-logs.md:67 |
| B-n3 | closed | arch/deep-dive/14-delivery-workflows.md:111 |
| B-n4 | closed | E7-T3:48 |
| B-n5 | closed | E7-T14:34 |
| B-n6 | closed | E8-T24:8 |
| B-n7 | closed | E8-T18:27 |
| B-n8 | closed | E9-T3:31 |
| B-n9 | closed | E9-T3:29, :31 |
| B-n10 | closed | E9-T1:8 |
| B-n11 | closed | E9-T5:30 |
| B-n12 | closed | E9-T5:34 |
| B-n13 | closed | E9-T11:28 |

## 2. Other files

9100: clean. Every hit (E3-T12:32, :33, :49; arch 17:237; E9-T1:29) agrees with the override file; none says `api` always publishes it.
B-F2: no contradiction found.

### D1 (fix, against B-F3): the prod role and the arch roles row still allow `ledger/*` only
`export` also writes `langfuse-units/<YYYY-MM>.json` (E8-T6:22), so this role gets access denied.
- E8-T13:22: `Ledger import (export and import): get and put on `ledger/*`.` -> `Ledger import (export and import): get and put on `ledger/*` and `langfuse-units/*`.`
- E8-T13:38: `(ledger import on `ledger/*`, no S3 grant for `eval-probe`)` -> `(ledger import on `ledger/*` and `langfuse-units/*`, no S3 grant for `eval-probe`)`
- arch/deep-dive/08-security-and-privacy.md:92: `S3: ledger import gets and puts `ledger/*`,` -> `S3: ledger import gets and puts `ledger/*` and `langfuse-units/*`,`

### D2 (fix, against B-F1): the runbook order has no demo bootstrap apply
E8-T20:31 lists step 0 "in this order" and ends it at the id commit. Following it, the step 4 copies from the demo account are refused. E9-T7:29 has the apply; the runbook does not.
- E8-T20:31: after `(rebuild the reaper Lambda package if E7-T20 made one)` add `; after the merge, from a laptop with demo credentials, apply `terraform/bootstrap/` with `profile=demo` (the repository policy and the bucket policy of E8-T9 item 5), keep the plan`
- E8-T20:54: `` `prod_account_id`, reaper package) `` -> `` `prod_account_id`, reaper package, `bootstrap` apply with `profile=demo`) ``

## 3. depends_on

Script over all 150 files in epic/E*/tickets; 150 rows in plan.md section 3, no extra or duplicate row.
- depends_on equal to the plan.md row: 150 of 150.
- Later dependency: one besides the known E1-T8: E1-T4 -> E1-T12 (E1-T4 file; plan.md:92). Both are done and done tickets keep their numbers. Nit, no change proposed.

## Not checked
- Nothing run: no tests, compose, check_plan.py or links.py. No GitHub, AWS or web check.
- Contradiction search was by grep on the key terms of B-F1 to B-F3, then the hits; other files were not read in full.
