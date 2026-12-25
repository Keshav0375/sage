# Verdict (attempt 2): PASS (0 blocking, 2 minor)

Final recheck after the fix round, 2026-12-25. `D/` = `context/finadvisor/arch/deep-dive/`. No arch file was edited. Attempt 1 is kept below.

## Rulings F1-F8, F3b

| Ruling | Result | Evidence (file:line) |
|---|---|---|
| F1 worker | fixed | D/04:17,31,36; D/06:92; D/12:15, worker config block; D/14:63; D/08:40,57,125,150; D/05:100 (`llm_ledger` grant); diagram:43,71 |
| F2 judge routes | fixed | D/13:16,64; no "(aux call)" left |
| F3 route from role | fixed, one leftover (finding 2) | D/12:15,20; D/04:31; D/11:55; ADR-054 (decision-logs:97) |
| F3b spend via transport | fixed | D/12:17; D/04:31; D/09:70 |
| F4 offline route on runner only | fixed | D/14:82,107; D/13:12,14; D/06:83,92; D/04:17; architecture.md:27; ADR-054; no "eval-run only" left |
| F5 ALB test open | fixed | D/14:105; D/10:30 |
| F6 diagram | fixed | diagram:111-112 |
| F7 ADR-016 note | fixed | decision-logs.md:1154; the only removed line against 601b007 is still header line 3 |
| F8 health routes | fixed | D/06:65,74; D/04:16 |

## Other checks

- Links and anchors: 316, 0 broken. Mermaid: the 11 blocks in files changed since d3ea601 render with mermaid-cli, 0 errors.
- Old-vendor grep: the only added-line hit is `search_results` in "replaces `search_results`" (D/12:20).
- No file is cut; edited deep-dives are under 250 lines (12-ai-system.md: 241).
- `git diff --name-only 601b007` plus untracked: only arch/, library/research/r5/decision-v3.1.md, memory/. The two decision-v3.1.md copies are identical.
- D/10 bullets: `/readyz` (D/10:31) matches D/09 and D/04. `fa_eval` (D/10:33) matches D/05:101 and D/05-1:7. Runner spend (D/10:32): see finding 1.

## Findings

1. **minor** `D/10-open-questions.md:32`. "only the `budget_usd` input of the workflow caps it" is false for `golden-gen`: its only input is `n_candidates` (D/14:83, D/13:14), so no workflow input caps that spend. The bullet also leaves out the retrieval-ladder spend on the runner's `local` target (D/13:11). Fix: "`budget_usd` caps `eval-run` only; `golden-gen` has no spend cap", and add the ladder to the list.
2. **minor** `D/01-context-and-goals.md:45` (also `context/finadvisor/arch/architecture.md:27`). "picks one Kong route per model" and "Six routes, one per model" contradict F3: luna has two routes and the route is picked from the role. Fix: "picks the Kong route from the role" and "Six routes, each fixed to one model".

Note, not counted (predates this edit, same cause as D/10:31): `D/14-delivery-workflows.md:98` checks "`/readyz` 200 through the ALB", which a runner cannot reach behind the CloudFront prefix list.

---

# Verdict: PASS (0 blocking, 8 minor)

Step `arch-check`, attempt 1, 2026-12-25. Base commit 601b007. `A/` = `context/finadvisor/arch/`, `D/` = `A/deep-dive/`.
Vendor facts were not checked on the web: the record is the authority. No arch file was edited.

## Done-when items

| # | Result | Evidence (command or lines) |
|---|---|---|
| 1 ADRs | OK | `git diff 601b007 -- .../decision-logs.md`: the only `-` line is header line 3 (`040..053` to `040..057`). ADR-054..057 (A/decision-logs.md:7-113) have status, context, options, decision, dissent, harder later, trigger; spikes S-K1/S-E1/S-L1 are in the ADR they gate; attribution matches D29-D39. "**Amended 2026-12-24 (v3.1).**" is in 038, 040, 041, 043, 044, 045, 046, 048, 050, 051, 053 (also 035, 037). |
| 2 old names | OK, finding 7 | `grep -rniE` with both patterns over A/ without 00, plus a Python grouping of decision-logs hits by ADR with its superseded/amended mark. Live-text hits say removed, "was"/"replaces", compare with native citations, or list outside work. 07 and 04-2 hits sit under "(Superseded v2, GCP)", "v2 history" or "v2 / superseded" marks. |
| 3 agreement | OK, findings 2, 3 | Full read of architecture.md, diagram, 12, 04, 04-1, 07, 08, 13, 14, 06, 09, 10, 02, 05, 05-1, 11, 01, 03, 04-2. Six routes and plugins, model ids, 1024, 700 ms, citation schema, ~$0.002, spike ids, run-task sidecar agree. |
| 4 keys, /readyz | OK | 06:18, 09:77, 12:186-195 agree (`KONG_LLM_API_KEY`, no provider key check); 06:109, 08:57, 14:63 give the api no provider key. `grep -rn "KONG_LLM_API_KEY\|/readyz"`. |
| 5 Mermaid | OK, finding 6 | All 20 blocks in A/ rendered with `npx @mermaid-js/mermaid-cli@11 mmdc` (11.17.1): 20 OK, 0 errors. api to Kong to OpenAI/Ollama, Kong to Langfuse, run-task to sidecar to OpenAI are drawn (diagram section 2; 04-1 flows). |
| 6 marks, numbers | OK | Per-fact grep of UNCONFIRMED/ESTIMATE/ASSUMPTION; word-diff list of numbers in added text. Redone: 0.0001+0.0043+0.0040+0.0020 = 0.0104; refusal 0.0044+0.002 = 0.0064; 350x0.0104+150x0.002 = 3.94; 2600x512 = 1.33M, x0.02/M = 0.027; 400x2x0.002 = 1.6; 400x0.0104 = 4.16; 800/(8-1.57) = 124; 120x18k = 2.16M; stage p50 sum 1.57 s, p95 sum 3.87 s. No unsourced number, no lost mark. |
| 7 open items | OK | D/10:57-66 lists merged Voyage code, `main.py`, epics/tickets; both addendum risks are in D/10 (after 10.2) and D/02:16-18. Ollama judge is only a candidate (D/10:30); ADR-050, D/13:36, D/12:239 say the vendor is open. |
| 8 copy, links | OK | `diff` of the two decision-v3.1.md files: identical. Script over all relative links and anchors in A/: 306 links, 0 broken. |
| 9 paths | OK | `git status --porcelain --untracked-files=all` and `git diff --name-only 601b007`: only A/, library/research/r5/decision-v3.1.md and memory/. No other path. |
| 10 truncation | OK | `wc -l` and last bytes of every file: all end complete; code fences balanced; table column counts consistent; longest edited deep-dive is 239 lines (under 250). |
| 11 technical sense | OK, findings 1-5, 8 | No 16 KB limit on `/llm/*`, no direct OpenAI call, no provider key for the api. Gaps below. |

