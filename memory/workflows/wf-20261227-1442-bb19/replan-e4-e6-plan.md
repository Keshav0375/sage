# replan, part E4-E6
N = memory/workflows/wf-20261227-1442-bb19. All workers: researcher:ticket-writer, sonnet, medium.

| step | inputs | output | done-when | state |
|---|---|---|---|---|
| s1 E4 (11 + epic.md) | content-rules, ci-rules | N/moves-E4.md + files in place | goal done-when for E4 | running |
| s2 E5 (13 + epic.md) | same | N/moves-E5.md + files | plus eval-smoke, Workflows table | running |
| s3 E6 (7 + epic.md) | same | N/moves-E6.md + files | goal done-when for E6 | running |
| s4 read results file by file | s1-s3 | fixes to same worker | content-rules met | todo |
| s5 join | N/moves-E*.md | N/moves-e4-e6.md | all rows | todo |
