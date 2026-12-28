---
name: layout
description: The binding layout of sage/context/<p>/ — library, arch (architecture.md, architecture-diagram.md, decision-logs.md, deep-dive/, state.md), epic folders with Markdown tickets, state.md — and the ticket frontmatter format. Load before reading or writing any project file.
---

# Project layout

All project knowledge lives in the sage repo under `context/` (the boss finds it from its own folder, or the option `sage_root`
points here). The repo is public on purpose: it shows how a project is planned with agents.

```
context/
  registry.json            projects, kinds, local repo paths
  policy.json              roles, model/effort tiers, caps, permissions, budgets, prices (boss mod)
  .runtime/                git-ignored scratch: builder ledger, context packs, drafts
  _inbox/state.md
  <p>/
    state.md               project state: Now, Open decisions, Blockers, Resume command
    library/               every resource an agent used
      index.md             one row per source: id | title | link | type | date read | licence | used in
      research/<round>/    evidence notes, skeptic verdicts, proposals, decision drafts (.md)
      files/               raw downloads (PDF, HTML, ZIP) — git-ignored, never committed
    arch/
      state.md             arch status: what is decided, validated, open
      architecture.md      the whole architecture explained, top down, linking each deep-dive
      architecture-diagram.md  the full-flow Mermaid diagram; every node names its deep-dive file
      decision-logs.md     ADRs, newest first, with the reasoning and the strongest dissent
      deep-dive/<nn>-<slug>.md  one key component or concern per file, small (≤ 250 lines)
    epic/
      README.md            GitHub project link, phases, epic order, status table
      <E>-<slug>/
        epic.md            frontmatter + goal, scope, ADRs, exit criteria
        tickets/<E>-T<m>-<slug>.md
```

What the factory did lives beside it, in `memory/` (see `memory/README.md`): events, workflow
state, provenance, worker reports, failures, KPI snapshot, and the resume data.

## Rules
- Agents write only inside their project folder. Research output goes to
  `library/research/<round>/` (committed); only transient scratch goes to `context/.runtime/`.
- Every source an agent cites gets a row in `library/index.md`. Downloads go to `library/files/`.
- Never commit secrets, credentials, personal data of real people, or third-party documents
  without a reuse licence; those stay in `library/files/` or `.runtime/`.
- `architecture-diagram.md` is the map: each component node carries the deep-dive file name, and
  each deep-dive starts with a link back to the diagram and to `architecture.md`.
- A ticket's `arch_refs` point at `deep-dive/<file>.md#<heading>` or `decision-logs.md#adr-<n>`.
  A phase or builder reads only the deep-dive files its tickets name.
- `decision-logs.md` keeps every ADR; a superseded ADR stays, marked `Superseded by ADR-<n>`.

## Ticket file
Frontmatter values are JSON (valid YAML), one key per line, in this order:

```markdown
---
key: "E1-T3"
title: "User table and migration"
type: "story"
epic: "E1"
repo: "FinAdvisor"
size: "S"
status: "todo"
depends_on: ["E1-T1"]
arch_refs: ["deep-dive/05-data-model.md#tables", "decision-logs.md#adr-002"]
issue: null
branch: null
pr: null
updated: "2026-11-07"
---

## Summary
One sentence.

## Description
What to build and why.

## Acceptance criteria
- [ ] Given … when … then … (each one a check that can fail)
```

- `type` is `story` (coding work), `spike` (a question to answer before the coding) or `bug`. GitHub shows it as a label with the
  same name and in the board field `Ticket type`.
- `status` is one of `todo`, `in_progress`, `review`, `done`, `blocked`.
- `issue` is `null` until published, then `{"repo":"o/r","number":12,"id":123,"url":"…"}`.
- A key can change only by the rules in "Update epics and tickets". Size `L` means split the ticket. A ticket with no `arch_refs` is not ready.
- During a build, change frontmatter only through `mcp__boss__ticket_update`.

## Update epics and tickets
The ticket number is the build order. The person who builds works T1 first, then T2, and so on.

1. **Number = place in the queue.** Spikes come first in their epic, then the stories. A spike that needs product code from a story
   of its epic is written again so that it runs on throwaway code. A ticket never depends on a higher number in its epic, or on a later epic. A ticket that
   needs work from a later epic belongs to that later epic. Production-only tickets come last in their epic.
2. **A new ticket gets the number of its place,** not the next free number. Move the open tickets after it up by one. After you
   remove a ticket, close the gap.
3. **Fixed numbers:** a ticket with a branch or a pull request (open or merged), or with status `in_progress`, `review` or
   `done`, keeps its number. Put new work after it. Change a fixed number only when Keshav asks.
4. **One change, all places.** Change these together: file name and folder, `key`, `epic`, every `depends_on`, every mention in
   `epic/`, `arch/` and `state.md` (also short forms such as `T10` and `T4..T6`), `epic.md` lists, `epic/README.md` counts and
   `plan.md`. Use one old-to-new map in one pass, so that two swapped numbers do not mix. Do not edit old research or `memory/`.
5. **Record it** in `epic/ticket-renumber.md`: old key, new key, issue, title.
6. **GitHub in the same run:** issue title, issue body, parent epic, sub-issue order (= number order), and the board fields Task ID
   and Epic. Save the titles and bodies first. Two issues never have the same key: a removed ticket gets the title
   `[Removed] ...`.
7. **One writer.** Before you start, check that no other session or agent edits or checks the same files.
8. **Check before you report:** no duplicate key, no gap, no dependency on a higher number, no cycle, all links resolve, and the
   order on GitHub is the same as the order of the files.

## Epic file
`epic.md` frontmatter: `key`, `title`, `phase`, `phase_name`, `repo`, `status`, `depends_on`,
`arch_refs`, `issue`, `updated`; body: Goal, Scope, ADRs, Exit criteria.
`epic/README.md` frontmatter: `github` (`{"owner","project_number","project_url","status_field"}`)
and `updated`; body: phases and the epic order line, and a status table.
