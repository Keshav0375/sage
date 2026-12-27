# Tickets check 1: the nine splits (researcher:skeptic, 2026-12-27)

**Result: 0 BLOCKER, 0 MAJOR, 12 MINOR.** No acceptance criterion and no Build item is lost or doubled. `check_plan.py` and `links.py` are clean. The defects are in `depends_on` and in mentions.

Paths used below: `P` = `/Users/keshav/Projects/sage/context/finadvisor`, `E7` = `P/epic/E7-infra-and-delivery/tickets`, `E8` = `P/epic/E8-observability/tickets`. "Old" = the text before the split (old keys).

## 1. The nine pairs
"Split" = one old criterion cut by clause; every clause is in exactly one part.

| Pair (old -> a + b) | Old | a | b | Split | Lost | Doubled |
|---|---|---|---|---|---|---|
| E5-T10 -> E5-T10 + E5-T11 | 18 | 12 | 6 | 0 | 0 | 0 |
| E7-T6 -> E7-T6 + E7-T7 | 11 | 7 | 5 | 1 (C6) | 0 (destroy now covers only part a, S1) | 0 |
| E7-T9 -> E7-T10 + E7-T11 | 10 | 3 | 7 | 0 | 0 | 0 |
| E7-T11 -> E7-T13 + E7-T14 | 17 | 14 | 6 | 3 (C10, C11, C15) | 0 | 0 |
| E7-T18 -> E7-T21 + E7-T22 | 18 | 11 | 7 | 0 | 0 | 0 |
| E8-T9 -> E8-T9 + E8-T10 | 8 | 6 | 3 | 1 (C8) | 0 | 0 |
| E8-T11 -> E8-T12 + E8-T13 (b also takes the schedule test of old E8-T14) | 8 + 1 | 5 | 4 | 1 (C3) | 0 | 0 |
| E8-T18 -> E8-T20 + E8-T21 | 14 | 8 | 6 | 0 | 0 | 0 |
| E8-T22 -> E8-T25 + E8-T26 | 10 | 9 | 1 | 0 | 0 | 0 |

Also checked: the changed-mention table of split-content-b.md is applied; every "item N" reference into a split ticket points at the right item; the `schema-check` schedule has one owner (E8-T13: text, run role, test; real message in E8-T21); the 47 new keys and titles in the v3.3 table of `ticket-renumber.md` equal the files; E4-T10 and E7-T24 agree (drill document, constants, no input); E7-T9 agrees with E7-T13/T14 on `jobs seed`.

## 2. Claims
- HOLDS: no criterion lost or doubled. Evidence: table above, old against new files.
- HOLDS: plan tables, build order, anchors, links. Evidence: section 4.
- WEAK: "each part stands alone". One `psql` check has no network path (S1), three `depends_on` lists lost a part (S3 to S5).
- WRONG: "no wrong mention". S8 to S12.

Hidden assumptions: Keshav builds in number order, so a missing `depends_on` does not stop him. One scratch env can live from E7-T7 to E7-T11 with no teardown ticket before E7-T16. A private RDS is reachable for a hand check.

Most dangerous problem: E7-T7 asks for `psql` against a private RDS without naming any way to reach it, in an env that no criterion destroys.

## 3. Findings (all MINOR)

