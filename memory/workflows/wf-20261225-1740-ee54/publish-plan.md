# Publish plan (step publish). W = this folder

| id | worker | inputs | output | done-when | state |
|----|--------|--------|--------|-----------|-------|
| A | researcher:publisher (sonnet, medium) | publish-rulings.md, publish-diff.md, ticket files | W/publish-dryrun.md | 76+4 rows accounted, every skip has a reason, no GitHub write | running |
| B | same publisher | dry run accepted | W/publish-log.jsonl | writes done per rulings | todo |
| C | Plan (sonnet, medium) | live GitHub, files, board-before.json | W/reports/publish-check.md | PASS on 6 points | todo |
| D | publisher then Plan | check findings | same | PASS, max 3 attempts | todo |
| E | coordinator | all reports | W/reports/publish.md | counts, numbers, skips, checker id, unchecked | todo |
