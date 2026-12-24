# Rules for every step of this workflow (FinAdvisor E1)

READ parallel.md TOO. It wins over this file: worktrees and parallel tickets are now the rule.

Authority: Keshav asked on 2026-12-23 for E1 to be completed end to end. Sage may merge FinAdvisor PRs and update board #7.

## Repo
- Clone: /Users/keshav/Projects/FinAdvisor. Base branch: `master` (NOT `main`, although `main` is the GitHub default). Start each branch from a fresh `origin/master`.
- Edit in the clone itself. No worktrees. One ticket and one working branch at a time; tickets in a step run in the order given, never in parallel.
- PR base `master`. Title `[Fin-E1T{XX}] summary`, two-digit number (E1-T1 is Fin-E1T01). The PR links the ticket issue.
- Auto-merge squash after the verifier says GREEN and all required checks are green. Never merge on red CI; fix the cause. No force push. Delete the remote branch on merge. A leftover local branch is harmless; do not fight the guard.
- No attribution lines in commits or PR bodies.
- Never edit migration `0001`. Never print, log or commit a value from `.env`.

## Source of truth
Ticket files: /Users/keshav/Projects/sage/context/finadvisor/epic/E1-rag-core/tickets/. Arch: /Users/keshav/Projects/sage/context/finadvisor/arch/. Arch wins over ticket text on conflict; record the conflict in `open:`.
Ticket status goes through mcp__boss__ticket_update (or the brancher's GitHub flow). Board flow: Ready, In progress, Dev complete, In review, Closed.
ASSUMPTION items in tickets: take the ticket's stated default, and list it in the PR body.

## Missing accounts
No AWS account or CLI. `VOYAGE_API_KEY` in .env looks like a placeholder (test once; do not print it). Use a stand-in and mark the result UNVERIFIED with the reason. Never write an invented measurement or a stand-in number as if it were measured.

## Economy (caps: $90 and 60 agents for the whole epic, about 9 agents per two-ticket step)
- Per ticket: one editor (it reads the ticket and arch sections itself; use a fetcher only for M tickets that need it), one runner, checkers, one verifier.
- Checkers: S ticket, one code-reviewer (compat lens). M ticket, or any ticket that touches roles, RLS, auth, signatures or tenant data: code-reviewer (compat), security-reviewer and warden.
- Put all findings in ONE fix round. Re-run only the checkers that failed. The verifier runs once, on the final commit.
- A maker never verifies its own work. The verifier checks that each acceptance test exists, was run, and can fail.
- Every worker must deliver its report before it stops; a long test run goes in the foreground with a timeout.
- Follow ponytail: the smallest change that meets the ticket.

## Reply
At most 12 lines. Line 1 `DONE <paths>` or `FAILED <reason>`. Per ticket: PR number, merge commit, verifier agent id, tests run and passed. Then `open:` with each unmet or UNVERIFIED criterion.

## Added 2026-12-23 after the first hand-back
- The verifier hook needs six fresh reports for HEAD (tests, security, arch, review-compat, review-standards, review-design). For an S ticket, ONE code-reviewer writes all three lenses. Always run security-reviewer and warden too. This replaces the S-ticket line under Economy.
- At most 3 agents run in parallel.
- A child that is still running is not a failure. If the harness ends your run while a child works, line 1 is `WAITING <child id> <next action>`, not `FAILED`. You will be resumed; go on from the next action until the whole step is done.
- Token for E1-T4 (docs only, UNVERIFIED live): the ID token, with `token_use=id` and `aud`.

## Added 2026-12-23 after step spikes (18 of 60 agents used)
- Agent cap: at most 8 agents per step, including the executor. Spawn each worker type once per step and resume it with SendMessage for fix rounds and for the second ticket. One code-reviewer writes all three lenses on every ticket. A maker and its checker are never the same agent.
- Role source (decided by the boss from 08 8.2 item 3 "entitlements come from the DB"): the api takes tenant from the ID token `custom:tenant_id`, and role, tier and jurisdictions from `users`. `custom:role` in the token is never used to authorize.
- Embed timeout for E1-T5: a config knob with a stated default below the 350 ms stage-5 limit is wrong if it was never measured; use a knob for the query path, default 350 ms, on timeout raise `EmbedUnavailable` (FTS-only path). Document batches get a separate, longer knob. List both as ASSUMPTION in the PR.
- Board: a merged and verified ticket goes to Closed, issue closed.

## Arch corrections for the close step (decided by the boss 2026-12-23)
- 05 5.3: `turn_events` gains `user_id` (composite FK to users); 5.11 needs it.
- 05 5.4: `fa_worker` gains column SELECT on `tenants` (id, corpus_epoch, active_embed_gen) and `answer_cache` (tenant_id, cache_key, source_document_ids, expires_at). Still open for E4: its missing INSERT on quarantine_items, outbox, ingest_jobs and SELECT on erasure_ledger.
- 06 6.1 and 04-components: role comes from `users`, not from the token.
- 05-1 5.13: chunk identity gains `kind` and becomes partial, WHERE upper_inf(system_range).
- E7: `fa_owner` is NOCREATEROLE, so RDS needs a privileged step that creates the four roles.

## Scratch files and containers
- A guard refuses forced or recursive deletes. Delete nothing: use a new empty scratch directory for each run and leave the old one.
- Start test containers so that Docker removes them by itself when they stop. Stop only your own.

## Added 2026-12-24: time limits (replaces "spawn each worker type once per step")
- The time limit counts from the first spawn of an agent and a resume does not reset it: checkers 20 min, runner 30 min, editor 45 min. After the limit every tool call is refused, also the report.
- Spawn fresh workers and checkers for each ticket. Resume one only if it is well inside its limit. Aim for 7 agents per ticket.
- A checker writes its report file as soon as it has a verdict, before optional extra checks. Mutation runs: at most 10 minutes, the main constraints first.

## Added 2026-12-24: budget
- Every agent, the executor too, has a hard cap of 3 usd. One executor handles ONE ticket, from build to merge. Keep briefs short, read only report heads, and do not read whole arch files.
- If the harness ends your run while a child works, hand back in 2 lines: `WAITING <id>` and the next action. Do not repeat earlier findings.

## Added 2026-12-24: landing
- FinAdvisor turns on GitHub auto-merge (squash) by itself when a PR into master opens. Do not run `gh pr merge`. So open the PR only AFTER the verifier says GREEN. Then wait for CI in one worker, confirm MERGED, close the issue and the ticket.

## Added 2026-12-24 after E1-T3 (14 workers; the target is 7)
- Do not start checkers until the editor has run the full suite and a self-check of its tests (each acceptance test fails when its rule is removed).
- Collect the reports of ALL checkers first, then ONE fix round. Fix only blocking and should-fix findings. A suggestion goes to open and does not change the commit after the checks.
- E1-T10: fa_worker needs column SELECT on embedding_generations (gen, status) for its UPDATE; the arch gives it only UPDATE(status).
- Arch corrections for the close step also include: user lookup policy by idp_sub (E1-T4), RLS on tables without tenant_id, TEMPORARY revoke, worker SELECT on content tables, seed policy for fa_owner (open, E4), E7 needs for role creation on RDS (see the E1-T3 report).

## Approved by Keshav 2026-12-24
- Agent cap of the workflow: 120 (was 60). The $90 cap stays.
- FinAdvisor CLAUDE.md line 26: change "PostgreSQL 16" to "PostgreSQL 17", this one line only, in the E1-T11 PR.
