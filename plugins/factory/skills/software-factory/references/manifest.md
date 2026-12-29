# The plugin manifest

`plugins/<name>/factory.json` makes a plugin a vertical: the boss can route to it with no central
edit. Template: `../templates/factory.json`. Add the plugin to the marketplace and enable it.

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

- a top-level key other than the three above (budgets, retry, prices, main, roles, checkers stay central);
- an agent, lead or `spawns` entry outside the `<name>:` prefix;
- a capability `lead` outside the prefix, unless `plugin_grants.<name>` in `context/policy.json` lists it;
- `role` other than coordinator, worker or checker;
- `model` or `max_model` above the role's `max_model` (or `model`), unless the central entry allows it;
- `effort` above high; `timeout_min` or `max_concurrent` above the scope role's value;
- a `tools_deny` without every tool the role denies;
- a `write` glob that is absolute, has an empty, `.` or `..` part, starts with a wildcard, or covers
  `plugins/**`, `.claude/**` or `context/policy.json` (so `context/**` is refused).

Machine paths and rights above these limits go in `context/policy.json` as an agent entry. A checker
counts as a step verifier only when `checkers` in `context/policy.json` lists it.

## A bad manifest

The boss keeps running. The plugin keeps its last good manifest from this session. With none, its
agents may not write, spawn or use Bash. The toast, the boss context and the catalog show the problem.
A plugin that is not enabled gets the same no-rights state. A plugin with no manifest keeps the
default role.

Check before you commit: `python3 -I plugins/boss/scripts/check_policy.py`.
