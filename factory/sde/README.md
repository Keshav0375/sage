# SDE: the FinAdvisor software factory as code

Type one line in a Claude Code chat in sage and a whole FinAdvisor epic is built: researched,
planned, coded, reviewed, tested and merged. No questions, no approval steps. It ends with a rundown.

## Run

| You type | What happens |
|---|---|
| `SDE: E2` or `SDE: <epic issue URL>` | builds the epic; the same line continues a stopped run |
| `SDE: plan E2` | stops after `execution.md`; FinAdvisor is not changed |
| `SDE: status E2` | where every ticket is |
| `SDE: stop E2` | stops; state is kept |

Use it from the terminal or the VS Code chat, opened in the sage folder, with the `sde@hq` plugin
enabled (`.claude/settings.json`). After a plugin change run `/reload-plugins` or start a new chat.
The agent map shows the tree; agents are named like `E2-T5 · executor` and
`E2-T5 · research: Kong routes`.

Start the chat in auto mode (Shift+Tab until the mode line says auto). In another mode Claude Code
asks before commands and writes that are not already allowed: the run then stops until you answer,
and a background agent can be refused the call and fail its stage. Before a long run sign in again
with `claude auth login`, so the login does not expire in the middle.

It needs `git`, `gh` (logged in), Docker and the FinAdvisor clone at
`/Users/keshav/Projects/FinAdvisor`. It needs no OpenAI or AWS key: it uses stubs and demo values
and marks what is UNVERIFIED.

## Flow

```
SDE (the chat)
  facts (script) -> epico (opus) -> planner + plan-checker -> tickets -> rundown
                                                    |
                         up to 10 sde:executor in parallel, one per ticket
   research -> plan -> build -> review -> test -> ui_test -> accept -> ship
   researcher    edit-planner  test-writer  reviewer    tester   ui-tester  acceptance  ship.py
   + parts       + checker     + editor     + parts              (frontend)  -checker   (PR, CI,
   + checker                                                                            merge)
```

| Stage fails | Goes back to |
|---|---|
| research | research |
| plan | plan |
| build, review, test, ui_test, accept, ship | build |
| same failure 3 times in a row | research |

A stage that fails 10 times blocks its ticket; tickets that depend on it wait; the others go on. A
merged spike makes the planner plan again before new tickets start.

Three parts hold the order: `blueprint.yaml` says the stages, `scripts/engine.py` says what is next
and refuses a result without the agent that produced it, and the hooks refuse an agent out of order
and keep the chat going until the run ends.

## Files

| Path | What | In git |
|---|---|---|
| `.epic/finadvisor/<epic>/` | facts.json, epico.md, execution.md, state.md, decision.md, rundown.md, follow-ups/ | yes |
| `.epic/finadvisor/<epic>/<KEY>/` | state.md, research.md, research/, plan.md, execution.md, review.md, tests.md, ui-tests.md, acceptance.md, ship.md, history/attempt-n/ | yes |
| `memory/sde/<epic>/<run>/` | events.jsonl (not in git), report.md | report only |
| `context/.runtime/sde/` | sessions, one git worktree per ticket, locks | no |
| `factory/sde/` | blueprint.yaml, limits.yaml, agents/, skills/, hooks/, scripts/, tests/ | yes |

`python3 -I factory/sde/scripts/report.py E2 --watch` shows the run live from a second terminal.

## Limits

| Limit | Value | Where |
|---|---|---|
| tickets at once | 10 | `limits.yaml` |
| loops per stage / same failure to research | 10 / 3 | `limits.yaml` |
| integration test runs at once | 2 | `limits.yaml` |
| cost per epic: warn / stop new agents | 300 / 600 USD | `limits.yaml` |
| agents per epic | 1500 | `limits.yaml` |
| wait for CI | 90 min | `limits.yaml` |
| cost per agent: warn / cap, spawn depth | 10 / 25 USD, 15 | `context/policy.json` `profiles.sde` |

Past the epic cost or agent limit nothing new starts and the run ends with the rundown.

## Safety

- Agents cannot run `git push`, `gh pr create|merge`, `gh issue close`, `terraform apply` or AWS
  writes. Only `ship.py` pushes: the commit that passed acceptance, with a clean merge of
  `origin/master` on top when master moved (CI tests that merge), never with force.
- A merge is not a pass. `ship.py` waits for every check; a red one after the merge, or a PR that a
  person closed, blocks the ticket for a person. After `pr-closed`: reopen the PR; when the run has ended, start `SDE: <epic>` again.
  After `merged-red`: repair master, then set `status: "done"` in the ticket file.
- Agents write in `.epic/finadvisor/**`; code goes only to the ticket worktrees.
- The hooks act only in a chat that typed `SDE:`.

## Change a stage

1. Edit `blueprint.yaml`: the stage's worker, check, output, pass and fail targets.
2. A new agent: `agents/<name>.md` (25 to 70 lines: job, steps, output format, reply format, what it
   never does), its entry in `factory.json`, and its entry under `agents:` in `blueprint.yaml` (the
   guard reads the stage's worker, check and helpers from that file).
3. A new skill: `skills/<name>/SKILL.md` (40 to 110 lines) and name it in `blueprint.yaml` for the
   stage or area that needs it.
4. A new limit on loops or tickets: keep `loops` equal to `profiles.sde.max_attempts` and
   `tickets_together` equal to `main_max_concurrent` in `context/policy.json`.
5. Check:

```
python3 -I factory/sde/scripts/engine.py check
python3 -I -m unittest discover -s factory/sde/tests
python3 -I plugins/boss/scripts/check_policy.py
claude plugin validate factory/sde
```

Agent prompts and replies follow one form: a header from `engine.py brief`, and a first reply line
of `DONE`, `PASS` or `FAIL <slug>: <reason>` (see `skills/handoff`).
