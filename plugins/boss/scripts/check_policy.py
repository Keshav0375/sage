"""Check context/policy.json and the plugin manifests (plugins/ and factory/, <name>/factory.json): every agent
file has an entry in one of the two, every lead has an agent file, no manifest passes its limits
(references/manifest.md, the same as checkManifest in hooks/policy.ts), roles and efforts
are valid, checkers are checker roles, scopes reason on the main tier, prices cover the models,
the depth limit in .claude/settings.json is the highest max_depth.

Usage: python3 -I plugins/boss/scripts/check_policy.py [--root <sage>]   (exit 1 on any problem)
"""

import argparse
import glob
import json
import os
import sys

ROLES = {"scope", "coordinator", "worker", "checker"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}
MODELS = ["haiku", "sonnet", "opus"]
FIELDS = {"role", "model", "max_model", "effort", "timeout_min", "max_concurrent", "spawns", "write", "tools_deny"}


def clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


def rank(model) -> int:
    return next((i for i, m in enumerate(MODELS) if isinstance(model, str) and m in model), -1)


def bad_write(path: str) -> bool:
    """The write allow list of a manifest glob; the same as badWrite in hooks/policy.ts."""
    if any(not " " <= ch <= "~" for ch in path):
        return True
    parts = path.lower().split("/")
    if any(s in ("", ".", "..") or ("**" in s and s != "**") for s in parts):
        return True
    if parts.count("**") > 2 or path.replace("**", "*").count("*") + path.count("?") > 4:
        return True
    top, sub = parts[0], parts[1] if len(parts) > 1 else ""
    if top in ("context", ".epic") and len(parts) >= 3 and sub != "**":
        return False
    if top == "memory" and len(parts) >= 2 and "*" not in sub and "?" not in sub:
        if sub == "workflows":
            return not (len(parts) >= 4 and parts[2] == "{workflow}")
        return sub in ("events", "kpi", "failures.jsonl")
    return True


def manifest_problems(name: str, m: dict, p: dict) -> list:
    """The limits a plugin manifest may not pass."""
    out = []
    own = name + ":"
    agents = clean(m.get("agents", {}))
    for k in clean(m):
        if k not in ("leads", "capabilities", "agents"):
            out.append(f"{k} may be set only in context/policy.json")
    for key, a in agents.items():
        override = p.get("agents", {}).get(key, {})
        role = a.get("role")
        if not key.startswith(own):
            out.append(f"agents.{key} is outside the {own} prefix")
        if role not in ROLES - {"scope"}:
            out.append(f"agents.{key}.role must be coordinator, worker or checker")
            continue
        base = p.get("roles", {}).get(override.get("role", role), {})
        ceiling = override.get("max_model") or base.get("max_model") or base.get("model")
        for f in sorted(set(clean(a)) - FIELDS):
            out.append(f"agents.{key}.{f} is not a manifest field")
        for f in ("model", "max_model"):
            if f in a and not 0 <= rank(a[f]) <= rank(ceiling):
                out.append(f"agents.{key}.{f} is above the ceiling {ceiling}")
        if "effort" in a and a["effort"] not in ("low", "medium", "high"):
            out.append(f"agents.{key}.effort must be low, medium or high")
        for f in ("timeout_min", "max_concurrent"):
            limit = p.get("roles", {}).get("scope", {}).get(f, 0)
            if f in a and not (type(a[f]) in (int, float) and a[f] == int(a[f]) and 1 <= a[f] <= limit):
                out.append(f"agents.{key}.{f} must be a whole number from 1 to {limit}, the scope value")
        for child in a.get("spawns", []):
            if not child.startswith(own):
                out.append(f"agents.{key}.spawns names {child}, outside the {own} prefix")
        for w in a.get("write", []):
            if bad_write(w):
                out.append(f"agents.{key}.write {w} is not allowed in a manifest")
        if "tools_deny" in a and set(base.get("tools_deny", [])) - set(a["tools_deny"]):
            out.append(f"agents.{key}.tools_deny removes a tool the {role} role denies")
    for lead in m.get("leads", []):
        if not lead.startswith(own) or lead not in agents:
            out.append(f"leads: {lead} is not an agent of this manifest")
    for cap, c in clean(m.get("capabilities", {})).items():
        lead = c.get("lead")
        if lead and not lead.startswith(own) and lead not in p.get("plugin_grants", {}).get(name, []):
            out.append(f"capabilities.{cap}.lead {lead} has no grant in plugin_grants.{name}")
    return out


