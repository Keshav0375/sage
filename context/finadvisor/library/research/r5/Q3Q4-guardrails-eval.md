# Q3/Q4 guardrails, compliance, eval/LLMOps (r5) - EVIDENCE
Date 2026-12-13. Worker W-guard-eval. Reuses r4/D-guardrail-tools.md and r4/A-eval-sets.md (not re-read in full; tool facts there are dated 2026-10/11). Tags: [1S] single source, [ARITH] my arithmetic from stated inputs, [MEM] from my background knowledge, not fetched today (verify), [PRE] preprint.

## Summary table
| concept | today in ADR | recommendation | why | source |
|---|---|---|---|---|
| PII: Presidio | ADR-009: Presidio in-process, DLP rejected, DE/FR recall measured first (ADR-036) | KEEP. Add a tiny labelled PII probe (ai4privacy openpii, already in ADR-037) and report recall per language; do not claim DE/FR | Presidio publishes no recall/latency; vanilla "not very accurate" (r4 D-presidio-nemo). DLP is a network call + $; LLM PII is the 0.5-1.5 s class | r4/D-guardrail-tools.md s2 (2026-11-02); ADR-009 |
| Injection: retrieved docs | ADR-036: ingest scan, JSON-encode + nonce, datamarking only an ablation arm, Model Armor behind flag | KEEP; CUT Prompt Guard 2 from default (keep as ablation); mark Model Armor optional demo item | Spotlighting evidence is GPT-3.5/4 2023 only; Anthropic guidance = untrusted text only in tool_result; PG2 CPU latency and licence unverified | r4 D-guardrail s4-s6; arXiv 2403.14720 [PRE]; anthropic.com/research/prompt-injection-defenses (2025-11-24) |
| Citation + numeric verification | ADR-009 deterministic citation verifier (ids + quote overlap); ADR-036 locale-aware numeric gate | KEEP both as deterministic L0. CHANGE: add an optional NLI/entailment (small cross-encoder) check as an offline eval metric only, not a runtime gate; keep LLM judge off the hot path | NLI beats a general LLM as verifier on cost with similar quality; LLM judges only help on abstractive claims; exact-number gate has no published precedent (already admitted) | VeriCite arXiv 2510.11394 [PRE, 2025]; grounding survey arXiv 2407.12858 (2024) |
| Advice boundary | ADR-036 licence footer, jurisdiction label; role policy; escalate_to_compliance | KEEP; ADD one explicit "demo compliance floor" (see Part D): informational-only answers, refusal of personalised "what should I buy" items, standing disclaimer, retained transcript | All three regimes regulate advice by what is said to whom, not by tech | FINRA RN 24-09; FCA PS25/22; ESMA statement |
| OWASP LLM 2025 | ADR-009 title only, mapping in arch | KEEP; add the explicit map in Part E to docs; LLM08/LLM07 get one test each | 10 entries confirmed from OWASP page | genai.owasp.org/llm-top-10 (fetched 2026-12-13) |
| Audit trail | ADR-023 Cloud Logging + BigQuery; chat.audit.v1 ids/hashes only, text in Postgres messages (M5) | KEEP. Make messages + retrieved chunk ids + prompt version + model id one immutable record per answer; retention set per tenant, documented as demo assumption | Reg/FINRA/MiFID all expect retrievable records; demo needs only reproducibility | FINRA 2210/3110 [MEM for retention rules]; ESMA [MEM] |
| Golden set / labelling | ADR-037: 200 own items, K4 46-63 h Keshav | CHANGE: LLM-drafted items + 100-item span-verification pass + 100-label judge calibration + 25 relabel = about 8 h (Part F) | Domain-expert binary labels on ~100 outputs is the published calibration recipe; ARES floor is 150 [1S each] | Husain evals skill (secondary); ARES NAACL 2024 |
| Judge acceptance | ADR-037 rho^2 >= 0.4 (phi) | CHANGE to report TPR and TNR (both >= 0.8 min, 0.9 target) with Wilson CIs, plus bias-corrected pass rate; keep rho^2 as secondary | Raw agreement/phi hides class imbalance; TPR/TNR gives the corrected estimator | Husain skill via tessl.io (2026) [1S, secondary]; Zheng 2023 arXiv 2306.05685 |
| CI regression gate | ADR-017/037: ~60-q PR subset, weekly full, Batches API | KEEP. Cache LLM calls keyed on prompt+config hash; deterministic metrics gate PRs, judge scores report only until calibrated | promptfoo documents threshold exit + cache; cost est. below | promptfoo CI docs (fetched 2026-12-13) |
| Prompt registry | ADR-018 Langfuse Cloud | KEEP. Prompts in Git as source of truth, synced to Langfuse labels; log prompt version on every trace | Langfuse versions + labels + SDK cache, no added latency; rollback not in page | langfuse.com/docs/prompt-management (2026-12-13) |
| Cost/latency | ADR: TTFT 2.0 s p50 / 3.5 s p95; retrieval p95 600 ms | KEEP; add a $/answer budget line (Part G) | no published p95 norms found for RAG QA; own numbers | ADR-035 M3 |

