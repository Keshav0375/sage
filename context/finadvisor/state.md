# finadvisor: state

## Now
- 2026-12-15 v3 PLAN READY (workflow wf-20261213-1421-3a8e, step plan). Architecture v3 is AWS
  (ECS, RDS PG17, CloudFront, Cognito, Anthropic direct via an in-process `llm_gateway`, Kong 3.9.5
  plain proxy, real public corpus S1-S4, synthetic firms and evals): arch/architecture.md,
  arch/deep-dive/12-ai-system.md, 13-evaluation-and-llmops.md, 14-delivery-workflows.md,
  ADR-040..053, library/research/r5/decision-v3.md (D1..D28).
  Plan: epic/plan.md (lanes, phases 0-4, critical path); 9 epics (E0, E7-E3), 95 tickets; v2
  epics archived in epic/_v2/, every v2 ticket mapped in epic/v2-ticket-map.md.
  Check: memory/workflows/wf-20261213-1421-3a8e/plan-check.md.
- E0 (foundation) is merged and done (Fin-E0T16 is PR #459). Its workflow wf-20261220-1535-af99 is still open in the records only.
- E1 (RAG core) BUILT 2026-12-24, workflow wf-20261223-2257-8e42: all 12 tickets are merged into FinAdvisor
  `master` (PRs #460 to #472). Review: memory/workflows/wf-20261223-2257-8e42/epic-review.md.
  - Not met: the gate thresholds are fitted on a demo set only. E5-T10 fits them on the real golden
    set and closes issue #409 (E1-T8 criterion 3).
    Keshav moved #409 to the E5 epic on the board (2026-12-24); the ticket file stays in E1.
  - UNVERIFIED (no accounts): real Voyage key (latency, rerank reply), Cognito pool, RDS roles.
  - Limits and items without an owner: memory/workflows/wf-20261223-2257-8e42/arch-fixes.md and
    arch/deep-dive/10-open-questions.md (10.3).
- 2026-12-24 ARCH v3.1 (Keshav): OpenAI (Ollama too, until D40), every model call through Kong with a custom Langfuse
  plugin, OpenAI embeddings, no Voyage or Anthropic. ADR-054..057, library/research/r5/decision-v3.1.md (D29..D39).
  It replaces the provider parts of the v3 lines above. Epics E2-E8, their tickets and board #7
  are at v3.1 since 2026-12-25 (100 tickets; new: E2-T1, E2-T3, E2-T7, E2-T8 = #473..#476). The merged E1 Voyage code stays until E2-T7 and E2-T8.
- 2026-12-25 D40 (Keshav): Ollama and the local model route are removed. OpenAI is the only model provider; Kong has five
  `/llm/*` routes. Ticket #377 is removed; E2 had 11 tickets, 99 in total. New diagrams: arch/architecture-diagram.md
  (one big picture + nine details).
- 2026-12-27: tickets of E2 to E8 renumbered; number = build order. Map: epic/ticket-renumber.md. This file uses the new numbers.
- 2026-12-27 ARCH v3.3 (Keshav): no user path to Kong (user -> CloudFront + WAF -> public ALB -> api -> internal ALB ->
  Kong -> OpenAI), ECS Fargate, Docker images in ECR with rollback, everything as code. ADR-068..077, deep-dives 15 and
  16, library/research/r6/decision-v3.3.md. 130 tickets (32 new issues); GitHub issues, epic order and board #7 match the
  files. E8 is now "Observability and production"; Kubernetes files are the last ticket (E8-T25). Issue #364 is removed.
- 2026-12-28 v3.4 APPLIED (Keshav): all code with unit and integration tests in E2 to E8, the end-to-end demo as the last
  epic E9 (#525; E9-T7..T11 are the paid production runs, the demo does not wait for them). React SPA separate from the
  backend (arch/deep-dive/17-frontend.md), seven PR workflows with one gate each, separate index, evaluation and deploy
  workflows, coverage gate in E2-T4. 150 tickets, 10 epics; issues, order and board #7 are published from the files.
  Decision: library/research/r6/decision-v3.4-build-first-demo-last.md. Keys: epic/ticket-renumber.md.
  UI (2026-12-28, Keshav): Claude style with NotebookLM sources (arch/design-system.md, ADR-080); step list for each answer (ADR-081).
  Each ticket has a type (story, spike, bug): label and board field `Ticket type`. Spikes come first in every epic.
- NEXT: E2 (LLM gateway), first ticket E2-T1 (#473). The build starts only when Keshav says so.
- History (v1, v2, round 4) is in the git history of this file and in library/research/.

## Open decisions
- (only scope, compliance or money; agents resolve the rest with evidence)
- Human labelling (Keshav): E5-T5 span-verify 150 items (~6 h), E5-T7 judge labels 150 outputs (~3-4 h).
- Accounts: AWS account (free plan), Langfuse Hobby keys, an OpenAI key with prepaid credit; missing ones get demo stand-ins.

## Blockers
- (none)
