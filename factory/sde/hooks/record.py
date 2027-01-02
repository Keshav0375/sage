"""Every event of an SDE chat: one JSON line in memory/sde/<epic folder>/<run>/events.jsonl.

Of a tool input only the path, the skill and the first 80 characters of a command are kept, secrets redacted.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402


def hook(event):
    s = lib.session(event)
    if not s:
        return
    name = event.get("hook_event_name")
    args = event.get("tool_input") or {}
    tool = event.get("tool_name")
    head = lib.agent_header(event)
    row = {"tool": tool}
    if tool in ("Agent", "Task"):
        # the row of a spawn carries the child's ticket and stage; its own transcript does not exist yet
        head = lib.header(str(args.get("prompt") or ""))
        row["spawn"] = args.get("subagent_type")
    row.update(ticket=head.get("ticket"), stage=head.get("stage"), attempt=head.get("attempt"))
    path = args.get("file_path") or args.get("path") or args.get("notebook_path")
    if path:
        row["path"] = lib.redact(str(path))
    if tool == "Skill":
        row["skill"] = args.get("skill")
    if tool == "Bash":
        row["cmd"] = lib.redact(str(args.get("command") or ""))[:80]
    if name == "PostToolUse":
        response = event.get("tool_response")
        row["ok"] = not (isinstance(response, dict) and (response.get("is_error") or response.get("isError")))
    if name == "PostToolUseFailure":
        row["ok"] = False
    if name == "SubagentStop":
        import re

        if str(head.get("ticket") or "-") != "-":
            row["sha"] = lib.head_sha(s, head["ticket"])  # ship.py wants a PASS on the commit it ships

        if event.get("agent_type") == "sde:research-checker":
            # the researcher can write after this check: engine.py compares
            row["checked"] = file_hash(os.path.join(lib.state_dir(s), str(head.get("ticket") or ""), "research.md"))

        text = str(event.get("last_assistant_message") or "").strip()
        verdict = re.match(r"\W*(PASS|FAIL|DONE)\b[\s*:]*(.*)", text.split("\n")[0]) if text else None
        if verdict:
            row["verdict"] = verdict.group(1)
            if verdict.group(1) == "FAIL":
                # apart, as engine.parse_failure: a slug like lint-secret is no key with a value
                slug, colon, reason = verdict.group(2).partition(":")
                row["failure"] = (lib.redact(slug) + colon + lib.redact(reason))[:200]
    lib.log(s, event, row)


def file_hash(path):
    """The same as file_hash in scripts/common.py."""
    import hashlib

    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return hashlib.sha1(f.read().encode()).hexdigest()
    except OSError:
        return None


lib.run(hook)