def problems(root: str) -> list:
    out = []
    with open(os.path.join(root, "context", "policy.json"), encoding="utf-8") as f:
        p = json.load(f)
    roles = p.get("roles", {})
    agents, capabilities, leads = {}, {}, []
    central_caps = clean(p.get("capabilities", {}))
    dirs = [os.path.join(root, top, "*") for top in ("plugins", "factory")]
    for f in sorted(f for d in dirs for f in glob.glob(os.path.join(d, "factory.json"))):
        name = f.split(os.sep)[-2]
        try:
            with open(f, encoding="utf-8") as fh:
                m = json.load(fh)
            out += [f"plugin {name}: {line}" for line in manifest_problems(name, m, p)]
            agents.update(clean(m.get("agents", {})))
            leads += m.get("leads", [])
            for cap, c in clean(m.get("capabilities", {})).items():
                if cap in capabilities and cap not in central_caps:
                    out.append(f"plugin {name}: capabilities.{cap} is also declared by another plugin")
                capabilities[cap] = c
        except (ValueError, TypeError, AttributeError, RecursionError) as err:
            out.append(f"plugin {name}: factory.json does not parse: {err}")
    for k, v in clean(p.get("agents", {})).items():
        agents[k] = {**agents.get(k, {}), **v}
    capabilities.update(central_caps)
    prices = {k for k in p.get("prices", {}) if not k.startswith("_")}
    main = p.get("main", {})
    for name in ROLES:
        if name not in roles:
            out.append(f"roles.{name} is missing")
    for key, a in agents.items():
        role = a.get("role")
        if role not in ROLES:
            out.append(f"{key}: role {role!r} is not one of {sorted(ROLES)}")
            continue
        base = roles.get(role, {})
        model = a.get("model", base.get("model"))
        effort = a.get("effort", base.get("effort"))
        if effort not in EFFORTS:
            out.append(f"{key}: effort {effort!r}")
        if model not in prices:
            out.append(f"{key}: model {model!r} has no price")
        if role == "scope" and (model, effort) != (main.get("model"), main.get("effort")):
            out.append(f"{key}: a scope should run on the main tier {main.get('model')}/{main.get('effort')}")
        for child in a.get("spawns", []):
            if child not in agents:
                out.append(f"{key}: spawns {child}, which has no entry")
    for c in p.get("checkers", []):
        if agents.get(c, {}).get("role") != "checker":
            out.append(f"checkers: {c} is not a checker role")
    for f in sorted(f for d in dirs for f in glob.glob(os.path.join(d, "agents", "*.md"))):
        plugin = f.split(os.sep)[-3]
        key = f"{plugin}:{os.path.basename(f)[:-3]}"
        if key not in agents:
            out.append(f"{key}: agent file with no entry in context/policy.json or a manifest (it would run as {p.get('default_role', 'worker')})")
    for lead in leads + [s for s in main.get("spawns", []) if ":" in s]:
        plugin, _, agent = lead.partition(":")
        if not any(os.path.isfile(os.path.join(root, top, plugin, "agents", f"{agent}.md")) for top in ("plugins", "factory")):
            out.append(f"lead {lead} has no agent file")
    for cap, c in capabilities.items():
        if c.get("lead") and c["lead"] not in agents:
            out.append(f"capabilities.{cap}: lead {c['lead']} has no entry")
    with open(os.path.join(root, ".claude", "settings.json"), encoding="utf-8") as f:
        env_depth = json.load(f).get("env", {}).get("CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH")
    depths = [p.get("budgets", {}).get("max_depth")] + [x.get("max_depth") for x in clean(p.get("profiles", {})).values()]
    depth = max((d for d in depths if d is not None), default=None)
    if env_depth != str(depth):
        out.append(f"max_depth is {depth}, but .claude/settings.json has {env_depth}")
    return out


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.abspath(os.path.join(here, "..", "..", "..")))
    found = problems(ap.parse_args().root)
    for line in found:
        print(line)
    print(f"{len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
