"""Append one JSON line per hook event to <trace_dir>/<yyyy-mm-dd>.jsonl.

Reads the hook input from stdin. Never blocks the session: any error exits 0.
"""

import datetime
import json
import os
import sys


def trace_dir() -> str:
    configured = os.environ.get("CLAUDE_PLUGIN_OPTION_TRACE_DIR", "").strip()
    if configured:
        return os.path.expanduser(configured)
    return os.path.join(os.environ.get("CLAUDE_PLUGIN_DATA", "."), "traces")


def add_usage(row: dict, event: dict) -> None:
    """Token usage of the agent that stopped (SubagentStop) or the main loop so far (Stop)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from usage import transcript_usage, total_of  # noqa: E402  (same folder)

    main = event.get("transcript_path") or ""
    if event.get("hook_event_name") == "SubagentStop":
        path = event.get("agent_transcript_path") or ""
        if not path and main and event.get("agent_id"):
            session_dir = main[: -len(".jsonl")] if main.endswith(".jsonl") else main
            path = os.path.join(session_dir, "subagents", f"agent-{event['agent_id']}.jsonl")
        row["scope"] = "agent"
    else:
        path = main
        row["scope"] = "session_cumulative"
    if not path or not os.path.exists(path):
        return
    by_model = transcript_usage(path)
    row["tokens"] = total_of(by_model)
    row["models"] = sorted(by_model)


def record(event: dict) -> dict:
    name = event.get("hook_event_name", "")
    row = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "event": name,
        "session": event.get("session_id"),
        "cwd": event.get("cwd"),
    }
    if event.get("agent_id"):
        row["agent_id"] = event.get("agent_id")
    if event.get("agent_type"):
        row["agent_type"] = event.get("agent_type")
    if name in ("SubagentStop", "Stop"):
        add_usage(row, event)
    if name == "PostToolUse":
        row["tool"] = event.get("tool_name")
        response = event.get("tool_response")
        if isinstance(response, dict):
            row["ok"] = not (response.get("is_error") or response.get("isError") or response.get("error"))
    if name == "PostToolUseFailure":
        row["tool"] = event.get("tool_name")
        row["ok"] = False
        row["error"] = str(event.get("error") or "")[:160]
    if name == "SubagentStart":
        row["model"] = event.get("model")
    if name in ("SessionStart", "SessionEnd", "PreCompact"):
        row["reason"] = event.get("source") or event.get("reason") or event.get("trigger")
    return row


def main() -> None:
    try:
        event = json.load(sys.stdin)
        row = record(event)
        directory = trace_dir()
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, datetime.date.today().isoformat() + ".jsonl")
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


if __name__ == "__main__":
    main()
