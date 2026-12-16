# skeptic: r5 synthesis.md vs its evidence (2026-12-13, wf-20261213-1421-3a8e, step research, attempt 1)

Checker: skeptic-synthesis. Method: read synthesis.md against Q1, Q2, Q3Q4, Q5, Q6, Q7, inventory.md and skeptic-evidence.md. I did not redo web facts that skeptic-evidence.md already checked. Fresh checks I ran today:
- Row coverage diff, inventory.md against the synthesis table.
- Repo lines on FinAdvisor `origin/main` f3a4ede, read with `git show`.
- `gh pr list --state open`, which returned `[]`.
- Wilson interval arithmetic (python).
- ADR-037 text in arch/decision-logs.md and Keshav's decisions in deep-dive 01 §1.2.

## Findings

Blocking means the finding must be fixed before done-when items 2 and 3 can be met.

1. **ADR-035 row, Q2 bullet 3, rows 04-2#4.27 and 05-1#5.10. WRONG. Blocking.**
   - Problem 1: "cuts ~9 tickets" misreads Q5. Q5's ADR-035 row says 9 tickets in total (3%) and a saving of about 4 tickets. inventory.md counts 12 tickets that cite ADR-035.
   - Problem 2: "Replace dual-write machinery" contradicts Q2. Q2 says "The 7-day dual-generation process is still needed for model-family jumps", and only same-family swaps inside voyage-4 are free. The code today uses `voyage-3` (`backend/src/retrieval/embeddings.py:11`, checked), so the first move to voyage-4 is itself a cross-family jump.
   - Fix: "Replace blue/green with a full re-embed in a maintenance window (Q5 lighter variant; about 4 tickets saved, ESTIMATE). At 10-50k chunks a re-embed costs $0.24-2.40 and takes minutes (Q2 arithmetic). The shared voyage-4 space only removes re-embeds within the family. Cross-family moves (voyage-3 to 4, context-4, finance-2) still need a full re-embed."

2. **ADR-029/030 rows, the Q5 deletion bullet, scope question 5, and rows 02#2.7, 04-2#4.19, 04-2#4.23, 05-1#5.11, 06#6.9, 09#9.8. Stated stronger than the evidence. Blocking.**
   - Q5's lighter variant is "Ledger + PG/BQ erasure + simple proof row, no cross-system attestation report" (about 8 tickets). It keeps the ledger.
   - The synthesis instead defers "ledger replay", "signed receipts, canary drill", and in question 5 "proof-of-deletion and ledger". Deferring the canary drill and the ledger is not in Q5.
   - Fix: match Q5. Keep the ledger plus a simple proof row, and drop signed receipts and the cross-system attestation. Label any further deferral (ledger replay, canary) "coordinator judgement" and word question 5 the same way.

3. **ADR-034 row, Q5 bullet, rows 04-2#4.16, 04-2#4.22, 09#9.7. WRONG and UNSUPPORTED. Blocking.**
   - Q5's contracts lighter variant is "dbt tests as contracts + one quarantine table, no UI (E8)", with source "—". The Q5 Kafka lighter variant (a) even drops Schema Registry.
   - The synthesis says "Schema Registry + dbt tests first; quarantine/reconciliation later", which matches neither, and cites a row that has no source.
   - Fix: say "dbt tests as contracts + one quarantine table, no quarantine UI (Q5, ESTIMATE ~6 tickets)". Mark the reconciliation deferral as coordinator judgement. Cite a repo or ADR line (inventory: ADR-034 Impl = no, 16 tickets) instead of the unsourced Q5 row.

4. **ADR-031/032/033 rows and the Q5 "Cells" bullet ("Not binding, so a recommendation"). WRONG label. Blocking.**
   - deep-dive 01 §1.2 records K-R4-1 (2026-11-02) as Keshav's decision: "Two regional cells are designed and tested locally in docker compose; one region is deployed."
   - Deferring the local two-cell runtime changes that decision. Cells are not on the brief's binding list, but they are not "not binding" either.
   - Fix: replace "Not binding" with "Keshav decision K-R4-1; verdict depends on scope question 7". Keep the change as a proposal only.

5. **ADR-037 row and Q4 "Why 150 and not 100". WEAK arithmetic: the fix is asserted, not shown. Blocking.**
   - With 150 labels and the recipe's 40-45% dev split, the dev set holds about 32 items per class. At p=0.9 and n=32, the Wilson 95% interval is 0.75-0.96 (±10.7 points). Wilson lower bound ≥ 0.8 then needs 31 of 32 correct.
   - Pooling dev and test gives about 64 per class: interval 0.80-0.95 at p=0.9, and the gate needs 58 of 64.
   - The Husain source sets ">80% minimum" on the point estimate, not on the lower bound (skeptic-evidence claim 15). So "min 0.8 lower bound" is stricter than the cited source and almost impossible to pass on dev alone.
   - Fix: "gate on pooled dev+test (~64/class at 150 labels): TPR and TNR ≥ 0.8 point estimate, Wilson lower bound reported (≥0.8 needs ~58/64)". Show this arithmetic.

