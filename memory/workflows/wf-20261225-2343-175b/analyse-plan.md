# analyse plan (wf-20261225-2343-175b)

## Part 1: evidence (done)
All workers: researcher:docs-reader, sonnet, medium, 20 min. Parallel: no shared inputs or files. Folder: evidence/

| Step | Output | Done-when | State |
|---|---|---|---|
| 1 aws-data | evidence/aws-data.md | each item has fact + url + date, or NOT FOUND | done (afe2eee018a64e263) |
| 2 aws-compute-edge | evidence/aws-compute-edge.md | same | done (a65c3a0648a23247e) |
| 3 kong-openai-langfuse | evidence/kong-openai-langfuse.md | same | done (a49e5cff2dbf5ea90) |
| 4 verify files (coordinator) | none | 3 files exist, NOT FOUND list explicit; one retry for a missing price or tier table | done (all read; no retry needed; read date is in each file header) |

## Part 2: proposals and gap facts
Parallel: A, B and C share no output file; A and B do not read each other. 20 min each. One send-back per worker at most.

| Step | Worker | Inputs | Output | Done-when | State |
|---|---|---|---|---|---|
| A | researcher:solution-architect, sonnet, high (lens: reliability and scale) | frame, design-frame, 3 evidence files, 7 arch deep-dives | proposals/A-reliability.md | <=180 lines; 12 decisions; L1-L3 topology; cost table with 3 totals; 3 new bottlenecks; not-build list | running |
| B | researcher:solution-architect, sonnet, high (lens: cost and simplicity, one engineer) | same as A | proposals/B-simplicity.md | same | running |
| C | researcher:docs-reader, sonnet, medium | official docs only | evidence/gaps.md | <=40 lines; 5 items with url + date + quote, or NOT FOUND | running |
| D verify (coordinator) | none (brief: no other workers) | the 3 outputs | none | files exist, line limits, 12 decisions, 6 cost totals recomputed | todo |
