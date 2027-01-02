# sage

Sage is my software factory on Claude Code. I talk to one agent, the **boss**. The boss turns an
ask into a workflow and routes each step to one or more **scopes** (Opus, reason only). Each
scope starts **coordinators** (Sonnet) that divide a task across cheap **workers** (Haiku, Sonnet)
and have a **checker** verify every output. One policy file bounds every agent, and every step leaves an event, so the
factory is cheap, safe, resumable and visible. Every artifact of the work stays in this repo.

```
me ─▶ BOSS  (main loop, Opus medium)                          plugins/boss
        │  each scope below starts boss:coordinator (Sonnet), which runs the workers
        │  workflow: goal + done_when (the scope gate) + steps
        ├─▶ boss:researcher ─▶ scouts, readers (Haiku/Sonnet) ─▶ skeptic checks
        ├─▶ boss:planner    ─▶ solution architects, arch writer ─▶ skeptic, docs check
        │                      then ticket writers, publisher   ─▶ plan check → GitHub Project
        ├─▶ boss:executor   ─▶ fetcher, brancher, editor, runner  ─▶ reviewers, verifier → PR, land
        ├─▶ boss:reviewer   ─▶ code / security / arch checkers    ─▶ verifier
        └─▶ gimme-job leads ─▶ scanners, evaluators, writer       ─▶ fact-checker, blind judge
context/policy.json ── model, effort, concurrency, depth, time, retries, cost, tools, write paths
plugins/*/factory.json ── each plugin's agents, leads and capabilities, merged under the policy
memory/             ── events, workflow state, provenance, failures, KPIs → cards in chat
```

The rules behind it are a portable skill, `factory:software-factory`: one front door, deciders vs
workers, every bound in one enforced policy, own context per worker, **no agent declares its own
success**, least privilege, a fixed event vocabulary, provenance on every artifact, state outside
the work branch, failure memory, a scope gate, bounded cost, a plugin catalog, reproducible runs.

## Plugins

| Plugin | Job |
|---|---|
| **boss** | The front door. Enforces `context/policy.json` on every spawn (role, caps, tier, deadline, retry), every model request (model, effort, cost) and every tool call (tools, write paths, deadline, cancel). Runs the workflow lifecycle (start, step, cancel, timeout, retry, resume, complete), writes events and provenance, draws KPI cards, the board pane and the band. It also holds the project registry and card, the builder ticket ledger and ship gate, the destructive-command guard, the weekly budget guard, lazy MCP and the STE style (formerly the brain plugin). Scopes: researcher, planner, executor, reviewer; one generic coordinator. |
| **factory** | The `software-factory` skill: the rules, references (roles and briefs, events and KPIs, the policy, an audit checklist) and templates for any harness. |
| **researcher** | Research, architecture and planning workers and skills (`/researcher:*`). |
| **builder** | Build workers, the build loop skill, `pr_land.py` and `board_set.py`. |
| **gimme-job** | Job hunt: 145 scanners, ranking, gap analysis, versioned resume rewrites, blind judge. |
| **observe** | Transcript token audit by agent type (`/observe:traces`). |
| **design-md** | UI design thinking: picks a DESIGN.md style from VoltAgent/awesome-design-md into `arch/design-system.md` (`/design-md:pick`). |
| **sde** (`factory/sde`) | The FinAdvisor software factory as code: `SDE: E2` in a chat builds a whole epic from a blueprint and ends with a rundown (`factory/sde/README.md`). Its agents have their own bounds in `profiles.sde`. |
| **ponytail** (external, `DietrichGebert/ponytail`) | Simplest-code rules in every coding session and subagent. |

## Add a plugin

1. Make `plugins/<name>/` with its agents and skills, and list it in `.claude-plugin/marketplace.json`.
2. Add `plugins/<name>/factory.json`: leads, capabilities, agents (template and limits: `factory:software-factory`, `references/manifest.md`).
3. Enable `<name>@hq` in `.claude/settings.json`, run `python3 -I plugins/boss/scripts/check_policy.py`, then reload the plugins.
4. A new checker can verify steps only after `checkers` in `context/policy.json` names it.

## Use it

```
/boss:run research RAG evaluation sets for finadvisor
/boss:run design the retrieval v2 architecture from that research
/boss:run create epics and tickets for retrieval v2
/boss:run build E3
/boss:run pick the UI design system for finadvisor
/boss:run find jobs and fix my resume
```

The boss starts a workflow, briefs scopes, records each verified step and shows cards
(`mcp__boss__kpi`). `/sage-board` opens every KPI in a pane; `python3 plugins/boss/scripts/board.py`
writes the same board as HTML. A dead session loses nothing: the next one resumes from
`memory/workflows/<id>/workflow.json`.

## Layout

```
context/                     what the factory knows about the work (committed)
  registry.json              projects and their repos
  policy.json                the central policy: roles, tiers, caps, budgets, retry, profiles, prices, overrides
  <project>/                 state.md, library/, arch/, epic/   (layout: boss:layout)
  .runtime/                  builder ledger, worktrees, drafts (local)
memory/                      what the factory did (see memory/README.md)
  events/                    every event, JSONL (local)
  workflows/<id>/            workflow.json, artifacts.jsonl (provenance), reports/ (local)
  failures.jsonl             failures with reasons, read before each plan
  resume/                    gimme-job data
.epic/<project>/             sde factory runs: state, plans, ticket outputs (committed)
plugins/                     the plugins above
factory/PRINCIPLES.md        the rules for every factory
factory/sde/                 the sde plugin
check.sh                     every check that needs no AI
```

Projects: [context/finadvisor](context/finadvisor), a multi-tenant compliance RAG assistant for
financial advisors (US, EU, UK), and [context/sentinel](context/sentinel), an autonomous DevOps
incident-response agent on Azure, built and merged.

## Install

Inside this repo, `.claude/settings.json` registers the marketplace and enables the plugins. For any
other repo, run once:

```
/plugin marketplace add ~/Projects/sage
/plugin install boss@hq factory@hq researcher@hq builder@hq gimme-job@hq observe@hq design-md@hq sde@hq
```

boss finds `context/` and `memory/` from its own folder; set its `sage_root` option in `/config`
only if the repo lives elsewhere. Set the `observe` option `trace_dir` to
`~/Projects/sage/context/.runtime/traces`.

## Develop

```
./check.sh           # every check, about 5 minutes; GitHub runs it on each PR that changes code
./check.sh fast      # without the long sde tests

# one at a time:
claude plugin validate ./plugins/<name>
cd plugins/boss && claude plugin test
python3 -I plugins/boss/scripts/check_policy.py
node --experimental-strip-types plugins/boss/tests/test_sde_policy.mjs   # real policy, with and without sde
```

Tested with Claude Code 2.1.332.
