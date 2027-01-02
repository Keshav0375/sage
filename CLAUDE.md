# Sage

Sage is the brain behind all of Keshav's projects. Research, architecture, planning, epics, tickets and
the agents that build are all here, in one place. The product code stays in the repo of each project.
Sage is also a plugin marketplace: each ability is a plugin, and one agent, the **boss**, uses them.

This repo is **public**. Never write a secret, a phone number, an address or other personal data in it.
This includes `context/`, `memory/` (also `memory/resume/`) and `.epic/`: a script publishes them.

If this file and an older text in sage disagree, this file wins. Tell Keshav about the conflict.

## Projects

`context/registry.json` is the list of projects and their local repos. Each project has
`context/<project>/`.

| Project | What it is | Epics and tickets | Code |
|---|---|---|---|
| finadvisor | Compliance assistant for financial advisors: answers with sources, access by country and tier | E0 to E9 in `context/finadvisor/epic/`, GitHub Project 7 | `~/Projects/FinAdvisor` (branch `master`) |
| sentinel | Agent on Azure that finds the cause of an incident and opens a revert PR | `context/sentinel/epic/`, GitHub Project 4, all built | `~/Projects/Sentinel`, `Sentinel-deployment`, `Sentinel-infra`, `sentinel-brain` |
| job hunt | Finds jobs and adapts the resume. Not in the registry; it is part of sage | none | `plugins/gimme-job/`, design in `context/gimme-job/` |

For the state of a project, read the `status` in its ticket files first, then `state.md`. `state.md` can
be old. Never put context files into a product repo.

## Where things are

| Path | What it holds |
|---|---|
| `context/<project>/` | `state.md`, `library/` (research), `arch/` (binding design and decisions), `epic/` (epics and tickets) |
| `context/policy.json` | The one policy: roles, models, limits, permissions, budgets |
| `plugins/` | The plugins |
| `factory/` | Software factories as code, and `factory/PRINCIPLES.md` |
| `memory/` | What the agents did: workflows, failures, events, costs |
| `.epic/<project>/` | Records of factory runs for each ticket. The tickets themselves are in `context/<project>/epic/` |
| `context/.runtime/` | Local temporary files, not in git |

Before you read or write in `context/<project>/`, load the skill `boss:layout`.

## The boss and its team

The main chat is the boss. Keshav talks only to the boss. The boss decides and routes, and others do
the work:

```
boss → scope (Opus) → coordinator (Sonnet) → workers and checkers (Sonnet, Haiku)
```

- **Scopes:** `boss:researcher` (research), `boss:planner` (design, epics, tickets), `boss:executor`
  (build), `boss:reviewer` (review).
- A request with more than one step becomes a workflow with a definition of done. The state is in
  `memory/workflows/<id>/`, so a new chat can continue it. The full loop is the skill `boss:run`.
- The boss writes a brief for each agent: goal, input paths, output path, checks. Never pass chat as context.
- No agent approves its own work. A different agent checks it.
- The boss plugin applies `context/policy.json` to each agent. If it refuses an action, do not look for
  a way around it, such as a shell command in place of Write. Report the rule.
- Ask Keshav only about goals, scope, money and compliance. For the rest, find evidence, decide and report.

## The plugin marketplace

`.claude-plugin/marketplace.json` lists the plugins (marketplace name: `hq`), and
`.claude/settings.json` enables them. A plugin declares its agents and abilities in `factory.json`. The
boss reads what is installed with `mcp__boss__catalog`; it does not use a fixed list. So a new ability is
a new plugin, not a change to the boss.

| Plugin | Job | Start it with |
|---|---|---|
| boss | Front door, policy, workflows, costs, guards, project list | `/boss:run <request>` |
| researcher | Research, architecture, epics and tickets, GitHub board | `/researcher:run`, or through the boss |
| builder | Builds tickets one at a time, from branch to merged PR | `/builder:build <project>`, or through the boss |
| sde (`factory/sde`) | Factory that builds a full FinAdvisor epic without questions | `SDE: E3` in a chat |
| gimme-job | Job search, ranking, resume versions | `/gimme-job` |
| design-md | Selects the visual style of a frontend | `/design-md:pick` |
| observe | Shows tool calls and token use | `/observe:traces` |
| factory | Rules to build an agent engine | skill `factory:software-factory` |
| ponytail (external) | Rules for the simplest code that works | always on |

To add a plugin, follow "Add a plugin" in `README.md`.

## How to change sage

Sage code is `plugins/`, `factory/`, `.claude/`, `.claude-plugin/`, `context/policy.json`, `README.md`
and this file. **Do not use a git worktree.** Work in this folder, in one session, from start to end:

1. Look first: `git status` and `git branch --show-current`. If there are code changes that are not
   yours, or the branch is not `main`, another session can be at work. Do not switch the branch. Tell Keshav.
2. `git switch main`, `git pull`, then `git switch -c <branch>`. If git refuses, stop and tell Keshav.
   Never stash or discard files of another session. Changed state files in `context/`,
   `memory/` and `.epic/` are normal; `context/policy.json` is code.
3. Make the change. One agent edits, and a different agent checks each edit against the plan.
4. Run the checks below.
5. Stage only your own files by name, never `git add -A`. Commit, push and open a PR.
6. The main chat merges the PR, without asking, after the checks pass and a different agent passed
   exactly the content of that commit: `gh pr merge --merge --delete-branch`. This also deletes the branch. Subagents do not merge.
7. Make sure that you are back on `main` (`git switch main`) and run `git pull`. If the local branch is
   still there, `git branch -d <branch>`.
8. After a change to a plugin, tell Keshav to run `/reload-plugins` or to start a new chat.

Always finish on `main`: the automatic sync below does nothing while another branch is open.

- **State files commit themselves.** `plugins/boss/scripts/sync_state.py` publishes `context/`,
  `memory/` and `.epic/` every 15 minutes. Do not commit them by hand. The exception is
  `context/policy.json`: change it only on a branch with a PR. On `main` the sync publishes it without a review.
- **Product repos have their own flow.** There, only the scripts of builder and sde merge, after green
  checks. An sde run uses a worktree for each FinAdvisor ticket. That is correct there, and only there.
- Keshav is the only author: no Claude attribution in commits or PRs.
- To delete a file, move it to `~/.Trash`. The guard refuses `rm -rf`, force push and `reset --hard`.

Checks (there is no CI, so run them yourself):

```
python3 -I plugins/boss/scripts/check_policy.py                 # policy and agent files agree
claude plugin validate ./plugins/<name>                         # or ./factory/sde
(cd plugins/boss && claude plugin test)                         # boss
node --experimental-strip-types plugins/boss/tests/test_sde_policy.mjs
python3 -I plugins/boss/tests/test_sync_state.py
python3 -I factory/sde/scripts/engine.py check                  # sde blueprint
python3 -I -m unittest discover -s factory/sde/tests            # sde, about 4 minutes
(cd plugins/gimme-job && python3 -m unittest discover -s tests -t . -p 'test_*.py')
```

## Factories

A factory is a shared, versioned definition of how agents do a type of work: a blueprint with stages,
transitions and gates.

**Before you create, change or review anything in `factory/` or `plugins/`, or `context/policy.json`,
read `factory/PRINCIPLES.md` in full.** Put it in the `inputs:` of each agent that you brief for such
work. An agent that only does a stage of a running factory follows its blueprint, unless that stage
changes or reviews factory files.

Read the last failures in `memory/failures.jsonl` before you plan. End each factory change with one
improvement suggestion from real evidence.
