# finadvisor: state

## Now
- 2026-12-15 v3 PLAN READY (workflow wf-20261213-1421-3a8e, step plan). Architecture v3 is AWS
  (ECS, RDS PG17, CloudFront, Cognito, Anthropic direct via an in-process `llm_gateway`, Kong 3.9.5
  plain proxy, real public corpus S1-S4, synthetic firms and evals): arch/architecture.md,
  arch/deep-dive/12-ai-system.md, 13-evaluation-and-llmops.md, 14-delivery-workflows.md,
  ADR-040..053, library/research/r5/decision-v3.md (D1..D28).
  Plan: epic/plan.md (lanes, phases 0-4, critical path); 9 epics (E0, E14-E21), 95 tickets; v2
  epics archived in epic/_v2/, every v2 ticket mapped in epic/v2-ticket-map.md.
  Check: memory/workflows/wf-20261213-1421-3a8e/plan-check.md.
- BUILD PAUSED (Keshav 2026-12-13). In-progress tickets kept with their branches: E0-T8, E0-T13,
  E2-T5 (now E14, Kong 3.9.5), E9-T1 (now E20, blocked).
- NEXT: sync the GitHub board, project #7 (https://github.com/users/Keshav0375/projects/7), to v3:
  epic and ticket issues for E14-E21, close or relink v2 issues per v2-ticket-map.md. Then review.
  Build starts only when Keshav says so.
- History (v1, v2, round 4) is in the git history of this file and in library/research/.

## Open decisions
- (only scope, compliance or money; agents resolve the rest with evidence)
- Human labelling (Keshav): E18-T5 span-verify 150 items (~6 h), E18-T7 judge labels 150 outputs (~3-4 h).
- Accounts: AWS account (free plan), Langfuse Hobby keys, Anthropic and Voyage keys; missing ones get demo stand-ins.

## Blockers
- (none)
