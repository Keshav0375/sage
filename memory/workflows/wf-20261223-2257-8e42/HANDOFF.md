# Handoff: FinAdvisor E1, workflow wf-20261223-2257-8e42 (written 2026-12-24 14:05, updated until the old chat says it stopped)

## Start in the new chat
1. Make sure that the old chat "E1 epic for FinAdvisor" does not run any more (ListAgents). Two chats must not work on E1 at the same time.
2. mcp__boss__status {resume: "wf-20261223-2257-8e42"}. Read rules.md and parallel.md in this folder; parallel.md wins.
3. Read the truth from GitHub and git, not from this file: `gh pr list -R Keshav0375/FinAdvisor --state all --base master`, `git worktree list` in /Users/keshav/Projects/FinAdvisor, and the reports in context/.runtime/builder/finadvisor/<ticket>/ (a report counts only if its sha is the HEAD of the branch).
4. A claim.json of the old chat can block builder agents for up to 2 hours. If the old chat is stopped, its claims are void: set `expires` to 0 in context/.runtime/builder/finadvisor/<ticket>/claim.json.
5. Agents of the old chat cannot be resumed. Use a fresh boss:executor for each ticket.

6. New limits: sage PR #42 (feat/five-level-depth: policy version 7, 120 usd and 200 agents per chat, depth 5, boss:executor is a scope that spawns coordinators, each brief needs model, effort, goal and done-when). It is merged on sage main (2026-12-24). Pull it into /Users/keshav/Projects/sage only after the old chat says SAFE TO SWITCH, then reload the plugins or restart the chat, so that the new rules are active. If context/policy.json still says version 3 or 5, tell Keshav. With version 7, the caps and agent roles in rules.md and parallel.md are old: policy.json wins. The product decisions in them stay valid.

## State (updated 2026-12-24, after T5)
- Merged, each GREEN by a separate verifier: T1 #460, T12 #461, T2 #462 (a792848f008c64d77), T3 #463 (a506fd5e731cbb180), T4 #464 (a0431ac405be071ad), T8 #465 (a9f1acaa79fbfe72b), T6 #466 (a284568095a3e696e), T5 #467 (aedbe74d1154dfc72, master 67267b0).
- T11: PR #468 at 59ab954, GREEN (a727f3788870ec1dd). See the last line of this section for the merge.
- T9: 78931de, all six reports fresh. See the last line of this section for the merge.
- T8: issue #409 stays OPEN on purpose (criterion 3 waits for E5-T3), board card "Dev complete". board_set.py does not know "Dev complete": a board sync can move the card back.
- Not started: T7 and T10. T5 and T6 are on master, so both can start at the same time. T10: fa_worker needs SELECT (gen, status) on embedding_generations, see rules.md. T7: must score every passage, or the gate refuses each query. Read embed.md, retriever.md, gate.md, cache.md, cells.md first.
- Steps retrieval, rank-cache and gen-gate were replaced by one step per ticket: mark them skipped.
- Then: step epic-review (boss:reviewer, exit criteria in epic.md at the head of master), then step close.
- TAKEOVER 2026-12-24 14:26, by Keshav: the chat "Epic work continuation" (or its restart) owns ALL remaining E1 work. The chats "E1 epic for FinAdvisor" and "FinAdvisor epic E1 workflow" must do nothing more on E1.
  - sage main is at eaac894 and context/policy.json is version 7 (depth 5, 120 usd, 200 agents). Spawns need the new plugin code: start or restart the chat after the pull. The agent caps and roles in rules.md and parallel.md are old.
  - T11: PR #468 MERGED as bf36e08, GREEN by a727f3788870ec1dd. Still to do: step t11 done, ticket file, issue #386, board card, cells.md (not written).
  - T9: no verdict, no PR, not pushed. Branch at 78931de, clean, checked out in the main clone; six reports have this sha. Repeat the trial merge with bf36e08 and run the unit and postgres tests on the merged tree, then start a FRESH verifier.
  - FINAL: the old chat stopped all its agents (SAFE TO SWITCH received). Its claims on T9 and T11 are void (expires 0). Next: T11 records, T9 verify and PR, T7 and T10 in parallel, epic-review, close.

## Known traps
- The plugin starts builder:verifier only when the MAIN clone is on the ticket's branch: detach the worktree, check the branch out in the main clone, verify, ship, next ticket ("Verify turn" in parallel.md).
- GitHub merges a PR by itself on green CI: open it only after GREEN.
- An agent has 3 usd and a fixed time limit from its first spawn; a resume does not reset it.
- workflow.json misses some agents that started at the same moment, so the cost it shows is too low.
- A guard refuses recursive and forced deletes.

