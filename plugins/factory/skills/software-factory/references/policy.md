# The policy file

One central file, versioned, read on every decision. Example: `../templates/policy.example.json`.
Each plugin adds its agents, leads and capabilities with a manifest (`manifest.md`); the loader
merges them into one policy. Order: central agent entry, then manifest, then role default.

## Sections

| Key | Holds |
|---|---|
| `version` | integer; recorded on each workflow |
| `main` | the boss tier: model, effort |
| `roles.<role>` | defaults for a role: model, effort, max_concurrent (children at once), timeout_min, tools_deny, write (path globs), may_spawn (roles) |
| `agents.<type>` | one agent type: role, and any override (model, effort, timeout_min, write, spawns: exact child types) |
| `brief_required` | header lines every brief must have (model, effort, goal, done-when), so the parent decides them at run time. The rest of the brief lint is in `briefs.md` |
| `checkers` | agent types that may verify a step |
| `budgets` | workflow_usd, worker_usd, max_workers_per_workflow, max_depth |
| `retry` | max_attempts, escalate (model ladder) |
| `profiles.<plugin>` | bounds for that plugin's agents only: worker_usd, worker_warn_usd, max_depth, max_attempts, main_max_concurrent (the boss's agents at once), escalate (false: a retry keeps its model). A field left out is the central value; a manifest may not set any. Workflow caps stay central |
| `prices` | usd per million tokens per model family: input, output, cache_write, cache_read |
| `capabilities.<name>` | lead agent, skills, and when to route there (most come from manifests) |
| `plugin_grants.<plugin>` | boss scopes that plugin's capabilities may name as lead |

## Decision order at a spawn

1. Workflow cancelled → deny `cancelled`. An agent of a plugin with no usable manifest, or not
   enabled → deny `plugin-blocked`.
2. Parent may spawn the child: the child type is in the parent's `spawns`, or the child's role is in the parent role's `may_spawn` → else deny `spawn-rule`.
3. The brief has each `brief_required` line → else deny `brief`.
4. Depth ≤ `max_depth` → else deny `depth`.
5. Running children of the parent < `max_concurrent` → else deny `concurrency`.
6. Workers in the workflow < `max_workers_per_workflow` → else deny `worker-cap`.
7. Workflow cost < `workflow_usd` → else deny `budget`.
8. Attempt for (workflow, step, type) ≤ `max_attempts` → else deny `retry-limit`.
9. Tier: explicit agent override, else role default; attempt 2+ climbs one step of `escalate`.
10. Deadline: now + timeout_min.

## Decision order at a tool call

1. Agent of a cancelled workflow → deny `cancelled`.
2. Past the deadline → deny `timeout` (once: emit `worker.time_out`), tell the agent to report.
3. Tool in the role's `tools_deny` → deny `tool`.
4. Write or edit outside the role's `write` globs → deny `write-path`.
5. Else allow; a write records provenance.

## Glob rules
`*` matches inside one path part, `**` matches any depth. Globs are relative to the harness root.
`{workflow}` expands to the active workflow's id.
The worker default `context/*/**` leaves out the top-level files (`policy.json`, `registry.json`).
Write rules cover Write, Edit and NotebookEdit. They do not cover Bash.
