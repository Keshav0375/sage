"""UserPromptSubmit: `SDE: <link|E2>`, `SDE: plan|status|stop E2` run the engine and tell the chat it is SDE.
SessionStart (resume): a resumed SDE chat lost its agents, the engine repeats what they were doing."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402


def hook(event):
    if event.get("hook_event_name") == "SessionStart":
        s = lib.session(event)
        if s and event.get("source") == "resume":
            lib.engine(s["root"], "resume", s["epic"], "--session", s["sid"], timeout=50)
        return None
    first = str(event.get("prompt") or "").lstrip().split("\n")[0]
    if first[:4].lower() != "sde:":
        return None
    words = first[4:].split()
    verb = words.pop(0).lower() if words and words[0].lower() in ("plan", "status", "stop") else "start"
    if not words:
        return context("The user typed SDE with no epic. Tell them the forms: `SDE: <epic link | E2>`, "
                       "`SDE: plan E2`, `SDE: status E2`, `SDE: stop E2`. Do nothing else.")
    ref = words[0] if "/" in words[0] else words[0].upper()
    args = [verb, ref]
    if verb in ("start", "plan"):
        args = ["start", ref, "--session", str(event.get("session_id"))] + (["--plan"] if verb == "plan" else [])
    code, out = lib.engine(lib.root(event), *args, timeout=160)
    if code:
        return context("SDE `%s %s` failed (engine exit %d). Tell the user this and do nothing else:\n%s"
                       % (verb, ref, code, out))
    if verb == "status":
        return context("The user asked for SDE status. Show them this as it is and do nothing else:\n" + out)
    if verb == "stop":
        return context("The user stopped the SDE run. Start no more agents; tell them the result:\n" + out)
    return context("This chat is now SDE. Load the skill sde:run with the Skill tool and follow it now. SDE replaces "
                   "the boss routing in this chat: no scope gate, no questions. Start no second agent for a ticket "
                   "and stage this chat still has running.\nengine.py output:\n" + out)


def context(text):
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}


lib.run(hook)
