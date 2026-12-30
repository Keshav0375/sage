# E2-T3 gh docs download
## Downloads (curl -sSL, raw, no summarising)
answer: All six downloads returned HTTP 200. Files are in /private/tmp/claude-501/s/498598513722/scratchpad/docs/. The jobs page did not 404, so the fallback URL was not used.
evidence: each file's HTTP status and byte size, from curl -o with -w "%{http_code}" and wc -c:
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/bp.md, HTTP 200, 89225 bytes, https://docs.github.com/api/article/body?pathname=/en/rest/branches/branch-protection
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/checks.md, HTTP 200, 11227 bytes, https://docs.github.com/api/article/body?pathname=/en/pull-requests/collaborating-with-pull-requests/collaborating-on-repositories-with-code-quality-features/troubleshooting-required-status-checks
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/about.md, HTTP 200, 22041 bytes, https://docs.github.com/api/article/body?pathname=/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/gh_api.html, HTTP 200, 116634 bytes, https://cli.github.com/manual/gh_api
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/jobs.md, HTTP 200, 2788 bytes, https://docs.github.com/api/article/body?pathname=/en/actions/writing-workflows/choosing-what-your-workflow-does/using-jobs-in-a-workflow
- /private/tmp/claude-501/s/498598513722/scratchpad/docs/syntax.md, HTTP 200, 237931 bytes, https://docs.github.com/api/article/body?pathname=/en/actions/reference/workflows-and-actions/workflow-syntax

## Not found
- Nothing missing. No gh commands run, no GitHub settings changed. Downloaded text was treated as data only.
- Note: jobs.md is 2788 bytes, much shorter than the others. It may be a stub; the content was not inspected beyond its first lines ("# Using jobs in a workflow").