### S1 MINOR. E7-T7 real apply: no network path, no destroy
- `E7/E7-T7-terraform-core-iam-and-log-groups.md:54`: "Given a real apply in a scratch env, then `psql -c "CREATE EXTENSION vector; ...`".
- `E7/E7-T6-terraform-core-stack.md:46`: "Given `terraform destroy` of the scratch env, then the tagging API returns no resource with that `env`". E7-T6 has no apply criterion any more, and its destroy runs before roles, groups and log groups exist. Old E7-T6 had apply and destroy together.
- Arch `P/arch/deep-dive/08-security-and-privacy.md:44`: "RDS | private subnets ... SG ingress from the api, worker and job SGs only, no public access". No task definition exists before E7-T9. The missing path is older than the split (old E7-T6 C9).
- Tried to refute: E7-T16 sweep later proves zero leftovers, and `psql` is possible from inside the VPC. So the ticket can be closed, but not from the text.
- Fix (E7-T7, replace line 54 with two criteria): "- [ ] Given a real apply in a scratch env, when a one-off `postgres:17` Fargate task (public subnet with public IP, `jobs` security group, registered by hand and deregistered after; ASSUMPTION) runs `psql -c "CREATE EXTENSION vector; SELECT extversion FROM pg_extension WHERE extname='vector'"`, then it returns 0.8.1 or higher (value in the PR)." and "- [ ] Given `terraform destroy` of that env, then the tagging API returns no resource with that `env` (output pasted)."

### S2 MINOR. E7-T18 lists E7-T14 twice
- `E7/E7-T18-skeleton-smoke-80-smoke.md:8`: `["E7-T13", "E7-T14", "E7-T16", ..., "E2-T14", "E7-T14"]`. `check_plan.py` does not test for this; the same list is in plan.md.
- Fix: delete the last `"E7-T14"`, then `check_plan.py --write`.

### S3 MINOR. E7-T12 lost its dependency on the app stack
- `E7/E7-T12-terraform-edge-stack.md:8`: `["E7-T1", "E7-T10"]`. Line 44: "Given a built env in `cloudfront` mode: `GET /v1/me` without a token returns 401". Only the `api` service of E7-T11 gives that 401.
- Old E7-T10 (edge): `["E7-T9", "E7-T1"]`, old E7-T9 = ALBs and app. split-map.md section 2 lists `E7-T1, E7-T10`; the ticket text does not justify it.
- Fix: `depends_on: ["E7-T1", "E7-T10", "E7-T11"]`.

### S4 MINOR. E7-T19 lost its dependency on the demo users
- `E7/E7-T19-release-gate-eval-run-workflow.md:8`: `["E5-T10", "E7-T13"]`, and the text: "The run logs in as a user of the `eval` tenant".
- E7-T14 builds that user: "it also creates one user in the `eval` tenant, because `eval-run` logs in as one (13.1)". Old E7-T16: `["E5-T10", "E7-T11"]`, old E7-T11 = env-up with the users.
- Fix: `depends_on: ["E5-T10", "E7-T13", "E7-T14"]`.

### S5 MINOR. E8-T10 lost its dependency on env-down
- `E8/E8-T10-prod-destroy-guard-and-drift.md:8`: `["E8-T9", "E7-T4"]`. Criterion: "`env-down` dispatched with prod credentials stops at the guard".
- split-content-b.md A2 orders `E8-T9, E7-T4, E7-T16`; old E8-T9 had old E7-T13 (= E7-T16). split-map.md section 2 omits it.
- Fix: `depends_on: ["E8-T9", "E7-T4", "E7-T16"]`.

### S6 MINOR. E8-T10 size
- `E8/E8-T10-prod-destroy-guard-and-drift.md:6`: `size: "M"`. split-content-b.md A2 and its section C: "E8-T10 and E8-T26 are S".
- Fix: `size: "S"`, then `check_plan.py --write`.

### S7 MINOR. E8-T12 keeps a test that must change (older than the split)
- `E8/E8-T12-terraform-prod-data.md:39`: "the demo test `test_core_plan.py::test_demo_profile_unchanged` still passes".
- `E7/E7-T6-terraform-core-stack.md:45`: "`profile=qa` and `profile=prod` fail". E8-T12 makes `profile=prod` plan, so the test cannot pass as it is.
- Fix (E8-T12, after "New variable `load_step`" paragraph): "Remove the precondition of E7-T6 on `profile=prod` and the `profile=prod` case of `test_demo_profile_unchanged`."

### S8 MINOR. E7-T13 names the wrong writer of the prod account id
- `E7/E7-T13-env-up-workflows.md:31`: "`{"prod_account_id": null}`; E8-T9 fills it".
- `E8/E8-T10-prod-destroy-guard-and-drift.md:22`: "Put the prod account id in `infra/accounts.json`".
- Fix: "E8-T10 fills it".

### S9 MINOR. ALB mentions that did not move to E7-T10
- `E7/E7-T8-kong-3-9-5-image-and-db-less-kong-yml.md:38`: "task definitions and the ALB (E7-T9, E7-T11)". Fix: "task definitions (E7-T9, E7-T11) and the ALB (E7-T10)".
- `P/epic/v2-ticket-map.md:57`: "| merge-into | E7-T11 | external ALB, now ALB in the app stack |". Fix: "| merge-into | E7-T10 | external ALB, now the ALBs in core |".

### S10 MINOR. plan.md drops parts from three lines
- `P/epic/plan.md:38` phase 3 ends "E7-T20, E7-T21"; E7-T22 is in no phase row. Fix: "E7-T20, E7-T21, E7-T22".
- `P/epic/plan.md:40` "restore drill (E8-T23) and load test (E8-T25) pass before launch": the rollback drill left the load test. Fix: "restore drill (E8-T23), load test (E8-T25) and rollback drill (E8-T26) pass before launch". Same line, older than the split: "12 alarms" but arch 09:74 says "Prod: 14 alarms". Fix: "14 alarms".
- `P/epic/plan.md:228` `INF["E7-T3, E7-T6, E7-T10..T14, E7-T16 ..."]` lost the IAM part. Fix: `"E7-T3, E7-T6, E7-T7, E7-T9..T14, E7-T16 stacks + env-up/down"`.

### S11 MINOR. arch 16.2 ticket column
File `P/arch/deep-dive/16-everything-as-code.md`.
- Line 26 (network, security groups, NAT, endpoints, log groups) lists E8-T13. E8-T13 builds none of these; E8-T12 items 1 and 4 do. Fix: "E7-T6, E7-T7, E8-T12".
- Line 49 (gate thresholds) lists E5-T11. E5-T11 "Out of scope: ... a new threshold or gate change". Fix: "E1-T8, E5-T10".
- Line 59 (runbooks) omits E8-T25, which creates `docs/runbooks/launch-gate.md`. Fix: "E7-T21, E8-T18, E8-T21, E8-T23, E8-T25, E8-T26".
- Line 16 (`fa-api` Dockerfile) omits E7-T14, which adds `COPY scripts`. Fix: "E7-T13, E7-T14".

### S12 MINOR. arch 13.4 gives E5-T11 the language arm
- `P/arch/deep-dive/13-evaluation-and-llmops.md:54`: "Two more test arms (ADR-076, E5-T11; adopt only on a win): language-aware text search config (EN, DE, FR) ...; and one extra retrieval after a gate refusal".
- E5-T10: "Out of scope: a language-aware (EN, DE, FR) text search arm (trigger: the first DE or FR document; the corpus is English)". E5-T11 builds only the extra retrieval.
- Fix: "Two more test arms (ADR-076; adopt only on a win): ... The extra retrieval is E5-T11. The language arm has no ticket: it starts with the first DE or FR document (ADR-076)."

## 4. Script output (no `--write`; `git status` hash the same before and after the first run)

### check_plan.py, exit 0
```
OK   plan tables E2-E8 = frontmatter (102 tickets)
OK   counts (9 epics, 130 tickets)
OK   no missing dep
OK   number = build order E2-E8
     allowed (done ticket): E1-T4 waits on E1-T12
     allowed (done ticket): E1-T8 waits on E5-T3
