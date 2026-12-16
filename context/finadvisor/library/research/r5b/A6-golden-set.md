EVIDENCE  A6 synthetic golden set (paper-scout, 2026-12-13, wf-20261213-1421-3a8e)

Reuse: r4/A-eval-sets.md (licences: FinanceBench NC, ObliQA Apache-2.0 synthetic), r5/Q3Q4-guardrails-eval.md G1 (Husain 100-label recipe 1S, ARES 150 floor, Wilson CI). Not redone.
Arms in ADR-037 (arch/decision-logs.md l.88, amended 2026-11-07): (1) LLM contextual retrieval vs section-path prefix; (2) voyage-context-4 vs plain chunks; (3) rerank-3 vs rerank-3-lite; (4) structured lookup vs table chunks. Max 4 confirmatory, Holm, cluster unit = provision/product, >=40 clusters, <=5 items/cluster. (The task text said baseline/hybrid/rerank/contextual; the ADR arms are different, so the power maths below is arm-agnostic.)

## 1. Synthetic test-set methods

A. RAGAS TestsetGenerator (docs.ragas.io/en/stable/concepts/test_data_generation/rag/, fetched 2026-12-13)
- Idea: split docs into nodes, run LLM/rule extractors (e.g. entities), a relationship builder links nodes by overlap (Jaccard); traversing the graph picks chunks; a query synthesizer per type (single-hop / multi-hop, each specific or abstract) makes query + reference answer. Scenario = nodes x query length (short/medium/long) x style (web search/chat).
- Persona: page lists persona as a scenario parameter marked "(Coming soon)" on that page (may be stale vs the package; check installed version).
- Complexity: O(nodes) LLM extractor calls + O(questions) generation; cost scales with corpus, not N.
- Failure modes: the page has no limitations section (read). No human-validation of answers in the docs read. Diversity weaker than DataMorgana per that paper (see C).
- Production use: widely used default; no quantified validity study read. WEAK evidence on quality.

B. ARES (Saad-Falcon et al., NAACL 2024, arXiv 2311.09476; read html v2)
- Idea: FLAN-T5-XXL generates synthetic query+answer per passage, keeps queries that retrieve the source passage top-1 (round-trip filter); strong/weak negatives; fine-tunes DeBERTa judges; PPI with a small human set gives CIs.
- Numbers: PPI uses 300 human annotations in main comparisons (Sec 3.3/5.1, Table 3); AIS 200 (Table 2). Sec 5.1: "150 is the minimum number required" (tested 25-400); below ~100-150 cannot distinguish systems. Real RAG systems (Table 5): Kendall tau avg 0.91 context relevance, 0.97 answer relevance, 0.16/0.15 above RAGAS; mock systems Table 1: tau +0.065 / +0.132 over RAGAS.
- Limits (Sec 7): needs 150-300 annotations, domain expertise for law/medicine; fine-tuning needs ~32GB GPUs; English only. Judges are fine-tuned classifiers, not our Haiku judge: we reuse only the PPI idea.

C. DataMorgana (Filice et al., Amazon/TII, arXiv 2501.12789, Jan 2025, preprint; used for SIGIR 2025 LiveRAG; read html)
- Idea: config of question and user categories with probabilities; per item sample one category per axis + a doc, LLM writes k=3 candidates, a filter checks constraints, category fit, faithfulness to the doc, keeps one. Question categories (Table 1): factuality, premise, phrasing, linguistic variation = 32 joint categories; user: expert/novice.
- Results: Table 4 COVID-QA lexical-diversity NGD 2.536 vs Vanilla 1.517, Know Your RAG 2.358, DeepEval 2.415; removing question categorisations drops NGD to 1.777. Bootstrapped t-test p<0.01 vs Vanilla.
- Limits (authors): answer correctness not human-verified ("defer ... to future research"); fidelity checked on ~200 questions informally; 2 corpora, 1 LLM; no category-consistency enforcement. Tool only to selected teams at writing: the idea (category-conditioned prompts) is reusable by hand, the tool may not be available (UNCONFIRMED availability today).

D. DeepEval Synthesizer / Evol-Instruct style: docs.deepeval.com did not resolve (DNS error); NOT READ. Skip claims.

E. Leakage-aware renewal (SeedRG, arXiv 2605.08838, May 2026, preprint): see section 3.

Also relevant: ObliQA itself is LLM-generated + NLI filter, not expert (r4 A-eval-sets). Evidence overall: no paper read that validates RAGAS testset answers against humans. WEAK.

## 2. Judge calibration

