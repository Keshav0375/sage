# r5b synthesis: FinAdvisor on AWS (A1-A8)

Round: r5b. Date: 2026-12-13. Workflow: wf-20261213-1421-3a8e (step research-aws, attempt 1). Writer: synthesis writer; every decision below is the coordinator's, nothing new was researched here.
Evidence (this folder): A1A2-aws-docs.md, A7A8-iac-observability.md, A3A4-llm-kong.md, A5-datasets.md, A6-golden-set.md (each with "Gap-fill"; A1A2 also has the GCP terraform inventory), skeptic-evidence.md. Where the skeptic corrects an evidence file, the skeptic wins.
Labels: ESTIMATE = arithmetic on cited unit rates, not measured. UNCONFIRMED = no official page read. WEAK = search snippet or single secondary source.

## Decisions

| Topic | Recommendation | Alternative | Cost (us-east-1, tokens excluded) | Evidence |
|---|---|---|---|---|
| AWS plan | Free plan for infra + Anthropic API route | Paid plan (credits still usable, UNCONFIRMED) only if Bedrock fallback is wanted | $0 within $100-200 credits | free-tier-plans.html; supported-services-sign-up-new.html |
| Compute (whole-stack figure) | ECS Fargate ARM behind ALB (ALB idle ~300 s + SSE heartbeats) | ECS Express Mode | ESTIMATE whole-stack ~$28-33 per demo-month (160 h) | apprunner-availability-change.html; ELB attributes page |
| Database | RDS PostgreSQL 17 db.t4g.micro + pgvector 0.8.1 | Aurora Serverless v2; on the free plan only express configuration (4 ACU, 1 GB, 2 clusters, IAM-only auth, AWS-owned KMS key, no engine-version choice, no VPC by default); scale-to-0 on express config UNCONFIRMED | ESTIMATE RDS ~$4.9 (160 h) / ~$14 (730 h); Aurora ~$9.8 / ~$44 | RDS release notes; Aurora auto-pause page; price list |
| Identity | Cognito, one pool + tenant claim | Pool per tenant | $0 (10k MAU free) | Cognito pricing; bp_user-pool-based-multi-tenancy |
| Analytics | Athena + Glue + dbt-athena | Redshift Serverless (paid plan only) | <$1 | Athena pricing; supported-services page |
| LLM route | Anthropic API direct | Bedrock global.anthropic.* (paid plan if cross-Region blocked); "Claude Platform on AWS" not evaluated | API list price; Bedrock global same, us./eu. +10% | model card sonnet-5-5; pricing page |
| PII / guardrails | Presidio in-app (also replaces Cloud DLP) | Bedrock ApplyGuardrail optional layer | $0 / $0.10-0.15 per 1k text units | Presidio site; Bedrock pricing |
| Gateway | Kong 3.9.5 DB-less as plain reverse proxy for the Anthropic /v1/messages route, no ai-* plugins there; OSS rate-limiting; PII/injection in-app | Kong Enterprise AI plugins (licence) | $0 | Docker Hub kong; Kong repo |
| Corpus | S1-S5 (SEC 497K sample, eCFR 275, EUR-Lex PRIIPs, legislation.gov.uk, ObliQA seeds) | Add CC0 10-K sections (K1) | ESTIMATE ~2,060-2,550 chunks | A5-datasets.md; EUR-Lex legal notice |
| Golden set | ~600 generated, filtered to ~400, 150 human-verified core, 150 judge labels | Smaller 200-item set (ADR-037; also ADR-037 gate rho^2 >= 0.4, 39-56 h) | ESTIMATE 10-11 h human time | arXiv 2411.00640, 2311.09476 |
| Observability | Langfuse Cloud Hobby + OTel OTLP/SigV4 to X-Ray + CloudWatch alarms + Budgets | Grafana Cloud free; Core $29/mo | $0 (Core $29) | langfuse.com/pricing; Transaction Search page |
| IaC | Bootstrap stack kept + env stack created/destroyed by workflow, S3 lockfile | Single stack | bootstrap <$1/month | Terraform 1.11 changelog |

## A1 What does the AWS free plan give, and what does a demo cost?

