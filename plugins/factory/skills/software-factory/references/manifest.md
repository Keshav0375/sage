# The plugin manifest

Plugins scale horizontally: `plugins/<name>/factory.json` lets the boss route to a plugin with no
central edit; add one next to the others. Template: `../templates/factory.json`. Add the plugin to the marketplace and enable it.

## Fields

| Key | Holds |
|---|---|
| `leads` | agents the boss may start directly; each one is also in `agents` |
| `capabilities.<name>` | `lead`, `skills`, `when`: the routing row in the catalog |
| `agents.<name>:<agent>` | `role`, `model`, `max_model`, `effort`, `timeout_min`, `max_concurrent`, `spawns`, `write`, `tools_deny` |

A field you leave out takes the role default. An entry in `context/policy.json` wins over the
manifest, field by field.

## Limits (a plugin cannot raise its own rights)

The merge refuses the whole manifest, and names the plugin and the field, on:

- a top-level key other than the three above (budgets, retry, profiles, prices, main, roles, checkers stay central);
- an agent, lead or `spawns` entry outside the `<name>:` prefix;
- a capability `lead` outside the prefix, unless `plugin_grants.<name>` in `context/policy.json` lists it;
- `role` other than coordinator, worker or checker;
- `model` or `max_model` above the role's `max_model` (or `model`), unless the central entry allows it;
- `effort` above high;
- `timeout_min` or `max_concurrent` that is not a whole number from 1 to the scope role's value;
- a `tools_deny` without every tool the role denies;
- a `write` glob outside this allow list: `context/<folder>/...`, `.epic/<folder>/...` or `memory/<folder>/...`, where
  `memory/events`, `memory/kpi` and `memory/failures.jsonl` are closed and `memory/workflows` opens
  only as `memory/workflows/{workflow}/...`. ASCII only, no empty, `.` or `..` part, `**` only as a
  whole part, at most 4 wildcards and 2 `**`.

Write rules cover Write, Edit and NotebookEdit. They do not cover Bash: a command that writes a
file is not checked against them.

Two plugins that declare one capability name both lose it. A name in `context/policy.json`, or
declared by boss, always wins.

Machine paths and rights above these limits go in `context/policy.json` as an agent entry. A checker
counts as a step verifier only when `checkers` in `context/policy.json` lists it.

## A bad manifest

The boss keeps running, and the central policy stays in force. The plugin keeps its last good
manifest from this session. With none, no agent of the plugin is started, and one that already runs
may not write, spawn or use Bash. The toast, the boss context and the catalog show the problem. No
agent of a plugin that is not enabled is started. A plugin with no manifest keeps the default role.

## After you add or change a plugin

Reload the plugins: the boss reads a manifest within 30 s, but the session loads new agent files
only at a reload. A new checker can verify a step only after `checkers` in `context/policy.json`
names it.

Check before you commit: `python3 -I plugins/boss/scripts/check_policy.py`.