- How many labels: ARES floor 150 (above, 1S paper); Lee et al. "How to Correctly Report LLM-as-a-Judge Evaluations" (arXiv 2511.21140, v4, preprint): worked example judge sensitivity 0.9 / specificity 0.7, naive p=0.3, a CI shorter than 0.1 "requires m~200 calibration examples"; calibration labels, not test size, dominate CI width; asymmetric split of calibration labels by class. Estimator theta = (p + q0 - 1)/(q0 + q1 - 1) (needs q0+q1>1), adjusted Wald CI with +2/+2. Husain/Chrome (r5, secondary): ~100 binary labels, 30 expert > 300 non-expert. So 30-50 is too few for a CI tighter than +-10 pts (r5 already says ~+-8-10 at 50/class, 0.9 TPR); 100-150 balanced is the defensible floor; 200 gives <0.1 CI width in Lee's example.
- Metric to report: TPR and TNR with Wilson CI (plus bias-corrected pass rate via the formula above), not only accuracy/kappa, because class imbalance hides errors. Cohen kappa as a secondary single number. PPI CIs (ARES) for headline judged metrics.
- Biases (Zheng et al. NeurIPS 2023 Datasets, arXiv 2306.05685, read html): position: GPT-4 consistent in 65.0% under swap (Table 2), Claude-v1 23.8%, favoured first position 75%; fix = swap and count a win only if both orders agree. Verbosity: repetitive-list attack failed 91.3% for Claude-v1 and GPT-3.5, 8.7% for GPT-4 (Table 3). Self-enhancement: ~10% higher win rate GPT-4, ~25% Claude-v1, authors say data too limited to conclude. Reference-guided grading cut math-grading failure 14/20 -> 3/20 (Table 4, only 10 questions). Agreement 85% non-tie MT-bench vs 81% human-human (Table 5a).
- Self-preference (Panickssery et al., arXiv 2404.13076, preprint abstract read): evaluators score own outputs higher; linear correlation with self-recognition. Mitigation: judge from a different family than generator and than the SUT answer model.
- Our case: pointwise, reference-guided (gold span + gold answer given) binary judge, so position bias disappears (no pairwise) except when comparing two arm answers: do not do pairwise, grade each arm independently against the gold. Verbosity: grade against reference with a rubric that ignores length; add a length-matched check.
- Note ADR-017 says Haiku 5.5 judge; SUT answers with Sonnet 5.5 (same vendor). Same family risk is real but cross-vendor judge is an egress question (ADR-038). ASSUMPTION: keep Haiku as judge, generator = Opus 5.5 (offline only per ADR-006), mitigate by reference-guided grading + human calibration; optionally audit 50 with a non-Anthropic judge (new processor, scope question).

## 3. Leakage and contamination

- Closed-book filter: SeedRG (arXiv 2605.08838, preprint, Table 1 and Sec 4.1): LLMs answer 31-78% of questions without retrieval on HotpotQA / WikiHop / QASC (e.g. HotpotQA 0.500 GPT-5, 0.459 Claude Sonnet 4.5, 0.311 Gemini 2.5 Flash). Filter: ask without context N=3 times, reject if any contains the gold answer; this cut leakage to 0.014-0.170. Limit: checked only against the tested LLMs. For SEC/EU filings, numbers like "FY2024 revenue" are mostly unanswerable closed-book, but regulatory definitions (MiFID II suitability, Reg BI) are memorised: closed-book filter matters most for regulation questions.
- FinanceBench (arXiv 2311.11944, read): GPT-4-Turbo closed-book 9% (14/150); RAG shared vector store 19%, per-filing store 50% (Table 2, n=150). The paper has NO contamination analysis. Open 150 only, NC licence (r4). Public benchmark rows may be in the SUT's training data: treat as smoke test, and report it separately.
- Same-model generator vs SUT: use a different model or at least a different prompt/context role; the generator sees the gold passage, the SUT never does. Self-preference of the judge applies to generator-written gold answers too.
- Filters to apply (my synthesis; each cited item above): (1) closed-book x3 with SUT-class model, drop if gold answer matched; (2) round-trip: gold passage must be in top-10 of a plain dense baseline? NO: this biases towards the baseline arm. Instead use a retriever NOT in any arm (e.g. BM25 only to drop trivially unanswerable items, or skip) -- ASSUMPTION: skip round-trip filter, because ARES uses it with its own retriever and it would favour that arm. (3) near-duplicate: embedding cosine > 0.9 dedupe and per-provision cap of 5 (ADR-037); (4) NLI/LLM faithfulness check that the gold answer is entailed by the span (DataMorgana does a filter at generation); (5) human span verification on the core set.

## 4. Size per arm

- Paired binary design, McNemar-type: n = (z_{a/2} sqrt(pd) + z_b sqrt(pd - d^2))^2 / d^2, pd = fraction of items where the two arms disagree, d = true accuracy delta (Connor 1987 formula; my computation, python 2026-12-13, not from a fetched paper).
  d=0.05, alpha=0.05, power 0.80: pd=0.10 -> 312; 0.15 -> 469; 0.20 -> 626; 0.30 -> 940. With Holm over 4 arms (worst case alpha 0.0125): pd=0.10 -> 443; 0.15 -> 666; 0.20 -> 889.
  Unpaired comparison would need ~1,319 per arm at p=0.7 (same formula family), so pairing saves ~3x.
