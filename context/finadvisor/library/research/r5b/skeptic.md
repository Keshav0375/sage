# Skeptic over r5b synthesis.md

workflow: wf-20261213-1421-3a8e  step: research-aws  attempt: 1  date: 2026-12-13
Target: r5b/synthesis.md (251 lines). Checked against A1A2, A3A4, A5, A6, A7A8 and skeptic-evidence.md, and against the live cited sources for 11 load-bearing claims (read today through the AWS Knowledge MCP, WebFetch, curl and the Docker Hub API). Arithmetic was recomputed with `python3 -I`. I did not edit the synthesis.

## Claims checked

| # | Claim (synthesis line) | Verdict | Evidence |
|---|---|---|---|
| 1 | Free plan supports ECS, ELB, WAF, RDS, Aurora, Bedrock, Cognito, Athena, Glue, ECR, Secrets Manager, KMS, X-Ray, Route 53, Budgets, S3 and VPC. Redshift needs the paid plan. Organizations, Control Tower and IAM Identity Center are unsupported. "Multi-Region or cross-Region features are not supported for any services" (l.30) | VERIFIED | https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html, read 2026-12-13. All listed. New detail missed by the synthesis: under AWS Marketplace the page says "Bedrock and Free only". |
| 2 | Free-plan Aurora is express configuration only, up to 4 ACU and 1 GB per cluster (l.31, l.232) | VERIFIED, incomplete | https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-free-tier.html: also "Maximum 2 clusters and 2 instances per account". The express config page (CHAP_GettingStartedAurora.AuroraPostgreSQL.ExpressConfig.html) adds more limits. By default the cluster has no VPC and is reached "through the internet access gateway". It supports "only IAM authentication" and the AWS-owned KMS key only, and it allows no choice of engine version. The synthesis states none of these. |
| 3 | Aurora resumes in ~15 s, 30 s or more after >24 h paused. Needs PG 16.3+. Storage is billed while paused. Open connections block the pause (l.63, l.52) | VERIFIED (one nit) | Auto-pause user guide page: "approximately 15 seconds"; "the resume time can be 30 seconds or longer"; "If any user-initiated connections are open ... the instance won't pause"; "AWS still charges for Aurora storage". The version floor is "16.3, 15.7, 14.12, or 13.15", so "16.3+" is right for PG16 only. The page also says an RDS Proxy blocks the pause. |
| 4 | Sonnet 5.5 on Bedrock has no in-Region ID, is reachable only through geo or global profiles, supports `tool_choice` auto/none only and explicit caching only (512 tokens, 5 min/1 h), has no implicit caching, and burns output tokens 10x (l.100) | VERIFIED | https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-anthropic-claude-sonnet-5-5.html: In-Region endpoint URL "N/A" on bedrock-runtime; "`tool_choice` types `auto` and `none` only"; "10x for output tokens"; thinking blocks are "bound to the AWS account". Combined with claim 1, the "Bedrock likely blocked on the free plan" inference holds as a labelled inference. |
| 5 | Anthropic list prices: Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 up to 100k tokens then $0.50/$2.50, Opus 5.5 $4/$20. Regional Bedrock endpoints carry +10% (l.101) | VERIFIED | https://platform.claude.com/docs/en/about-claude/pricing: the table matches, and "Regional and multi-region endpoints include a 10 percent premium over global endpoints". |
| 6 | "Claude Platform on AWS" is Anthropic-operated, billed through AWS Marketplace, at the same list price (l.96) | VERIFIED, incomplete | Same pricing page: CCUs at $0.01 each, "Token usage rated in USD at standard per-model, per-feature rates", "Arrears only (postpaid); no prepaid credits". Not in the synthesis: (a) postpaid with no prepaid credits, so whether AWS promotional credits cover it is unknown; (b) the free-plan Marketplace is "Bedrock and Free only" (claim 1), so this route is likely unavailable on the free plan. |
| 7 | Kong: use DB-less Kong as a **plain reverse proxy** for the Anthropic route **with `ai-prompt-guard`** (l.18, l.107) | WRONG (internally contradictory) | https://developer.konghq.com/plugins/ai-prompt-guard/: the plugin "requires either AI Proxy or AI Proxy Advanced to be configured first". The synthesis's own A4 (l.111) says ai-proxy on 3.9 converts to OpenAI shape, so `cache_control` and citations likely do not survive. A plain proxy therefore cannot run ai-prompt-guard (the synthesis's own table, l.117, says "requires ai-proxy"). The A3A4 evidence recommendation does not include ai-prompt-guard; the synthesis added it. ai-prompt-decorator (l.107) is in the same AI-plugin family and is likely bound the same way: UNCONFIRMED. |
| 8 | Kong newest official image is 3.9.5 = latest, pushed 2026-12-02 (l.107) | VERIFIED | Docker Hub API `library/kong/tags` today: `latest`, `3.9.5` and `3.9-ubuntu` share digest sha256:68befe568d7f..., last_updated 2026-12-02. |
| 9 | Langfuse Hobby: free, 50k units, 2 users, 30 days, 1 annotation queue, no additional usage. Core: $29, 100k units, $8 per extra 100k, 90 days (l.199) | VERIFIED | https://langfuse.com/pricing, read 2026-12-13: Hobby "Additional usage: --". |
| 10 | S3-native locking is GA in Terraform 1.11.0 (2025-02-27), experimental in 1.10, DynamoDB args deprecated (l.211) | VERIFIED | v1.11 CHANGELOG l.57/66: "S3 native state locking is now generally available ... deprecated the DynamoDB-related arguments". v1.10 CHANGELOG l.80: "The s3 backend now supports S3 native state locking". |
| 11 | ARES: 150 is the minimum human annotation set (l.178) | VERIFIED | arXiv 2311.09476 §5.1: "found that 150 is the minimum number required"; main runs used 300. |
| 12 | ADR-037 arm names and rules (l.226) | VERIFIED (one nit) | arch/decision-logs.md ADR-037 Decision and its 2026-11-07 amendment: arms (1) LLM contextual retrieval vs section-path prefix, (2) voyage-context-4 vs plain chunks, (3) `rerank-3` vs `rerank-3-lite`, (4) structured lookup vs table chunks. Holm, provision/product cluster, >=40 clusters, <=5 per cluster: all match. Nit: ADR-037 calls 40 a **floor** that "is raised if the corpus yields more usable provisions", so it does not cap the set at 200 as l.192 says. Only 40 clusters x 5 caps it. |
| 13 | ADR-037 judge gate and labelling effort vs the synthesis recipe (l.178-179, l.20) | WEAK (unflagged conflict) | ADR-037 as written gates the judge on "judge-human rho^2 >= 0.4" and estimates "Labelling takes about 39-56 h". The synthesis recommends a TPR/TNR >= 0.8 gate and ~10-11 h without saying either differs from the binding ADR. Both come from the r5 synthesis's CHANGE proposal (r5/synthesis.md l.49), which is not yet an ADR. |
| 14 | Boss ruling 1: a cross-vendor judge audit is fine because "the demo uses only public data and synthetic questions, no client data" (l.220) | WEAK (premise) | ADR-037 has a "public/private split (private items from 497K, KIDs, ADV run only where the private bucket is mounted)". ADR-038 allows "private demo publisher documents" and names only Anthropic and Voyage as egress paths. The ruling holds only if the audit items come from the public split. |
| 15 | Cost totals: ~$28 RDS / ~$33 Aurora for 160 h; "~$100-140" for 24/7 (l.51-52) | VERIFIED (wording nit) | Recomputed from the A1A2 rows: 160 h gives RDS $28.2 and Aurora $33.1. 730 h gives RDS $108, Aurora paused $104 and Aurora at 0.5 ACU $138. Line 52 says "use $44" but still quotes a range; it should say ~$110 (RDS) / ~$140 (Aurora). The Aurora row assumes 2 GB storage, but free-plan Aurora caps at 1 GB (claim 2). |
| 16 | EUR-Lex consolidated texts are CC BY 4.0 (l.140) | WEAK (my re-check failed) | WebFetch and curl returned an empty page today. This rests on skeptic-evidence claim 13 (read live), which quotes "Creative Commons Attribution 4.0". |

