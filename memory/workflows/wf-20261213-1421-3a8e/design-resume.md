# design-resume wf-20261213-1421-3a8e (attempt 3)
- W0 DONE a2ff143e41722effe: decision-v3.md (D1..D28, ADR-040..053).
- slice b DONE a3cf6b12052608d56: 12, 13, 05, 05-1, 09; 04-2, 07 superseded; 9 assumptions flagged.

# design-finish attempt 1 (2026-12-14)
- slice a DONE a32744d52e163a17b: diagram (6), 11, README, 00 header, banners on 01-04-1,06,10.
- slice c DONE abe5447248c0219b6: 14, 08 (already AWS), decision-logs ADR-040..053 + 29 superseded lines. epic/plan.md blocked by guard -> draft memory/workflows/wf-20261213-1421-3a8e/plan-v3-draft.md (planner copies).
- skeptic a4f61b12650b54fa6: FAIL, 33 findings (skeptic-arch.md). Decisions: keep long ADR copy; run-task owns ingest; Parquet silver; schemas/events/; 80-smoke; ECS cluster/taskdefs to core; Cognito client in edge; SG egress 443+5432; llm_egress_ack on tenants; model_retirement_days = CI check; llm_spend_mtd_usd gauge; EVAL_SAMPLE_RATE=0.05, LOG_RETENTION_DAYS=3 (ASSUMPTION); HNSW gen literal inlined; assumptions b,c,d,e,f,h,i ACCEPT, a,g FIX.
- fixes: slice a DONE (a32744d52e163a17b), slice b-fix DONE (a14c74c4d4ac54675), slice c running (abe5447248c0219b6).
- NEXT: re-check by same skeptic a4f61b12650b54fa6. Boss: context/finadvisor/state.md still v2 -> rewrite in plan step.
