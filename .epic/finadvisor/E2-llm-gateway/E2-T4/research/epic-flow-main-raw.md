# E2-T4 epic-flow on main (2026-12-30, read-only; no fetch run)

Heads: origin/main 9095f7d9d902a946cfda16c8b19e2fe1f04f35d1 (equals GitHub refs/heads/main); origin/master 38894fe8bfc654de907f5b7068d45f0e9ec55e71 (equals GitHub refs/heads/master). `gh api repos/Keshav0375/FinAdvisor --jq .default_branch` -> `main`.

## Q1. epic_flow.py and epic-flow.yml on main
answer: Both files exist on main. epic_flow.py is identical on main and master. epic-flow.yml differs in one line, the checkout action pin. Local origin/main matches GitHub.
evidence: .github/scripts/epic_flow.py:20 (origin/main) "ORDER = [1, 356, 355, 361, 357, 358, 359, 354, 360]  # E0 to E8"
evidence: .github/scripts/epic_flow.py:19 "# Epic issue numbers in work order."
evidence: `git diff origin/main origin/master -- .github/scripts/epic_flow.py .github/workflows/epic-flow.yml` (whole output):
```
diff --git a/.github/workflows/epic-flow.yml b/.github/workflows/epic-flow.yml
index e0c57f7..c95f19f 100644
--- a/.github/workflows/epic-flow.yml
+++ b/.github/workflows/epic-flow.yml
@@ -22,7 +22,7 @@ jobs:
     runs-on: ubuntu-latest
     timeout-minutes: 5
     steps:
-      - uses: actions/checkout@v4
+      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683 # v4.2.2
       - name: Move the active epic
         env:
           # GITHUB_TOKEN cannot write user-owned projects; needs a PAT with project + repo scopes.
```
Blob SHAs, `git rev-parse origin/<b>:<f>` vs `gh api "repos/Keshav0375/FinAdvisor/contents/<f>?ref=<b>" --jq .sha` (local = GitHub in all four):
- epic_flow.py: main 7b356572c55d93fad487320d42ec5db1c3a4da79, master 7b356572c55d93fad487320d42ec5db1c3a4da79
- epic-flow.yml: main e0c57f772007b0b4a5158ce45a751059ae0c0136, master c95f19fd8b72507f60f679e408cc675442096a4e

Related lines on main:
- epic-flow.yml "on: issues: types: [closed, reopened]"; "pull_request: ... branches: [master]; types: [opened, reopened, edited, closed]"; "workflow_dispatch:"
- epic_flow.py:49 `ISSUE_REF = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?)\s+#(\d+)", re.I)`
- epic_flow.py:51 `TICKET_KEY = re.compile(r"\bFin-E\d+T\d{2}\b")`

## Q2. Open PRs and issue references
answer: There are no open PRs, so there are no matches.
evidence: `gh pr list -R Keshav0375/FinAdvisor --state open --json number,title,body,baseRefName,headRefName,isDraft` -> "[]"

## Q3. Issue 514
answer: OPEN, labels `ticket` and `story`, project "FinAdvisor" status `Ready`.
evidence: `gh issue view 514 -R Keshav0375/FinAdvisor --json state,labels,projectItems` -> "state":"OPEN"; labels "ticket" (empty description), "story" ("Coding work"); "projectItems":[{"status":{"optionId":"f2303532","name":"Ready"},"title":"FinAdvisor"}]

## Not found
- Open PRs: none returned by the `gh pr list` command above.
