# E2-T4 epic-flow board raw facts (run 2026-12-30, read-only)

Method: the SDE hook (factory/sde/hooks/guard.py, gh_api_write) rejects any `gh api` call with -f/-F and no GET method, so `gh api graphql` queries could not run. Nothing was worked around. Used instead: REST GET (`gh api <path>`), `gh project view/field-list/item-list`, `gh issue view`, `gh run list/view`, and an unauthenticated `curl` of the public project page. Nothing on GitHub was changed. Raw JSON: /private/tmp/claude-501/s/498598513722/scratchpad/q

## Q1. Issue 525
answer: Exists. "[E9] End-to-end demo", open, label `epic`, no parent, 11 sub-issues (0 closed). It is an item of project #7: item id `PVTI_lAHOBTMg2M4BqpYOzhVtnhc`, Status Ready, Level Epic, Epic E9 End-to-end demo, no Ticket type.
evidence: `gh api repos/Keshav0375/FinAdvisor/issues/525`, `.../525/parent` (404 "No parent issue found"), `gh issue view 525 -R Keshav0375/FinAdvisor --json projectItems` ("title":"FinAdvisor", status "Ready"), `gh project item-list 7 --owner Keshav0375 --format json -L 1000`
sub-issues in order (`gh api "repos/Keshav0375/FinAdvisor/issues/525/sub_issues?per_page=100"`):
```
526 open [ticket,story] [Fin-E9T01] Run the full stack locally: all tests, coverage and Playwright with real OpenAI
436 open [ticket,story] [Fin-E9T02] Bring up the demo on AWS, run the smoke test, destroy, prove nothing is left
527 open [ticket,story] [Fin-E9T03] Check traces, metrics, logs, alarms, budgets and drift on the live demo
528 open [ticket,story] [Fin-E9T04] Run the full evaluation and the release gate on the live demo
529 open [ticket,story] [Fin-E9T05] Run the demo drills: rollback, reindex, erasure, TTL reaper
530 open [ticket,story] [Fin-E9T06] Record the end-to-end demo: login, cited answer, refusal, trace, deploy, rollback
506 open [ticket,story] [Fin-E9T07] Production, paid: first deploy from the runbook
531 open [ticket,story] [Fin-E9T08] Production, paid: domain cutover and edge tests
532 open [ticket,story] [Fin-E9T09] Production, paid: restore drill
533 open [ticket,story] [Fin-E9T10] Production, paid: load test
511 open [ticket,story] [Fin-E9T11] Production, paid: rollback drill
```