## Part A. PII (Q3a)
- Presidio: no vendor recall/latency numbers; DE/FR need per-language recognizers (r4 D-guardrail s2). No new evidence today that changes this. Recommend recall probe on ai4privacy openpii (CC-BY-4.0, already in ADR-037) for EN/DE/FR, reported not gated.
- GCP DLP / Model Armor SDP: Model Armor SDP Basic is detection only, cannot de-identify; so cannot replace Presidio (r4). LLM-based PII: latency/FP class in ADR-009 (arXiv 2605.06669, cited there; not re-read).

## Part B. Prompt injection (Q3b)
- Anthropic: untrusted content in tool_result, JSON-encode; classifiers + safeguards cut ASR Sonnet 4.5 13.8 -> 1.9 percent, Opus 4.5 8.0 -> 1.4 percent in a browser-agent setting (r4 D-guardrail s5, 2025-11-24, read via r4). Those classifiers are not an API product (NOT FOUND).
- Spotlighting arXiv 2403.14720: delimiting halves ASR from ~60%; datamarking <3% on GPT-3.5; no Claude. [PRE, 2023, >3 yrs not yet but model-stale].
- Classifiers: Prompt Guard 2 22M/86M latency 19.3/92.4 ms on A100 only; CPU NOT FOUND. Keep as arm only.
- Recommendation: current ADR-036 stands. Real gate is the ASR line (<=3 of 300) on LLMail-Inject/Gandalf-derived items; that is the evidence, not the tools.

## Part C. Citation and numeric verification (Q3c)
- Production practice found: NLI/cross-encoder verifiers for cheap per-claim attribution; LLM judges for abstractive claims but too slow/expensive for inference-time guards (survey arXiv 2407.12858, 2024; VeriCite arXiv 2510.11394, 2025 [PRE]). CiteEval (arXiv 2506.01829) argues NLI on cited passage alone is a weak proxy [PRE].
- ALCE (arXiv 2305.14627) metrics citation recall/precision are NLI-based (AutoAIS). Cited in ADR-009.
- Exact-number matching: no published production precedent found (consistent with ADR-036 dissent). NOT FOUND.
- Recommendation: runtime = ids + quote-overlap + numeric gate (deterministic, free). Offline = add AutoAIS-style NLI citation precision/recall as a metric (ALCE-compatible, comparable to literature). LLM judge only for faithfulness (L2).

## Part D. Advice boundary (Q3d)  - minimal demo floor
US
- FINRA Regulatory Notice 24-09 (2024-06-27, fetched today): rules are technology neutral; Rule 2210 content standards apply "whether member firms' communications are generated by a human or technology tool"; Rule 3110 supervisory system must cover model risk, privacy, reliability; page does not mention Reg BI or recordkeeping.
- SEC predictive data analytics proposal withdrawn June 2025 (Federal Register notice 2025-06-17; WatersTechnology/Proskauer/Paul Hastings summaries, search only). So no AI-specific SEC rule; existing adviser/BD conflict and recommendation rules apply [secondary].
- Reg BI (recommendation to retail customer must be in best interest) and the Advisers Act fiduciary duty: [MEM] attach to a "recommendation" / personalised advice, which is the line a demo must not cross.
EU
- ESMA public statement on AI in investment services (2024-05-13) [MEM; fetch of PDF returned binary, NOT read]. Content as I recall it: firms remain responsible under MiFID II, management body accountable, client information and suitability duties unchanged; general-purpose AI should not be relied on for advice without controls. VERIFY before citing.
- EU AI Act: Digital Omnibus moves Annex III high-risk obligations from 2026-08-02 to 2027-12-02 (Orrick 2026-07, CMS, CSA research note; Council approval 2026-06-29 per one source, ratification status inconsistent across sources). Investment advice is not in my recollection of Annex III [MEM, VERIFY]; credit scoring and life/health insurance pricing are. Transparency duty (disclose AI interaction) applies regardless [MEM].
UK
- FCA PS25/22 (2025-12-11): targeted support regime, between guidance and personalised advice, expected from early April 2026; legal instrument dated 2026-02-26; FCA said perimeter guidance on advice/guidance boundary to be revised and targeted support "does not move the boundary" (CMS summary). Authorisation gateway needed. Go-live not verified today.
- Consumer Duty and COBS: [MEM] firm duties; not fetched.
Minimal demo floor (recommendation, not legal advice)
1. Answer regulation/product information questions; refuse or redirect "which should I buy / is X suitable for me" (personal recommendation) with an escalate offer (already `escalate_to_compliance`).
2. Standing "educational information, not advice, AI generated" footer per answer and per jurisdiction label (fits ADR-036 footer machinery).
3. Retain full transcript + sources + prompt/model versions (Part F audit).
4. No real client data in the demo (ADR-038 egress flag already says acceptance not residency).
5. Treat the UK targeted-support perimeter as out of scope: the demo is not an authorised firm.

