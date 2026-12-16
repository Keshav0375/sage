# skeptic-evidence: r5 falsification pass (2026-12-13, workflow wf-20261213-1421-3a8e)

Method: each claim re-fetched from the primary page today (WebFetch, small-model extraction) or recomputed from the repos. Q5 numbers were not rechecked (out of the listed claim set).

## Per-claim verdicts

### Q1
1. CONFIRMED Claude 5.5 prices. https://platform.claude.com/docs/en/about-claude/pricing : Opus 5.5 $4/$5/$8/$0.20/$20; Sonnet 5.5 $2/$2.50/$4/$0.10/$10; Haiku 5.5 <=100K $0.10/$0.125/$0.20/$0.01/$0.50, >100K $0.50/$0.625/$1/$0.05/$2.50; Fable 5.2 $8/$10/$16/$0.20/$40. Cache hit 0.05x on Opus/Sonnet 5.5 (footnote 2). Batch and tokenizer (+30%) also match.
2. CONFIRMED citations + output_config.format -> 400. citations page: "If you enable citations on any user-provided document (document blocks or search_result blocks) and also include the output_config.format parameter ... the API returns a 400 error." Strict tool use is not mentioned (gap stays UNCONFIRMED, as the file says).
3. CONFIRMED Priority Tier legacy and excludes 5.5. https://platform.claude.com/docs/en/api/service-tiers : "Service tiers are legacy"; "capacity commitments are no longer available for purchase"; supported = all models "except ... Haiku 5.5, ... Opus 5.5, Opus 5, Sonnet 5.5, Sonnet 5, Fable 5.2". Note: Fable 5 (not 5.2) and Opus 4.5-4.8 remain supported for existing commitments.
4. CONFIRMED 512-token cache minimum for Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.2 (prompt-caching page, "Cache limitations" bullet). I read the first 100K of 157K chars; the bullet sits in that range.
5. WEAK (wording only) "single LLM call with retrieval" guidance. Actual sentence (anthropic.com/engineering/building-effective-agents): "optimizing single LLM calls with retrieval and in-context examples is usually enough." The evidence file presents a paraphrase inside quote marks ("a single LLM call with retrieval and examples is enough"). Substance holds; fix the quote before it goes into an ADR.
6. CONFIRMED contextual retrieval 35/49/67% and 5.7 -> 3.7/2.9/1.9% (anthropic.com/news/contextual-retrieval, exact sentences). Note both sources are the same vendor, dense baseline; the file already flags that.

### Q2
7. CONFIRMED pg_textsearch preview on Cloud SQL PG17+. Google Cloud blog dated 2026-09-18: "preview of the native BM25 index in AlloyDB and Cloud SQL for PostgreSQL 17+" (https://cloud.google.com/blog/products/databases/native-bm25-search-in-alloydb-and-cloud-sql). v1.0 on 2026-04-03 confirmed at postgresql.org/about/news/pg_textsearch-v10-3264 (that page says nothing about Cloud SQL or PG versions; ParadeDB AGPL contrast is there). GA date still unknown (Cloud SQL doc page not opened by either of us).
8. CONFIRMED voyage-4 family shares one space. docs.voyageai.com/docs/embeddings: "All embeddings created with the 4 series are compatible with each other." voyage-context-4 is not mentioned on that page, so the file's "assume NOT compatible" is correctly marked ASSUMPTION.
9. CONFIRMED arXiv 2411.06037 (Sufficient Context, Joren et al.): large models "often output incorrect answers instead of abstaining"; selective generation raises correct-among-answered by 2-10% for Gemini, GPT, Gemma. Venue "ICLR 2025" still unverified (immaterial). Single-source for the "add a sufficiency path" change, correctly tagged 1SRC.

### Q3 (VERIFY items)
10. CONFIRMED (existence/date) Reg BI. SEC page https://www.sec.gov/rules-regulations/2019/06/s7-07-18 : "Regulation Best Interest: The Broker-Dealer Standard of Conduct", issued 2019-06-05, effective 2019-09-10. The final-rule PDF came back binary, so the "applies to a recommendation to a retail customer" scope is the rule's own title and common knowledge, not re-read today. Keep the footnote "recommendation = the line not to cross".
11. CONFIRMED FINRA Regulatory Notice 24-09, 2024-06-27, title "FINRA Reminds Members of Regulatory Obligations When Using Generative AI and LLMs"; Rules 2210 and 3110; technology neutral; no mention of Reg BI or recordkeeping. https://www.finra.org/rules-guidance/notices/24-09
12. WRONG ESMA date. Evidence says "ESMA public statement on AI in investment services (2024-05-13)". Correct: 30 May 2024, ref ESMA35-335435667-5924. Sources: https://www.esma.europa.eu/press-news/esma-news/esma-provides-guidance-firms-using-artificial-intelligence-investment-services (dated 30/05/2024) and the PDF https://www.esma.europa.eu/sites/default/files/2024-05/ESMA35-335435667-5924__Public_Statement_on_AI_and_investment_services.pdf . The press release itself does not use the word "suitability" (it says "obligation to act in the best interest of the client"); suitability emphasis is from law-firm commentary (CMS, Simmons) so label that part secondary. The evidence's "general-purpose AI should not be relied on" was recall, not confirmed: WEAK.
13. CONFIRMED FCA PS25/22: published 2025-12-11; "The regime will go live from 6 April 2026" (fca.org.uk PS25/22 page); Board confirmed final rules 2026-02-26 (secondary summary of FCA page). "Does not move the boundary / perimeter guidance to be revised" is NOT on the PS page but is reported by the FCA update via CMS: WEAK-secondary.
14. CONFIRMED EU AI Act Annex III scope. artificialintelligenceact.eu/annex/3: point 5 = public benefits, creditworthiness/credit score (fraud detection excluded), life/health insurance risk and pricing, emergency calls. Investment advice is NOT listed. Correction to the evidence's Omnibus line ("ratification status inconsistent"): now settled. Digital Omnibus on AI published in the OJ 2026-07-24, in force 2026-07-27 (Regulation (EU) 2026/1744 per White & Case/Cuatrecasas search results; the regulation number is one source, WEAK). Annex III date 2027-12-02 is a backstop; high-risk rules can start 6 months after the Commission confirms standards, so earlier is possible. The "VERIFY before citing" tags can be dropped for Annex III scope and Omnibus, kept for ESMA text.

### Q4
15. WEAK (1 secondary source) labelling recipe and TPR/TNR. Husain evals-skills "validate-evaluator" (tessl.io/registry/skills/github/hamelsmu/evals-skills/validate-evaluator): ~100 labels (50 Pass / 50 Fail), splits train 10-20 / dev 40-45 / test 40-45, TPR and TNR >90% target, >80% minimum, correction (p_obs + TNR - 1)/(TPR + TNR - 1); the skill itself says CIs get wide below ~60. Numbers in the evidence match that skill. It is one practitioner skill, not a peer-reviewed method.
16. UNSUPPORTED ARES figures "150 annotated datapoints or more" and "78% fewer annotations". arXiv 2311.09476 abstract only says "only a few hundred human annotations"; the abstract has neither figure. They may sit in the full paper (not read by the worker or me). Do not cite until checked.
17. WRONG (arithmetic/assumption) CI claim: "with ~50 positives per class the CI half-width is about +-8 to 10 pts at 0.9". True only if all 50 per class are scored on one split. Under the recipe's own train/dev/test split, dev has ~40-45 items, ~22 per class; Wilson 95% half-width at p=0.9, n=22 is about +-13 pts (centre 0.84, range ~0.71-0.97), and "TPR and TNR >= 0.8 with Wilson lower bound reported" is reachable only with ~22/22 right (lower bound 0.85). Fix: either gate on pooled dev+test (about 90 items, ~45/class, +-8-9) or budget more labels (the file's +50 labels option becomes necessary, not optional). The 8.5 h total also rests on assumed per-item minutes (stated as ARITH). Direction (cut 46-63 h) is supported; the 8.5 h and "detects ~10 pt drops" are not.

