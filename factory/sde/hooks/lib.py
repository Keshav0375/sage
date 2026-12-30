"""What the SDE hooks share: the hook input, the session, state files, the event log, engine.py calls.

A chat is an SDE chat only when context/.runtime/sde/sessions/<session_id>.json exists.
"""

import json
import os
import sys

PLUGIN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def common():
    """scripts/common.py: what the engine and the hooks share."""
    scripts = os.path.join(PLUGIN, "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    import common

    return common


def redact(text):
    return common().redact(text)


def has_secret(text):
    return common().has_secret(text)


def root(event):
    return os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()


def session(event):
    """The session file of an SDE chat, plus `root` and the epic `folder`. None in every other chat."""
    sid = os.path.basename(str(event.get("session_id") or ""))
    base = root(event)
    path = os.path.join(base, "context", ".runtime", "sde", "sessions", sid + ".json")
    if not sid or not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data.update(root=base, sid=sid, folder=epic_folder(base, data["epic"]))
    return data


def epic_folder(base, epic):
    """`E2` or `E2-llm-gateway` -> the epic's folder name."""
    epics = os.path.join(base, "context", "finadvisor", "epic")
    if not os.path.isdir(os.path.join(epics, epic)):
        for name in sorted(os.listdir(epics) if os.path.isdir(epics) else []):
            if name.startswith(epic + "-"):
                return name
    return epic


def frontmatter(path):
    """`key: <json value>` lines between the two `---`. {} when there is no file."""
    out = {}
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as f:
        if f.readline().strip() != "---":
            return out
        for line in f:
            if line.strip() == "---":
                break
            key, colon, value = line.partition(":")
            if colon:
                try:
                    out[key.strip()] = json.loads(value)
                except ValueError:
                    out[key.strip()] = value.strip()
    return out


def state_dir(s):
    return os.path.join(s["root"], ".epic", "finadvisor", s["folder"])


def events_path(s):
    return os.path.join(s["root"], "memory", "sde", s["folder"], str(s["run"]), "events.jsonl")


def log(s, event, row):
    """Append one line to the run's events.jsonl; empty fields are left out."""
    import datetime

    full = {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"),
        "event": event.get("hook_event_name"),
        "session": s["sid"],
        "agent": event.get("agent_id"),
        "agent_type": event.get("agent_type"),
    }
    full.update(row)
    path = events_path(s)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        # one write call, so lines of parallel agents do not mix
        os.write(fd, (json.dumps({k: v for k, v in full.items() if v is not None}) + "\n").encode())
    finally:
        os.close(fd)


def head_sha(s, ticket):
    """HEAD of the ticket's worktree, or None."""
    import subprocess

    path = os.path.join(s["root"], "context", ".runtime", "sde", "worktrees", os.path.basename(ticket))
    if not os.path.exists(os.path.join(path, ".git")):
        return None
    done = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
    return done.stdout.strip() or None


def header(text):
    """The SDE header fields of an agent prompt; lines before `step:` are not part of it."""
    import re

    start = re.search(r"(?m)^step:", text or "")
    if not start:
        return {}
    text = text[start.start():]
    out = {}
    for key, value in re.findall(r"(?m)^(step|model|epic|ticket|stage|skills|goal|inputs|output|done-when):[ \t]*(.*)$", text):
        out.setdefault(key, value.strip())
    effort = re.search(r"effort:[ \t]*(\S+)", text)  # `model: <m>  effort: <e>` share a line
    if effort:
        out["effort"] = effort.group(1)
    attempt = re.search(r"attempt:\s*(\d+)", out.get("step", ""))
    if attempt:
        out["attempt"] = int(attempt.group(1))
    if out.get("done-when") == "":
        item = re.search(r"(?m)^done-when:[ \t]*\n[ \t]*-[ \t]*(\S.*)$", text)
        out["done-when"] = item.group(1) if item else ""
    return out


def skill_names(value):
    return [n.strip() for n in (value or "").split(",") if n.strip().strip("-")]


def transcript(event):
    """The rows of the stopping or acting agent's transcript (it does not exist yet at SubagentStart)."""
    path = event.get("agent_transcript_path")
    main = event.get("transcript_path") or ""
    if not path and main and event.get("agent_id"):
        path = os.path.join(main[: -len(".jsonl")], "subagents", "agent-%s.jsonl" % event["agent_id"])
    if not path or not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def agent_header(event):
    """The header of the first prompt of the agent this event belongs to; {} for the main chat."""
    if not event.get("agent_id"):
        return {}
    for row in transcript(event):
        if row.get("type") == "user":
            content = (row.get("message") or {}).get("content")
            if isinstance(content, list):
                content = "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
            return header(content)
    return {}


def engine(s_root, *args, timeout=25):
    """Run engine.py; returns (exit code, output text)."""
    import subprocess

    done = subprocess.run(
        [sys.executable, "-I", os.path.join(PLUGIN, "scripts", "engine.py"), *args],
        cwd=s_root, env=dict(os.environ, CLAUDE_PROJECT_DIR=s_root),
        capture_output=True, text=True, timeout=timeout,
    )
    return done.returncode, (done.stdout.strip() + ("\n" + done.stderr.strip() if done.returncode else "")).strip()


def run(hook):
    """Read the event and run the hook. A hook never breaks the chat: any error exits 0."""
    event = None
    try:
        event = json.load(sys.stdin)
        out = hook(event)
        if out:
            print(json.dumps(out))
    except Exception as error:
        try:
            s = session(event)
            if s:
                log(s, event, {"error": "%s: %s" % (type(error).__name__, redact(str(error))[:160]),
                               "hook": os.path.basename(sys.argv[0]), "ok": False})
        except Exception:
            pass
    sys.exit(0)
