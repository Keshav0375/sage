# frontend-arch, part B

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| text | a5885553eb5073c24 (sonnet) | edits-cicd.md 1-5 | arch text files | each item once | done |
| diagram | a5731709d9353742f (sonnet) | edits-cicd.md 5-6 | diagrams/main-15, architecture-diagram.md | PNG clean, section 15 | done |
| links | a5885553eb5073c24 | links.py | arch/ | 0 broken in arch/ | running |

Checks: coordinator looked at main-15.png and grepped old names (only map table and old ADR text left). Skeptic: the caller.