Not re-checked by me: ALB HTTP/2 PING, ADOT deprecation, aws-nuke config, Grafana limits, SEC FAQ wording, Kaggle licences (all carried from the evidence, with labels kept).

## Done-when

| Item | Status | Evidence |
|---|---|---|
| Every A1-A8 has a recommendation with >=1 dated official-doc or paper citation | PARTLY MET | A1 l.29, A2 l.76, A3 l.100, A4 l.110, A6 l.175 (arXiv IDs, RAGAS read 2026-12-13), A7 l.199, A8 l.211 carry dates. A5 cites the EUR-Lex legal notice (l.140) and "SEC FAQ" (l.138) with no read date, and the SEC FAQ has no URL. Fix 6. |
| A5 lists a licence per dataset and flags those not usable in a public repo | MOSTLY MET | The table at l.146-165 has a public-repo column and a "cannot commit" summary at l.167. Missing: R11 ESMA Q&A (A5 l.49, "link-only") and the 497K vendor dumps (sec-api.io and secfeedapi, "store-link-only"). Fix 7. |
| A1+A2 give a demo-month and idle cost labelled ESTIMATE | MET | l.50 "ESTIMATE per demo-month" covers 160 h, 730 h and after-destroy. Decisions table row l.13 gives figures with no ESTIMATE label (Fix 8). |
| No overstatement (UNCONFIRMED/ESTIMATE kept); no design decisions beyond recommendations; Decisions table, Boss rulings, For designer with both arm sets and A6 sizes; short money/scope/compliance questions | NOT MET | All sections exist (l.7, l.218, l.223-228, l.234-238), and both arm sets and the A6 sizes are at l.226-228. Failures: the Kong recommendation is self-contradictory (claim 7). The judge gate and the hours replace ADR-037 terms silently (claim 13). The Decisions table row l.13 says "Aurora Serverless v2 scale-to-0 (express config on free plan)", but no source shows that express config allows min 0 ACU, IAM-only auth or no-VPC (claim 2; UNSUPPORTED). l.176 states "Skip the round-trip retriever filter" as a recipe step, while A6 l.45 marks it ASSUMPTION. "Buy a Kong licence" (l.229) is a money question routed to the designer. |
| Skeptic-evidence corrections folded | MET | Aurora 24/7 $44: l.13, l.52. Unpaired 1,251: l.190. 200 cap vs >=80 clusters: l.192, l.228. Chunks 2,060-2,550: l.19, l.144. Supported-services page: l.30. Aurora resume from the user guide: l.63 (verified, claim 3). Claude Platform on AWS gap: l.16, l.96, l.244. |
| ADR-037 arm names match decision-logs.md | MET | Claim 12. |