## Findings (all minor)

1. **minor** `D/13-evaluation-and-llmops.md:64` (also `D/04-components-and-responsibilities.md:17,36`, `D/06-interfaces-and-contracts.md:91,109`, `D/14-delivery-workflows.md:63`, `D/12-ai-system.md:186`). The worker calls a model for online sampling, but has no key and no allowance for it. Evidence: 13:64 "worker reads the redacted turn ... scores with the calibrated judge"; 04:17 "`/llm/*`, api and jobs only"; the key lists name only `api`, jobs and `kong`. A builder gets 401 from `key-auth`. Fix: give `worker` `KONG_LLM_BASE_URL` and `KONG_LLM_API_KEY` in 06.6, 12.10 and 14.4, and write "api, worker and jobs" at 04:17.

2. **minor** `D/13-evaluation-and-llmops.md:16`. The judge is called an "(aux call)", but `/llm/aux` serves only luna (D/06 route table; D/12:61 says `ai-proxy` answers 400 for another model). Calibration is sol (13:34) and the fallback online judge is terra. Fix: replace "(aux call)" with "luna on `/llm/aux`, terra on `/llm/answer`, sol on `/llm/offline`".

3. **minor** `D/12-ai-system.md:15` and `D/04-components-and-responsibilities.md:31` (also sheet section 5). "picks the Kong route from the model" cannot work: `gpt-6-luna` is served by both `/llm/degrade` and `/llm/aux`, and `DEGRADE_MODEL` = `AUX_MODEL`. Fix: "picks the route from the role (answer, degrade, aux, offline, local, embeddings)".

4. **minor** `D/14-delivery-workflows.md:82` and `:107`. Line 82 says `eval-run` models are called by an `eval-probe` run-task through its sidecar; line 107 says the runner starts its own Kong with `KONG_OFFLINE_ROUTE_ENABLED=true`. No file sets that flag for the eval-probe sidecar (default `false`, D/12:193), so `judge-calib` (sol, `/llm/offline`, "local and eval-run only") would get 404 there. Fix: state which calls come from the sidecar and which from the runner, and set the flag in the eval-probe task definition (14:59) if it runs the judge.

5. **minor** `D/14-delivery-workflows.md:105`. It says TBD how the `/llm/answer`-through-the-ALB test can reach an ALB that accepts only the CloudFront prefix list, yet 14:81, D/12.13 and D/08 done-checks require that test. The open question is not in `D/10-open-questions.md`. Fix: add it to 10 (for example: assert the ALB listener rules in CI, or send the test through CloudFront and check it never reaches Kong).

6. **minor** `A/architecture-diagram.md:110`. `O-->>A: scores via kong` draws OpenAI answering the api directly, against D29. Fix: `O-->>K: scores` then `K-->>A: scores, keep top 6 (700 ms, else RRF order)`.

7. **minor** `A/decision-logs.md:1131-1144` (ADR-016). No superseded or v3.1 note, so by line 3 ("where marked superseded, ADR-040..057 rule") it still reads as live: Haiku 5.5 through the Batch API. D36 changes it (luna prefix, arm A3). Not in the record's ADR list, and the gap predates this edit for v3. Fix: append "**Amended 2026-12-24 (v3.1).** Superseded in part by ADR-050, ADR-055, ADR-056: the prefix is by `gpt-6-luna`, no Batch."

8. **minor, predates this edit** `D/06-interfaces-and-contracts.md:65-73`. "Kong returns 404 for any path not listed", and the edge routes list only `/v1/*`; `/healthz` (ALB health check through Kong, 06:17) and `/readyz` (14 done-check) have no route. Same text at 601b007 (line 60). Fix: add `/healthz` and `/readyz` to the edge route table.

## Not counted

- Hidden assumption: rerank and embedding clients are separate from `llm_gateway` (D/12:17), while the ledger is written "by `llm_gateway`" (D/09:70). Who writes their spend to `llm_ledger` is implicit; the shape predates v3.1.
- Most dangerous problem: finding 1 (a container that must call a model has no key on any secret list).