## Part E. OWASP LLM Top 10 2025 map (Q3e)
Names fetched 2026-12-13 from genai.owasp.org: LLM01 Prompt Injection; 02 Sensitive Information Disclosure; 03 Supply Chain; 04 Data and Model Poisoning; 05 Improper Output Handling; 06 Excessive Agency; 07 System Prompt Leakage; 08 Vector and Embedding Weaknesses; 09 Misinformation; 10 Unbounded Consumption.
Matters most for RAG QA (mapping to existing controls, mapping is mine):
- LLM01 (ingest scan, JSON encode, ASR set); LLM02 (Presidio, tenant RLS, cross-tenant leak = 0 gate); LLM08 (tenant-scoped vectors, ACL filter, chunk poisoning quarantine, ADR-034); LLM09 (citation + numeric gates, abstain); LLM05 (sanitised markdown, citation events); LLM10 (input cap, budget alert $180, rate limits).
Lower: LLM06 (few tools, policy.py default deny); LLM07 (assume prompt leaks, no secrets in it); LLM03/04 (pinned deps, quarantine on ingest).

## Part F. Audit trail (Q3f)
No new external source fetched. Design already splits ids/hashes (Kafka/BigQuery) from text (Postgres, erasable). Add: prompt version, model id, retrieval ids with scores, guard flags, gate verdicts on every answer so any answer can be re-explained. Retention duration: [MEM] FINRA/SEC books-and-records rules (e.g. 17a-4: 3-6 y) and MiFID II 5 y are firm obligations, VERIFY; for a demo set a documented retention and note it is not a compliance claim.

## Part G. Eval (Q4)
### G1. Golden-set size, judge calibration (Q4a)
Facts
- Anthropic eval guidance: "Prioritize volume over quality: more questions with slightly lower signal automated grading is better than fewer questions with high-quality human hand-graded evals"; use a different model as judge (platform.claude.com/docs/en/test-and-evaluate/develop-tests, fetched 2026-12-13).
- Zheng et al. 2023 (arXiv 2306.05685, MT-Bench): swap order; GPT-4 agreed with humans ~80% [MEM]. Judging the Judges (arXiv 2406.18403, 2024): across 20 datasets "reliable evaluators on some tasks but substantial variability"; "should be carefully validated against human judgments" (abstract only read).
- Shankar et al. EvalGen (arXiv 2404.12272, 2024): criteria drift; humans must grade a subset; LLM evaluators inherit LLM problems (abstract only).
- Husain "validate-evaluator" skill [1S, secondary summary via tessl.io]: ~100 expert binary Pass/Fail labels, train/dev/test split, TPR and TNR >= 90% target, 80% minimum; correction theta = (p_obs + TNR - 1)/(TPR + TNR - 1). Chrome developer guide (developer.chrome.com/docs/ai/evals/expert-judge): 30 expert labels better than 300 non-expert [1S].
- ARES (arXiv 2311.09476, NAACL 2024): PPI with human validation set "150 annotated datapoints or more"; paper's PPI runs used 300; claims 78% fewer annotations than baseline [1S, no independent replication found].
- Regression sizing (ARITH): SE of a pass rate p=0.90 at n=200 is sqrt(0.9*0.1/200)=2.1 pts, so a 5-pt drop is ~2.4 SE unpaired; paired same-item McNemar is tighter (depends on discordance). ADR-037 already defers the detectable effect to the pilot; keep.
- RAGAS testset generation and Anthropic/OpenAI cookbooks: NOT fetched today; r4/A-eval-sets.md part 2 covers a synthetic route and notes ObliQA is synthetic, not expert.
Recipe (can 46-63 h become under ~10 h) - YES for the gate, with a smaller set of human-validated claims
| step | items | min/item | hours |
|---|---|---|---|
| Sonnet drafts 250 Q + gold answer + evidence span from sampled provisions (cluster rules of ADR-037 unchanged), plus unanswerable/cross-jurisdiction/injection items | 250 | 0 | 0 (about $2-5 [ARITH]) |
| Keshav verifies question realism, span, answerable flag, binary keep/fix/drop (span shown, no reading whole doc) | 150 kept-sample | 1.5 | 3.75 |
| Judge calibration: Keshav gives binary faithful/unfaithful + 1-line critique on 100 system outputs, balanced ~50/50 pass/fail | 100 | 2.5 | 4.2 |
| Intra-rater relabel of 25 items 1 week later | 25 | 1.5 | 0.6 |
| Total | | | about 8.5 h [ARITH, per-item minutes are my assumptions] |
- Keep tier-1 deterministic metrics (span recall, MRR, numeric-in-span, footer, ASR): these need only valid spans, not judged labels.
- Trustworthy gate: judge gates only if TPR and TNR dev >= 0.8 with Wilson 95% lower bound reported; with ~50 positives per class the CI half-width is about +-8 to 10 pts at 0.9 [ARITH], so say "coarse gate, detects ~10 pt drops in judge-scored metrics", while deterministic metrics carry fine regressions. Use PPI (ARES) to put CIs on the judged faithfulness using 100 labels + the unlabeled runs.
- Risk: 100 labels is below ARES's 150 floor; options if TPR/TNR CIs too wide: add 50 labels (+2 h) on the failure modes only. Items not human-verified (about 100 of 250) stay exploratory, not gating.
- Differs from ADR-037: set stays 200 but only 150 are human-verified; judge gate metric TPR/TNR; relabel 25 not 30; 8.5 h vs 46-63 h.

