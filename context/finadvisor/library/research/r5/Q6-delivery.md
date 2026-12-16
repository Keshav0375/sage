# Q6 Delivery: why 24 of 315 FinAdvisor tickets are done, and what plan shape reaches a demo fastest

Date 2026-12-13, workflow wf-20261213-1421-3a8e, worker W-delivery. Facts and measurements only. Method: frontmatter of the 315 files `epic/*/tickets/*.md` parsed by script (status, size, depends_on, acceptance-criteria checkboxes under `## Acceptance criteria`); builder logs `/Users/keshav/Projects/sage/context/.runtime/builder/finadvisor/<ticket>/log.jsonl` (one line per agent spawn with timestamp); run state `/Users/keshav/Projects/sage/context/.runtime/runs/finadvisor.json`.

Note: ticket files show 24 done; the run-state summary said 23/315 (one ticket finished after that count). Title-based type tagging in section 1 is a heuristic (keyword rules), so treat it as +-10%.

## 1. Counts per epic

Sources: ticket frontmatter `status`, `size`. Blocked / in-progress come from the frontmatter plus builder dirs.

| Epic | Total | Done | In progress | Blocked | S | M | Spike | Terraform/cloud | AI feature | Product UI | Platform/infra other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E0 Foundation | 15 | 12 | 2 (T8, T13) | 0 | 5 | 10 | 1 | 1 | 1 | 0 | 12 |
| E1 Identity, tenancy | 23 | 0 | 0 | 0 | 5 | 18 | 3 | 0 | 0 | 0 | 20 |
| E2 Gateway, edge | 22 | 5 | 1 (T5) | 0 | 6 | 16 | 7 | 5 | 1 | 0 | 9 |
| E3 Retrieval v2 | 18 | 0 | 0 | 0 | 11 | 7 | 2 | 0 | 16 | 0 | 0 |
| E4 Agent, guardrails | 34 | 0 | 0 | 0 | 9 | 25 | 3 | 0 | 31 | 0 | 0 |
| E5 Kafka platform | 15 | 0 | 0 | 0 | 4 | 11 | 2 | 1 | 0 | 0 | 12 |
| E6 ETL, data eng | 22 | 0 | 0 | 0 | 6 | 16 | 1 | 0 | 0 | 0 | 21 |
| E7 Evaluation | 26 | 0 | 0 | 0 | 7 | 19 | 2 | 0 | 24 | 0 | 0 |
| E8 Frontend | 17 | 1 (T1) | 0 | 0 | 4 | 13 | 0 | 0 | 0 | 17 | 0 |
| E9 Observability | 23 | 0 | 0 | 1 (T1) | 3 | 20 | 0 | 10 | 2 | 0 | 11 |
| E10 Cloud deploy | 28 | 0 | 0 | 0 | 11 | 17 | 3 | 13 | 1 | 0 | 11 |
| E11 Real data | 28 | 3 (spikes) | 0 | 0 | 9 | 19 | 3 | 0 | 1 | 0 | 24 |
| E12 Lifecycle, deletion | 28 | 3 (spikes) | 0 | 0 | 12 | 16 | 4 | 0 | 0 | 0 | 24 |
| E13 Regional cells | 16 | 0 | 0 | 0 | 7 | 9 | 0 | 0 | 0 | 0 | 16 |
| **Total** | **315** | **24** | **3** | **1** | **99** | **216** | **31** | **30** | **77** | **17** | **160** |

- Status totals: 287 todo, 24 done, 3 in_progress (E0-T8, E0-T13, E2-T5), 1 blocked (E9-T1, fix loop 4). Run state is `waiting_keshav`, paused 2026-12-13 for this re-plan (`.runtime/runs/finadvisor.json`).
- Size: 99 S, 216 M, 0 L (68.6% M). Plan file says "all S/M" (`/Users/keshav/Projects/sage/context/finadvisor/state.md:11`).
- Type mix (heuristic): platform/infra 160 + terraform 30 + spikes 31 = 221 (70%); AI-feature 77 (24%); product UI 17 (5%). Only E8 holds UI, and E8 is phase 4 (`epic/plan.md:13-14` phase table; E8 depends on E1, E4, E13).
- What is done: of 24 done, 10 are spikes (E0-T1, E2-T1/T2/T10, E11-T1/T2/T3, E12-T1/T2/T3), 12 are E0 foundation, E2-T3/T4 (stub, Terraform network), E8-T1 (Vite scaffold). Zero done tickets are AI-feature (E3/E4/E7) tickets. Nothing a user can see runs end to end.

