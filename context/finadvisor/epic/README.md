---
github: {"owner": "Keshav0375", "status_field": "Status", "project_number": 7, "project_url": "https://github.com/users/Keshav0375/projects/7", "project_id": "PVT_kwHOBTMg2M4BqpYO", "linked": true, "status_options_set": true, "milestones": {"0": 1, "1": 2, "2": 3, "3": 4, "4": 5}, "previous_project_number": 5, "board_number": 7}
updated: "2026-12-15"
---

# Epics (v3, AWS)

GitHub project: https://github.com/users/Keshav0375/projects/7 (synced to v3).

Ticket keys on GitHub: `Fin-E{n}T{XX}` (file key `E16-T3` = issue title `[Fin-E16T03] ...`). Keshav codes the tickets on branch `master` (`main` stays default until v3 is done). PR titles into master must start with `[Fin-E{n}T{XX}]`; green PRs auto-merge and move the ticket (opened → In progress, merged → Dev complete). Board flow: Ready → In progress → Dev complete → In review → Closed, one epic at a time (FinAdvisor `.github/scripts/epic_flow.py`).

The delivery plan (lanes, phases, tickets by lane, critical path, planner decisions) is in [plan.md](plan.md).
Each epic folder holds `epic.md` and `tickets/`; the format is in the boss:layout skill.
The 315 v2 tickets are archived in [_v2/](_v2/) and mapped keep / merge-into / close in [v2-ticket-map.md](v2-ticket-map.md).

| Epic | Lane | Title | Tickets | Issue |
|---|---|---|---|---|
| E0 | L-FOUND | Foundation (carried from v2; 12 done) | 15 | https://github.com/Keshav0375/FinAdvisor/issues/1 |
| E14 | L-INFRA | Infra and delivery | 15 | https://github.com/Keshav0375/FinAdvisor/issues/354 |
| E15 | L-GATEWAY | LLM gateway and answer workflow | 8 | https://github.com/Keshav0375/FinAdvisor/issues/355 |
| E16 | L-RAG | RAG core | 12 | https://github.com/Keshav0375/FinAdvisor/issues/356 |
| E17 | L-DATA | Data platform | 11 | https://github.com/Keshav0375/FinAdvisor/issues/357 |
| E18 | L-EVAL | Evaluation and LLMOps | 13 | https://github.com/Keshav0375/FinAdvisor/issues/358 |
| E19 | L-SAFE | Safety | 7 | https://github.com/Keshav0375/FinAdvisor/issues/359 |
| E20 | L-OBS | Observability | 8 | https://github.com/Keshav0375/FinAdvisor/issues/360 |
| E21 | L-UI | SPA | 6 | https://github.com/Keshav0375/FinAdvisor/issues/361 |

Total: 9 epics, 95 tickets. First slice: plan.md section 3, "First slice".