- MDE at 80% power, alpha 0.05, no clustering: n=150: 7.2 pts (pd 0.10) / 8.8 (0.15); n=200: 6.2 / 7.6; n=400: 4.4 / 5.4.
- Source for pairing and clustering: Miller, "Adding Error Bars to Evals", arXiv 2411.00640 (read html): "recommend using the paired version of the standard error"; Eq 9 n = (z_{a/2}+z_b)^2 (omega^2 + ...)/delta^2; worked example delta=0.03 needs ~969; "at least 1,000 questions"; clustered SE up to 3.05x the naive (DROP). Cluster correction inflates n further: if SE x1.5-2, n x2.25-4 (my arithmetic). So 5-pt confirmatory per arm on 200 items is NOT achievable for generation accuracy; ADR-037 already concedes this. Deterministic retrieval metrics (span recall) have lower pd, so more power.
- Same set serves all four arms: yes, required for pairing (same items, same judge, same run seed). Cache SUT outputs per arm. Use K>1 samples only if temperature>0; Miller says do not lower temperature to cut variance.
- Synthetic items are cheap to add: generation ~$ small; only the judge-calibration and the span verification are human-limited. So grow N with filter-only items and keep humans on a core.

## 5. Mix

- Seed from public sets: FinanceBench 150 is NC and likely memorised; ObliQA is ADGM (UAE) and synthetic. Share: <=10% (e.g. 20-30 items) as external smoke tests, reported separately, not in the arm comparison. No source gives an optimal share: my judgement, WEAK.
- Unanswerable / refusal: no paper read gives a share. ADR-037 has a refusal gate (>=0.90). ASSUMPTION: 15% (about 60 of 400) unanswerable-by-corpus, made by pairing a question with a corpus slice that lacks the answer (different jurisdiction or as-of date) so a human check is trivial; cite DataMorgana premise categories ("with-premise") for false-premise cases.
- Multi-jurisdiction: stratify by US / EU / UK x doc type (filing, prospectus/KID, regulator text); at least 30 items per jurisdiction so slices are reportable (ADR-037 rule "slices under 30 stay exploratory"). Include ~20% multi-hop (Ragas multi-hop specific) and ~10% cross-jurisdiction comparison questions.
- Question-style diversity: category-conditioned prompts (DataMorgana idea: factoid/open, concise/verbose, expert/novice), not one generic prompt.

## RECOMMENDED RECIPE (fits ADR-037 ~10-11 h; my estimate 11-12 h)

1. Corpus: stratified sample, >=40 provisions/products, cap 5 items per cluster (ADR-037).
2. Generate ~600 candidates with Opus 5.5 (offline), category-conditioned DataMorgana-style prompts + Ragas-style multi-hop (take chunk pairs linked by shared entity/cross-reference), each with gold span + gold answer + unanswerable 15%. Cost tiny; log in Langfuse dataset (items: input, expected_output, metadata incl. jurisdiction, type, cluster id; versioned per Langfuse docs).
3. Auto filters: closed-book x3 (drop leak), cosine dedupe 0.9, entailment/faithfulness check of gold from span, cap per cluster. Target ~400 survivors.
4. Human (Keshav): (a) span+answer verify 150 core items stratified by jurisdiction/type ~2.5 min each = ~6 h; (b) judge calibration: 150 balanced pass/fail labels from system outputs (spans in same session) ~3-4 h (ARES floor 150; Lee example ~200 for CI<0.1); (c) relabel 25 after judge prompt fix ~0.5 h. Total ~10-11 h (ESTIMATE; r5 used 2.5 min/item).
5. Judge: reference-guided, pointwise binary, different tier/family from generator; gate TPR and TNR >= 0.8 with Wilson CI reported; correct pass rates with Lee formula; PPI CI for headline faithfulness.
6. Run 4 arms on the same 400 items (paired); analyse at cluster level, exact McNemar / sign-flip, Holm. Expected MDE at n=400: ~4.4-5.4 pts without clustering, ~7-10 with it (my arithmetic): say so in the report; confirm only when the delta also holds on the 150 human-verified core.
7. External smoke test: 20-30 ObliQA / FinanceBench-style items, report separately.

## Gaps
- DeepEval synthesizer docs not read (host unresolved). RAGAS persona support and any validity study of RAGAS testsets not found. DataMorgana tool availability UNCONFIRMED.
- Lee et al. read only the first 100k chars of 150k; Zheng and Panickssery from page extracts (Panickssery abstract only). Husain/Chrome claims remain secondary (r5).
- No source for the unanswerable share, public-seed share, or hours/item; those are ASSUMPTIONs. pd (disagreement rate) is unmeasured: run a 30-item pilot per ADR-037 to fix it.
- Closed-book leakage numbers are on HotpotQA/WikiHop/QASC, not finance.
- Position/verbosity numbers are from 2023 models (GPT-4, Claude-v1); current judges likely better, not measured here.
- Langfuse comparison-of-runs page not read; judge evaluators in Langfuse not verified.
Questions: judge model family (cross-vendor audit = new processor, ADR-038).