**Answer.** The free plan gives $100 at signup plus up to $100 earned credits. It ends at 6 months or when credits run out, then there is a 90-day window to upgrade, then the account and its data are deleted. Free Tier credits expire 12 months after opening (AWS's FAQ also says 6 months in one answer, so treat expiry as WEAK). Free plan fits the infra plus the Anthropic-API route. A paid plan is needed only if the Bedrock fallback is wanted (credits remain usable after upgrade: the billing guide says remaining credits apply to future bills; whether the $200 stays usable for Bedrock is UNCONFIRMED).

**Reasoning.**
- Plan terms: "The account closes on its own 6 months after you open it or when your credits run out, whichever comes first." https://aws.amazon.com/free/ (read 2026-12-13). After expiry, 90 days to upgrade, then "AWS will permanently close your account and delete the content and resources", https://aws.amazon.com/free/terms/ (Last Updated July 9, 2025). So any demo state bucket on a free-plan account has a hard end date (skeptic hidden assumption).
- Service list (skeptic correction, the evidence file said "not found"): ECS, ELB, WAF, RDS, Aurora, Bedrock, Cognito, Athena, Glue, ECR, Secrets Manager, KMS, X-Ray, Route 53, Budgets, S3 and VPC are supported; Redshift is paid-plan only; Organizations, Control Tower and IAM Identity Center are unsupported; "Multi-Region or cross-Region features are not supported for any services". https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html (read 2026-12-13). Consequence: Sonnet 5.5 has no in-Region bedrock-runtime ID in any commercial Region and is reachable only through geo or global profiles, so Bedrock is likely blocked on the free plan (inference from the card plus this page).
- Aurora on the free plan is "express configuration" only: up to 4 ACU and 1 GB per cluster, 2 clusters and 2 instances per account (https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-free-tier.html); IAM-only auth, AWS-owned KMS key, no engine-version choice, no VPC by default (internet access gateway) (https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_GettingStartedAurora.AuroraPostgreSQL.ExpressConfig.html); both read 2026-12-13. Whether express config allows min 0 ACU auto-pause: UNCONFIRMED. RDS db.t4g.micro stays the recommendation.
- UNCONFIRMED: the page covers the "Sign up for AWS (new)" flow; whether Keshav's account used it is not known. The 12-month RDS 750 h free tier applies only to accounts created before 2025-07-15 (https://aws.amazon.com/rds/pricing/).

Unit rates used (us-east-1; table rates unless "page rate"):

| Item | Rate | Source |
|---|---|---|
| Fargate ARM | $0.03238/vCPU-h, $0.00356/GB-h | https://aws.amazon.com/fargate/pricing/ |
| ALB | $0.0225/h + ~$0.008/LCU-h (page rate); partial hours bill as full | https://aws.amazon.com/elasticloadbalancing/pricing/ |
| Public IPv4 | $0.005/h each | price list AmazonVPC, 2026-12-10 |
| NAT gateway | $0.045/h + $0.045/GB (Ohio example) | https://aws.amazon.com/vpc/pricing/ |
| RDS db.t4g.micro | $0.016/h; gp3 $0.115/GB-mo | price list AmazonRDS, 2026-12-11 |
| Aurora Serverless v2 | $0.12/ACU-h Standard (page rate; IO-Optimized $0.16) | https://aws.amazon.com/rds/aurora/pricing/ |
| WAF | $5/ACL, $1/rule, $0.60/M req (to 2027-01-31; model changes 2027-02-01) | https://aws.amazon.com/waf/pricing/ |
| Secrets Manager | $0.40/secret-month | https://aws.amazon.com/secrets-manager/pricing/ |
| Route 53 zone | $0.50/month (free if deleted within 12 h) | https://aws.amazon.com/route53/pricing/ |
| ECR | $0.10/GB-month | price list AmazonECR |
| Bedrock Guardrails | $0.15/1k text units (content, topics); $0.10 (PII, grounding) | https://aws.amazon.com/bedrock/pricing/ |

**ESTIMATE per demo-month** (sizing: backend 0.5 vCPU/1 GB, Kong 0.25/0.5, frontend 0.25/0.5, worker 0.25/0.5; 8 h x 20 days = 160 h):
- Destroyed after each ~8 h session (160 h): ~$28 with RDS micro (~$33 with Aurora). Components: Fargate $7.9, ALB $4.9, IPv4 $4.8, DB $4.9 (RDS) or $9.8 (Aurora), WAF $1.8, Secrets $2, Guardrails $1.2, rest <$2. ALB partial-hour rounding makes many short sessions cost slightly more (skeptic).
- Left up 24/7 (730 h): ESTIMATE ~$110 with RDS micro, ~$140 with Aurora at 0.5 ACU. Use the skeptic's Aurora figure of $44, not $9.8 (free-plan Aurora storage is capped at 1 GB, the row assumed 2 GB): an open user connection blocks auto-pause (https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2-auto-pause.html), and a backend pool holds connections. RDS micro 24/7 is ~$14.
- After destroy: <$1/month (bootstrap S3 state bucket; Route 53 zone $0.50 if kept; ECR $0.10/GB if kept outside Terraform).
- Not included: Anthropic, Voyage, Langfuse over-limit. eu-west-2 prices: UNCONFIRMED (typically higher than us-east-1).

## A2 GCP to AWS service map

**Answer.** One-to-one map below. Compute is ECS Fargate ARM behind an ALB; the database is RDS PostgreSQL 17 + pgvector 0.8.1 (cost and simplicity), Aurora Serverless v2 as the scale-to-0 alternative; identity is Cognito; analytics is Athena.

| GCP piece | AWS option 1 (recommended) | Option 2 | Limit that matters |
|---|---|---|---|
| Cloud Run (backend SSE, Kong, Next.js, worker) | ECS Fargate ARM + ALB | ECS Express Mode (no extra charge) | App Runner closed to new customers (page: https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html; the 2026-04-30 date is not on that page, WEAK). Lambda streams natively on Node only; API Gateway streams only on REST APIs, 15 min max, 5 min idle regional (https://docs.aws.amazon.com/apigateway/latest/developerguide/response-transfer-mode.html). ALB idle timeout default 60 s, max 4000 s; HTTP/2 PING does not reset it (https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-load-balancer-attributes.html). Set ~300 s and send SSE heartbeats every 15-30 s |
| Cloud SQL PG16 + pgvector | RDS PG 17 db.t4g.micro, pgvector 0.8.1 | Aurora Serverless v2 (min 0 ACU only outside free-plan express config; UNCONFIRMED there) | Aurora resume ~15 s, 30 s or longer after >24 h paused, needs PG 16.3+ (or 15.7/14.12/13.15), an RDS Proxy also blocks the pause, storage billed while paused; open connections prevent pause (auto-pause page, skeptic correction). Client connect timeout >15 s |
| Identity Platform multi-tenancy | Cognito: one pool + tenant claim/groups | Pool per tenant (max isolation, high effort) | 10k MAU free on Lite/Essentials; same-email-in-two-tenants spike (ADR V5) must be re-run on Cognito |
| GCS | S3 | | |
| BigQuery + dbt | Athena + Glue + dbt-athena (no idle cost) | Redshift Serverless (4 RPU min, paid plan only) | Athena 10 MB minimum per query |
| Secret Manager | Secrets Manager $0.40/secret | SSM Parameter Store Standard (free) | |
| Cloud Armor + LB | ALB + AWS WAF (optional for demo) | | $5/ACL + $1/rule; pricing model changes 2027-02-01 |
| Cloud Trace/Monitoring/Logging | CloudWatch + X-Ray via OTLP | | 5 GB logs, 100k traces free |
| Model Armor | Bedrock Guardrails ApplyGuardrail (optional) / in-app Presidio | | $0.15 per 1k text units |
| Budget alerts | AWS Budgets + Cost Anomaly Detection (free; needs 10 days of data) | | Budgets update up to 3x/day |
| Artifact Registry | ECR | | |
| Cloud DLP (backend pii/redactor.py) | Presidio in-app | | AWS-native replacement not researched: gap |
| (network) | No NAT gateway: public subnets + security groups, or VPC endpoints ($0.01/h per endpoint-AZ) | | NAT ~$33/month |

Other cited facts: Cognito pool-per-tenant guidance https://docs.aws.amazon.com/cognito/latest/developerguide/bp_user-pool-based-multi-tenancy.html; Lambda streaming https://docs.aws.amazon.com/lambda/latest/dg/configuration-response-streaming.html; pgvector 0.8.1 on RDS PG 17.8 https://docs.aws.amazon.com/AmazonRDS/latest/PostgreSQLReleaseNotes/postgresql-versions.html (all read 2026-12-13).

### GCP terraform inventory
Source: local read-only ref f3a4ede (2026-11-27); no `git fetch` was run, so newer remote commits are not included.

| File | google_* resources / backend | AWS replacement |
|---|---|---|
| terraform/main.tf | provider google; backend gcs | provider aws; backend s3 with use_lockfile |
| terraform/cloud_run.tf | 3x cloud_run_v2_service | ECS cluster, task definition, service (Fargate ARM) + ALB, target group, listener |
| terraform/cloud_sql.tf | 2x sql_database_instance, 2x database, 2x user, 2x random_password, 1 secret version | aws_db_instance (micro PG17) or aws_rds_cluster v2; check whether both instances are needed |
| terraform/cloud_storage.tf | 2x storage_bucket | aws_s3_bucket + public-access block + encryption |
| terraform/secrets.tf | 6x secret_manager_secret | SSM SecureString (free) or Secrets Manager ($2.40/month) |
| terraform/iam.tf | 2 service accounts, 4 iam_member, 2 run invoker bindings | task and execution roles; invoker IAM becomes ALB/SG + Cognito |
| terraform/artifact_registry.tf | 1 repository | aws_ecr_repository + lifecycle policy |
| terraform/edge/main.tf, versions.tf | compute network/subnet, 2 dns zones, 2 record sets; backend gcs | VPC + public subnets (no NAT), Route 53 zone/records, WAF ACL + association; backend s3 |

Not in Terraform on main, new resources needed: Cognito, WAF, Budgets, Guardrails, Athena/Glue, CloudWatch log groups. Backend GCP hits: pii/redactor.py (`google.cloud.dlp_v2`); lifecycle/bq_probe.py and scripts/spike_bigquery_time_travel.py plus their tests and fixtures (BigQuery time-travel erasure probe, needs Athena/Iceberg or S3 versioning rework); pyproject.toml mypy override. No firebase, secretmanager or storage.Client hits.

## A3 Claude on Bedrock or the Anthropic API?

**Answer.** Anthropic API direct is primary. Fallback is Bedrock `global.anthropic.claude-sonnet-5-5` via bedrock-runtime, which needs a paid plan if cross-Region is blocked on the free plan (see A1). "Claude Platform on AWS" (Anthropic-operated, billed through AWS Marketplace, same list price) was not evaluated: gap. Known facts: postpaid, no prepaid credits (https://platform.claude.com/docs/en/about-claude/pricing); free-plan AWS Marketplace is limited to "Bedrock and Free only" (supported-services page), so the route is likely unavailable on the free plan; whether AWS credits apply: UNCONFIRMED.

**Reasoning.**
- API has full features: automatic prompt caching, citations/search_result, structured outputs, Files API, Batches.
- Bedrock limits (Sonnet 5.5 model card, https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-5.html, read 2026-12-13): IDs are `anthropic.claude-sonnet-5-5` or geo (`us./eu./...`) and `global.` profiles; bare ID fails outside eu-west-2 for Opus and for Sonnet has no in-Region ID in commercial Regions; explicit prompt caching only (512-token minimum, 5 min/1 h, system/messages/tools); no implicit caching; `tool_choice` auto and none only; Priority/Flex/Batch tiers unsupported; Guardrails on bedrock-runtime only (not bedrock-mantle); output tokens burn quota at 10x for Sonnet 5.5; thinking blocks bound to the producing AWS account. Not on Bedrock: Files API, Message Batches (https://platform.claude.com/docs/en/build-with-claude/claude-on-amazon-bedrock-legacy).
- Price: global.* equals API list price (Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 up to 100k-token prompts then $0.50/$2.50, Opus 5.5 $4/$20 per MTok, https://platform.claude.com/docs/en/about-claude/pricing); us./eu. regional profiles carry +10%. Bedrock per-MTok tables for 5.5 and new-account default TPM/RPM: UNCONFIRMED (new accounts "might have lower initial quotas", https://repost.aws/knowledge-center/bedrock-throttling-error). Set `max_tokens` low always.
- Guardrails: Presidio in-app for PII in/out (free; https://presidio.dataprivacystack.org/, community-owned, "may not find all sensitive information"). Bedrock ApplyGuardrail is an optional prompt-attack/grounding layer ($0.15 content/denied topics, $0.10 PII/grounding per 1k text units, https://aws.amazon.com/bedrock/pricing/). Streaming behaviour of ApplyGuardrail and Presidio-vs-Guardrails entity coverage: UNCONFIRMED. Kong AI PII plugins are Enterprise (A4).
- Keep one client interface with explicit `cache_control` on blocks so both routes work.

## A4 Kong gateway without an Enterprise licence

**Answer.** The official `kong` image newest tag is 3.9.5 (= latest, pushed 2026-12-02, https://hub.docker.com/_/kong); no 3.10+ tags. Use Kong 3.9.5 DB-less as a plain reverse proxy for the Anthropic /v1/messages route with no ai-* plugins on that route. `ai-prompt-guard` "requires either AI Proxy or AI Proxy Advanced to be configured first" (https://developer.konghq.com/plugins/ai-prompt-guard/, read 2026-12-13), and ai-proxy on 3.9 likely drops `cache_control` and citations, so a plain proxy cannot run it. Prompt-injection and PII controls stay in-app (Presidio and the existing guardrails). Rate limiting uses the OSS rate-limiting plugin (request-based); token-based limits and semantic cache stay in-app. Run a short spike to confirm SSE through the proxy and that unlicensed plugins load (include: does ai-prompt-guard load without ai-proxy).

**Reasoning.**
- Tier check (skeptic, independent): the Kong OSS repo ships exactly 6 `ai-*` plugins (ai-proxy, ai-prompt-guard, ai-prompt-decorator, ai-prompt-template, ai-request-transformer, ai-response-transformer) via `gh api repos/Kong/kong/contents/kong/plugins`. Seven are Enterprise/AI licence: "only available as part of our AI Gateway Enterprise offering" (https://developer.konghq.com/plugins/ai-semantic-cache/, read 2026-12-13).
- Native `llm_format` passthrough needs 3.10+ (https://developer.konghq.com/plugins/ai-proxy/). On 3.9, `ai-proxy` converts to OpenAI shape, so `cache_control`/citations likely do not survive (inference; docs silent). Anthropic-specific SSE through ai-proxy: UNCONFIRMED (`response_streaming` default "allow", https://developer.konghq.com/plugins/ai-proxy/reference/).
- Whether 3.10+ has free builds: WEAK (user posts only, https://github.com/Kong/kong/discussions/14405); no Kong statement.

| Plugin | Tier | Min GW | Note |
|---|---|---|---|
| ai-proxy | OSS | 3.6 | native llm_format 3.10+ |
| ai-prompt-guard | OSS | 3.6 | PCRE allow/deny; requires ai-proxy |
| ai-prompt-decorator | OSS | 3.6 | |
| ai-prompt-template | OSS | 3.6 | |
| ai-request-transformer | OSS | 3.6 | one LLM call per request |
| ai-response-transformer | OSS | 3.6 | |
| ai-proxy-advanced | Enterprise | 3.8 | Redis/pgvector balancing |
| ai-semantic-cache | Enterprise | 3.8 | needs vector DB |
| ai-semantic-prompt-guard | Enterprise | 3.8 | needs embeddings + Redis/pgvector |
| ai-rate-limiting-advanced | Enterprise | 3.7 | |
| ai-sanitizer (PII) | Enterprise | 3.10 | external anonymizer service >=600 MB |
| ai-azure-content-safety | Enterprise | 3.7 | |
| ai-aws-guardrails | Enterprise | 3.11 | wraps Bedrock Guardrails |

Any ADR assuming ai-sanitizer, ai-semantic-cache or ai-aws-guardrails on the free image must change.

## A5 Which public datasets can the corpus use?

**Answer.** Recommended corpus S1-S5:

| Source | Role | Commit or script | Licence |
|---|---|---|---|
| S1 SEC 497K summary prospectuses, 50-fund sample | US product docs | script-fetched (declared User-Agent, <=10 req/s) | SEC: government content "free to access and reuse" (SEC FAQ, read 2026-12-13 via skeptic-evidence; URL not recorded in the evidence) |
| S2 eCFR 17 CFR Part 275 | US regulation | commit | US government work; measured 225,615 chars (skeptic) |
| S3 EUR-Lex PRIIPs Reg 1286/2014 + RTS 2017/653, consolidated | EU regulation | commit, label "consolidated, not authentic" | CC BY 4.0, https://eur-lex.europa.eu/content/legal-notice/legal-notice.html (read 2026-12-13 via skeptic-evidence; direct re-fetch returned an empty page) |
| S4 legislation.gov.uk UK PRIIPs-related SIs | UK regulation | script-fetched, keep attribution string | OGL v3.0 (r4, not re-read) |
| S5 ObliQA questions (27,869) | eval seed only (ADGM, not US/EU/UK) | commit | Apache-2.0 (HF API, read 2026-12-13) |

Chunk estimate for S1-S4: ~2,060-2,550 at 512 tokens (skeptic correction of the "1,600-2,600" sum). ESTIMATE, not measured: S1 (40k chars per filing) and S3 (1.0 MB) sizes are assumptions. Adding 100 CC0 10-K filings (K1) adds ~2,500 chunks.

Licence table by dataset (public-repo column = may it be committed):

| Dataset | Licence | Public repo |
|---|---|---|
| FinQA, TAT-QA (cc-by-4.0), ConvFinQA, DocFinQA (MIT) | per r4 | yes |
| K1-K4 Kaggle SEC sets | CC0 (search snippets, WEAK) | yes after re-check |
| K9 HoldingsIntel 13F | CC BY 4.0 (snippet, WEAK) | yes, low fit |
| K6 ETFIQ | computed fields free with attribution; issuer fields owner's terms | link only for issuer fields |
| K7 / K8 | CC0 on scraped Yahoo / CC BY-SA on scraped Schwab | no (source terms unread, stale) |
| H3 eloukas/edgar-corpus | apache-2.0 metadata vs card "publicly available" (HF API, read 2026-12-13) | link only (stale, 2020) |
| FinanceBench, FinDER | cc-by-nc-4.0 (HF API, read 2026-12-13) | NO |
| Financial PhraseBank (takala, K10) | cc-by-nc-sa-3.0 | NO |
| virattt/financial-qa-10K | no licence on card (HF API, read 2026-12-13) | NO until read |
| PleIAs/SEC | metadata cc0-1.0 vs card "All rights reserved" | NO until resolved |
| K5 toobasohail134 | Unknown | NO |
| ObliQA-XRef | "other" | NO until read |
| SCRIBE FINANCE | paper CC-BY-NC-4.0; data licence not read | NO until read |
| L1nus KID PDFs, issuer KIDs, OpenKID | no open licence found | NO |
| FCA Handbook | OGL v3 in Handbook T&C vs fca.org.uk clause forbidding retrieval-system storage | NO until FCA permission |
| ESMA Q&A (R11) | ESMA copyright notice (r4, not re-read) | link only |
| 497K vendor dumps (sec-api.io, secfeedapi) | licence not read | link only; fetch from sec.gov |
| FINRA Rulebook | forbids copying/scraping/ML use | NO, do not ingest |

Cannot commit (summary): FinanceBench, FinDER, Financial PhraseBank, financial-qa-10K, PleIAs/SEC, Kaggle unknown-licence sets, issuer KID PDFs, FCA Handbook, SCRIBE, L1nus KID. Kaggle licences came from search snippets (WEAK); re-check on the page before committing. The recommended corpus already excludes all of them.

## A6 Synthetic golden set: recipe and sample sizes

**Answer.** Generate ~600 candidates, filter to ~400, human-verify a 150-item core, label 150 judge outputs, and run all arms on the same items (paired).

**Recipe.**
1. Corpus: stratified sample of provisions/products; cap items per cluster (see inconsistency below).
2. Generate ~600 with Opus 5.5 offline: DataMorgana-style category-conditioned prompts (factuality, premise, phrasing, expert/novice; Filice et al., arXiv 2501.12789, preprint, Jan 2025) plus RAGAS-style multi-hop (https://docs.ragas.io/en/stable/concepts/test_data_generation/rag/, read 2026-12-13); ~15% unanswerable (ASSUMPTION, no source), ~20% multi-hop, ~10% cross-jurisdiction. No paper read validates RAGAS testsets against humans (WEAK).
3. Auto filters to ~400: closed-book x3 and drop on match (SeedRG, arXiv 2605.08838, preprint; 31-78% leakage is on HotpotQA/WikiHop/QASC, not finance, WEAK); cosine dedupe 0.9; entailment check of gold answer from span; per-cluster cap. Skip the round-trip retriever filter (ASSUMPTION: it favours the arm whose retriever is used).
4. Generator family differs from judge where possible (self-preference, Panickssery et al., arXiv 2404.13076).
5. Judge: reference-guided, binary, pointwise (no position bias). Calibrate on 150 human-labelled judge outputs (ARES minimum is 150, arXiv 2311.09476; 30-50 is too few for a CI tighter than +-10 pts; Lee et al. arXiv 2511.21140 worked example needs ~200 for CI <0.1, body-only so WEAK). Gate TPR and TNR >= 0.8 with Wilson CIs; correct pass rates with the Lee estimator.
   Differs from ADR-037 as written: ADR-037 gates the judge on judge-human rho^2 >= 0.4 and estimates 39-56 h of labelling. TPR/TNR >= 0.8 and ~10-11 h are the r5 CHANGE proposal (r5/synthesis.md), not yet an ADR.
6. Human time ~10-11 h (ESTIMATE): span+answer verify 150 core items ~6 h (2.5 min/item), calibration labels ~3-4 h, relabel 25 after judge fix ~0.5 h.
7. Analysis: cluster level, paired exact McNemar / sign-flip, Holm. Miller (arXiv 2411.00640): use paired SE; clustered SE up to 3.05x naive.
8. External smoke test: 20-30 public items (ObliQA/FinanceBench-style), public seed share <=10%, reported separately; >=30 items per jurisdiction slice (US/EU/UK).

**Sample sizes** (Connor formula, 5-point delta, alpha 0.05, power 0.80, skeptic recomputed):

| Disagreement rate pd | 0.10 | 0.15 | 0.20 |
|---|---|---|---|
| Paired n | 312 | 469 | 626 |
| Holm x4 (alpha 0.0125) | 443 | 666 | 889 |

Unpaired comparison: ~1,251 per arm at p=0.7 (skeptic correction of 1,319; pairing saves 2.7-4x). MDE at n=400, no clustering: 4.4 pts (pd 0.10) / 5.4 (pd 0.15); with clustering 1.5-2x SE roughly 7-10 pts. pd is unmeasured: run a 30-item pilot (ADR-037) first.

**Inconsistency (skeptic).** At ADR-037's 40-cluster floor, the <=5 cap allows at most 200 items. ADR-037 (amended 2026-11-07) already says the floor is raised if the corpus yields more provisions; 400 items need >=80 clusters. A confirmatory 5-point claim is not reachable at 200 items; ADR-037 already concedes this. Designer must reconcile.

## A7 Tracing, LLM metrics and monitoring on AWS

**Answer.** Langfuse Cloud Hobby for LLM traces, prompts and judge evals, plus OpenTelemetry SDK exporting OTLP/HTTP with SigV4 to the X-Ray endpoint (CloudWatch Transaction Search), CloudWatch alarms for SLOs (TTFT p95, error rate), AWS Budgets and Cost Anomaly Detection. Fallback is Grafana Cloud free. Reject Langfuse self-host on AWS.

**Reasoning.**
- Langfuse Hobby: free, 50k units/month, 2 users, 30-day access, prompt management, LLM-as-judge, 1 annotation queue; Core $29/month (100k units, $8 per extra 100k, 90 days). "Additional usage: Not available" on Hobby, so it looks like a hard cap with unspecified over-limit behaviour (skeptic). https://langfuse.com/pricing (read 2026-12-13).
- Self-host: official `langfuse/langfuse-terraform-aws` = EKS on Fargate + Aurora + ElastiCache + in-cluster ClickHouse + NAT + ALB; destroy "Expect 30-45 minutes"; no cost published. https://github.com/langfuse/langfuse-terraform-aws (read 2026-12-13). Poor fit with the no-crumbs rule.
- Infra traces: ADOT's X-Ray exporter page is "deprecated and is no longer maintained"; use `otlp_http` with SigV4 to `https://xray.<region>.amazonaws.com/v1/traces`, which requires Transaction Search. https://aws-otel.github.io/docs/getting-started/x-ray (read 2026-12-13). Span indexing $0.75 per million; alarms $0.10/metric/month; 5 GB logs, 10 alarms, 3 dashboards, 100k X-Ray traces free (https://aws.amazon.com/cloudwatch/pricing/, partly read). ADOT ECS sidecar guidance: UNCONFIRMED.
- LLM metrics: TTFT, tokens in/out, cost, cache hit rate, judge scores (in Langfuse). OTel GenAI semconv is "Status: Development" (https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/gen-ai-metrics.md); metric names may change (`gen_ai.client.inference.usage.*` seen; `gen_ai.client.token.usage` not seen). Anthropic/Voyage spend is outside AWS billing, so LLM cost must come from an app metric (`llm_cost_usd_total`); AWS Budgets only blocks Bedrock spend.
- Fallback: Grafana Cloud free, 10k series, 50 GB logs, 50 GB traces, 14 days (https://grafana.com/pricing/).
- Survives destroy: Langfuse Cloud and Grafana Cloud data (so erasure duty from r4 still applies), Budgets in the bootstrap stack. Goes with the env: CloudWatch logs, metrics, traces, dashboards, alarms (if Terraform owns them, see A8).

## A8 IaC: create and destroy with no crumbs

**Answer.** Two stacks. Bootstrap (kept, ~<$1/month): S3 state bucket with `use_lockfile`, GitHub OIDC provider + role, AWS Budgets. Env stack (created and destroyed by a workflow, state key per env id, TTL scheduled destroy).

**Reasoning.**
- State locking: S3-native locking GA in Terraform 1.11.0 (2025-02-27); 1.10 was experimental; DynamoDB args deprecated. Pin >= 1.11. https://raw.githubusercontent.com/hashicorp/terraform/v1.11/CHANGELOG.md; https://developer.hashicorp.com/terraform/language/backend/s3 (read 2026-12-13).
- OIDC: `id-token: write`, trust on `aud`=sts.amazonaws.com and `sub`; avoid `ForAllValues:` in Allow; jobs using a GitHub environment change `sub` to include `environment:`. https://github.com/aws-actions/configure-aws-credentials (read 2026-12-13).
- Destroy flags (provider main-branch docs, no version shown): ECR `force_delete = true`; S3 `force_destroy = true` (versioned-object coverage UNCONFIRMED); RDS `skip_final_snapshot = true`, `delete_automated_backups = true` (default), `deletion_protection = false`; Secrets `recovery_window_in_days = 0`; KMS `deletion_window_in_days = 7`. Pending-deletion KMS keys and secrets in a recovery window are not charged (https://aws.amazon.com/kms/pricing/, https://docs.aws.amazon.com/secretsmanager/latest/userguide/manage_delete-secret.html). Same-name secret reuse inside the window: UNCONFIRMED.
- Log groups: pre-create `aws_cloudwatch_log_group` for Lambda (`/aws/lambda/<name>`, https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs.html) and ECS so Terraform destroys them; ECS auto-create behaviour UNCONFIRMED.
- Real crumbs: RDS retained automated backups and final/manual snapshots ("Retained automated backups and manual snapshots incur billing charges until they're deleted", https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_DeleteInstance.html), EIPs/public IPv4, NAT, Route 53 zones, log groups not in state. Aurora delete specifics: UNCONFIRMED.
- Post-destroy sweep: Resource Groups Tagging `GetResources` by env tag (expect empty) misses untagged resources (https://docs.aws.amazon.com/resourcegroupstagging/latest/APIReference/API_GetResources.html), so add Resource Explorer `tag:none` plus aws-nuke (ekristen fork) in dry-run. aws-nuke config needs a blocklist with >=1 account and explicit regions (https://aws-nuke.ekristen.dev/config/); dry-run default and tag filters UNCONFIRMED. Then check Cost Explorer next day. Budgets refresh 3x/day (8-12 h gaps, https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html), so it cannot be the only detector.

## Boss rulings (2026-12-13)

1. A cross-vendor judge audit (a non-Anthropic judge on ~50 items) is acceptable: the demo uses only public data and synthetic questions, no client data, so the ADR-038 egress rule is not breached.
   Scope note: this covers public-corpus and synthetic items only. ADR-037 also has private publisher items (497K, KIDs, ADV) and ADR-038 names only Anthropic and Voyage as egress paths; if those items are kept they are excluded from the cross-vendor judge audit until the boss rules on them.
2. ADR-037 arms versus brief arms are not decided here; see "For designer".

## For designer

- FLAGGED CONFLICT: A6 proposes a judge gate of TPR/TNR >= 0.8 and ~10-11 h of labelling; ADR-037 says rho^2 >= 0.4 and 39-56 h. The A6/r5 proposal is not yet an ADR. Both are listed; the designer decides. A6 does not replace ADR-037.
- Two arm sets exist; decide which is the confirmatory set.
  - ADR-037 (amended 2026-11-07), 4 arms: (1) LLM contextual retrieval vs section-path prefix; (2) voyage-context-4 vs plain chunks; (3) rerank-3 vs rerank-3-lite; (4) structured lookup vs table chunks. Rules: Holm, cluster unit = provision/product, >=40 clusters, <=5 items per cluster.
  - Brief arms, 4 arms: baseline RAG, +hybrid/RRF, +rerank, +contextual retrieval.
  - A6 sample size is the same for both (both 4-arm, paired, same items): n = 312 / 469 / 626 paired at pd 0.10 / 0.15 / 0.20; Holm x4 n = 443 / 666 / 889. Cluster constraint: ~400 items need >=80 clusters at <=5 per cluster (ADR-037's 40 clusters caps at 200). Inconsistency to resolve in the ADR.
- Kong 3.9 vs licence: free image stops at 3.9.5, so no native passthrough and no Enterprise AI plugins. Recommended: plain proxy on the Anthropic route, no ai-* plugins. Options: (a) spike ai-proxy + ai-prompt-guard on a separate non-cached utility route; (b) Kong 3.10+ with a licence, which allows native llm_format. ADRs that assume ai-sanitizer, ai-semantic-cache or ai-aws-guardrails must change.
- Cloud DLP replacement: `backend/src/pii/redactor.py` uses `google.cloud.dlp_v2`; recommended Presidio in-app (ADR-036 already names Presidio as the fallback). AWS-native options (Comprehend PII) not researched.
- Athena rework of the BigQuery time-travel erasure probe (`lifecycle/bq_probe.py`, `scripts/spike_bigquery_time_travel.py`, tests, fixtures): Iceberg time travel on Athena or S3 versioning; erasure ADR needs rework.
- Aurora express config (free plan) is IAM-auth only with no VPC by default and an AWS-owned KMS key; this weighs for RDS micro.
- Also: Cognito same-email-in-two-tenants spike (ADR V5) and the Aurora/RDS choice (free-plan Aurora is express-only, 1 GB).

## Scope questions for Keshav

1. Plan: stay on the free plan (no Bedrock fallback, Aurora capped, hard end at 6 months + 90 days) or upgrade to a paid plan with credits to allow the Bedrock cross-Region fallback?
2. Region: us-east-1 (cheapest, cited) or eu-west-2 / eu-* for a UK/EU data story (prices UNCONFIRMED, likely higher)?
3. Langfuse: is Hobby's 30-day data access and 50k-unit cap acceptable, or $29/month Core?

## Open gaps

- Boss: confirm the ruling's scope vs ADR-037 private publisher items.
- Whether Keshav's account used the new sign-up flow (decides whether the free-plan service limits apply).
- Whether the $200 credits stay usable after upgrading to a paid plan.
- "Claude Platform on AWS" not compared (postpaid; likely unavailable on the free plan); Bedrock per-MTok prices and new-account quotas for 5.5 models not found.
- Kong: SSE and unlicensed plugin load on 3.9.5 unverified; ai-proxy handling of `cache_control`/citations on 3.9 inferred; 3.10+ free builds unconfirmed.
- AWS-native Cloud DLP replacement not researched; ApplyGuardrail streaming and Presidio vs Guardrails entity coverage unconfirmed.
- eu-west-2 price deltas; Aurora resume behaviour with pooled connections in practice; Aurora delete specifics.
- A5: S1/S3/S4 sizes unmeasured; Kaggle licences from snippets; H2/H3/H4/H7 licences unresolved.
- A6: pd unmeasured (30-item pilot); unanswerable share, public-seed share and hours/item are assumptions; DeepEval and DataMorgana availability unread; Zheng/Panickssery numbers not re-checked.
- A7/A8: ADOT ECS sidecar status, ECS log-group auto-create, S3 `force_destroy` on versioned objects, aws-nuke dry-run and tag filters, Grafana limits not re-checked.
- Terraform inventory comes from a local ref (f3a4ede, 2026-11-27) and may be stale.
