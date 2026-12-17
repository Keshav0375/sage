# review-skeptic: FinAdvisor v3 re-plan (wf-20261213-1421-3a8e), 2026-12-15
Read-only. Root: /Users/keshav/Projects/sage/context/finadvisor.

## Item 1 PASS (one open note)
- library/research/r5/synthesis.md summary table (lines 9-165) has rows for ADR-001..ADR-039, all 39, each marked keep/change/cut (rows lines 13-51). Missing: none. Marks: 1 cut (ADR-025), keep and change otherwise.
- Deep-dives covered: README, 00 (sections 0-14, 15 rows), 01 (1.1-1.4), 02 (2.1-2.10), 03, 04 (4.1-4.13), 04-1, 04-2 (4.15-4.27), 05, 05-1, 06 (6.1-6.11), 07 (7.1-7.6), 08 (8.1-8.8), 09 (9.1-9.9), 10, 11. Row count 157 lines of table.
- As-built code: Q7 section (synthesis.md:224-229) plus library/research/r5/Q7-asbuilt.md (24 merged PRs, file:line gaps jwt.py:10, schema.sql:52, embeddings.py:11, tracing.py:24); table evidence cells cite backend/db/schema.sql:52.
- Skeptic pass: sibling files library/research/r5/skeptic-evidence.md (claims 1-19, ends "VERDICT: met") and skeptic.md (findings, Re-check, Re-check 2, ends line 162).
- Open note: skeptic.md Re-check 2 says "VERDICT: not met", one row open (synthesis row 05#5.1, line 110). Verified fixed: synthesis.md:110 now reads "ERD drops LIST partitions only (ADR-003); generation tables stay (ADR-035 KEEP)". But there is no Re-check 3 recording the fix (skeptic.md and synthesis.md both mtime Dec 13 14:39), so the skeptic file's last recorded verdict is still "not met". Fix is real, closure is unrecorded.

## Item 2 PASS (with one caution)
- ADR-040..053: all 14 exist as headings in arch/decision-logs.md (lines 7 ADR-053 ... 243 ADR-040; grep "^## ADR-0[45]" count 14) and in library/research/r5/decision-v3.md table lines 118-131. v2 ADRs carry "Superseded by ADR-0xx" markers.
- architecture.md:3 "FinAdvisor v3 (AI-system-centred RAG on the AWS free plan...)"; architecture-diagram.md:5 "FinAdvisor v3 on AWS"; AWS/ECS/CloudFront/Cognito term hits 16 and 17. Deep-dives 12-ai-system.md and 13-evaluation-and-llmops.md present; 14-delivery-workflows.md too. 13 has 0 GCP hits.
- GCP-as-target grep (Cloud Run, GCP, Cloud SQL, Pub/Sub, GKE, BigQuery, Vertex, GCS, Identity Platform): no file names GCP as the current target. Files 01, 02, 03, 04, 04-1, 06, 08, 10, 11, 12, 05, 05-1, 09, 14, README: 0-3 hits each, all of the form "v2 (GCP) superseded", "Superseded (v2, GCP)", or "no Vertex route". Caution: 04-2-source-lifecycle-and-cells.md (44 hits) and 07-scaling-failure-modes-and-recovery.md (35 hits) keep full v2 GCP bodies, each under a heading marked "(Superseded v2, GCP)", with a "> v3 (AWS):" note and "do not build from it". 07 has a full v3 section 7.0. That is labelled history, not target, but a builder grep-reading 04-2 sees many GCS/BigQuery/Identity Platform lines. 04-2 sections 4.19-4.21, 4.24 etc. carry only a header marker plus v3 note; 04-2 mermaid at lines 44-57 is GCS/BigQuery under the marker.
- skeptic-arch-confirm.md: "# Re-check 2 (final, after fix pass), 2026-12-14" at line 46, "VERDICT: PASS" (line 48). Residuals R1-R5: R4 part 3 (13.10 Holm m=3 bullet) was a non-blocking gap. Verified fixed now: 13-evaluation-and-llmops.md:115 "Stats module (m=3, Holm, D16): alpha 0.0167, z=2.394 ... 625 at delta 0.05, 243 at 0.08 and 154 at 0.10". Cosmetic leftover noted by checker (05:40 ER sketch kind omits eval) not re-verified.

## Item 5 PASS with a gap
- epic/plan.md:182-187 section 5 critical path: v3 16.0 days, 17 tickets on the chain, remaining 12.0 days (13 open tickets): E0-T13 -> E16-T2 -> E16-T5 -> E17-T2 -> E17-T3 -> E17-T6 -> E18-T3 -> E18-T5 -> E18-T6 -> E18-T7 -> E18-T9 -> E18-T10 -> E18-T11 (full chain starts E0-T3 -> E0-T9 -> E0-T11 -> E0-T12 -> E0-T13). v2 row: 27.0 days, 31 tickets.
- state.md:9 "Plan: epic/plan.md (lanes, phases 0-4, critical path); 9 epics (E0, E14-E21), 95 tickets" and "v3 PLAN READY" (line 4). It records the plan and points to plan.md but does NOT itself quote the critical path (no length, no chain). So "same path/length" cannot be compared line against line; state.md defers to plan.md. Count verified: 15+15+8+12+11+13+7+8+6 = 95 ticket files.
- Compare with plan-check.md: round 1 computed chain via E17-T4 (not E17-T6), 14 remaining / 18 total tickets; plan.md says 13 open / 17 on chain. Days equal (16.0 / 12.0). plan-check round 2 C8: "chains differ only at ties (E17-T4 vs E17-T6, E0-T4/T5 vs E0-T9)". So length (days) agrees, ticket counts (17 vs 18, 13 vs 14) and one chain node differ; plan.md does not mention the tie.

## Item 3 spot-check PASS
Random sample, anchors resolved with a GitHub-slug script against arch/ headings (all "ok"):
- E0-T15 (done ticket, v2-era key, arch_refs repointed): 4 Given/when/then ACs; 5 refs all resolve (incl. superseded ADR-017/026/028 headings).
- E15-T8: 5 ACs, each names a test (`backend/tests/llm_gateway/test_tracing.py::test_one_generation_capture_off` ...); 4 refs resolve.
- E17-T7: 5 ACs; 5 refs resolve (06#64-outbox..., 05#56, 05#58, 09#94, ADR-046).
- E19-T2: 5 ACs; 6 refs resolve (12#127, 12#122, 12#124, 08#86, 08#811, ADR-045).
- E21-T3: 5 ACs, 4 Given/when/then with test names (`Answer.test.tsx::test_no_raw_html`), 5th is "npm run typecheck/lint/test exit 0"; 5 refs resolve.
- (extra) E16-T5: 5 ACs; 4 refs resolve.
Failing-first: ACs are Given/When/Then with named test ids, so a test can be written red first; none inspected for the build-time red state (no code exists).
- epic/v2-ticket-map.md exists (317 table lines = 315 rows + 2 header lines).
- plan-check.md: round 1 "Verdict: FAIL" (C1,C2,C3,C8,C9), "# Round 2 ... Verdict: PASS. C1-C9 all pass." Cosmetic: E8-T1 size M in file, "-" in plan.md.

## Overall
Items 1, 2, 5, 3: PASS. Risks: (a) skeptic.md last verdict "not met" is stale though fixed; (b) 04-2 and 07 are still mostly v2 GCP text (marked history); (c) plan.md vs plan-check critical-path chain/count mismatch at ties and state.md carries no critical-path line.
Not checked: Mermaid syntax, external price/version facts, ADR body text beyond headings, every ticket (5-6 sampled), board sync.