## Decisions of Keshav
- 2026-12-24: agents up to 200, more parallel agents, 90 usd for the workflow (Keshav raised the limits: read context/policy.json). CLAUDE.md line 26 of FinAdvisor to PostgreSQL 17 (it is in T11). E1 first; E2 only after Keshav sees the result and the cost of E1.

## For the close step
- Arch corrections listed in rules.md, plus arch-check.md of T4, T8 and T11. Addendum lines S-V1 and S-C2 in decision-logs.md must reach sage main.
- Open list: real Voyage key (latency unmeasured), real Cognito pool, real RDS role bootstrap (E7), immutable custom:role (E7), fa_worker INSERT rights (E4), seed policy for fa_owner (E4), empty valid_range accepted in 0002, check_image.sh fails 9 tests also on master, E5-T3 format adapter for fit_gate.py, no floor on refusals in fit_gate --check, LOW_CONFIDENCE mapping (E2-T4), the answer cache key has no conversation history, so E2-T4 may use the cache only for a turn without history, small T4 suggestions (JWKS wait about 10 s, unknown kid gives 401 while JWKS is down, lookup DB error gives 500).
- Remove the worktrees (`git worktree remove`) and put the main clone on master.
- The boss plugin should look at the ticket's worktree in headOf (plugins/boss/hooks/project.ts), as a sage PR.

- From T5: the retriever (T6) must also catch EmbedDimMismatch and use text search only; callers must apply Presidio and llm_egress_ack; cache delete is missing; arch 11 lacks httpx, boto3, moto; arch 12.2 stage 5 retry count differs from the ticket; arch 12.10 lacks VOYAGE_*, EMBED_*, S3 keys. Needs its own ticket: compose with docker-compose.override.yml fails with "invalid choice: 'uvicorn'".
- From T11: new_id() defaults to the constant use1-a, not HOME_CELL; `cryptography` is only a transitive dependency; arch 07:73 mentions a cell hint that the 421 does not send; arch 07, 08 and 05-1 say no DB read before the 421, but the ticket allows the tenant lookup.
- Stopped test container t11v-verify-pg is left from T11.

## Open decisions from E1-T6 (for the designer or Keshav, before E2 uses the retriever)
- FTS: websearch_to_tsquery needs ALL words, so a long question gets few or no text hits, and the FTS-only fallback (Voyage down) is weak. Decide: OR query, or keyword extraction. Measure on the golden set.
- Public chunks follow the caller's active_embed_gen: a tenant that flips before the public tenant has that generation loses public passages. E1-T10 must guard `activate` against this.
- doc_version = version_last_id can cite a version later than as_of. E2 citations must decide this.
- API tickets: limit the query length; do not log driver exception text; map a double timeout to 503.

## Note on compose tests
- `up` in the compose check has no --build: a reused project name can run an old migrate image after a rebase. Build first or use a new project name.

## Update 2026-12-24, chat "E1"
- T11 #468, T9 #469 (afd7d2f92b1fd5029) and T7 #470 (ad733ff9ac9a830b0) are merged and recorded. T10 is in its fix round; then verify turn, epic-review, close.
- For the close step, from T9: E2-T4 must use the cache only for a turn without history; arch gaps: history and key, `put` signature, ADR-048 says one corpus_epoch. board_set.py maps done to "Done", but board #7 has "Closed".
- For the close step, from T7: the gate answers with reason DEGRADED and no score check while Voyage is down (gate.py:78); children of one parent can fill several of the 6 places; RERANK_TOP_N is missing from arch 12.10; a score outside 0..1 is accepted; real reply shape and latency UNVERIFIED.
- Extra worktree to remove at close: scratchpad/t9-merged-a2 of session 253091863168.
- T10 #471 merged as 64156f7 (aa09ce313850c7d34). All 12 tickets are merged. The step epic-review runs in .worktrees/E1-review at 9fa3233. After it: close.
- For the close step, from T10: arch 5.3/5.14 "only migrations write rows" against the owner step owner_sql; arch 5.4 lacks the fa_worker SELECT (gen, model_id, dim, status); retire sees only own and public tenants; activate accepts a partial build; rollback has no order guard; no test proves that activate is one transaction; check_compose.sh does not rebuild stale images.
- 2026-12-24, close: #472 merged (2f68949, verifier a66bb65e514164bd5). close-check.md by a3ff21577539544c4: 5 of 6 items PASS. Item 4: .github/scripts/epic_flow.py keeps epic #356 "In progress" while #409 is open. The boss reopened #356 and asked Keshav: move #409 from E1 to E5? Yes: change its parent to the E5 epic, epic-flow then closes #356 and starts #355; set epic.md of E1 to done; re-check item 4; step close done; workflow_complete.