OK   no dependency on a later number or epic
OK   epic depends_on: no cycle, no later epic
OK   no cycle
OK   critical path row | v3.3 | 26.0 days, 29 tickets on the chain | 24.5 days (27 open tickets) | E2-T1 -> E2-T2 -> E2-T3 -> E2-T4 -> E2-T5 -> E2-T6 -> E2-T7 -> E2-T9 -> E2-T11 -> E4-T2 -> E4-T3 -> E4-T4 -> E5-T3 -> E5-T5 -> E5-T6 -> E5-T7 -> E5-T9 -> E5-T10 -> E7-T19 -> E7-T21 -> E7-T22 -> E8-T18 -> E8-T20 -> E8-T21 -> E8-T22 -> E8-T25 -> E8-T26
OK   arch_refs anchors E2-E8 (800 refs)
     hit plan.md:9 [allowed] Rules: free option wins every tie (R5); the demo profile pays nothing beyond the AWS free 
     hit plan.md:35 [allowed] | 0 Spikes | S-K1 (model part), S-L1, S-E1, S-A1, S-O1, S-D1, Lambda free-plan check; S-C2
     hit plan.md:55 [allowed] | E0-T6 | Remove LiteLLM and Kong wiring; call Anthropic directly | M | E0-T3 | done |
     hit plan.md:70 [allowed] | E1-T1 | Spike S-V1: measure Voyage embed latency, dim and free tier | S | - | done |
     hit plan.md:74 [allowed] | E1-T5 | Add Voyage voyage-4 embed client with sha256 embedding cache | S | E1-T1, E1-T2 
     hit plan.md:76 [allowed] | E1-T7 | Add rerank-3-lite top-6 with 700 ms timeout and RRF fallback | M | E1-T6 | done 
     hit plan.md:91 [allowed] | E2-T6 | Replace Voyage embeddings with OpenAI embeddings through Kong | M | E2-T5 | yes 
     hit plan.md:92 [allowed] | E2-T7 | Replace Voyage rerank with luna scoring through Kong | M | E2-T6 | yes |
     hit plan.md:251 [allowed] | P4 | Library pins | langfuse 5.3.0, FastAPI 0.168.1 (0.162 is not current; E2-T9 confirm
     hit plan.md:291 [allowed] Removed in v3.1: Anthropic and Voyage as providers, and the Bedrock stub and route (ADR-05
OK   banned words in plan.md (10 hits)
     read this: E2-llm-gateway/epic.md:25 - E2-T8: Valkey in compose and CI, and the answer cache moved to it (drops `answer_cache`).
     read this: E2-llm-gateway/epic.md:70 - [ ] Every acceptance criterion of E2-T8 passes: the answer cache is in Valkey, a stopped Valkey is a miss, and `answer_cache` is dropped (
     read this: E2-llm-gateway/tickets/E2-T11-budget-guard-ledger-export.md:46 - Remove the always-allow class, `LLM_MONTHLY_HARD_STOP_USD` wherever it appears, and any global spend check.
     read this: E2-llm-gateway/tickets/E2-T11-budget-guard-ledger-export.md:71 - [ ] `mtd` exits 3 at 21 USD, 0 at 19.99 and 0 with no object (`::test_mtd_exit_codes`), and `grep -r LLM_MONTHLY_HARD_STOP_USD backend/src
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:22 - `backend/scripts/spikes/s_l1.py`, `s_e1.py` (new). Flags: `--live`, `--n` (default 20, ASSUMPTION), `--budget-usd` (default 1 for `s_l1.py
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:36 - Rerank: `/llm/aux` (`gpt-6-luna`, `reasoning_effort: "none"`, structured output `{id, score 0-100}` per candidate; wrapper and schema name
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:38 Arch 12.2 (D44): "Target p95 < 700 ms. Hard timeout 1,500 ms (`RERANK_TIMEOUT_MS`). One call, no retry. Pass rule (E2-T3, E5-T10): timeouts 
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:43 | terra first content delta | p50 <= 700 ms, p95 <= 1800 ms (UNCONFIRMED budget) | shorter quotes, or Keshav sets a new target |
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:44 | first sentence complete after first delta | p50 <= 350 ms, p95 <= 700 ms (to measure again) | same |
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:51 | rerank at 15 and at 30 candidates, latency | p95 < 700 ms | record and report to the boss |
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:52 | rerank at 15 and at 30 candidates, failures | <= 0.3% of at least 1,000 calls each | run again with `--hedge-ms 700`; if that also fails, 
     read this: E2-llm-gateway/tickets/E2-T3-spike-s-c1-citations-ttft-rate-tier.md:66 - [ ] `tests/spikes/test_s_e1_script.py::test_rerank_failure_rate`: with canned timeouts, 500s and bad scores at both 15 and 30 candidates, 
     read this: E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md:19 Arch (12.2): "one call scores 15 candidates (`RERANK_CANDIDATES=15`) with structured output, `{id, score 0-100}` per candidate, effort `none
     read this: E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md:23 - `rerank_passages(query, passages, client, settings)`: search still returns 30 (`RETRIEVAL_CANDIDATE_LIMIT`); only the first `RERANK_CANDID
     read this: E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md:61 Out of scope: rerank latency and score stability on the live model (spike S-E1, E2-T3), the check of 15 against 30 candidates, the second ca
     read this: E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md:64 - [ ] Given 30 passages, then the request holds exactly the first 15 in RRF order and one call is made, also after a 500 (`test_rerank.py::t
     read this: E2-llm-gateway/tickets/E2-T7-luna-rerank-through-kong.md:67 - [ ] Given a missing score, a repeated id, a score of 101 or a string, non-JSON content, a refusal, a 500, or a reply after 1,500 ms, then 
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:16 Valkey 8 runs in compose and CI, the api has one shared client, the answer cache lives in Valkey, and a migration drops `answer_cache`.
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:19 Arch 04 4.13: "`fa:ac:{tenant_id}:{sha256}`, hash fields as in 12.6 | 24 h | Tenant from the verified token. Every hit re-reads the cited pa
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:39 **Cache** (`backend/src/cache/answer_cache.py`, rewritten in place)
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:47 - `upgrade`: `DROP TABLE answer_cache`. No data is copied (it is a cache).
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:50 **Update what names the table or the old head:** `backend/src/db/rls.py`; `backend/tests/integration/{test_answer_cache,rls_support,test_lea
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:55 - [ ] Given a `complete` answer stored for tenant A, then `get` returns the same answer, citations and document ids, the key is `fa:ac:{A}:{
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:57 - [ ] Given a client that points at a closed port, or a stored value that is not valid JSON, then `get` returns `None`, `put` raises nothing
     read this: E2-llm-gateway/tickets/E2-T8-valkey-and-answer-cache-move.md:58 - [ ] On the migrated database `answer_cache` does not exist; `upgrade head`, `downgrade base`, `upgrade head` succeeds (`backend/tests/test
     read this: E2-llm-gateway/tickets/E2-T9-answer-workflow-sse-mapper.md:50 Order in a turn: `reserve` comes before the first paid call, then the cache lookup (arch 12.2 stage 5). `amount_usd` (ASSUMPTION) = the wors
     read this: E2-llm-gateway/tickets/E2-T9-answer-workflow-sse-mapper.md:68 7. After `done`: persist the message (`complete`, `refused`, `interrupted` or `failed`), one outbox row `turn.completed` v1 with ids and has
     read this: E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md:22 - Exploratory arms in the same harness (rerank off / 15 / 30 candidates; contextual vs prefix; structured lookup vs table chunks; `AGENTIC_F
     read this: E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md:31 1. 15 against 30 candidates: run both. "15 is released only if recall@6 and refusal precision each stay within 2 points of 30". The report h
     read this: E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md:34 4. Repeat the failure check of E2-T3: `gpt-6-luna` rerank timeouts (`RERANK_TIMEOUT_MS=1500`) plus errors <= 0.3% over at least 1,000 calls.
     read this: E5-evaluation-llmops/tickets/E5-T10-ladder-run-a0-a3.md:48 - [ ] Given scripted results at 15 and 30 candidates, when 15 is 2.0 points below 30 in recall@6 and refusal precision, then the report rele
     read this: E6-safety/tickets/E6-T1-citation-verifier-bound-to-ranges.md:29    - `refetch_cited_chunks` moves with the answer cache module: E2-T8 moves the cache from Postgres to Valkey ("Every hit re-reads the cited
     read this: E8-observability/tickets/E8-T3-emf-metrics-and-dashboard.md:22 1. `backend/src/observability/metrics.py`: `emit(name, value, unit)` writes an EMF JSON line to stdout (namespace `FinAdvisor`, dimension `e
     read this: E8-observability/tickets/E8-T4-four-alarms-and-slos.md:19 Why: "Demo: four CloudWatch alarms (CloudWatch free tier covers 10; one SNS email topic, proposed set, ASSUMPTION)" (9.4). SLOs: "TTFT p50 <
OK   publish-diff rows = git diff + untracked (122 rows)
OK   publish-diff content current
OK   key/issue/status/branch/pr unchanged vs 3e3459d
```
### links.py, exit 0
```

0 broken (170 files)
```
The "read this" lines are information only. None is a split defect.

## 5. depends_on against split-map.md section 2
Differences that the ticket text justifies (no finding): E7-T11 adds E7-T9 (`migrate` from `jobs`), E8-T13 adds E7-T15, E8-T14 adds E8-T10, E8-T16 swaps E8-T13/E7-T15 for E8-T12, E8-T23 adds E8-T13. Findings: S2 to S5.

## 6. Not checked
GitHub, the FinAdvisor repo, AWS. No outside documentation (the task is internal consistency). Arch text without a split key, apart from the lines cited. The `_v2` folder. `publish-diff.md` beyond what `check_plan.py` tests.