## Q2. Fields and views
answer: 25 fields. `Ticket type` exists (options exactly `Spike`, `Story`, `Bug`). Views visible: `Ticket board` (#27, board, filter `level:Task parent-issue:"Keshav0375/FinAdvisor#355"`) and `Epic board` (#28, board, filter `level:Epic`).
evidence: `gh project field-list 7 --owner Keshav0375 --format json -L 100`; `curl https://github.com/users/Keshav0375/projects/7` (script id `memex-views`). `gh project view 7`: public true, items 161, fields 25.
```
Title
Assignees
Status (single select): Ready | In progress | Dev complete | In review | Closed
Labels
Linked pull requests
Milestone
Repository
Reviewers
Parent issue
Sub-issues progress
Created
Updated
Closed
Priority (single select): P0 | P1 | P2
Size (single select): XS | S | M | L | XL
Estimate (ProjectV2Field)
Iteration (ProjectV2IterationField)
Start date
Target date
Level (single select): Epic | Phase | Task
Epic (single select): E0 Foundation | E1 RAG core | E2 LLM gateway and answer workflow | E3 SPA | E4 Data platform | E5 Evaluation and LLMOps | E6 Safety | E7 Infrastructure and delivery | E8 Observability and production | E9 End-to-end demo
Phase (single select): Phase 0 Spikes | Phase 1 Walking skeleton | Phase 2 Quality core | Phase 3 LLMOps loop | Phase 4 Data platform | Phase 5 Production | Demo
Task ID (ProjectV2Field)
Lane (single select): L-FOUND | L-INFRA | L-GATEWAY | L-RAG | L-DATA | L-EVAL | L-SAFE | L-OBS | L-UI | L-DEMO
Ticket type (single select): Spike | Story | Bug
```

## Q3. All items
answer: 161 items, all Issues from Keshav0375/FinAdvisor (0 DraftIssue, 0 PullRequest, 0 null, 0 other repo, 0 duplicate numbers) = 151 tickets + 10 epics. Tickets: 120 open, 31 closed. Empty `Ticket type`: 1 (#377, closed, label `ticket` only, so group "none"). Set: Story 141, Spike 9, Bug 0; 0 disagree with labels. 0 tickets without parent, 0 nested. 0 empty Status.
evidence: `gh project item-list 7 --owner Keshav0375 --format json -L 1000` joined (python3 -I, a.py) with `gh api "repos/Keshav0375/FinAdvisor/issues?state=all&per_page=100" --paginate` (472 issues, 128 open; state, labels, parent_issue_url). Output of a.py:
```
issues in repo 472 open 128
content types Counter({'Issue': 161})
repos Counter({'Keshav0375/FinAdvisor': 161})
dup numbers []
tickets 151 Counter({'open': 120, 'closed': 31}) empty 1
empty by group/state [(('none', 'closed'), 1)]
all by group/state [(('none', 'closed'), 1), (('spike', 'closed'), 4), (('spike', 'open'), 5), (('story', 'closed'), 26), (('story', 'open'), 115)]
set Counter({'Story': 141, 'Spike': 9})
disagree []
none/multi [(377, ['ticket'], 'closed')]
no parent []
nested/other parent []
EPICS
1 [E0] Foundation item True closed Closed ['epic'] tt None parent None
356 [E1] RAG core: schema, RLS, identity, retrieval, gate, cache item True closed Closed ['epic'] tt None parent None
355 [E2] LLM gateway and answer workflow item True open In progress ['epic'] tt None parent None
361 [E3] Frontend: React app, separate from the backend item True open Ready ['epic'] tt None parent None
357 [E4] Data platform item True open Ready ['epic'] tt None parent None
358 [E5] Evaluation and LLMOps (L-EVAL) item True open Ready ['epic'] tt None parent None
359 [E6] Safety: verifiers, guards and safety eval sets item True open Ready ['epic'] tt None parent None
354 [E7] Infrastructure and delivery item True open Ready ['epic'] tt None parent None
360 [E8] Observability and production item True open Ready ['epic'] tt None parent None
525 [E9] End-to-end demo item True open Ready ['epic'] tt None parent None
empty status []
status x state [(('Closed', 'closed'), 33), (('Dev complete', 'open'), 1), (('In progress', 'open'), 2), (('Ready', 'open'), 125)]
epic 1 kids 16 closed 16 on board 16
epic 356 kids 11 closed 11 on board 11
epic 355 kids 18 closed 4 on board 18
epic 361 kids 13 closed 0 on board 13
epic 357 kids 11 closed 0 on board 11
epic 358 kids 14 closed 0 on board 14
epic 359 kids 7 closed 0 on board 7
epic 354 kids 25 closed 0 on board 25
epic 360 kids 25 closed 0 on board 25
epic 525 kids 11 closed 0 on board 11
== extra
not on board count 311 Counter({'closed': 311}) titled E* removed/no parent 14
377 [Removed] Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false 355 closed
odd status [(409, 'Dev complete', 'open'), (355, 'In progress', 'open'), (374, 'In progress', 'open')]
```
Note: 311 repo issues are not on the board; all 311 are closed.

## Q4. Active epic
answer: #355 (E2) is the active epic: #1 (16/16) and #356 (11/11) are fully closed, #355 has 4/18 closed. Its two spikes (#473 closed, #374 open) come before all non-spikes. #525 has 0/11 closed, all `story`, no spikes. The `Ticket board` filter points at #355.
evidence: `gh api "repos/Keshav0375/FinAdvisor/issues/355/sub_issues?per_page=100"`
```
473 closed [ticket,spike] [Fin-E2T01] Spike S-K1: Kong 3.9.5 model egress without a licence
374 open [ticket,spike] [Fin-E2T02] Spikes S-L1 and S-E1: answer, embed and rerank through Kong
513 closed [ticket,story] [Fin-E2T03] Split CI into backend, security and compose workflows with gates
514 open [ticket,story] [Fin-E2T04] Add the coverage gate and E9 to the epic order
474 open [ticket,story] [Fin-E2T05] Add Kong model egress routes /llm/* to the compose stack
375 open [ticket,story] [Fin-E2T06] llm_gateway v0: frozen types and OpenAI adapter through Kong
382 open [ticket,story] [Fin-E2T07] Cost meter, llm_ledger appends and OpenAI replay cassettes
475 open [ticket,story] [Fin-E2T08] Replace Voyage embeddings with OpenAI embeddings through Kong
476 open [ticket,story] [Fin-E2T09] Replace Voyage rerank with luna scoring through Kong
481 closed [ticket,story] [Fin-E2T10] Add Valkey to compose and CI, and move the answer cache to it
390 open [ticket,story] [Fin-E2T11] Build the answer workflow and SSE mapper with the eight events
376 open [ticket,story] [Fin-E2T12] Circuit breaker, terra to luna to retrieval-only, concurrency slot
383 open [ticket,story] [Fin-E2T13] Per-tenant monthly budgets and ledger export
482 open [ticket,story] [Fin-E2T14] Limit requests per user and tenant in the api
378 open [ticket,story] [Fin-E2T15] Add the langfuse-tracer Kong plugin for one generation per model call
483 open [ticket,story] [Fin-E2T16] Add the api edge middleware: header strip, body limit, fuse, request id
515 open [ticket,story] [Fin-E2T17] Add the api routes for conversations and feedback
377 closed [ticket] [Removed] Replace Bedrock stub: Ollama /llm/local, OLLAMA_ENABLED=false
```

## Q5. Workflow runs and timing
answer: Last 10 epic-flow runs all succeeded, 14 to 44 s (startedAt to updatedAt). In run 52745146870 step "Move the active epic" took 5 s (11:58:44Z to 11:58:49Z); job 11:58:40Z to 11:58:51Z (11 s). One REST page of 100 items: 1.05, 1.13, 1.09 s. `gh project item-list -L 100`: 3.30, 3.00, 3.36 s. The GraphQL items(first:100) query was NOT timed (hook).
evidence: `gh run list -R Keshav0375/FinAdvisor --workflow epic-flow.yml --limit 10 --json databaseId,event,status,conclusion,createdAt,startedAt,updatedAt,headBranch`; `gh run view 52745146870 -R Keshav0375/FinAdvisor --json jobs`; `/usr/bin/time -p gh api "users/Keshav0375/projectsV2/7/items?per_page=100"` x3; `/usr/bin/time -p gh project item-list 7 --owner Keshav0375 --format json -L 100` x3
| run id | event | branch | createdAt | seconds |
|---|---|---|---|---|
| 52745146870 | issues | main | 2026-12-30T11:58:08Z | 44 |
| 52745144112 | pull_request | feat/E2-T10-valkey-and-answer-cache-move | 2026-12-30T11:58:07Z | 16 |
| 52744593289 | pull_request | feat/E2-T10-valkey-and-answer-cache-move | 2026-12-30T11:54:29Z | 16 |
| 52740841587 | issues | main | 2026-12-30T11:30:30Z | 26 |
| 52740814851 | pull_request | spike/E2-T1-spike-s-k1-kong-model-egress | 2026-12-30T11:30:20Z | 17 |
| 52740119835 | pull_request | spike/E2-T1-spike-s-k1-kong-model-egress | 2026-12-30T11:25:47Z | 15 |
| 52733331503 | issues | main | 2026-12-30T10:43:22Z | 32 |
| 52733305168 | pull_request | feat/E2-T3-split-ci-workflows-and-gates | 2026-12-30T10:43:12Z | 28 |
| 52732662470 | pull_request | feat/E2-T3-split-ci-workflows-and-gates | 2026-12-30T10:39:10Z | 14 |
| 52159321169 | issues | main | 2026-12-27T19:24:26Z | 16 |

## Q6. Visibility and scopes
answer: The repo is PUBLIC (default branch main); project #7 is also public. Local gh (2.102.0) token scopes: `gist`, `project`, `read:org`, `repo`, `workflow`.
evidence: `gh repo view Keshav0375/FinAdvisor --json visibility,isPrivate,defaultBranchRef` ("visibility":"PUBLIC"); `gh auth status`

## Not found
- Views through the API: `gh api users/Keshav0375/projectsV2/7/views` returned 404. Views come from the public page read without auth; a view hidden from anonymous readers would not show (none known).
- Any `gh api graphql` result: not run (hook). So GraphQL-only values (items(first:100) timing, `views(first:50)` as the script sees them, issue 525 projectItems node ids from the issue side) are not verified.
- Archived project items: not queried separately.
