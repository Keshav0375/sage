# SDE decisions

Newest first. Why the factory is as it is; the what is in `blueprint.yaml`.

- 2027-01-01 A merge is not a pass: `ship.py` waits for every check, because FinAdvisor `master` does not
  require all of them (PR 537 and 549 merged before their gates ended).
- 2027-01-01 A PR that a person closed is a stop. Only the person reopens it.
- 2027-01-01 A research verdict holds for the text that was read (hash in `events.jsonl`), because the
  researcher wrote `research.md` after its check in E2-T2 and E2-T16.
- 2027-01-01 Slow CI ships again and does not rebuild (`env-ci-timeout`).
- 2027-01-01 Past a limit no agent of any type starts. Without a recorded cost the run stops after
  `agents_without_cost` agents.