### G2. Offline vs online, CI gates (Q4b)
- promptfoo (docs fetched 2026-12-13): `--fail-on-error` or threshold on `results.stats` (example 95%); cache via PROMPTFOO_CACHE_PATH keyed on prompt/config hashes; PR-trigger on prompt/config paths; scheduled redteam action.
- Morgan Stanley (openai.com/index/morgan-stanley, undated page, 2026 copyright): eval framework before every use case; advisors and prompt engineers grade; daily regression with sample questions; no accuracy number published [1S]. This supports a small standing regression set plus expert grading, not a large human set.
- Not found today: Klarna, Ramp, Harvey, Hebbia eval specifics (NOT searched).
- Cost per PR run (ARITH from ADR price Sonnet 5.5 $2/$10 per MTok): 60 questions x (about 6k in, 0.6k out) = 0.012+0.006 = $0.018 per answer, about $1.1 per run; judge on a cheaper model adds <= $0.3 (Haiku 5.5 price not fetched); Batches API -50%. Weekly 200-item full run about $4-6 plus judge. With caching, unchanged PRs cost about $0. ADR-037 cost line ($22-30/month) is consistent.
- Gate on deterministic metrics only until judge calibrated (TPR/TNR). Online: ADR L4 sample 5-10% stays; judge score drift watched against the 100 labelled items as a fixed canary.

### G3. Prompt registry (Q4c)
Langfuse (docs, fetched 2026-12-13): versions, labels (production), SDK client cache, "adds no latency", link prompts to traces; rollback not on that page. Recommendation: Git is canonical, CI syncs to Langfuse with label per environment; each audit record stores prompt version hash.

### G4. Cost/latency budgets (Q4d)
No published RAG-QA p95 norms found; use own ADR numbers: retrieval p95 <= 600 ms, TTFT 2.0 s p50 / 3.5 s p95 (first complete sentence). Add $/answer: about $0.02-0.04 for a 6-10k token context on Sonnet 5.5 [ARITH]; monthly budget $180 alert exists. Anthropic prompt caching not re-checked here.

## Takeaways for the ADRs
1. ADR-037/K4: replace full 46-63 h with the ~8.5 h verify + calibrate recipe; change judge gate to TPR/TNR with CIs. [Husain skill 1S, ARES 1S]
2. ADR-009/036: keep deterministic guards; add offline NLI citation metric (AutoAIS style); do not add NLI/LLM to hot path.
3. Add a one-page "demo compliance floor" (Part D) and mark EU AI Act/MiFID/ESMA claims VERIFY.
4. PR gate on deterministic metrics + cached promptfoo-style run (about $1/run); judge reports only until calibrated.
5. OWASP map in docs; LLM08 and LLM07 get one test each.

## Gaps
- ESMA 2024 statement PDF not readable (binary); MiFID II suitability, Consumer Duty, COBS, Reg BI, SEC/FINRA retention: from memory, not fetched.
- Whether EU AI Act Annex III covers investment advice not verified; Omnibus ratification status inconsistent.
- Zheng 2023 figures and Judging-the-Judges numbers not read beyond abstract; RAGAS testset, Klarna/Ramp/Harvey/Hebbia not searched; Haiku 5.5 price not fetched.
- No published Presidio/Model Armor latency or recall (unchanged from r4).
- Husain/Chrome numbers are secondary summaries.
