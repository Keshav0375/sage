# Publish rulings (step publish, set by the planner scope)

W = /Users/keshav/Projects/sage/memory/workflows/wf-20261225-1740-ee54
Repo Keshav0375/FinAdvisor, board #7 (owner Keshav0375). Old files = commit 4f3ab18.

publish-diff.md has 82 rows: 76 with an issue, 4 new tickets, and 2 (README.md, plan.md) that have
no issue and are never sent to GitHub.

## Rulings
1. **project_board.py is banned here.** It sets Status of every item from the files (todo becomes
   Backlog) and can rebuild the Phase and Epic options, which clears values. Use gh / GraphQL for
   single items. Never change field options, views or workflows.
2. **One deterministic script** `W/publish_v31.py` (Python stdlib + gh), with a dry run mode and safe to
   run again. No hand edits of issues. Bodies go through files, not the command line.
3. **Order.** (a) Copy publish-diff.md to `W/publish-diff-input.md` and work from the copy.
   (b) Save live title, body, state, labels, milestone, updatedAt of the 76 issues to `W/issues-before.json`;
   if the file exists, never overwrite it. (c) Work out the render rule: render(old file) must equal the
   live body. (d) Dry run. (e) Create the 4 new issues in the order T9, T10, T11, T12, so numbers exist.
   (f) Render and update the 76. (g) Board fields. (h) Write-back.
4. **Text a person added.** For each of the 76, compare the live body in issues-before.json with
   render(old file). Equal after line-ending and trailing-space normalization: overwrite. Not equal: look at
   the difference. If it comes from the renderer or an older file version in git history, overwrite and
   log it. If a person added it (notes, ticked boxes, new links), do NOT overwrite: put it in the skip list
   with the difference. If in doubt, skip. A title that is not the old rendered title gets the same rule.
5. **New issues.** Search all states for `Fin-E2T09` to `Fin-E2T12` and for the titles before each create.
   Copy labels, milestone and assignee use from open sibling E2 tickets (#374 to #378). Link as
   sub-issue of #355. Write number, id, node_id, url into the ticket frontmatter `issue` line at once,
   in the same JSON shape as E2-T2.
6. **Board.** Adding a sub-issue can add the board item automatically, and an automation can set its Status
   later. Add the item (idempotent), wait about 20 s, then set Status Ready and the same fields as the
   siblings (Priority, Size, Estimate, Level Task, Phase, Epic, Task ID, any other field they fill), wait
   and read Status again. Priority: a spike is one level higher than its siblings (E2-T9), as E2-T1 has now.
   For existing items never send a Status mutation; change only Size and Estimate, and only where the file size
   differs between 4f3ab18 and now (estimate S 2, M 3, L 5).
7. **References.** If the live form writes dependencies as issue numbers, use the 4 new numbers too.
8. **Write-back.** Only the `issue` line of the 4 ticket files (and README.md or plan.md only if sibling
   tickets have their issue number there). No other content change. Then run `check_plan.py --write` to refresh
   publish-diff.md, and confirm that plan.md is byte-equal to before.
9. **Safety.** No close, reopen, delete, comment. Nothing in /Users/keshav/Projects/FinAdvisor. 1 to 2 s between
   writes; on a secondary rate limit stop, wait (60 s and up), continue. Before the first write, scan every
   rendered body and title for email addresses, key-like strings and attribution lines; a hit stops that row.
   The placeholder names in tickets (for example `demo-openai-api-key`) are not secrets.
