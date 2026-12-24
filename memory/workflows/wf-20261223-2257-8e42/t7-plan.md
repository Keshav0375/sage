# E1-T7 coordinator plan
| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 build | builder:editor (sonnet, medium) | ticket, arch 12.2/12.10-12, T | commit on branch + T/../W/rerank.md | 5 tests, mutation shown, suites pass, rebased | running |
| 2a tests + issue #391 | builder:runner | T | R/tests.md | full suites, coverage, timeout test x10, one comment | todo |
| 2b review | builder:code-reviewer | diff, ticket | R/review-{compat,standards,design}.md | verdicts | todo |
| 2c security | builder:security-reviewer | diff | R/security.md | verdict | todo |
| 2d arch | builder:warden | diff, arch | R/arch-check.md | verdict | todo |
| 3 fix round (max 1) | editor one model up, then 4 fresh checkers | findings | same | no blocking/should-fix | todo |
