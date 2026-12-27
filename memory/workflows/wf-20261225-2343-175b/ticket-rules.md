# Rules for the ticket step, v3.2 (boss, 2026-12-26)
> Ticket keys in this file are the old numbers (before 2026-12-27). Old to new: `context/finadvisor/epic/ticket-renumber.md`.
Source: context/finadvisor/library/research/r5/decision-v3.2.md. Section 6 = the exact list: 36 existing tickets change
(E8-T4 is in ruling 14, E4-T11 in ruling 21, E5-T12 in ruling 17), 12 are new. Section 9 = rulings, also binding. The arch in context/finadvisor/arch/ is already v3.2: link and quote it.

1. Change only what v3.2 changes in a ticket. Replace old text; do not leave the old rule beside the new one. Every changed
   rule has an acceptance criterion that names its test. Remove criteria for removed behaviour (E2-T6 `test_hard_stop_at_25`).
2. Frontmatter of an existing ticket: never touch `key`, `issue`, `status`, `branch`, `pr`. You may change `title` (E2-T6 only),
   `size` (E2-T6 to M), `depends_on` (only the rows in section 6), `arch_refs`, `updated: "2026-12-26"`.
3. New tickets: same shape as an existing ticket of the epic; `issue: null`, `status: "todo"`, `branch: null`, `pr: null`; key,
   size and depends_on exactly from section 6; file name `<KEY>-<short-slug>.md`. Prod tickets say "For: prod profile" in the
   first line of the description and state that the demo works without them.
4. Builder-ready: files to change, settings with defaults, failure behaviour, 4 to 8 testable criteria. Real AWS steps have a
   check that runs without AWS where possible (`terraform validate`, plan test, moto, compose).
5. The code is written by Keshav. Read /Users/keshav/Projects/FinAdvisor only to check that a file or function exists
   (read-only). Never change it. Write "new" for files that do not exist.
6. E2 must be buildable alone and in the order T9, T10, T1, T2, T3, T11, T12, T13, T4, T5, T6, T14, T8.
   T12 returns "no score"; T4 owns the gate branch; T6 owns all budget tables and the migration for them; T3 owns the four new
   ledger columns and their migration; T13 owns Valkey in compose and CI, the client, the cache move and the migration
   that drops `answer_cache`; T14 owns the request limits.
7. If the text of E2-T4 needs a budget before E2-T6 exists: E2-T4 only calls a small interface that always allows; E2-T6
   replaces it.
8. Also update the epic.md files (E2, E3, E4, E5, E6, E7, E8 where v3.2 changes a goal or list), epic/README.md and plan.md.
   plan.md: header v3.2 and sources, risks, phases, and a new phase "Production" after the phase 1 to 4 gates with E4-T12, E4-T13,
   E7-T16 to E7-T22, E8-T9. It is the only place where E7 and E8 mix. The tables in section 3 and the critical path row
   are generated: `python3 memory/workflows/wf-20261225-2343-175b/check_plan.py --write`.
9. Do not contact GitHub.
10. Simple English, short sentences.