## FIX list

1. **l.18 (Decisions, Gateway) and l.107 (A4 Answer).** Remove "+ ai-prompt-guard" and "optionally ai-prompt-decorator" from the plain-proxy recommendation. Add: "ai-prompt-guard requires ai-proxy or ai-proxy-advanced (https://developer.konghq.com/plugins/ai-prompt-guard/, read 2026-12-13). On 3.9, ai-proxy converts to OpenAI shape, so a plain proxy cannot run it. Do prompt-injection regex checks in-app, or accept ai-proxy and lose Anthropic-native fields." Keep the spike, and add "check whether ai-prompt-guard loads without ai-proxy" to it.
2. **l.178-179 (A6 steps 5-6) and l.20 (Decisions, Golden set).** Add one line: "Differs from ADR-037 as written: ADR-037 gates the judge on judge-human rho^2 >= 0.4 and estimates 39-56 h of labelling. TPR/TNR >= 0.8 and ~10-11 h are the r5 CHANGE proposal (r5/synthesis.md), not yet an ADR." Repeat it as a bullet under "For designer".
3. **l.13 (Decisions, Database alternative), l.63 and l.232.** Replace "(express config on free plan)" with: "on the free plan Aurora is express configuration only: 4 ACU, 1 GB, 2 clusters, IAM-only auth, AWS-owned KMS key, no engine-version choice, no VPC by default (internet access gateway). Whether express config allows min 0 ACU auto-pause: UNCONFIRMED." Cite aurora-free-tier.html and CHAP_GettingStartedAurora.AuroraPostgreSQL.ExpressConfig.html, read 2026-12-13. Add the IAM-auth and no-VPC points to "For designer" next to the Aurora/RDS choice.
4. **l.220 (Boss ruling 1).** Qualify the premise: "valid only for items from the public split. ADR-037 has private publisher items (497K, KIDs, ADV) and ADR-038 names only Anthropic and Voyage as egress paths, so exclude private-split items from the cross-vendor audit." This is the boss's ruling, so the writer should flag it to the boss, not rewrite it.
5. **l.52 (A1 24/7).** Replace "~$100-140" with "ESTIMATE ~$110 with RDS micro, ~$140 with Aurora at 0.5 ACU (pooled connections block pause)". Note that free-plan Aurora storage is capped at 1 GB, while the row assumes 2 GB.
6. **l.138 and l.140 (A5 table).** Add read dates and URLs: "SEC FAQ <URL> (read 2026-12-13, skeptic-evidence)" and "EUR-Lex legal notice (read 2026-12-13, skeptic-evidence)". Also add "(HF API, read 2026-12-13)" to the HF licence rows.
7. **l.146-165 (A5 licence table).** Add the row "ESMA Q&A (R11) | ESMA copyright notice (r4, not re-read) | link only". Also add the row "497K vendor dumps (sec-api.io, secfeedapi) | licence not read | link only; fetch from sec.gov".
8. **l.12-13 (Decisions, Cost column).** Prefix the compute and DB figures with "ESTIMATE". Rename l.12's figure "whole-stack demo-month", because it is the total, not compute alone.
9. **l.96 and l.244 (A3, Claude Platform on AWS gap).** Add the two cited facts: "postpaid, no prepaid credits (pricing page)" and "free-plan AWS Marketplace is limited to 'Bedrock and Free only' (supported-services page), so the route is likely unavailable on the free plan; whether AWS credits apply: UNCONFIRMED." Keep it marked as not evaluated.
10. **l.176 (A6 step 3).** Mark "Skip the round-trip retriever filter" as ASSUMPTION (A6 l.45).
11. **l.192 (A6 inconsistency).** Reword: "At ADR-037's 40-cluster floor, the <=5 cap allows at most 200 items. ADR-037 (amended 2026-11-07) already says the floor is raised if the corpus yields more provisions; 400 items need >=80."
12. **l.229 (For designer, Kong).** Move "or buy a licence" to the Scope questions as a money question (Enterprise AI licence: yes or no). Leave the designer the plain-proxy design.
13. **l.63 (nit).** "needs Aurora PG 16.3+" becomes "PG 16.3+ (or 15.7/14.12/13.15). An RDS Proxy also blocks the pause."

