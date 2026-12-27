# Tickets recheck: index of the independent rechecks (2026-12-27)

**Final state: 0 BLOCKER, 0 MAJOR, 3 MINOR open.** All checkers are researcher:skeptic and wrote no ticket or arch file.

| Round | Part | Checker | Result | Report |
|---|---|---|---|---|
| 1 | E7 | a4183d15e674284cc | all listed findings FIXED; new: 2 MAJOR, 11 MINOR | tickets-recheck-e7.md |
| 1 | E8 and arch | a50f5a66a4d48e8e9 | all listed findings FIXED; new: 4 MAJOR, 9 MINOR | tickets-recheck-e8.md |
| 2 | E7 | a37aa5c3f56b81657 | 11 of 11 FIXED; new: 2 MINOR (R1, R2) | tickets-recheck-e7-2.md |
| 2 | E8 and arch | aedc9aa5ff1afe7f6 | 12 of 13 FIXED; open: N3 MAJOR | tickets-recheck-e8-2.md |
| 3 | N3, R1, R2 | a803b1354544cc48d | 3 of 3 FIXED; new: 3 MINOR | tickets-recheck-3.md |

Open, not fixed:
- MINOR E8-T12:32 does not say that the demo instance block is for `profile=demo` only.
- MINOR E8-T12:42 has no criterion "exactly one `aws_db_instance` in the plan".
- MINOR E8-T23:29 "that local value" does not say which value.
- Ungraded, not verified: the restore at E8-T23:23 sets no Multi-AZ, so the zero-drift check at E8-T23:47 could fail.

Not checked in any round: no Terraform, Kong, ECS or RDS behaviour was run; GitHub and AWS were not read.
