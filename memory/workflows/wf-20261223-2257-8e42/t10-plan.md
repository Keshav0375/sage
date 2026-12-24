# E1-T10 plan (coordinator)
R = context/.runtime/builder/finadvisor/E1-T10

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| A build | builder:editor sonnet/medium | ticket, arch 05 and 05-1, W notes, boss decisions | W/generations.md + commit in TREE | 5 tests proven by mutation; unit+integration+ruff+mypy green; rebased; issue #388 in progress | running |
| B1 tests | builder:runner haiku/low | TREE HEAD | R/tests.md | full suite, coverage, ruff, mypy on HEAD | todo |
| B2 review | builder:code-reviewer sonnet/medium | diff, ticket, arch | R/review-{compat,standards,design}.md | sha + status lines | todo |
| B3 security | builder:security-reviewer sonnet/medium | diff, rulings | R/security.md | sha + status | todo |
| B4 arch | builder:warden sonnet/low | diff, rulings | R/arch-check.md | sha + status | todo |
| C fix | builder:editor mode=fix (only if blocking/should-fix, once) | reports | new HEAD + six reports | no open finding | todo |