## Hidden assumptions

- The Anthropic API and Voyage spend is outside the AWS credits. The Claude API has "no free tier ... new accounts don't include free credits" (pricing page FAQ). The $0 for the AWS plan covers infra only. The synthesis says "tokens excluded", but scope question 1 should make the cash cost explicit.
- The Aurora alternative assumes VPC networking, password auth and a chosen engine version. Free-plan express config gives none of these by default.
- The judge-audit ruling assumes no private-split items in the golden set.
- The A6 sample sizes assume pd from a pilot not yet run (labelled correctly).

## Most dangerous problem

The Gateway recommendation (plain proxy + ai-prompt-guard) cannot work as written, because ai-prompt-guard needs ai-proxy, and ai-proxy on 3.9 breaks the Anthropic-native caching and citations the A3 recommendation depends on.

## VERDICT: NOT MET

Fixes 1-4 are required. Fixes 5-13 are small edits. After them the synthesis should pass. All skeptic-evidence corrections are folded, and the ADR-037 arm names match.

## Re-check (2026-12-13, synthesis.md 258 lines)

| Fix | Status | Evidence (synthesis line) |
|---|---|---|
| 1 Kong plain proxy without ai-prompt-guard | APPLIED | l.18 says "no ai-* plugins there". l.107 quotes the requirement from the ai-prompt-guard page and adds the load check to the spike. l.234 gives options (a) ai-proxy + ai-prompt-guard on a separate utility route and (b) 3.10+ with a licence. The new claim "OSS rate-limiting plugin" is VERIFIED: `gh api repos/Kong/kong/contents/kong/plugins` lists `rate-limiting`. |
| 2 Judge gate and hours vs ADR-037 | APPLIED | l.20, l.181, and l.229 "FLAGGED CONFLICT". |
| 3 Aurora express config limits; scale-to-0 UNCONFIRMED | APPLIED | l.13, l.31, l.63, l.237. Residual nit: l.58 still says "Aurora Serverless v2 as the scale-to-0 alternative" without the qualifier. Not blocking, because l.63 directly below qualifies it. |
| 4 Boss ruling scope | APPLIED | l.224 scope note and l.248 open gap. The l.223 premise text is unchanged but qualified by l.224. Acceptable, since the ruling is the boss's. |
| 5 24/7 totals ~$110 / ~$140, 1 GB cap | APPLIED | l.52. Matches my recompute: $108 / $138. |
| 6 A5 read dates | APPLIED | l.138, l.140, l.142, l.155-158. The SEC FAQ is honestly marked "URL not recorded in the evidence", and I could not find the URL quickly on sec.gov. A5 still has a dated official citation (EUR-Lex l.140, eCFR measured), so the done-when holds. Optional: add the SEC URL if the evidence writer has it. |
| 7 ESMA and 497K vendor rows | APPLIED | l.165-166. |
| 8 ESTIMATE labels and whole-stack naming | APPLIED | l.12-13. |
| 9 Claude Platform on AWS facts | APPLIED | l.96 and l.251. They match the pricing page ("Arrears only (postpaid); no prepaid credits") and the supported-services page ("Bedrock and Free only"). |
| 10 Round-trip filter marked ASSUMPTION | APPLIED | l.178. |
| 11 40-cluster floor wording | APPLIED | l.195. l.233 keeps "ADR-037's 40 clusters caps at 200", which is consistent once read as 40 clusters x 5. |
| 12 Licence purchase moved to scope questions | NOT APPLIED (coordinator ruling) | It is kept as designer option (b) at l.234. Acceptable because the recommendation is the free plain proxy. ASSUMPTION: if the designer picks (b), it becomes a money question for Keshav before any ADR. |
| 13 Aurora version floor and RDS Proxy | APPLIED | l.63. |

New errors found: none. The added text matches the sources I read earlier: ai-prompt-guard page, aurora-free-tier.html, the express config page, the auto-pause page, the pricing page and the supported-services page.

Done-when after the fixes: A1-A8 dated citations MET. A5 licences and flags MET. A1+A2 ESTIMATE costs MET. No overstatement, with all required sections MET. Skeptic-evidence corrections MET. ADR-037 arm names MET.

## VERDICT (re-check): MET
