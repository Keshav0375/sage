# Research plan: wf-20261213-1421-3a8e step research attempt 1

Round: context/finadvisor/library/research/r5/ ; output synthesis.md + skeptic.md
Budget: 7 usd / 90 min; waves of <=3 workers; Sonnet workers (no Haiku).
Stop rule: done when Q1-Q7 each have a keep/change/cut answer with a source, the summary table
covers ADR-001..039 and every deep-dive section, and a skeptic pass is folded in; or budget spent.

Questions
- Q1 AI core: orchestration, model routing/fallback (Claude 5.5 family), prompt caching, structured outputs, citations, streaming.
- Q2 RAG: chunking, hybrid+RRF, rerank, contextual retrieval, query rewrite, parent expansion, confidence gate, answer cache, bitemporal as-of, multi-jurisdiction.
- Q3 Guardrails/compliance: Presidio, injection defense, citation/numeric verifiers, suitability boundary US/EU/UK, OWASP LLM 2025, audit.
- Q4 Eval/LLMOps: golden set size + labelling cost (K4 46-63 h), synthetic + judge calibration, CI gates, prompt registry, Langfuse, cost/latency budgets.
- Q5 Platform weight: Kong, Kafka/Confluent, BigQuery+Dagster+dbt, cells, Model Armor, blue/green embeddings, deletion ledger. Flag binding choices, do not overturn.
- Q6 Delivery: why 23/315; ticket size/deps; fastest plan shape.
- Q7 As-built: origin/main merged vs arch; in-flight branches and PRs.

Reuse: r2, r3-plan, r4 (dates in files).

Waves
1. W-asbuilt (general-purpose: Q7 + inventory of ADRs/deep-dive sections), W-delivery (general-purpose: Q6 internal), W-anthropic (docs-reader: Q1 + caching/citations/Langfuse).
2. W-ragguard (reference-scout: Q2, Q3, Q4 practice), W-platform (docs-reader: Q5 costs/lighter alternatives).
3. skeptic on evidence -> synthesis writer -> skeptic on synthesis (r5/skeptic.md) -> fold fixes.

---

# Research plan: wf-20261213-1421-3a8e step research-aws attempt 1 (round r5b)

Round: context/finadvisor/library/research/r5b/ ; output synthesis.md + skeptic.md
Budget: 13 usd / 90 min; waves of <=3 workers; Sonnet workers (no Haiku), Opus skeptic.
Stop rule: done when A1-A8 each have a recommendation with >=1 dated official-doc or paper citation,
A5 has a licence per dataset with public-repo flags, A1+A2 give ESTIMATE demo-month and idle cost,
and a skeptic pass (r5b/skeptic.md) is folded and re-checked; or budget spent.

Questions (A1-A8 as in the boss brief)
- A1 AWS free plan Dec 2026: credits, duration, exclusions; demo-month and idle cost.
- A2 GCP->AWS service map, 1-2 options each, limits (SSE via ALB/API GW, cold start, pgvector).
- A3 Anthropic API direct vs Bedrock for Claude 5.5; Bedrock Guardrails vs Kong AI vs Presidio.
- A4 Kong 3.9 AI plugins OSS vs Enterprise, DB-less, SSE.
- A5 Real public datasets, licence per dataset, Q&A seeds, size; corpus of 3-5 sources.
- A6 Synthetic golden-set method, leakage/judge bias, size for 4 ablation arms.
- A7 Tracing/monitoring on AWS; Langfuse Hobby vs self-host; ADOT; what survives destroy.
- A8 Terraform ephemeral create/destroy, no crumbs.

Reuse: r4/A-eval-sets.md, r4/A-us-sources.md, r4/A-eu-uk-sources.md (dataset licences), r4 Langfuse pages,
r5/synthesis.md (verdicts). Do not redo.

Waves
1. W-aws (docs-reader: A1+A2), W-iac-obs (docs-reader: A7+A8), W-llm-kong (docs-reader: A3+A4).
2. W-data (web-scout, sonnet: A5), W-golden (paper-scout: A6).
3. skeptic on evidence -> one return per not-met -> synthesis writer -> skeptic on synthesis (r5b/skeptic.md) -> fold -> skeptic re-check.