### Q6 / Q7 (numbers recomputed from the repos)
18. CONFIRMED 24 done / 315 tickets: parsed frontmatter `key:`/`status:` of epic/*/tickets: 315 keys, 287 todo, 24 done, 3 in_progress, 1 blocked. (find returns 316 md files; one extra non-ticket or non-keyed file path, not material. Q7's "316 files vs 315" remark is therefore only a file count, not a ticket count.)
19. CONFIRMED E0-T14 gates 279 tickets (transitive dependents recomputed = 279; E0-T13 = 280).
20. CONFIRMED demo A closure: E4-T14 + E4-T19 + E4-T11 closure 56, 47 not done; list starts E0-T13, E0-T14, E1-T1, E1-T10, E1-T11 (consistent with appendix).
21. CONFIRMED 24 merged PRs #330-#353 on /Users/keshav/Projects/FinAdvisor (`gh pr list --state merged`: 24, min 330, max 353, contiguous); origin/main head f3a4ede = merge of #353.
22. CONFIRMED tracing.py v2 vs pyproject: origin/main `backend/src/observability/tracing.py` lines 24 (`self._langfuse.trace(`), 41 (`self._trace.generation(`), 55 (`self._trace.span(`); `backend/pyproject.toml:17` `langfuse = "5.1.0"`.
23. CONFIRMED X-User-Id auth at `backend/src/auth/jwt.py:10` (`user_id = request.headers.get("X-User-Id")`, checked against MOCK_USERS).

## Per question: met / not met
- Q1 AI core: MET. All five load-bearing facts match primary pages; fix one misquote.
- Q2 RAG: MET. Platform facts confirmed; all paper-level numbers still abstract-only (declared); the rerank/chunking numbers were not in my sample and stay vendor/preprint.
- Q3 Guardrails/compliance: MET after one correction (ESMA date 30 May 2024). All VERIFY items now have primary URLs above; only Reg BI scope text and ESMA suitability wording remain secondary.
- Q4 Eval/LLMOps: MET for the direction (change ADR-037 to a verify-and-calibrate recipe, report TPR/TNR). NOT usable as stated for the numbers: 8.5 h, the CI width, and the ARES floor must be reworded (claims 16, 17).
- Q5 Platform weight: MET, WEAK. Not rechecked by me; its own file marks the Kong/Dagster cost as ESTIMATE and ticket shares as loose grep (cells 92 vs ~15 core), so the verdicts are scope questions with estimated savings, which is what the file says.
- Q6 Delivery: MET (all spot numbers reproduce).
- Q7 As-built gap: MET (all spot numbers reproduce).

## Hidden assumptions
- Doc pages were read through a small-model extractor, same method as the evidence workers; an extractor error would repeat on both sides. The pricing table and service-tier page were returned verbatim, which lowers that risk.
- Evidence treats the Anthropic docs (API version 2026-10-21) as stable for the build window; Haiku 5.5 length-tier pricing and the 5.5 cache multiplier are new and could change.
- Q4's 8.5 h assumes Keshav is the only labeller with domain judgement and that 100 outputs split 50/50 pass/fail exist before the system is built (needs a running pipeline, but demo A is 47 tickets away).

## VERDICT: met
Corrections required before ADR use: ESMA date 30 May 2024 (claim 12); Q4 CI width and the ARES numbers (claims 16, 17); the "single LLM call" quote wording (claim 5).
