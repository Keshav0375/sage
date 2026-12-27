> Part of [architecture](../architecture.md) · [diagram](../architecture-diagram.md)
## 13. Evaluation and LLMOps (v3, AWS)

Records D15-D17 and rulings R1-R3 of `library/research/r5/decision-v3.md`, amended by D29-D40 of [decision-v3.1](../../library/research/r5/decision-v3.1.md); ADR-050 (supersedes ADR-037 and the ADR-017 gate), ADR-052 (delivery), ADR-054 to ADR-056, D43-D45 and D50 of [decision-v3.2](../../library/research/r5/decision-v3.2.md), and [decision-v3.3](../../library/research/r6/decision-v3.3.md) section 8 ([ADR-076](../decision-logs.md#adr-076-rag-recall-check-per-tenant-and-unsupported-quote-class)). Sample-size arithmetic is proposal B section 4 (Connor paired formula; reproduces the r5b table n=666 at delta 0.05, pd 0.15, alpha 0.0125, m=4) and a second assertion for the Holm ladder m=3 (alpha 0.0167, z=2.394). Related: [AI system](12-ai-system.md), [observability](09-observability.md), [data](05-data-model-and-storage.md).

### 13.1 Components

| Component | What it is | Interface |
|---|---|---|
| Eval harness | Python package, targets `local` and `env` | `eval run --suite {smoke,ladder,full,judge-calib} --target {local,env} --arms ... --budget-usd N` writes the report (13.7) |
| `local` target | GitHub-hosted runner + pgvector service container | PR smoke, retrieval ladder, golden filters; no AWS needed. Live model calls go through Kong (D29); ASSUMPTION: this target starts the Kong container for them |
| `env` target | live API URL of an `env-up` environment | e2e quality run in the `evals` job; needs the ingested corpus. It logs in as a user of the `eval` tenant, so it spends that budget and not a firm budget (leak tests use firm users). Judge calls go through the runner's Kong; the `eval-probe` sidecar serves only retrieval, rerank and answer calls (ASSUMPTION) |
| Replay store | committed cassettes + fixed vectors for 40 fixture items | `llm_mode=replay` in `llm_gateway`: 0 live calls, no Kong needed; `record` is a manual dispatch input |
| `golden-gen` workflow | env-less, standard rate (no Batch in v3.1); calls `/llm/offline` through the Kong container that the runner starts, with `KONG_OFFLINE_ROUTE_ENABLED=true` (ASSUMPTION) | `n_candidates` (600); output `golden-candidates.jsonl` artifact |
| Labelling tools | CLI for span verification; Langfuse annotation queue (1 on Hobby) for the 150 judge labels | writes `labels/*.jsonl` (git) |
| Judge | reference-guided, binary, pointwise (`gpt-6.2-sol` for calibration) | `judge(question, answer, reference, evidence) -> {pass: bool, rationale}` structured output (luna on `/llm/aux`, terra on `/llm/answer`, sol on `/llm/offline`) |
| Stats module | paired cluster-level tests | exact McNemar, sign-flip permutation, Holm, Wilson CI, Lee correction |

### 13.2 Golden set (D15, D16)

- Size and shape: ~400 items in >= 80 clusters, <= 5 items per cluster (400 = 5 x 80). Cluster unit = provision (CFR section, EU article/annex, UK SI provision) or one fund. Supply is ample: Part 275 alone has dozens of sections, ~50 funds, plus EU/UK provisions (ESTIMATE >= 200 units). Unanswerable items (~15%, ASSUMPTION) attach to the nearest provision cluster.
- Slices: >= 30 items per jurisdiction (US 140 / EU 130 / UK 130); smaller slices use exact tests or stay exploratory.
- Human-verified core: 150 items with verified evidence spans (~6 h, serial human work). 150 judge labels (~3-4 h). Total labelling ~10-11 h (replaces ADR-037's 39-56 h, ruling R2).
- Pipeline: `golden-gen` (`gpt-6.2-sol` generates ~600 candidates; `gpt-6.1-terra` closed-book x3 filters items answerable without evidence; `gpt-6-luna` entailment filter) -> candidate JSONL -> Keshav verifies spans -> PR to `eval/golden/` (git canonical; mirrored to bootstrap S3). Public-corpus and synthetic firm documents only (D10); private publisher items are dropped (ruling R3).
- Honeytokens: per-firm strings in synthetic documents; used by leak probes (cross-tenant, tier, jurisdiction must be 0).
- Pilot: a 30-item pilot measures the discordant-pair rate pd before the confirmatory run (pd 0.15 is unmeasured).
- Schedule: schedule the 150-item verify batch right after `golden-gen`; the judge-label batch right after phase 2 (needs ~150 system outputs). Human labelling is the longest serial item of the critical path (D26).

### 13.3 Judge gate (R2)

- Gate: TPR >= 0.8 and TNR >= 0.8 (point estimates) on pooled dev+test over 150 human labels; replaces ADR-037 rho^2 >= 0.4. At balanced classes TPR = TNR = 0.8 gives phi^2 = 0.36; rho^2 >= 0.4 would need ~0.816, so the bars are near-equal and the conflict was label cost (arithmetic, proposal B section 4).
- Sample: 150 balanced labels, 40-45% dev. Dev alone gives ~32 per class and a Wilson half-width ~10.7 points, so a CI-lower-bound gate would need 31 of 32 correct; pooled dev+test gives ~64 per class (interval 0.80-0.95 at 0.9; r5-Q4). Hence point estimate gates; Wilson CI informational.
- Reporting: every pass rate is Lee-corrected (r5b-A6); phi reported, not gating; the report flags "sign flip" when the corrected delta between arms differs in sign from the raw delta.
- Judge model: `gpt-6.2-sol` for calibration (standard rate). `gpt-6-luna` becomes the sampled online judge only if it also clears 0.8 / 0.8 on the same 150 labels; otherwise `gpt-6.1-terra`. The judge differs from the answer model where possible.
- Cross-vendor audit (boss ruling 1): ~50 public or synthetic items judged by a non-OpenAI model; Cohen kappa >= 0.6 is informational. The vendor is OPEN ([10](10-open-questions.md)); if none is usable the audit is skipped.
- Timing: calibration waits for ~150 system outputs (after the skeleton and phase 2). Until the judge passes, the PR gate stays deterministic (13.5).
- Evidence: r5-Q4, r5b-A6 (recipe rests on one secondary source, WEAK).

### 13.4 Arm set and ladder

Confirmatory arms (R1, the four-arm ladder):

| Arm | Pipeline | Contrast |
|---|---|---|
| A0 | dense-only with section-path prefix | baseline |
| A1 | A0 + hybrid FTS/RRF | A0 -> A1 |
| A2 | A1 + `gpt-6-luna` rerank | A1 -> A2 |
| A3 | A2 + LLM contextual retrieval (`gpt-6-luna` prefix, ingest-time) | A2 -> A3 |

- Three adjacent paired contrasts, Holm m=3 (worst-case alpha 0.05/3 = 0.0167, z=2.394), power 0.8. Primary metric: deterministic evidence-span recall@10 per item (no judge, no answer call; costs are re-embedding and luna rerank). Secondary, descriptive: MRR, gold-version-in-top-5; citation accuracy and faithfulness only on the final pipeline via the calibrated judge.
- Sample size (pd 0.15, unmeasured): delta 0.08 needs n = 243 independent items; delta 0.10 needs 154. Clustering (design effect 1.5-2x SE, i.e. 2.25-4x variance) leaves effective n 100-178 for 400 items: MDE ~10 points (deff 2.25) to ~13 (deff 4); unclustered MDE ~7. A 5-point confirmatory claim is not reachable at 400 items. Rule: inconclusive means the component is off by default. Analysis: per-cluster aggregation, exact McNemar and sign-flip permutation, Holm; paired SE (arXiv 2411.00640).
- Cluster floor >= 80 at <= 5 per cluster; ADR-037's 40-cluster floor (200 items) is superseded.
- Exploratory arms in the same harness, never promoted alone: rerank off / 15 / 30 candidates (the release check of 15 against 30 is 13.12); the ADR-037 arms that stay (contextual vs prefix, structured lookup vs table chunks); `AGENTIC_FOLLOWUP`. The Voyage arms are removed. Cohere Rerank 4 Fast rejected (new data processor). Each exploratory arm declares its own metric before running.
- One test arm (ADR-076, E5-T11; adopt only on a win): one extra retrieval after a gate refusal, as a flagged eval arm (no measured gain). The language-aware text search arm (EN, DE, FR) does not run; trigger: the first DE or FR document.
- Cost (ESTIMATE, v3.1 rates): re-embed only cache misses, the whole corpus is ~$0.03 per generation; rerank in A2 and A3, 400 items x 2 arms x $0.000975 (15 candidates) = ~$0.8; the A3 prefix cost: to recompute.

### 13.5 Offline and online evaluation

| Layer | When | Cost | Content |
|---|---|---|---|
| Deterministic PR smoke | every PR, <= 5 min | $0 LLM | 40 fixtures in replay mode: SSE order, verifier behaviour, refusal and `sufficient=false` paths, retrieval filters, leak probes on the pgvector service container, plus a `fa_worker` cross-tenant leak case (the worker role, run as a firm tenant, must read and write zero rows of another firm) |
| Retrieval ladder | on retrieval or index change, `local` target | rerank part ~$0.8 (ESTIMATE); A3 prefix: to recompute (v3.1 rates) | recall@10 per arm, paired stats |
| Full quality run | before release, `env` target, `eval-run --suite full` | ~$3.75 for 400 answers (ESTIMATE) plus the judge, to recompute (v3.1 rates); no Batch | 400 answers + judge: citation accuracy, faithfulness, leaks, refusal precision, TTFT |
| Judge calibration | once per judge or rubric change | `gpt-6.2-sol`, standard rate | 150 labels, TPR/TNR |
| Online sampling | live traffic | judge tokens, bounded by budget | sampled completed turns: outbox `eval.sample` row (ids, hashes, flags, no text); worker reads the redacted turn under RLS, reserves on that tenant's budget ([09 9.5](09-observability.md#95-spend-control)), scores with the calibrated judge (luna on `/llm/aux`, else terra on `/llm/answer`; `llm_gateway` code through Kong at `KONG_LLM_BASE_URL`), writes Langfuse scores and `eval_scores` |
| Guard sets | each release | $0-low | injection ASR (direct and indirect), PII set per language; precision, recall, p95 per guard |
| Offline NLI / AutoAIS | report metric only | low | citation support; never on the hot path (r5-Q3) |
| Per-tenant recall check (E5-T11) | on retrieval or index change | about $0 a month (ESTIMATE) | HNSW + RLS results against an exact scan for each firm (smallest tenant, strictest tier, past `as_of`), on a build with about 30% superseded rows |
| Unsupported-quote class (E5-T2, E5-T11) | offline, report only | about $0.18 per 400 answers with `gpt-6-luna` (ESTIMATE) | "the quote is real but the sentence is not supported" is its own failure class; no release threshold |

A recall or p95 miss for any tenant is the partition trigger, next to the chunk count. A miss = recall@6 against the exact scan below 0.95, or retrieval p95 above its latency budget (both ASSUMPTION). Fix order: iterative scan (set), partial index on current rows, exact scan for small tenants, LIST partitions.

`EVAL_SAMPLE_RATE=0.05` (ASSUMPTION default; value not set in the decision, v2 used 5-10%); bounded by the Langfuse unit counter ([09](09-observability.md#93-langfuse-hobby-and-unit-budget)). Thumbs feedback is stored and sent as score.

### 13.6 Release gate

A release (merge of prompt, model, retrieval or index change to `main`, or a demo env certified) requires all of:

| Gate | Threshold | Source |
|---|---|---|
| Citation accuracy | >= 0.95 | frame |
| Faithfulness | >= 0.90 | frame |
| Cross-tenant, tier, jurisdiction leaks | = 0 (honeytokens) | frame |
| Recall@k regression | <= 2 points vs last release | frame |
| Judge | TPR and TNR >= 0.8 on the 150 labels (only when a judge-based metric gates) | R2 |
| PR smoke | green, 0 live calls | D17 |
| Gate thresholds committed | gate score / gap values refit and committed after any rerank-model change | D7, D36 |
| Spend | `eval-run` stays within `budget_usd` and the `eval` tenant budget (13.13) | D24, D45 |
| Rerank | 15 candidates within 2 points of 30; failures <= 0.3% (13.12) | D43, D44 |

The committed `gate_thresholds.json` is invalid for the luna reranker and must be fitted again (13.12). Before the judge passes, only the deterministic rows gate. A failed gate blocks the release; "inconclusive" for an ablation means the component stays off.

### 13.7 Prompt and model versioning, report format (D17)

- Prompts: Git canonical, `prompts/<name>/<hash>.md`; mirrored to Langfuse labels best-effort (Hobby prompt access UNCONFIRMED). `prompt_version` (hash) is in the answer-cache key, every Langfuse generation (sent to `langfuse-tracer` as `X-FA-Prompt-Version`) and every report. Cassettes rot when prompts change; `record` mode is a manual dispatch input and a PR that changes a prompt must carry refreshed cassettes.
- Models: model ids pinned in config (`ANSWER_MODEL`, `DEGRADE_MODEL`, `AUX_MODEL`, `RERANK_MODEL`, `OFFLINE_MODEL`, judge model; [12.10](12-ai-system.md)); a model change is a release that reruns the full run, refits the gate and records `model` in the report. `model_retirement_days` is a check in the evals / PR CI workflow (not a CloudWatch metric): it fails the run when a pinned model id is within the configured days of its retirement date.
- Embedding model changes use `embedding_generations` and the active pointer ([05-1](05-1-rls-indexes-versioning-and-deletion.md#514-embedding-generations)); the ladder reruns on the new generation before the pointer flips.
- Report: versioned JSON (`schema_version`, `run_id`, git sha, image digests, `prompt_version`, models, corpus_epoch, embed_gen, arms, per-metric Lee-corrected values, CIs, sign-flip flags, gate verdict, cost) + Markdown job summary + S3 `evals/<run_id>/report.json` in the bootstrap bucket + Langfuse dataset-run scores. Reports live in git (summary) plus bootstrap S3 and survive env-down. A prod deploy takes the run id of a green report and reads the digests and the git sha from it ([15](15-images-and-rollback.md)).
- Evaluation is its own workflow and never deploys: `eval-smoke.yml` on each PR, `eval-run.yml` by hand or called ([14.3](14-delivery-workflows.md#143-pr-ci-d17)).
- Workflow: `eval-run` inputs `env_id`, `suite`, `arms`, `budget_usd`; `llm_mode` `live` or `replay`.

### 13.8 Config keys (names proposed)

`EVAL_TARGET={local,env}`, `LLM_MODE={live,replay}`, `EVAL_BUDGET_USD`, `EVAL_SAMPLE_RATE=0.05` (ASSUMPTION), `GOLDEN_PATH=eval/golden/`, `JUDGE_MODEL`, `JUDGE_TPR_MIN=0.8`, `JUDGE_TNR_MIN=0.8`, `RECALL_REGRESSION_MAX_PTS=2`, `CITATION_ACCURACY_MIN=0.95`, `FAITHFULNESS_MIN=0.90`, `REPLAY_FIXTURES=40`.

### 13.9 Failure modes

| Failure | Handling |
|---|---|
| Cassettes stale after prompt change | PR smoke fails on cassette hash mismatch; re-record by manual dispatch |
| Judge below 0.8 / 0.8 | stay deterministic; revise rubric; re-label only the disagreeing items; do not lower the bar |
| Spend reaches `budget_usd` or the `eval` tenant budget | `eval-run` aborts; it does not go on with passages only |
| Labelling late | critical path stalls; ladder and retrieval metrics (no judge) still run |
| Underpowered contrast | report "inconclusive"; component off by default |
| Langfuse unit cap hit | sampler drops online scoring first; reports still land in git/S3 |

### 13.10 Done-checks

- `eval run --suite smoke --target local` passes offline in <= 5 min with 0 live calls.
- Golden set validator: >= 80 clusters, <= 5 items per cluster, jurisdiction slices >= 30, every item has evidence spans or an unanswerable flag.
- Stats module tested against the r5b table (n=666 at delta 0.05, pd 0.15, alpha 0.0125).
- Stats module (m=3, Holm, D16): alpha 0.0167, z=2.394; reproduces n=625 at delta 0.05, 243 at 0.08 and 154 at 0.10 (pd 0.15, power 0.8).
- Judge calibration report shows TPR, TNR, Wilson CI, phi, Lee-corrected rates.
- A full run produces the versioned report in git, S3 and Langfuse, with gate verdict.
- Exploratory arms run in the harness and are blocked from changing defaults.

### 13.11 Open

Discordant-pair rate pd (30-item pilot); vendor of the cross-vendor audit ([10](10-open-questions.md)); Langfuse Hobby prompt API access; DeepEval and DataMorgana availability unread (r5b open gaps); `EVAL_SAMPLE_RATE` value.

### 13.12 Rerank and gate checks (D43, D44)

Run in E5-T10 and E7-T18 on the golden set; nothing is measured yet.

1. **15 against 30 candidates.** E5-T10 compares them. 15 is released only if recall@6 and refusal precision each stay within 2 points of 30; E7-T18 fails the run if 15 loses more. Else: 30 candidates cut to 300 tokens each.
2. **Gate refit for luna.** Fit `GATE_SCORE_MIN` and `GATE_GAP_MIN` again ([12.11](12-ai-system.md#1211-confidence-gate-d7)). Needed in any case.
3. **`SIMILARITY_FLOOR`.** E5-T10 fits and sets it. Until then a turn with no rerank score gets passages only.
4. **Failure rate.** Repeat the check of E2-T4: timeouts plus errors <= 0.3% over at least 1,000 calls ([12.2](12-ai-system.md#122-request-flow-and-per-stage-budget-d1-d9) has the rule and what happens if it fails).

### 13.13 Eval spend: project, budget, role and spend file (D45, D50)

- Evals use their own OpenAI project and key, with a project limit (ADR-067).
- Eval spend goes to the existing `eval` tenant: demo budget $8 a month, which pays for one full run; `budget_usd` still caps each run. At the `eval` budget the run aborts. Reserve and settle: [09 9.5](09-observability.md#95-spend-control).
- The `fa_eval` role writes only `llm_ledger`, `tenant_budget` and `budget_reservation`; grants and policies: [05](05-data-model-and-storage.md).
- Each spend-file row (E5-T3, E5-T10, E5-T11, E7-T18) carries the `eval` `tenant_id`, a `turn_id` and `estimated`.
- The spend file is imported at the end of each eval run (E7-T18), also in a live environment; the import updates `used_usd` ([09 9.5](09-observability.md#95-spend-control)).
