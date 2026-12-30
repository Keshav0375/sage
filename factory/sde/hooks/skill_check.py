"""SubagentStop: an sde agent that did not load every skill of its header is sent back, at most 2 times,
then recorded as `skills_missing` (engine.py done refuses it as pass)."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

SEND_BACKS = 2


def loaded(event):
    calls, failed = {}, set()
    for row in lib.transcript(event):
        content = (row.get("message") or {}).get("content")
        for part in content if isinstance(content, list) else []:
            if part.get("type") == "tool_use" and part.get("name") == "Skill":
                calls[part.get("id")] = str((part.get("input") or {}).get("skill") or "")
            if part.get("type") == "tool_result" and part.get("is_error"):
                failed.add(part.get("tool_use_id"))
    return {name.removeprefix("sde:") for call, name in calls.items() if call not in failed}


def sent_back(s, agent):
    if not os.path.isfile(lib.events_path(s)):
        return 0
    with open(lib.events_path(s), encoding="utf-8") as f:
        return sum(1 for line in f if '"skill_sent_back"' in line and json.loads(line).get("agent") == agent)


def hook(event):
    s = lib.session(event)
    if not s or not str(event.get("agent_type") or "").startswith("sde:"):
        return None
    head = lib.agent_header(event)
    have = loaded(event)
    missing = [n for n in lib.skill_names(head.get("skills")) if n.removeprefix("sde:") not in have]
    if not missing:
        return None
    row = {"ticket": head.get("ticket"), "stage": head.get("stage"), "attempt": head.get("attempt")}
    if sent_back(s, event.get("agent_id")) >= SEND_BACKS:
        lib.log(s, event, dict(row, event="skills_missing", skills_missing=missing))
        return None
    # logged before blocking: if the log cannot be written, the agent is not held in a loop
    lib.log(s, event, dict(row, event="skill_sent_back"))
    return {"decision": "block", "reason": "You did not load these skills of your header: %s. Load each with the "
            "Skill tool, check your work against them, then give your final reply again." % ", ".join(missing)}


lib.run(hook)
