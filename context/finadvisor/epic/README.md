---
github: {"owner": "Keshav0375", "status_field": "Status", "project_number": 7, "project_url": "https://github.com/users/Keshav0375/projects/7", "project_id": "PVT_kwHOBTMg2M4BqpYO", "linked": true, "status_options_set": true, "milestones": {"0": 1, "1": 2, "2": 3, "3": 4, "4": 5}, "previous_project_number": 5, "board_number": 7}
updated: "2026-12-27"
---

# Epics (v3.4, AWS)

GitHub project: https://github.com/users/Keshav0375/projects/7 (synced to v3.4 on 2026-12-28).

Ticket keys on GitHub: `Fin-E{n}T{XX}` (file key `E1-T3` = issue title `[Fin-E1T03] ...`). Keshav codes the tickets on branch `master` (`main` stays default until v3 is done). PR titles into master must start with `[Fin-E{n}T{XX}]`; green PRs auto-merge and move the ticket (opened → In progress, merged → Dev complete). Board flow: Ready → In progress → Dev complete → In review → Closed, one epic at a time (FinAdvisor `.github/scripts/epic_flow.py`).

The delivery plan (lanes, phases, tickets by lane, critical path, planner decisions) is in [plan.md](plan.md).
Each epic folder holds `epic.md` and `tickets/`; the format is in the boss:layout skill.
The 315 v2 tickets are archived in [_v2/](_v2/) and mapped keep / merge-into / close in [v2-ticket-map.md](v2-ticket-map.md).

**Code first, demo last** (2026-12-27): E0 to E8 are code with unit and integration tests; E9 is the end-to-end demo and writes no feature code. Epics run one at a time in number order. E9-T1 to T6 are the demo; E9-T7 to T11 are production, paid, and the demo does not wait for them. Frontend (`frontend/`) and backend (`backend/`) are built as separate artifacts, and deployed and rolled back separately.
Ticket numbers in E2 to E9 are the build order since 2026-12-27: work T1 first, then T2, and so on. Each ticket has a type (`story`, `spike` or `bug`): spikes come first in their epic, then the stories. No open ticket depends on a later number or a later epic. Old numbers: [ticket-renumber.md](ticket-renumber.md). A new ticket gets the number of its place in the build order, not the next free number.
Re-planned 2026-12-20 for the pruned master (Fin-E0T16): 26 tickets rewritten to build from scratch on the E0 KEEP set; see each epic.md "Re-plan 2026-12-20".
v3.1 (2026-12-25): OpenAI only, every model call through Kong (ADR-054..057); four new E2 tickets (E2-T1, E2-T5, E2-T8, E2-T9).
v3.2 (2026-12-26): Valkey, a budget per tenant and a prod profile (ADR-058..067); 12 new tickets (E2-T10, E2-T14, E8-T8, E4-T11, E8-T9, E8-T12, E8-T15, E8-T21, E8-T22, E8-T18, E8-T24, E8-T16). Ten of them are prod only and form the Production phase; no demo ticket depends on them.
v3.3 (2026-12-27): Kong is internal only and everything is code (ADR-068..077). E7 is the demo on AWS only; E8 is observability, then production, then Kubernetes (E8-T25). 20 new ticket files, one removed ticket, 130 in total. Map: [ticket-renumber.md](ticket-renumber.md).
v3.4 (2026-12-27): code first, demo last (E9, new); the frontend is a separate system (ADR-078); one workflow for one job (ADR-079). 10 epics, 150 tickets. Map: [ticket-renumber.md](ticket-renumber.md).

| Epic | Lane | Title | Tickets | Status | Issue |
|---|---|---|---|---|---|
| E0 | L-FOUND | Foundation (carried from v2) | 16 | done | https://github.com/Keshav0375/FinAdvisor/issues/1 |
| E1 | L-RAG | RAG core | 12 | done | https://github.com/Keshav0375/FinAdvisor/issues/356 |
| E2 | L-GATEWAY | LLM gateway and answer workflow | 17 | todo | https://github.com/Keshav0375/FinAdvisor/issues/355 |
| E3 | L-UI | Frontend: React app, separate from the backend | 13 | todo | https://github.com/Keshav0375/FinAdvisor/issues/361 |
| E4 | L-DATA | Data platform | 11 | todo | https://github.com/Keshav0375/FinAdvisor/issues/357 |
| E5 | L-EVAL | Evaluation and LLMOps | 13 | todo | https://github.com/Keshav0375/FinAdvisor/issues/358 |
| E6 | L-SAFE | Safety | 7 | todo | https://github.com/Keshav0375/FinAdvisor/issues/359 |
| E7 | L-INFRA | Infra and delivery | 25 | todo | https://github.com/Keshav0375/FinAdvisor/issues/354 |
| E8 | L-OBS | Observability and production | 25 | todo | https://github.com/Keshav0375/FinAdvisor/issues/360 |
| E9 | L-DEMO | End-to-end demo | 11 | todo | https://github.com/Keshav0375/FinAdvisor/issues/525 |

Total: 10 epics, 150 tickets. First slice: the whole of E2 (plan.md section 3, "First slice").
