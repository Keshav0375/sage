# Harness audit

Score each line 0 (absent), 1 (in a prompt only), 2 (enforced by code and visible in events).
Fix the lowest-scored rule first. A total under 20 of 28 means the harness will burn tokens.

| # | Rule | Question | Score |
|---|---|---|---|
| 1 | One front door | Does the user talk to one agent that routes from a catalog? | |
| 2 | Deciders vs workers | Do deciders lack product write tools, and workers lack spawn tools? | |
| 3 | One policy | Do model, effort, concurrency, depth, time and money come from one file, enforced per spawn and per request? | |
| 4 | Own context | Does each worker get a brief with inputs, output path and done-when, and reply in 8 lines? | |
| 5 | No self-certification | Is `done` refused without a separate checker's evidence? | |
| 6 | Least privilege | Does each role have a tool and write-path allow-list, with denials logged? | |
| 7 | Events | Does every step emit one event of a fixed vocabulary? | |
| 8 | Provenance | Can you name the agent, model and step behind any artifact? | |
| 9 | Lifecycle | Do start, cancel, timeout, retry and resume exist as code, with state outside the branch? | |
| 10 | Failure memory | Is each failure recorded with a reason and read before planning? | |
| 11 | Scope gate | Does each workflow have done-when, and research a question list and a budget? | |
| 12 | Cost | Is there a money cap per workflow and per worker, priced per request? | |
| 13 | Catalog | Can a new plugin be routed to with no change to the boss? | |
| 14 | Reproducible | Does the state record policy version, goal, inputs and briefs? | |

## Smells

- A plan grows each round and nothing is built: rule 11.
- The main loop reads 20M+ cached tokens: rule 4 (chat as context) and rule 3 (no caps).
- "Done" with no test named: rule 5.
- A cheap agent ran on an expensive model: rule 3 (bound in a prompt, not in code).
- A restart re-reads everything: rule 9.
