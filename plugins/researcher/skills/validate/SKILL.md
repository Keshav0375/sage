---
name: validate
description: Validate and improve an existing design or decision — check each technology choice against its current official docs (Azure via Microsoft Learn, AWS, GCP, Context7 for libraries) and compare the design with well-known similar systems and vendor reference architectures. Returns keep / improve / change per decision. Trigger /researcher:validate <project> [section or ADR].
argument-hint: "<project> [arch section or ADR number]"
---

# /researcher:validate

## 1. Extract (main session or its coordinator)
Read the target from `context/<p>/arch/` (one section, one ADR, or the whole `architecture.md` and its deep-dive files by
section). List:
- every **decision** (what was chosen, and the reason given),
- every **technology** it relies on (cloud services, databases, brokers, frameworks, libraries),
  with the version when known,
- the **requirements as numbers** the design must meet.

## 2. Gather (waves of ≤ 3 per `boss:pipeline`; independent inputs only)
- One `researcher:docs-reader` per technology. Give each the decisions that rely on it and the
  numbers it must meet.
- One `researcher:reference-scout` with the problem, the scale and the cloud in use: similar
  well-known systems and the vendor's reference architecture for this workload.
- `researcher:paper-scout` only when a decision has an algorithmic core.

## 3. Challenge
Spawn `researcher:skeptic` on the decisions that the evidence calls into question.

## 4. Verdict per decision (main session or its coordinator)
One table: decision, verdict, evidence, suggested change.
- **Keep**: the official docs confirm it and the references support it.
- **Improve**: it holds, but the docs or the references show a better setting, pattern or limit
  to plan for.
- **Change**: the docs contradict it, a limit breaks it at our scale, or the references show a
  clearly better approach.
- **Unknown**: the evidence does not settle it; say what would.

## 5. Hand off
Inside `/researcher:run` or `/builder:build`, apply every `improve` or `change` that the evidence
supports through `researcher:arch-writer`, with an ADR each, and report them. When Keshav runs
this skill by itself, present the table and the top three improvements, and record his choices
with `/researcher:decide`. Save the evidence to
`context/<p>/library/research/<round>/validate-<project>.md` and add a row for every source it cites to
`context/<p>/library/index.md`.
