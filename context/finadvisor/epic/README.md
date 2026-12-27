---
github: {"owner": "Keshav0375", "status_field": "Status", "project_number": 7, "project_url": "https://github.com/users/Keshav0375/projects/7", "project_id": "PVT_kwHOBTMg2M4BqpYO", "linked": true, "status_options_set": true, "milestones": {"0": 1, "1": 2, "2": 3, "3": 4, "4": 5}, "previous_project_number": 5, "board_number": 7}
updated: "2026-12-26"
---

# Epics (v3.2, AWS)

GitHub project: https://github.com/users/Keshav0375/projects/7 (synced to v3; the v3.1 and v3.2 changes are not published yet).

Ticket keys on GitHub: `Fin-E{n}T{XX}` (file key `E1-T3` = issue title `[Fin-E1T03] ...`). Keshav codes the tickets on branch `master` (`main` stays default until v3 is done). PR titles into master must start with `[Fin-E{n}T{XX}]`; green PRs auto-merge and move the ticket (opened → In progress, merged → Dev complete). Board flow: Ready → In progress → Dev complete → In review → Closed, one epic at a time (FinAdvisor `.github/scripts/epic_flow.py`).

The delivery plan (lanes, phases, tickets by lane, critical path, planner decisions) is in [plan.md](plan.md).
Each epic folder holds `epic.md` and `tickets/`; the format is in the boss:layout skill.
The 315 v2 tickets are archived in [_v2/](_v2/) and mapped keep / merge-into / close in [v2-ticket-map.md](v2-ticket-map.md).

Epics run one at a time in number order (E0 first, E8 last), except the Production phase of plan.md; renumbered 2026-12-20 from the planning ids E14..E21.
Ticket numbers in E2 to E8 are the build order since 2026-12-27: work T1 first, then T2, and so on. No open ticket depends on a later number or a later epic. Old numbers: [ticket-renumber.md](ticket-renumber.md). A new ticket gets the number of its place in the build order, not the next free number.
Re-planned 2026-12-20 for the pruned master (Fin-E0T16): 26 tickets rewritten to build from scratch on the E0 KEEP set; see each epic.md "Re-plan 2026-12-20".
v3.1 (2026-12-25): OpenAI only, every model call through Kong (ADR-054..057); four new E2 tickets (E2-T1, E2-T2, E2-T6, E2-T7).
v3.2 (2026-12-26): Valkey, a budget per tenant and a prod profile (ADR-058..067); 12 new tickets (E2-T8, E2-T12, E7-T19, E4-T11, E7-T20..T24, E8-T9, E8-T10, E8-T8). Ten of them are prod only and form the Production phase; no demo ticket depends on them.

| Epic | Lane | Title | Tickets | Status | Issue |
|---|---|---|---|---|---|
| E0 | L-FOUND | Foundation (carried from v2) | 16 | done | https://github.com/Keshav0375/FinAdvisor/issues/1 |
| E1 | L-RAG | RAG core | 12 | done | https://github.com/Keshav0375/FinAdvisor/issues/356 |
| E2 | L-GATEWAY | LLM gateway and answer workflow | 13 | todo | https://github.com/Keshav0375/FinAdvisor/issues/355 |
| E3 | L-UI | SPA | 6 | todo | https://github.com/Keshav0375/FinAdvisor/issues/361 |
| E4 | L-DATA | Data platform | 11 | todo | https://github.com/Keshav0375/FinAdvisor/issues/357 |
| E5 | L-EVAL | Evaluation and LLMOps | 12 | todo | https://github.com/Keshav0375/FinAdvisor/issues/358 |
| E6 | L-SAFE | Safety | 7 | todo | https://github.com/Keshav0375/FinAdvisor/issues/359 |
| E7 | L-INFRA | Infra and delivery | 24 | todo | https://github.com/Keshav0375/FinAdvisor/issues/354 |
| E8 | L-OBS | Observability | 10 | todo | https://github.com/Keshav0375/FinAdvisor/issues/360 |

Total: 9 epics, 111 tickets. First slice: the whole of E2 (plan.md section 3, "First slice").
