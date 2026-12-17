# Skeptic confirm: arch (design-finish attempt 2), 2026-12-14

VERDICT: FAIL (1 blocking item; everything else passes)

## 1 ADR headings
decision-logs.md: ADR-040..ADR-053 each exactly once (grep count 1 for each of the 14; headings at lines 7 (053) down to 243 (040)). No duplicates, none missing. Header line 3 present ("v2 ADRs (001-039) describe the GCP design; where marked superseded, ADR-040..053 rule").

## 2 Links and anchors
Script: /private/tmp/claude-501/s/605755496091/scratchpad/links.py (all arch/**.md, GitHub slug rules, code fences skipped, external URLs skipped). Result: broken 0 (file and anchor).

## 3 GCP terms
Scanned arch/*.md and deep-dive/*.md except 00-as-built-baseline.md.
- Acceptable: banner-marked Superseded v2 sections in 04-2 (4.15, data-flow view, 4.19 deletion flow, 4.20, 4.22-4.25), 07 (7.1-7.6), 05:17,112, 05-1:4,96, 08:4,112, 09:113-115, 14:167-169; negation or "v2 is history" statements in architecture.md:3, 01:5, 02:4, 03:50, 04:4, 04-1:4, 06:4, 10:4, 11:4, README:5; ADR-040..053 text that names retired services; ADR-001..039 under the decision-logs.md:3 header and "Superseded by" banners.
- Judgement call, non-blocking: ADR-002, 004, 026, 028, 038 (carried, no per-ADR banner) hold GCP words at decision-logs.md:318-380 (Vertex EU option), 580+, 641+, 1306, 1344. The file-level line 3 covers them; ADR-026 has the v3 amendment (653).
- BLOCKING: state.md:22,26,28,31 (BigQuery, Identity Platform, Cloud SQL, Cloud Run, Cloud Armor, "GCP project") are live text with no banner. The whole file is v2 (ADR-001..039, "Round 4 stage reached", "Open items" with GCP spikes). mtime Dec 5, untouched by the re-plan. architecture.md:3 links it as "Status". The earlier skeptic pass accepted it per the designer; under this step's rule it is an unbannered GCP term in live text. Minimum fix: rewrite state.md for v3 (decided ADR-040..053, open spikes S-*, build paused) or add a banner at line 1 "v2 history, superseded by ADR-040..053; current status is the architecture.md section 6" and drop the open-items list.

## 4 Spot-check of fixes (10 checked, all fixed)
- #2 FIXED: architecture.md:31 (run-task ingest embeds and indexes; worker only relays outbox), 04 4.6 line 31 ("does not claim ingest_jobs"), architecture-diagram.md:123 (R, the run-task, inserts chunks and ingest_jobs + outbox in one transaction).
- #14 FIXED: 14-delivery-workflows.md:58 (ECS cluster, task definitions, task SG in `core`), :59 (`app` on the core cluster), :76, :95, :97.
- #19 FIXED: 05-data-model-and-storage.md:45,70 (`llm_egress_ack` column on tenants); 08-security-and-privacy.md:90 states it, no ASSUMPTION text left.
- #25 FIXED: 05-1:44,50,58 (`<G>` literal inlined into SQL, not a bind), :36 (`hnsw.iterative_scan = relaxed_order`). Residual R2 at 05-1:33 is known, not re-reported.
- #3 FIXED: architecture.md:49, 11-tech-stack.md:32, 02:65 all say `valid_range` + `system_range` (D13 `recorded_at`).
- #7 FIXED: 07:12, 09:75 use `80-smoke`; matches 14:80,98,140,157.
- #16 FIXED: 08:36, 11:75, 03:45 say egress 443 plus 5432 to the RDS SG (more precise than D20 "egress 443"; see section 5, non-blocking).
- #17 FIXED: no `ogl_fca` and no FCA in live 08 text; 08:98,112 only licence footers and v2 history; diagram no longer lists FCA.
- #20 FIXED: the gauge is gone; `model_retirement_days` is a CI check window (08:126,146; 14:42).
- #22 FIXED: 12-ai-system.md:43 states the p95 sum 3.87 s exceeds the 3.5 s target.
(#26 SNS topic in bootstrap: diagram:137, 14:94 agree; 09:54 describes the topic. #30 thinking off and truncation: 12:79. Also verified.)

## 5 Contradictions with decision-v3 D1..D28
None blocking. Compared architecture.md with decision-v3 lines 10-34 and decision-logs ADR-040..053:
- Compute: D18 one ECS service, one 1 vCPU/2 GB Fargate ARM task, kong/api/worker: architecture.md:23-24 and ADR-040 (decision-logs.md:245) match.
- Database: D19 RDS PG17 db.t4g.micro, pgvector 0.8.1, pool 5, no RDS Proxy, backups off: architecture.md:49 matches; remaining PG16 text is only inside superseded 07 7.4 (07:172) and 05:17.
- Gateway: D22, R4 Kong at inbound edge only, 3.9.5: architecture.md:25,38; ADR-041; 11:64 ("bump from 3.9.4" only as history). No stale 3.9.4 as a pin.
- Model/provider: D2 Sonnet 5.5 / Haiku 5.5 / retrieval-only / Opus 5.5 offline, Bedrock stub: architecture.md section 11 and ADR-043 match. D3 max_tokens 600, <= 180 words match.
- Eval gate: D15 TPR/TNR >= 0.8 on 150 labels, D16 Holm m=3, 400 items, >= 80 clusters: architecture.md:15,60 and ADR-050 match (13:114 alpha 0.0125 is known residual R4).
- Cost ceiling: D24 hard stop $25/month; AWS <= ~$30 per demo-month, 160 h: architecture.md:15,70,78 and 13.1 (~$22.3), 08:19, 11:89, 12:137, 13:83, ADR-043/051/052 all consistent. 13.1 "~$90 at 730 h" vs 14.7 "3.7 times" is known R4.
- Non-blocking wording note: D20 says "egress 443"; the arch says 443 plus 5432 to the RDS SG. The arch is the correct reading (RDS on 5432); consider noting it in decision-v3 or an ADR-040 line.

## Blocking
1. /Users/keshav/Projects/sage/context/finadvisor/arch/state.md:22,26,28,31 (and the whole file, lines 1-28): unbannered v2 text with GCP terms, linked live from architecture.md:3 and README. Fix as above.

## Not checked
Mermaid syntax, epic/plan.md, external facts (AWS prices, versions), content of ADR bodies beyond the key numbers.

# Re-check 2 (final, after fix pass), 2026-12-14

VERDICT: PASS. The earlier blocking item is closed. One non-blocking gap remains (R4 part 3).

## Blocking
None.

## 1 state.md rewrite: PASS
- grep -niE "GCP|Cloud Run|Cloud SQL|BigQuery|Vertex|Pub/Sub|GCS|Artifact Registry|Secret Manager|gcloud|Firestore" arch/state.md returns 0 lines. The previous blocker (state.md:22,26,28,31) is gone.
- The file describes v3: Decided (ADR-040..053, D-sources, decision-v3 path), Stage reached (build paused), Open items.
- Spikes S-C1, S-V1, S-A1, S-O1, S-D1, plus S-K1, S-C2 and Lambda: match deep-dive/10-open-questions.md:10-17 (S-A1, S-K1, S-C1, S-V1, S-O1, S-D1, S-C2, Lambda row 17) and architecture.md section 6 (lines 39-43 table of the five; line 45 adds S-K1, S-C2 and the Lambda conditional).
- The S-C1 text in state.md equals 10:12 and architecture.md:39.

## 2 Residuals R1-R5
- R1 PASS: 08-security 8.11 now uses `waf_enabled` (Terraform var; env `WAF_ENABLED`) at 08:120 and `llm_monthly_hard_stop_usd` (env `LLM_MONTHLY_HARD_STOP_USD`) at 08:125. They match 12-ai-system.md:141 and 04:9. 08:34 and 12:111 keep lower-case `waf_enabled` as the flag name, which is consistent with 08:120.
- R2 PASS: 05-1:33 reads "HNSW on `embedding halfvec_cosine_ops`" with no `vector_cosine_ops` alternative. grep for `vector_cosine_ops` in 05*.md returns nothing.
- R3 PASS: 05:70 has `kind` (`firm`,`public`,`eval`). 05-1:24 says "`fa_worker` matches tenant only on `messages` (online eval reads them)". 05:100 gives fa_worker SELECT on `messages`. Residual: the ER sketch at 05:40 still says `kind "firm or public"` (cosmetic).
- R4 PARTIAL, non-blocking:
  - PASS: 09.10 (09:8) now says "none remain ... except the Budgets and the bootstrap SNS topic in bootstrap".
  - PASS: 14-delivery-workflows.md:128 says "about 4.0 times the cost at 730 h (~$90, 13.1)". Arithmetic: the 13.1 rows sum to 6.3+4.9+2.4+4.9+0+1.8+1.0+1.0 = 22.3. 90/22.3 = 4.04. The $90 is "B's scaling (ESTIMATE)" at architecture.md:93. Pure linear 730/160 would give ~$102, but WAF, gp3 and S3 are not hourly, so ~$90 is plausible and is labelled an estimate.
  - Numbers: Holm m=3 gives alpha 0.05/3 = 0.0167 and two-sided z = 2.39398 (python NormalDist), so "z=2.394" is right. Connor paired formula at pd 0.15, power 0.8: n(m=4, alpha 0.0125, delta 0.05) = 666.2, which reproduces the r5b table. n(m=3, delta 0.05) = 625.4. n(m=3, delta 0.08) = 242.6 (13:51 says 243) and n(m=3, delta 0.10) = 154.3 (13:51 says 154). All agree.
  - GAP: 13.10 (13-evaluation-and-llmops.md:114) is unchanged. It still has only "r5b table (n=666 ... alpha 0.0125)". The m=3 assertion exists only in the header (13:4) and in 13:50-51, not in the done-check list. A builder reading 13.10 would not write the second test. Fix: add the bullet "Stats module: alpha 0.0167 (m=3), z=2.394 reproduces n=625 at delta 0.05, 243 at 0.08, 154 at 0.10 (pd 0.15, power 0.8)".
- R5 PASS: 14:64 says the fallback Cognito app client callback URL uses the ALB DNS name instead of the CloudFront domain. 14:59 says the `app` service has "its own 3-container task definition (kong, api, worker)".

## 3 No regressions: PASS
- python3 -I scratchpad/links.py: "broken 0" (all relative links and #anchors under arch/).
- decision-logs.md: ADR-040 through ADR-053 each have count 1 as a heading (grep -cE "^#+ ADR-0NN\b" = 1 for all 14; headings at lines 7 (053) to 243 (040)).

## Non-blocking notes
1. R4 part 3 (above): add the m=3 done-check bullet to 13.10.
2. 05:40 ER sketch `kind "firm or public"` omits `eval` (cosmetic).
3. state.md says "residuals closed", which is true except note 1.

## Not checked
Mermaid syntax, epic/plan.md, external prices and versions, ADR body text beyond headings.