6. **Done-when 2 sourcing gap. UNSUPPORTED. Blocking.** These change rows cite only Q5 rows whose source is the library note r4/P-simplicity.md or "—". That is not a doc URL, a paper or a repo file:line:
   - ADR-029, ADR-030, ADR-031, ADR-032, ADR-033, ADR-034
   - 02#2.7
   - 04-2#4.16, 04-2#4.19, 04-2#4.22, 04-2#4.23, 04-2#4.24
   - 05-1#5.11
   - 06#6.9, 06#6.11
   - 07#7.6
   - 09#9.7, 09#9.8

   ADR-031 also cites the Q6 E8-T2 dependency, which comes from a ticket's frontmatter and is acceptable.

   Fix: carry the underlying sources from r4/P-simplicity.md into the rows. Otherwise label them "coordinator judgement, ESTIMATE" and add repo evidence, the way the ADR-003 row does (for example, inventory Impl = no; Q6 demo-A closure excludes them).

7. **ADR-039 row (and ADR-008 "rerank by ablation"). Stated stronger than the evidence. Blocking.**
   - Q2 row 3 says KEEP: the rerank-3-lite default stays, plus one added Cohere Rerank 4 Fast arm.
   - ADR-037 (decision-logs.md:88, 99) already allows at most 4 confirmatory arms, and arm 3 is rerank-3 vs rerank-3-lite. A Cohere arm would be a fifth arm, so it must be exploratory under Holm, or it must replace an arm.
   - Fix: change ADR-039 to keep (rerank-3-lite default) with Cohere 4 Fast as an exploratory arm. Note that Cohere would be a new data processor (an egress and ADR-038 question).

8. **Q7 section, "E0-T8 built, review not started". WRONG.** Q7 §4 says "security review started 11-27 06:56; no review verdicts yet". Fix: "built; security review started, no verdicts".

9. **ADR-017 row and row 02#2.4. WEAK.**
   - Q3Q4 G2 cites "promptfoo (docs fetched 2026-12-13)" without a URL. Fix: add the page URL.
   - Q3Q4 rates ADR-017 KEEP with a tweak, but the synthesis says change. State that this is a re-labelling.
   - The $1.1 estimate already uses Sonnet 5.5 prices but leaves out the +30% tokenizer effect. Fix: "about $1.4 per run with +30% tokens (ARITH)" in place of "recompute on 5.5".

10. **Rows 04-1#4.14 and 06#6.2, and Q1 "native Citations with search_result blocks". WEAK.**
    - Q1 line 48 says: "I did not read the dedicated search_result section (UNCONFIRMED details: required fields, per-request limits)". The synthesis gaps list leaves this out.
    - Fix: add "search_result block spec UNCONFIRMED" to Open gaps. Note that ADR-009's verifier ("ids + quote overlap") would have to move to native citation ranges.

11. **ADR-005 row and row 04#4.13, "same model id on Vertex AI as second route". WEAK.**
    - Q1 line 77 calls the cross-platform fallback "inference, not a vendor quote". Regional endpoints cost +10%.
    - K-R4-1 records Vertex AI as "a costed option in the ADR, not built". Building it adds scope, and it depends on K1 (the GCP project).
    - Fix: label it as inference and add it as an optional item or a scope question. Do not present it as a settled change.

12. **ADR-025 cut row. Nit.** It cites only "inventory.md (0 tickets)". Fix: cite the command (`grep -l ADR-025 epic/*/tickets` returns 0), which counts as evidence from command output.

13. **ADR-037 / scope question 1. Hidden assumption.** About 150 balanced judge labels need about 150 system outputs split 50/50 pass/fail. Those exist only after demo A, which is 47 not-done tickets away (Q6, skeptic-evidence hidden assumptions). Fix: state that the judge-calibration hours fall after the walking skeleton, and that the PR gate stays deterministic until then.

Checked and holding:
- All 39 ADR rows and 113 deep-dive rows are present (diff against inventory is empty).
- Repo citations match origin/main f3a4ede: iam.tf:40,48 `allUsers`; cloud_sql.tf:21,65 `ipv4_enabled = true`; schema.sql:52 ivfflat; schema.sql:61 RLS; rls.py:11 `SET ROLE`; embeddings.py:11 `voyage-3`. jwt.py:10 and tracing.py were already confirmed by skeptic-evidence.
- Q1 prices, 512-token minimum, Priority Tier legacy, citations + output_config 400.
- Q6 numbers: 279 dependents, chain of 31, 0 ready, 47/74/93, 9.5 spawns, 77 h gap, 61 days.
- Q5 totals: 181/315 tickets, $5-35 per month.
- skeptic-evidence corrections applied: ESMA 30 May 2024, the exact "optimizing single LLM calls…" quote, ARES not cited, Omnibus number WEAK, FCA boundary WEAK, 100-label CI corrected.