## 2. Dependency structure

Script over `depends_on` of all 315 tickets (no missing refs, no cycles; mean 2.55 deps per ticket).

| Measure | Value |
|---|---|
| Longest dependency chain | 31 tickets, ending E7-T14. Path: E0-T3 > T4 > T5 > T11 > T12 > T13 > T14 > E1-T3 > T4 > T6 > T23 > T11 > T21 > E3-T2 > T4 > T5 > T6 > T7 > T9 > E4-T10 > T18 > T19 > T27 > E7-T2 > T5 > T6 > T27 > T20 > T21 > T13 > T14 |
| Tickets with 0 deps | 15; 0 of them still not done (all 15 are done or in flight) |
| Tickets whose deps are all done and are still todo ("ready now") | 0 |
| Transitive dependents of E0-T14 (trivy/gitleaks/pip-audit CI jobs) | 279 of 315 |
| Transitive dependents of E0-T13 (CI rewrite, in progress) | 280 |
| Transitive dependents of E1-T21 (IdP tenant provisioning script) | 192 |
| Transitive dependents of E3-T9 / E4-T19 | 105 / 85 |

Finding: the whole backlog is gated by one in-flight ticket, E0-T13, then E0-T14. E0-T14 is the declared dep of E1-T1/T2/T3, E2-T11/T16, E3-T1/T3, E5-T1/T2/T4, E7-T11. E0-T14's own acceptance needs Keshav input K5 (branch protection; `state.md` Open decisions K5). Ready-now count is 0 because E0-T14 is todo.

### Minimal ticket set for the first end-to-end demo (user asks a question, gets a cited answer)

Computed as the transitive closure of the target tickets over `depends_on`, minus done ones.

| Demo definition | Target tickets | Closure size | Not yet done | Of which M | Epics (not-done count) |
|---|---|---|---|---|---|
| A. Chat API returns a cited answer (data seeded by hand or by a fixture, curl as client) | E4-T14 POST /v1/chat, E4-T19 orchestrator LLM loop, E4-T11 CitationVerifier | 56 | 47 | 33 | E1 15, E3 13, E4 17, E0 2 |
| A + stream resume, PII redaction, outbox | A + E4-T15, E4-T12, E4-T21 | 59 | 50 | 36 | same epics |
| B. A + real ingestion into the index (E6 indexer) | A + E6-T10 | 83 | 74 | not computed | E5 11, E1 16, E11 4, E3 13, E4 17, E6 10, E0 2, E12 1 |
| C. B + browser UI showing the cited turn | B + E8-T7 | 105 | 93 | not computed | adds E8 6, E13 6, E2 2 |
| Full E4 epic | all E4 | 110 | 101 | 76 | |

Evidence for A: E4-T19 deps `E4-T7, T10, T11, T12, T18` (`epic/E4-agent-and-guardrails/tickets/E4-T19-*`); E4-T18 (pre-LLM stages) has 8 deps including E3-T9, E3-T13, E3-T14 and E1-T14, so a "thin" retrieve-and-answer path still pulls the answer cache (E3-T13/T14) and the tenant principal (E1-T14), none of which a first demo strictly needs. Smallest list for A (47) is in the Appendix. Nothing in the closure of A loads documents; A needs seeded chunks (E1-T11 tenant seeding is in the closure, a corpus loader is not), so demo B or a fixture loader is needed to answer from real text.

The UI path is longer than it looks: E8-T2 depends on E13-T3 (regional cells) and E8-T4 on E13-T3/T4/T7, so a basic sign-in-and-chat screen is gated behind 6 E13 tickets, although regional cells are a phase-3 scale feature (`epic/E8-frontend/tickets`, frontmatter deps shown by script).

## 3. Throughput, stalls, cost

