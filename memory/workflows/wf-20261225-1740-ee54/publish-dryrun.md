# Publish dry run (no GitHub write)

Rendered bodies: /var/folders/8z/r4v8k6hx6tn67tv_3b1_68k80000gn/T/publish-v31-w8itcguy

## Render rule
Title: ticket `[Fin-E{n}T{XX}] <title>`, epic `[E{n}] <title>`.
Body: file body after the frontmatter, stripped (epics: `## Re-plan ...` sections dropped); `## Architecture` list `- [ref](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/ref)`; tickets `## Depends on` `- #N [KEY]` or `- None`; epics `## Tickets` `- [ ] #N [KEY] title` in file-name order; then `---` and `Plan file: [path](url)`.
Compared after line-ending and trailing-space normalization.

## Counts
- overwrite: 76
- create: 4
- total rows: 76 + 4
- render(old) verdicts: same 67, renderer 0, git 9, person 0

## Live title or body differs from render(old file)
### E3 #361: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -2 +2 @@
-Lane L-UI: the Vite + React 19 + TypeScript SPA (scaffolded from scratch in E3-T6) that signs a user in through Cognito managed login (Authorization-code + PKCE, tokens in memory), streams `POST /v1/chat` with a fetch-based SSE client, renders sentence-gated answers with citation panels from sanitized markdown only, shows `degraded` and `refusal` states with the disclaimer and licence footers, and is covered by Playwright specs.
+Lane L-UI: the Vite + React 19 + TypeScript SPA (scaffold done in E8-T1) that signs a user in through Cognito managed login (Authorization-code + PKCE, tokens in memory), streams `POST /v1/chat` with a fetch-based SSE client, renders sentence-gated answers with citation panels from sanitized markdown only, shows `degraded` and `refusal` states with the disclaimer and licence footers, and is covered by Playwright specs.
@@ -6 +6 @@
-- E3-T6 Scaffold Vite + React 19 + TS frontend (from scratch on the pruned master, with the `frontend` CI job and trivy frontend scan)
+- E8-T1 Vite + React 19 + TS scaffold (done, moved from v2 E8)
@@ -24 +24 @@
-- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront)
+- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3-cloudfront)
@@ -38 +38 @@
-- [ ] #190 [E3-T6] Scaffold Vite + React 19 + TS frontend
+- [ ] #190 [E8-T1] Replace Next.js 14 with a Vite React 19 TS scaffold
```
### E3-T1 #433: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -25 +25 @@
-- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront)
+- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3-cloudfront)
@@ -29 +29 @@
-- #190 [E3-T6]
+- #190 [E8-T1]
```
### E3-T5 #438: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -24 +24 @@
-- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront)
+- [deep-dive/04-components-and-responsibilities.md#44-spa-s3--cloudfront](https://github.com/Keshav0375/sage/blob/main/context/finadvisor/arch/deep-dive/04-components-and-responsibilities.md#44-spa-s3-cloudfront)
```
### E6-T2 #420: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -15 +15 @@
-Out of scope: PII-out (T4), ingest scan (T5), eval sets (T6), Kong rate and size limits (E7/E7-T15).
+Out of scope: PII-out (T4), ingest scan (T5), eval sets (T6), Kong rate and size limits (E7/E2-T5).
```
### E7 #354: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -9 +9 @@
-- E7-T15 Kong 3.9.5 image and DB-less `kong.yml` (kept key, retargeted)
+- E2-T5 Kong 3.9.5 image and DB-less `kong.yml` (kept key, retargeted)
@@ -53 +52,0 @@
-- [ ] #43 [E7-T15] Kong 3.9.5 image and DB-less kong.yml
@@ -61,0 +61 @@
+- [ ] #43 [E2-T5] Kong 3.9.5 image and DB-less kong.yml
```
### E7-T11 #436: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -44 +44 @@
-- #207 [E8-T8]
+- #207 [E9-T1]
```
### E7-T2 #364: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -9 +9 @@
-Out of scope: the production image and `kong.yml` (E7-T15), ECS wiring (E7-T6).
+Out of scope: the production image and `kong.yml` (E2-T5), ECS wiring (E7-T6).
@@ -13 +13 @@
-- [ ] Given the note, then ADR-041 has an addendum with the measured result and, for any plugin that failed to load, the chosen replacement (`pre-function` or an in-app control) so E7-T15 has no TBD.
+- [ ] Given the note, then ADR-041 has an addendum with the measured result and, for any plugin that failed to load, the chosen replacement (`pre-function` or an in-app control) so E2-T5 has no TBD.
```
### E7-T6 #368: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -33 +33 @@
-- #43 [E7-T15]
+- #43 [E2-T5]
```
### E8 #360: git -> overwrite
```diff
every live-only line is text of an older git version of the files (pre-renumber keys, old list title) or the old `--` anchor form; same issue numbers, no ticked box
@@ -6 +6 @@
-- E8-T8 structured JSON logging with redaction (moved from v2, blocked, kept)
+- E9-T1 structured JSON logging with redaction (moved from v2, blocked, kept)
@@ -46 +46 @@
-- [ ] #207 [E8-T8] Structured JSON logging with redaction processor
+- [ ] #207 [E9-T1] Structured JSON logging with redaction processor
```

## Size/Estimate changes (file size 4f3ab18 -> now; Status never sent)
- E2-T1 #374: S -> M, Estimate 2 -> 3; board now size=S estimate=2
- E2-T8 #378: S -> M, Estimate 2 -> 3; board now size=S estimate=2

Existing issues not on the board: none

## Sensitive-text scan (ruling 9)
No hit in 80 titles and bodies.

## Create (in this order; labels ticket, no milestone, no assignee; sub-issue of #355)
- E2-T9: `[Fin-E2T09] Spike S-K1: Kong 3.9.5 model egress without a licence` board {'Status': 'Ready', 'Priority': 'P0', 'Size': 'S', 'Estimate': 2, 'Level': 'Task', 'Phase': 'Phase 0 Spikes', 'Epic': 'E2 LLM gateway and answer workflow', 'Lane': 'L-GATEWAY', 'Task ID': 'E15-T9'}
- E2-T10: `[Fin-E2T10] Add Kong model egress routes /llm/* to the compose stack` board {'Status': 'Ready', 'Priority': 'P1', 'Size': 'M', 'Estimate': 3, 'Level': 'Task', 'Phase': 'Phase 1 Walking skeleton', 'Epic': 'E2 LLM gateway and answer workflow', 'Lane': 'L-GATEWAY', 'Task ID': 'E15-T10'}
- E2-T11: `[Fin-E2T11] Replace Voyage embeddings with OpenAI embeddings through Kong` board {'Status': 'Ready', 'Priority': 'P1', 'Size': 'M', 'Estimate': 3, 'Level': 'Task', 'Phase': 'Phase 1 Walking skeleton', 'Epic': 'E2 LLM gateway and answer workflow', 'Lane': 'L-GATEWAY', 'Task ID': 'E15-T11'}
- E2-T12: `[Fin-E2T12] Replace Voyage rerank with luna scoring through Kong` board {'Status': 'Ready', 'Priority': 'P1', 'Size': 'M', 'Estimate': 3, 'Level': 'Task', 'Phase': 'Phase 1 Walking skeleton', 'Epic': 'E2 LLM gateway and answer workflow', 'Lane': 'L-GATEWAY', 'Task ID': 'E15-T12'}

## All rows
| Key | Issue | State | Verdict | Action | New title |
|---|---|---|---|---|---|
| E1-T8 | 409 | OPEN | same | overwrite  | [Fin-E1T08] Add confidence gate with thresholds fitted on the golden set |
| E2 | 355 | OPEN | same | overwrite  | [E2] LLM gateway and answer workflow |
| E2-T1 | 374 | OPEN | same | overwrite  | [Fin-E2T01] Spikes S-L1 and S-E1: answer, embed and rerank through Kong |
| E2-T2 | 375 | OPEN | same | overwrite  | [Fin-E2T02] llm_gateway v0: frozen types and OpenAI adapter through Kong |
| E2-T3 | 382 | OPEN | same | overwrite  | [Fin-E2T03] Cost meter, llm_ledger appends and OpenAI replay cassettes |
| E2-T4 | 390 | OPEN | same | overwrite  | [Fin-E2T04] Build the answer workflow and SSE mapper with the eight events |
| E2-T5 | 376 | OPEN | same | overwrite  | [Fin-E2T05] Circuit breaker, terra to luna to retrieval-only, concurrency slot |
| E2-T6 | 383 | OPEN | same | overwrite  | [Fin-E2T06] Stop paid model calls at $25 a month and export the ledger |
| E2-T7 | 377 | OPEN | same | overwrite  | [Fin-E2T07] Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false |
| E2-T8 | 378 | OPEN | same | overwrite  | [Fin-E2T08] Add the langfuse-tracer Kong plugin for one generation per model call |
| E3 | 361 | OPEN | git | overwrite  | [E3] SPA: login, streamed cited answer, Playwright |
| E3-T1 | 433 | OPEN | git | overwrite  | [Fin-E3T01] Cognito managed login with PKCE, tokens in memory |
| E3-T2 | 434 | OPEN | same | overwrite  | [Fin-E3T02] fetch-based SSE client with sentence-gated rendering |
| E3-T3 | 435 | OPEN | same | overwrite  | [Fin-E3T03] Cited answer UI: sanitized markdown, citation panels |
| E3-T4 | 437 | OPEN | same | overwrite  | [Fin-E3T04] Degraded and refusal UI, disclaimer and licence footers |
| E3-T5 | 438 | OPEN | git | overwrite  | [Fin-E3T05] Playwright specs: login, streamed cited answer, refusal, 401 |
| E3-T6 | 190 | OPEN | same | overwrite  | [Fin-E3T06] Scaffold Vite + React 19 + TS frontend |
| E4 | 357 | OPEN | same | overwrite  | [E4] Data platform |
| E4-T1 | 393 | OPEN | same | overwrite  | [Fin-E4T01] Spike S-D1: Athena + dbt-athena and plain-Parquet erasure probe |
| E4-T10 | 403 | OPEN | same | overwrite  | [Fin-E4T10] Erasure ledger, erase_subject, proof and drill |
| E4-T11 | 394 | OPEN | same | overwrite  | [Fin-E4T11] Three synthetic firms overlay: tier, jurisdiction, honeytokens |
| E4-T2 | 395 | OPEN | same | overwrite  | [Fin-E4T02] S2 eCFR Part 275 committed-file connector and ingest run-task |
| E4-T3 | 396 | OPEN | same | overwrite  | [Fin-E4T03] Connector protocol, HTTP fetch base, bronze sha256 and silver layers |
| E4-T4 | 397 | OPEN | same | overwrite  | [Fin-E4T04] S3 EUR-Lex connector |
| E4-T5 | 398 | OPEN | same | overwrite  | [Fin-E4T05] S4 legislation.gov.uk connector |
| E4-T6 | 399 | OPEN | same | overwrite  | [Fin-E4T06] S1 SEC 497K fund prospectus connector, 50-fund sample |
| E4-T7 | 400 | OPEN | same | overwrite  | [Fin-E4T07] Worker outbox relay (SKIP LOCKED) and the D28 contract |
| E4-T8 | 401 | OPEN | same | overwrite  | [Fin-E4T08] Quarantine table and Pandera silver validation |
| E4-T9 | 402 | OPEN | same | overwrite  | [Fin-E4T09] Athena/Glue + dbt-athena gold: corpus_stats, eval_results, llm_usage |
| E5 | 358 | OPEN | same | overwrite  | [E5] Evaluation and LLMOps (L-EVAL) |
| E5-T1 | 405 | OPEN | same | overwrite  | [Fin-E5T01] Build replay smoke harness: local target, 10 items, 0 live calls |
| E5-T10 | 416 | OPEN | same | overwrite  | [Fin-E5T10] Run the retrieval ladder A0-A3 with paired stats |
| E5-T11 | 417 | OPEN | same | overwrite  | [Fin-E5T11] Add release gate, eval-run workflow and deterministic CI gate |
| E5-T12 | 418 | OPEN | same | overwrite  | [Fin-E5T12] Add online sampling and judge scoring on messages |
| E5-T13 | 406 | OPEN | same | overwrite  | [Fin-E5T13] Make prompts Git-canonical with best-effort Langfuse mirror |
| E5-T2 | 407 | OPEN | same | overwrite  | [Fin-E5T02] Add env target and freeze the eval report schema |
| E5-T3 | 408 | OPEN | same | overwrite  | [Fin-E5T03] Add golden schema, validator and golden-gen with gpt-6.2-sol through Kong |
| E5-T4 | 410 | OPEN | same | overwrite  | [Fin-E5T04] Build labelling CLI: span-verify and judge-label modes |
| E5-T5 | 411 | OPEN | same | overwrite  | [Fin-E5T05] HUMAN: span-verify 150 core golden items (~6 h) |
| E5-T6 | 412 | OPEN | same | overwrite  | [Fin-E5T06] Run the judge over 150 system outputs with gpt-6.2-sol |
| E5-T7 | 413 | OPEN | same | overwrite  | [Fin-E5T07] HUMAN: label 150 judge outputs (~3-4 h) |
| E5-T8 | 414 | OPEN | same | overwrite  | [Fin-E5T08] Build stats module: paired, cluster-aware, Holm m=3 |
| E5-T9 | 415 | OPEN | same | overwrite  | [Fin-E5T09] Calibrate judge: TPR and TNR >= 0.8 on 150 labels |
| E6 | 359 | OPEN | same | overwrite  | [E6] Safety: verifiers, guards and safety eval sets |
| E6-T1 | 419 | OPEN | same | overwrite  | [Fin-E6T01] Citation verifier bound to source labels and quotes |
| E6-T2 | 420 | OPEN | git | overwrite  | [Fin-E6T02] Input guard: Presidio, injection heuristics, spotlighting, disclaimer |
| E6-T3 | 421 | OPEN | same | overwrite  | [Fin-E6T03] Numeric gate: every number must appear in cited text |
| E6-T4 | 422 | OPEN | same | overwrite  | [Fin-E6T04] Sentence-buffered PII-out scan |
| E6-T5 | 423 | OPEN | same | overwrite  | [Fin-E6T05] Ingest scan into quarantine |
| E6-T6 | 424 | OPEN | same | overwrite  | [Fin-E6T06] Injection ASR and PII eval sets with per-guard report |
| E6-T7 | 425 | OPEN | same | overwrite  | [Fin-E6T07] Refusal policy, role policy, licence footers, OWASP map test |
| E7 | 354 | OPEN | git | overwrite  | [E7] Infrastructure and delivery |
| E7-T1 | 362 | OPEN | same | overwrite  | [Fin-E7T01] Spike S-A1: CloudFront free plan, SSE and 30 s read timeout |
| E7-T10 | 363 | OPEN | same | overwrite  | [Fin-E7T10] PR CI v3 deltas: PG17 service, IaC checks, no Kafka |
| E7-T11 | 436 | OPEN | git | overwrite  | [Fin-E7T11] Skeleton smoke 80-smoke on a built env, then destroy (phase 1 gate) |
| E7-T12 | 373 | OPEN | same | overwrite  | [Fin-E7T12] TTL reaper: GitHub cron layer 1, Lambda layer 2 if the spike passed |
| E7-T13 | 404 | OPEN | same | overwrite  | [Fin-E7T13] reindex-drill and erasure-drill workflows |
| E7-T14 | 371 | OPEN | same | overwrite  | [Fin-E7T14] Release and rollback: tagged release, task-definition rollback |
| E7-T15 | 43 | OPEN | same | overwrite  | [Fin-E7T15] Kong edge routes and plugins in the DB-less kong.yml |
| E7-T2 | 364 | OPEN | git | overwrite  | [Fin-E7T02] Spike S-K1, edge part: Kong 3.9.5 SSE no-buffer and unlicensed edge plugins |
| E7-T3 | 365 | OPEN | same | overwrite  | [Fin-E7T03] Spike: Lambda and EventBridge inside the AWS free plan |
| E7-T4 | 366 | OPEN | same | overwrite  | [Fin-E7T04] Terraform bootstrap stack: state, ECR, OIDC roles, budgets |
| E7-T5 | 367 | OPEN | same | overwrite  | [Fin-E7T05] Terraform core: VPC, RDS PG17, ECS cluster, Cognito, SSM |
| E7-T6 | 368 | OPEN | git | overwrite  | [Fin-E7T06] Terraform app: one ECS service, kong/api/worker task, ALB |
| E7-T7 | 369 | OPEN | same | overwrite  | [Fin-E7T07] Terraform edge: CloudFront, SPA bucket, WAF flag, Cognito client |
| E7-T8 | 370 | OPEN | same | overwrite  | [Fin-E7T08] env-up workflows 1a-1g: preflight to frontend and smoke hook |
| E7-T9 | 372 | OPEN | same | overwrite  | [Fin-E7T09] env-down and sweep: destroy in order, prove zero leftovers |
| E8 | 360 | OPEN | git | overwrite  | [E8] Observability and spend control |
| E8-T1 | 426 | OPEN | same | overwrite  | [Fin-E8T01] Spike S-O1: OTLP with SigV4 to X-Ray from Python |
| E8-T2 | 427 | OPEN | same | overwrite  | [Fin-E8T02] OTel tracing to X-Ray with ADOT then logs-only fallback |
| E8-T3 | 428 | OPEN | same | overwrite  | [Fin-E8T03] EMF metrics (max 10 names) and one dashboard |
| E8-T4 | 429 | OPEN | same | overwrite  | [Fin-E8T04] Four CloudWatch alarms and SLO checks to the SNS topic |
| E8-T5 | 430 | OPEN | same | overwrite  | [Fin-E8T05] Langfuse unit counter and sampler for the Hobby budget |
| E8-T6 | 431 | OPEN | same | overwrite  | [Fin-E8T06] Spend ledger export and preflight check at env-down |
| E8-T7 | 432 | OPEN | same | overwrite  | [Fin-E8T07] readyz v3 checks: RLS, pgvector, keys, verifier, JWKS |
| E8-T8 | 207 | OPEN | same | overwrite  | [Fin-E8T08] Structured JSON logging with redaction processor |
| E2-T9 | - | - | - | create | [Fin-E2T09] Spike S-K1: Kong 3.9.5 model egress without a licence |
| E2-T10 | - | - | - | create | [Fin-E2T10] Add Kong model egress routes /llm/* to the compose stack |
| E2-T11 | - | - | - | create | [Fin-E2T11] Replace Voyage embeddings with OpenAI embeddings through Kong |
| E2-T12 | - | - | - | create | [Fin-E2T12] Replace Voyage rerank with luna scoring through Kong |
