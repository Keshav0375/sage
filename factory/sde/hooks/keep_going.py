"""Stop: while the engine has a next action and no sde agent runs, keep the SDE chat going.

At most `stop_hook_blocks` (limits.yaml) times without a change in a state.md. An older chat of the
epic is left alone.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402


def limit():
    try:
        with open(os.path.join(lib.PLUGIN, "limits.yaml"), encoding="utf-8") as f:
            return int(re.search(r"(?m)^\s*stop_hook_blocks:\s*(\d+)", f.read()).group(1))
    except (OSError, AttributeError):
        return 5


def state_hash(s):
    import hashlib

    digest = hashlib.sha1()
    for folder, dirs, files in os.walk(lib.state_dir(s)):
        dirs.sort()
        if "state.md" in files:
            with open(os.path.join(folder, "state.md"), "rb") as f:
                digest.update(folder.encode() + b"\0" + f.read())
    return digest.hexdigest()


def hook(event):
    s = lib.session(event)
    if not s or event.get("agent_id"):
        return None
    for task in event.get("background_tasks") or []:
        if str(task.get("agent_type") or "").startswith("sde:") and task.get("status") == "running":
            return None
    epic = lib.frontmatter(os.path.join(lib.state_dir(s), "state.md"))
    if epic.get("sessions") and epic["sessions"][-1] != s["sid"]:
        return None
    if epic.get("status") in ("stopped", "done") or (s.get("mode") == "plan" and epic.get("stage") == "tickets"):
        return None
    code, out = lib.engine(s["root"], "next", s["epic"], timeout=50)
    plan = json.loads(out) if code == 0 else {}
    if not plan.get("actions") or plan.get("status") in ("stopped", "done"):
        return None
    counter = os.path.join(s["root"], "context", ".runtime", "sde", "stop", s["sid"] + ".json")
    seen = {}
    if os.path.isfile(counter):
        with open(counter, encoding="utf-8") as f:
            seen = json.load(f)
    now = state_hash(s)
    count = seen.get("n", 0) if seen.get("state") == now else 0
    if count >= limit():
        lib.log(s, event, {"event": "keep_going_gave_up"})
        return None
    os.makedirs(os.path.dirname(counter), exist_ok=True)
    with open(counter, "w", encoding="utf-8") as f:
        json.dump({"state": now, "n": count + 1}, f)
    return {"decision": "block", "reason": "SDE is not finished and no SDE agent is running. Do the next action now "
            "(skill sde:run): %s. To end the run the user types `SDE: stop %s`." % (json.dumps(plan["actions"]), s["epic"])}


lib.run(hook)