## Done-when

1. **Met.** Every ADR-001..039 and every deep-dive section appears with a keep/change/cut verdict: 39 ADR rows, and 113 deep-dive rows that match inventory.md exactly (diff empty).
2. **Not met.** 18 change rows rest on Q5 rows that have no URL, paper or file:line (finding 6). ADR-017's promptfoo citation has no URL (finding 9).
3. **Not met.** Several claims conflict with the evidence: ADR-035's ticket count and dual-generation claim, deletion keeps the ledger, ADR-034, the cells label, E0-T8 status (findings 1-4, 8). Some claims are stated stronger than the evidence: the rerank default and the judge-gate math (findings 5, 7). The skeptic-evidence.md corrections themselves are applied.
4. **Met.** The Q7 section lists 24 merged PRs (#330-#353, 10 spikes), no open PRs (re-checked today: `gh pr list --state open` returned `[]`), and in-flight E0-T8, E0-T13, E2-T5 and E9-T1 with merged E12-T2, E12-T3 and E0-T15. One wording fix is needed (finding 8).
5. **Met, with a correction.** All 7 scope questions are scope, money or compliance. Kong, Kafka, ETL (dbt + BigQuery kept, Dagster asked), eval, guardrails, demo multi-tenant and the budget are not overturned. The one problem is that cells is Keshav decision K-R4-1 and is mislabelled "not binding" (finding 4). The Vertex route touches K-R4-1's "not built" (finding 11).

## Hidden assumptions
- The Q5 lighter variants are treated as sourced. They come from the r4 notes and estimates, and the skeptic did not re-check them.
- The judge-label hours assume system outputs that exist only after demo A.
- Native Citations assume search_result blocks work for this RAG path. That section was not read.
- The Cohere and Vertex additions assume new processors or routes are free of scope, egress and K1 cost.

## Most dangerous problem
About 18 change verdicts (deletion, contracts, cells) rest on a Q5 lighter-variant table that has no external source. In three places the synthesis goes further than that table: it defers the ledger, adds Schema Registry, and calls cells "not binding". So the v3 plan would drop design that Keshav decided or that the evidence kept.

VERDICT: not met

## Fixes folded (synthesis-writer)
1. ADR-035 row, Q2 bullet, rows 4.27 and 5.10: now full re-embed in a maintenance window (~4 tickets saved, ESTIMATE; 12 tickets cite it); blue/green only for family jumps; voyage-3 in embeddings.py:11 means the first move to voyage-4 is a family jump.
2. ADR-029/030, Q5 bullet, SQ5, rows 2.7, 4.19, 4.23, 5.11, 6.9, 9.8: match Q5 (ledger kept, simple proof row, no attestation report); canary and replay deferral labelled coordinator judgement.
3. ADR-034, Q5 bullet, rows 4.16, 4.22, 9.7: dbt tests plus one quarantine table, no Schema Registry claim; labelled coordinator judgement, cites inventory (Impl = no, 16 tickets).
4. ADR-031/032/033 and rows 4.24, 6.11, 7.6: verdict KEEP (K-R4-1); one-region variant is scope question 7; Q5 text updated.
5. ADR-037 and Q4: gate on pooled dev+test point estimate >= 0.8, Wilson CI informational; arithmetic shown (dev ~32/class lower bound ~0.75 at 0.9; pooled ~64/class, 58 of 64).
6. Unsourced Q5 rows: now cite inventory/Q6 evidence or are labelled "coordinator judgement (ticket-count estimate)".
7. ADR-039: KEEP rerank-3-lite; Cohere 4 Fast exploratory or replaces one of ADR-037's four arms; new processor note; ADR-008 and row 11#Target aligned.
8. Q7: E0-T8 now "built, security review started, no verdicts".
9. ADR-017 and row 2.4: promptfoo cited as fetched 2026-12-13 with URL-not-recorded note; cost ~$1.4 with +30% tokens; labelled re-labelling of Q3Q4's KEEP.
10. Q1 and Open gaps: search_result spec UNCONFIRMED; ADR-009 verifier must move to native citation ranges.
11. ADR-005, row 4.13, Q1: Vertex route marked inference, optional, new scope question 8.
12. ADR-025: cites the grep command.
13. ADR-037 and Q4: judge-calibration hours fall after the walking skeleton; PR gate deterministic until then.

## Re-check (skeptic-synthesis, 2026-12-13)

I re-checked the 13 findings against synthesis.md as it stands now. Line numbers refer to synthesis.md.

1. **Not fixed.** The fix added a new contradiction (ADR-035 row at line 47, Q2 bullet at line 180).
   - The row says "Replace blue/green with a full re-embed in a maintenance window (~4 tickets saved)". It also says "blue/green stays only for family jumps" and "the first move to voyage-4 IS a family jump".
   - Taken together, blue/green is still needed for the only migration in sight, so the ~4-ticket saving does not follow.
   - Fix: say that family jumps, including voyage-3 to voyage-4, use the same full re-embed in a maintenance window, and blue/green is dropped. Or keep blue/green and remove the saving claim. Rows 04-2#4.27 (line 109) and 05-1#5.10 (line 119) must follow the same choice.
2. **Fixed.** ADR-029 and ADR-030 (lines 41-42), the Q5 bullet (line 208), scope question 5 (line 237), and rows 2.7, 4.19, 4.23, 5.11, 6.9 and 9.8 now keep the ledger and a simple proof row. The canary and ledger-replay deferrals are labelled coordinator judgement.
3. **Fixed.** ADR-034 (line 46), line 206, and rows 4.16, 4.22 and 9.7 now say dbt tests plus one quarantine table. The Schema Registry claim is gone, and the rows are labelled coordinator judgement.
4. **Fixed.** ADR-031, ADR-032 and ADR-033 (lines 43-45) and rows 4.24, 6.11 and 7.6 are now keep, citing K-R4-1. Line 207 and scope question 7 (line 239) match.
5. **Fixed.** Line 195 shows the arithmetic: dev 0.75-0.96, so 31 of 32 needed; pooled 0.80-0.95, so 58 of 64 needed. These match my python run. Line 196 gates on the pooled point estimate ≥ 0.8, with the CI informational.
6. **Fixed.** The rows that had no source now cite inventory or K-R4-1 evidence, or carry the label "coordinator judgement (ticket-count estimate)". This applies to lines 41-46, 78, 98, 101, 104-106, 120, 132, 134, 140, 155 and 156.
7. **Fixed.** ADR-039 (line 51) is keep with rerank-3-lite. Cohere is exploratory or replaces one of the four arms, and is noted as a new processor. ADR-008 (line 179) and line 181 match.
8. **Fixed.** Line 228 now reads "E0-T8 built, security review started, no verdicts".
9. **Not fixed.** ADR-017 (line 29) and row 02#2.4 (line 75) still cite "promptfoo CI docs ... (URL not recorded)", which is not a doc URL. The $1.4 figure and the re-labelling note are fixed.
   - Fix: add the promptfoo CI/CD docs URL with its read date. Or drop promptfoo as the source and label the change "coordinator judgement" with Q3Q4 G2 as the evidence. Both rows need the same treatment.
10. **Fixed.** Line 172 and Open gaps (line 244) now mark the search_result block spec UNCONFIRMED and note that the ADR-009 verifier must move to native citation ranges.
11. **Fixed.** ADR-005 (line 17), row 4.13 (line 95) and line 171 mark the Vertex route as inference and optional. It is now scope question 8 (line 240), which is scope and money, so it fits done-when 5.
12. **Fixed.** Line 37 now cites the grep command.
13. **Fixed.** Lines 49 and 196 say judge calibration happens after the walking skeleton and the PR gate stays deterministic until then.

Done-when after the re-check:
- 1, 4 and 5: met.
- 2: not met (finding 9, two rows).
- 3: not met (finding 1, a new internal contradiction).

VERDICT: not met. 2 findings are open: 1 and 9.

## Re-check 2 (skeptic-synthesis, 2026-12-13)

**Finding 9: fixed.** ADR-017 (line 29) and row 02#2.4 (line 75) now cite "coordinator judgement (no URL); Q3Q4-guardrails-eval.md G2". They no longer claim a doc URL they do not have.

**Finding 1: mostly fixed, one row still contradicts.**
- Fixed and consistent with each other: ADR-035 (line 47), row 04-2#4.27 (line 109), row 05-1#5.10 (line 119) and the Q2 bullet (line 180). They all keep blue/green, because the move from voyage-3 to voyage-4 is a model-family jump (embeddings.py:11), and they claim no ticket saving. This matches Q2.
- Still contradicts: row 05#5.1 (line 110) says the "ERD drops partitions and generation tables (ADR-003/035)". ADR-035 is now keep, so the generation tables must stay.
- Fix: change line 110 to "ERD drops LIST partitions (ADR-003); generation tables stay (ADR-035)".

Done-when after re-check 2:
- 1, 2, 4 and 5: met.
- 3: not met, only because of line 110.

VERDICT: not met. 1 row is open: line 110, row 05#5.1. After that one-line edit the verdict is met.