Done tickets by `updated` date (frontmatter): 2026-11-20: 5, 11-21: 4, 11-22: 6, 11-23: 6, 11-27: 3 (total 24). Builder log spawn timestamps cover 2026-11-20 05:48 UTC to 2026-11-27 only: 5 active build days, about 4.8 done tickets per active day, 24 done in 8 calendar days. No builder activity after 2026-11-27 (traces for 12-05, 12-06 and 12-13 exist but no ticket changes; run state paused 12-13). At 4.8 per active day the 291 open tickets are 61 more build days, before any rework; this assumes the same per-ticket cost and ignores that the early done tickets were mostly spikes (10) and small S tasks.

Agent work per ticket (28 tickets touched; `log.jsonl` agent lines):

| Measure | Value |
|---|---|
| Builder agent spawns (28 tickets) | 302; median 9.5 per ticket |
| By role | brancher 57, editor 49, editor in fix mode 48, code-reviewer 38 (+2 fix), fetcher 31, runner 25, warden 19, verifier 19, security-reviewer 13 (+1 fix) |
| Fix-loop spawns | 48 fix editors over 28 tickets = 1.7 per ticket, 1 fix editor per initial editor; 16% of all spawns. Highest: E11-T1 7, E0-T12 5, E0-T15 5, E0-T4 5, E9-T1 4 (blocked at fix loop 4: runs.state) |
| Ticket wall-clock first-to-last spawn | median 9.6 h; slowest: E0-T13 97.3 h, E0-T15 97.2 h, E12-T2 97.1 h, E12-T3 96.9 h (all span the usage-limit gap), E0-T12 37.0 h, E0-T1 34.9 h |
| Tokens or cost per ticket | not recorded. Only `.runtime/traces/usage-2026-11-01.md` exists, for the research session (Sonnet 370 calls, Opus 121 calls; main loop 28.35M cache-read tokens). No per-ticket build usage. |

Stall causes, with evidence:
1. Weekly usage limit. Run-state history says: weekly limit hit Nov 23 ~11:40, reset Nov 26 17:00, resumed Nov 27 01:32 (research-run summary in session context; consistent with the 97 h spans above and with log activity jumping from 11-23 to 11-27). About 77 h with no builds, in a total build window of 8 days.
2. Review and fix loops. 48 fix-editor rounds, plus review files per ticket (compat, design, standards, security, arch-check, tests). Example E9-T1: round 2 plan fixes ReDoS in a log scrubber, then a re-review (`E9-T1/plan-fix2.md`, `review-compat.md`); the ticket ended blocked after 4 loops. E0-T13 passed a final merge-only re-review (`E0-T13/review-standards.md`) only to re-merge `origin/main`.
3. Hot-file serialization and the CI gate. The run notes ("hot file serialization: lock/tests", E0-T13 then E0-T15 then E0-T14) plus `.runtime/locks`. All 279 other tickets sit behind E0-T14, so parallel lanes were not available even if limit was not hit. One ticket (E0-T13) in "checking, fix loop 1" blocks the whole graph.
4. Human inputs. K1 (GCP billing project), K2 (Langfuse keys), K3 (domain), K4 (46-63 h of golden-set labelling), K5 (branch protection) (`state.md` Open decisions). 12 ticket files mention GCP project or billing; 75 mention Terraform, Cloud Run or gcloud (cloud-gated).
5. Spikes first. 31 spikes (10% of tickets), 21 still open, each being a separate ticket with full agent pipeline (fetch, branch, edit, run, review, verify, PR). The 10 done spikes consumed 10 of the 24 done count.

## 4. Granularity

- Acceptance criteria per ticket: median 4, mean 4.48 (range 3 to 9). Median words per ticket body 300 or so; per-epic medians 245 to 476.
- Size field is not discriminating: 216 M and 99 S, no L, while 5 tickets with 8+ criteria or 680+ words are marked M: E1-T11 (9 AC, 692 words, tenant onboarding + seeding), E3-T5 (8 AC, 779 words, hybrid search with RRF and as_of), E0-T13 (8 AC, 681 words), E3-T14 (8 AC), E8-T4 (8 AC); E3-T2 (793 words), E1-T5 (760).
- Too small (overhead above work): 37 tickets have 3 AC. Examples: E4-T23 PATCH advisors (118 words, S); E4-T22 token budget (137 words, marked M with 3 AC); E4-T17 follow-up condensation (146 words); E7-T14, E7-T15 (150-160 words); E8-T9 thumbs feedback (160 words); E4-T33 calculator tool (3 AC); E11-T27, E12-T18 (docs wording); and the 10 spikes done in minutes: E2-T2 (5 spawns, 0.2 h), E0-T6 (8 spawns, 0.2 h), E0-T3 (9 spawns, 0.3 h). Each ticket costs min 3 to 9 agent spawns plus a PR regardless of size (median 9.5), so a 118-word ticket pays the same pipeline as a 780-word one.
- Spikes as tickets: E2 has 7 spikes in 22 tickets, several chained (E2-T5 > T6 > T7 > T9) before any gateway code; E10 has 3 spikes and 13 Terraform tickets none runnable until K1/K3.
- Layered cut: epics are horizontal (identity, gateway, retrieval, Kafka, ETL, observability, UI) in phases; the plan states "E0, E1, then E2, E3, E5; then E4 ... E8 and E9 after" (`epic/plan.md:20`). First user-visible ticket (E8-T7) transitively needs 79 not-done tickets.

