# P2a split script (dry run only)

| step | worker | inputs | output | done-when | state |
|---|---|---|---|---|---|
| 1 map check | researcher:skeptic aedc7778305c1d813 | split-map.md, ticket-split.md | reply | PASS or mistakes | done (PASS) |
| 2-3 script + dry run | general-purpose sonnet ad8569c184f007087 | brief | apply_split_map.py | asserts OK on a copy | done |
| 4 copy check | researcher:skeptic | copy vs original | reply | PASS | running |
| real run | ad8569c184f007087 (resumed by scope) | after ticket edits finish | C/ | asserts OK | todo |
