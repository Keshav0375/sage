---
name: research-docs
description: Which FinAdvisor design text is binding, how to quote it, and how to check current library docs for the versions the repo pins.
---

# Research design and library docs

## Precedence

1. `context/finadvisor/arch/architecture.md` and `context/finadvisor/arch/deep-dive/` are binding;
   newer decisions win: v3.4 (ADR-078 to ADR-081) over v3.3 (ADR-068 to ADR-077) over v3.2 over
   v3.1 over v3 (source: `context/finadvisor/arch/architecture.md`, first paragraph, and
   `context/finadvisor/arch/decision-logs.md#adr-077-everything-as-code`).
2. A section headed "(Superseded v2, GCP)" is history. So are ADR-001 to ADR-039 where marked.
   Never build from them.
3. Ticket text is newer than the arch only where it says so ("decision v3.4 wins"). Else the arch
   wins and the difference goes into `.epic/finadvisor/<epic folder>/decision.md`.
4. The repo `CLAUDE.md` is partly old (Anthropic direct, "ask the user before anything
   ambiguous"). Its coding standards hold; where it disagrees with the arch, the arch wins, and
   the factory decides from evidence and writes it in `.epic/finadvisor/<epic folder>/decision.md`.

## Where to look

- Start from the ticket's `arch_refs`. Then `context/finadvisor/arch/architecture.md` for the
  owner deep-dive of anything they do not cover.
- Versions: `context/finadvisor/arch/deep-dive/11-tech-stack.md#111-runtime-and-application`.
  The lock files win for what is installed today: `backend/poetry.lock`.
- A failed or unrun spike changes the design:
  `context/finadvisor/arch/deep-dive/10-open-questions.md#101-phase-0-spikes`, then `docs/spikes/`.
  Where a spike result differs from a ticket or the arch, the spike result wins (E2-T6).

## UNCONFIRMED is data

The arch marks facts UNCONFIRMED, ASSUMPTION, ESTIMATE, TBD or "to measure". Keep the mark in
your report. Never restate one as fact. Among them:

- Kong 3.9.5 `ai-proxy` behaviour (SSE, field pass-through, embeddings `preserve`): UNCONFIRMED.
- OpenAI rate tier, `gpt-6.1-terra` latency and tokens per second, rerank latency: UNCONFIRMED.
- CloudFront SSE on the free plan: UNCONFIRMED (S-A1).

If the ticket depends on one, say what the code does when it is false; the arch usually names the
fallback (`context/finadvisor/arch/architecture.md#6-risks-and-unconfirmed-spikes`).

## Library docs

- Use Context7 first for FastAPI, SQLAlchemy, Alembic, pydantic, Langfuse, Kong, Vite, React,
  Terraform; vendor docs for OpenAI and AWS. Ask for the pinned version, not the latest.
- Before naming an API, confirm it exists in the installed version (read the package in the
  environment, or the version's docs).
- Do not send project names, code or keys to a search service.

## Quoting

One claim, one source: `file.md#anchor` for arch, URL plus version or read date for the web.
Quote the exact sentence for limits, numbers and "must" rules. A number without a source is not
reported.