## 5. External sources on plan shape

| Source | URL | Line |
|---|---|---|
| Cockburn, Walking Skeleton | https://alistair.cockburn.us/walking-skeleton/ (primary page returned HTTP 404 on fetch; quote taken from Cockburn's own LinkedIn post of 2026-01-19, https://www.linkedin.com/posts/alistaircockburn_what-is-a-walking-skeleton-and-why-do-i-need-activity-7419086703577071616-D8Cs) | "A Walking Skeleton is a tiny implementation of the system that performs a small end-to-end function. It need not use the final architecture, but it should link together the main architectural components. The architecture and the functionality can then evolve in parallel." |
| Hunt and Thomas, Tracer Bullets (The Pragmatic Programmer), via Andy Hunt interview | https://www.artima.com/articles/tracer-bullets-and-prototypes | "Central to tracer bullet development is the idea of a skeleton application, in which one thin line of execution goes end to end." And, book text (https://flylib.com/books/en/1.315.1.25/1/): "Tracer code is not disposable: you write it for keeps." |
| Shape Up ch. 11, Get One Piece Done | https://basecamp.com/shapeup/3.2-chapter-11 | "Instead they should aim to make something tangible and demoable early, in the first week or so. That requires integrating vertically on one small piece of the project instead of chipping away at the horizontal layers." |
| Shape Up ch. 12, Map the Scopes | https://basecamp.com/shapeup/3.3-chapter-12 | "We call these integrated slices of the project `scopes`... separate scopes ... that can be finished independently of each other." Also scopes complete "in a short period of time, a few days or less." |

Freeman and Pryce (GOOS) define the skeleton as "the thinnest possible slice of real functionality that we can automatically build, deploy and test end-to-end" (quoted in https://accu.org/conf-docs/PDFs_2012/Walking_skeleton.pdf, slide "What is a Walking Skeleton?"); they include build, deploy and acceptance test automation in the skeleton.

## Implications (no design decisions)

- Delivery is bounded by a serial spine, not by ticket count: all work is behind E0-T13 then E0-T14 (279 dependents); 0 tickets are ready now.
- 5 active build days produced 24 done at about 5 per day, with ~77 h lost to one weekly limit; at that pace 291 open tickets is about 61 more build days.
- 70% of tickets are platform, spikes or Terraform; 24% AI features; 5% UI. No done ticket is an AI-feature ticket. The first visible chat answer needs 47 more tickets (curl demo) up to 93 (with ingestion and UI).
- The per-ticket pipeline cost is flat (median 9.5 agent spawns, 1.7 fix rounds) while 37 tickets are 3-AC small and a few M tickets carry 8-9 AC, so ticket size does not track effort.
- The UI path is gated by regional-cell tickets (E13-T3/T4/T7) that a first demo does not need by the plan's own phases.
- Open facts needed before choosing a shape: per-ticket token cost (not recorded), whether E4-T18's 8 deps (cache, entitlement) are required for demo A, and whether K1 to K5 can be unblocked.

## Appendix: demo A not-done set (47 tickets)

E0-T13, E0-T14; E1-T1, T2, T3, T4, T5, T6, T7, T9, T10, T11, T13, T14, T21, T22, T23; E3-T1 to T11, T13, T14 (13: T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T13, T14); E4-T1, T2, T3, T4, T5, T7, T8, T9, T10, T11, T12, T13, T14, T16, T17, T18, T19.
