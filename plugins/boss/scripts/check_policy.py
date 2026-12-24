"""Check context/policy.json against the plugins: every agent file has an entry, roles and efforts
are valid, checkers are checker roles, scopes reason on the main tier, prices cover the models,
the depth limit in .claude/settings.json is the same.

Usage: python3 -I plugins/boss/scripts/check_policy.py [--root <sage>]   (exit 1 on any problem)
"""

import argparse
import glob
import json
import os
import sys

ROLES = {"scope", "coordinator", "worker", "checker"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


def problems(root: str) -> list:
    out = []
    with open(os.path.join(root, "context", "policy.json"), encoding="utf-8") as f:
        p = json.load(f)
    roles = p.get("roles", {})
    agents = {k: v for k, v in p.get("agents", {}).items() if not k.startswith("_")}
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
    for f in sorted(glob.glob(os.path.join(root, "plugins", "*", "agents", "*.md"))):
        plugin = f.split(os.sep)[-3]
        key = f"{plugin}:{os.path.basename(f)[:-3]}"
        if key not in agents:
            out.append(f"{key}: agent file with no policy entry (it would run as {p.get('default_role', 'worker')})")
    for cap, c in p.get("capabilities", {}).items():
        if cap.startswith("_"):
            continue
        if c.get("lead") and c["lead"] not in agents:
            out.append(f"capabilities.{cap}: lead {c['lead']} has no entry")
    with open(os.path.join(root, ".claude", "settings.json"), encoding="utf-8") as f:
        env_depth = json.load(f).get("env", {}).get("CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH")
    if env_depth != str(p.get("budgets", {}).get("max_depth")):
        out.append(f"max_depth is {p.get('budgets', {}).get('max_depth')}, but .claude/settings.json has {env_depth}")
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
