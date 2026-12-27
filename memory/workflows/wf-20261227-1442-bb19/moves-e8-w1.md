# Moves from E8-T1..T8 (writer e8-w1)

| id | old key now (new number) | criterion | E9 ticket | test in its place |
|---|---|---|---|---|
| M-e8-w1-01 | E8-T3 (E8-T3) | Given a built env after a smoke chat, when `aws cloudwatch list-metrics --namespace FinAdvisor` runs, then at most 10 distinct metric names are listed. (Also check on the env that the dashboard `fa-<env_id>` exists with its widgets.) | E9-T3 | `backend/tests/observability/test_metrics.py::test_demo_at_most_ten`; dashboard: `tests/infra/test_dashboard.py::test_one_dashboard` |
| M-e8-w1-02 | E8-T4 (E8-T4) | Given a built env, when `aws cloudwatch set-alarm-state` forces `fa-llm-spend` to ALARM, then the SNS subscriber receives one message (manual check on a built demo env, result noted in the PR). | E9-T3 | `tests/infra/test_alarms.py::test_spend_alarm_reaches_topic` |
| M-e8-w1-03 | E8-T4 (E8-T4) | Given `env-down` then `sweep`, then no `fa-*` alarm remains and the SNS topic still exists. | E9-T2 | `tests/infra/test_alarms.py::test_alarms_destroyed_topic_kept` |
| M-e8-w1-04 | E8-T5 (E8-T5) | Given 20 smoke requests, then `docs/spikes/langfuse-units.md` is committed with the measured units per request, plugin generations included, against the ~100 per request budget (`test -s docs/spikes/langfuse-units.md`). | E9-T3 | `backend/tests/observability/test_langfuse_budget.py::test_units_per_turn_under_budget` |
| M-e8-w1-05 | E8-T6 (E8-T6) | Given a built env with 3 ledger rows, when `env-down` then `env-up` run, then month-to-date after import equals the earlier total (run on a demo env, both totals noted in the PR). | E9-T3 | `backend/tests/integration/test_preflight.py::test_export_import_keeps_mtd` |
