"""PreToolUse in an SDE chat. Refuses:
- an sde agent spawn that is incomplete, out of order, over budget or from an older chat of the epic,
  and any other agent type started by an SDE agent;
- a write by tool or by an obvious Bash command to what only the scripts and hooks write (state.md,
  ship.md, facts.json, memory/sde/, the session files), and a Bash write of a secret into .epic/;
- shipping commands run by an SDE agent (only ship.py ships).
"""

import os
import re
import shlex
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib  # noqa: E402

HEADER = ("step", "model", "effort", "epic", "ticket", "stage", "skills", "goal", "inputs", "output", "done-when")

# shortcut: reads the command text only; a script file, an alias or a variable that pushes or writes
# passes. The GitHub branch rules and the PASS check of ship.py are the real fence.
OPTS = (r"(?:\s+(?:-C|-c|-R|--repo|--region|--profile|--git-dir|--work-tree|--namespace)(?:\s+|=)\S+"
        r"|\s+-[\w-]+(?:=\S+)?)*\s+")
AT = r"^(?:\S*/)?"
FORBIDDEN = [
    ("git push", AT + "git" + OPTS + r"(?:subtree\s+)?(?:push|send-pack)\b"),
    ("gh pr create|merge", AT + "gh" + OPTS + "pr" + OPTS + r"(?:create|merge)\b"),
    ("gh issue close", AT + "gh" + OPTS + "issue" + OPTS + r"close\b"),
    ("terraform apply|destroy", AT + "(?:terraform|tofu)" + OPTS + r"(?:apply|destroy)\b"),
    ("an aws write", AT + "aws" + OPTS + r"(?:s3\s+(?:cp|mv|rm|sync|mb|rb)\b|[\w-]+\s+(?:batch-)?(?:create|delete|put|update|"
     r"terminate|remove|run|start|stop|modify|attach|detach|register|deregister|invoke|send|publish|set|tag|untag|reboot|"
     r"restore|associate|disassociate|enable|disable|import|copy|deploy|add|execute|cancel|reset|revoke|authorize|rotate|"
     r"purge|promote|release|allocate|write)(?![\w]))"),
]

PUNCT = ";&|()<>\n`"
# words in front of the command that runs
WRAP = {"sudo", "env", "nohup", "time", "timeout", "nice", "stdbuf", "setsid", "xargs", "exec", "command", "builtin",
        "if", "then", "elif", "else", "while", "until", "do", "!", "{", "}"}
SHELLS = {"sh", "bash", "zsh", "dash"}
# named anywhere outside a quoted heredoc's body, the body may be fed to it
FEEDS = r"(?<![\w.-])(?:sh|bash|zsh|dash|ksh|eval|source|ssh|SHELL|BASH)(?![\w.-])|(?:^|[;&|(`\n])[ \t]*\.[ \t]"
HEREDOC = r"<<(-?)[ \t]*((?:'[^'\n]*'|\"[^\"\n]*\"|\\.|[^\s;&|()<>`'\"\\])+)"
# stand for a backtick and $( inside single quotes: text, not commands
MARKS = (("`", "\x01"), ("$(", "\x02"))
# what only engine.py, ship.py, epic_facts.py and the hooks write: the first three names under .epic/,
# the two folders anywhere
EPIC_FILES = r"(?:^|/)(?:state\.md|ship\.md|facts\.json)$"
OURS = r"(?:^|/)memory/sde(?:/|$)|(?:^|/)\.runtime/sde/sessions(?:/|$)"
# removing or moving one of these folders takes its state.md with it
STATE_DIR = r"(?:^|/)\.epic(?:/[^/.]+){0,2}(?:/(?:e\d+-t\d+|\*))?(?:/\*)?/?$"


def deny(reason):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": "SDE: " + reason}}


# ---- Bash ----

def split(text):
    """(words, redirect targets) of each command of a command line."""
    lex = shlex.shlex(text, posix=True, punctuation_chars=PUNCT)
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    try:
        tokens = list(lex)
    except ValueError:  # an open quote, mostly in a heredoc: quotes only separate words then
        tokens = re.findall(r"[;&|()<>\n`]+|[^\s;&|()<>`\"']+", text)
    words, targets, take = [], [], None
    for token in tokens + [";"]:
        if token and set(token) <= set(PUNCT):
            if ">" in token or "<" in token:
                if len(words) > 1 and words[-1] in ("0", "1", "2"):
                    words.pop()  # the 2 of 2>/dev/null is no argument
                take = ">" if ">" in token else "<"
                continue
            yield words, targets
            words, targets, take = [], [], None
        elif take:
            targets += [token] if take == ">" else []
            take = None
        else:
            words.append(token)


def mark(text, back=False):
    for real, sign in MARKS:
        text = text.replace(sign, real) if back else text.replace(real, sign)
    return text


def prepare(script):
    """A script as split() should read it: without comments and without the bodies of quoted heredocs that
    no shell reads, and with a backtick or $( inside single quotes marked as text."""
    out, bodies, stack, pending, i = [], set(), [""], [], 0
    while i < len(script):
        char, size = script[i], 1
        if script.startswith("\\\n", i):  # a continued line
            i += 2
            continue
        if char == "\\":
            size = 2
        elif script.startswith("$(", i):
            stack.append("(")
            size = 2
        elif char == "`":
            stack.pop() if stack[-1] == "`" else stack.append("`")
        elif char == '"':
            stack.pop() if stack[-1] == '"' else stack.append('"')
        elif stack[-1] == '"':
            pass  # a quote, # or << in double quotes is a plain character
        elif char == "'":
            quoted = r"'(?:\\.|[^'\\])*'" if i and script[i - 1] == "$" else r"'[^']*'"
            found = re.compile(quoted, re.S).match(script, i)
            if found:  # an open quote is left to split()
                out.append(mark(found.group()))
                i = found.end()
                continue
        elif char == "(":
            stack.append("(")
        elif char == ")" and stack[-1] == "(":
            stack.pop()
        elif char == "#" and (i == 0 or script[i - 1] in " \t\n;&|()<>"
                             and not (out and out[-1][:1] == "\\")):
            end = script.find("\n", i)
            i = len(script) if end < 0 else end
            continue
        elif script.startswith("<<<", i):
            size = 3
        elif script.startswith("<<", i):
            found = re.compile(HEREDOC).match(script, i)
            if found:
                pending.append(found.groups())
                size = found.end() - i
        elif char == "\n" and pending:
            out.append(char)
            i += 1
            for dash, word in pending:
                delimiter = re.sub(r"['\"\\]", "", word)
                end = re.compile(r"(?m)^%s%s$" % (r"\t*" if dash else "", re.escape(delimiter))).search(script, i)
                if not end:
                    break  # no end line: read the rest as commands
                if delimiter != word:
                    bodies.add(len(out))
                out.append(script[i:end.end()])
                i = end.end() + 1
                out.append(script[end.end():i])
            pending = []
            continue
        out.append(script[i:i + size])
        i += size
    skeleton = "".join(part for n, part in enumerate(out) if n not in bodies)
    fed = re.search(FEEDS, re.sub(r"['\"\\]", "", skeleton))
    return "".join(out) if fed else skeleton


def commands(text, depth=0, script=True):
    """(words from the command name on, redirect targets), also of what a shell, eval, $(...) or
    worktree.py run is given to run. `script` is False for a word that holds a substitution: its quotes
    were already read."""
    for words, targets in split(prepare(text) if script else text):
        wrapped = False
        while words:
            if re.match(r"\w+=", words[0]) or os.path.basename(words[0]) in WRAP:
                wrapped = True
            elif not (wrapped and re.match(r"-|\d", words[0])):
                break
            words = words[1:]
        yield words, targets
        if depth == 3:
            continue
        for word in words:
            if "$(" in word or "`" in word:
                yield from commands(word, depth + 1, script=False)
        inner = []
        name = os.path.basename(words[0]) if words else ""
        if name == "eval":
            inner.append(" ".join(words[1:]))
        if name in SHELLS:
            inner += [words[i + 1] for i in range(1, len(words) - 1) if re.match(r"-[a-z]*c$", words[i])]
        if "--" in words and any(os.path.basename(w) == "worktree.py" for w in words):
            inner.append(shlex.join(words[words.index("--") + 1:]))
        for given in inner:
            yield from commands(mark(given, back=True), depth + 1)


def gh_api_write(words):
    """gh api with a writing method, or with fields and no method (gh then sends a POST)."""
    if not words or os.path.basename(words[0]) != "gh" or "api" not in words[1:4]:
        return False
    method, fields = None, False
    for i, word in enumerate(words):
        found = re.match(r"(?:-X|--method(?==|$))=?(.*)$", word)
        if found:
            method = (found.group(1) or "".join(words[i + 1:i + 2])).upper()
        elif re.match(r"-[fF]|--(?:raw-)?field\b|--input\b", word):
            fields = True
    return method not in ("GET", "HEAD") if method else fields


def forbidden(command):
    for words, _ in commands(command):
        # blanks inside a word are no word breaks for the patterns
        line = " ".join(re.sub(r"\s+", "_", w) for w in words)
        label = next((label for label, pattern in FORBIDDEN if re.search(pattern, line)), None)
        if label or gh_api_write(words):
            return label or "a writing gh api call"
    return None


def protected(path):
    if "/.runtime/sde/worktrees/" in path:  # a ticket's worktree is code: it may hold such files of its own
        return False
    # a variable may stand for .epic: taken as under it
    return bool(re.search(OURS, path) or re.search(EPIC_FILES, path) and re.search(r"(?:^|/)\.epic/|\$", path))


def copied(words, dirs):
    """(sources, what is written) of a cp or mv: the destination, and the files put into it when it is a folder."""
    args, dest, rest = [], None, iter(words[1:])
    for word in rest:
        if word in ("-t", "--target-directory"):
            dest = next(rest, None)
        elif word.startswith("--target-directory="):
            dest = word.split("=", 1)[1]
        elif not word.startswith("-"):
            args.append(word)
    into = dest is not None
    if dest is None and args:
        dest = args.pop() if len(args) > 1 else args[0]
    if dest is None:
        return args, []
    into = into or dest.endswith("/") or len(args) > 1 or any(os.path.isdir(os.path.join(d, dest)) for d in dirs)
    return args, [dest] + [os.path.join(dest, os.path.basename(a.rstrip("/"))) for a in args if into]


def bash_write(command, cwd):
    """Why this command may not write what it writes, or None."""
    into_epic, here, dirs = False, cwd, [cwd]  # where a `cd` may have led: a word counts if any makes it ours
    for words, targets in commands(command):
        name = os.path.basename(words[0]) if words else ""
        args = [w for w in words[1:] if not w.startswith("-")]
        if name in ("cd", "pushd") and args:
            here = os.path.normpath(os.path.join(here, args[0]))
            dirs += [here, os.path.join(cwd, args[0])]  # the second: a `cd` in a subshell ended
        written, removed = list(targets), []
        if name in ("cp", "mv"):
            sources, ends = copied(words, dirs)
            written += ends
            removed = sources if name == "mv" else []
        elif name == "rm":
            removed = args
        elif name in ("tee", "truncate", "dd") or (
                name in ("sed", "perl") and any(re.match(r"-[a-zA-Z]*i|--in-place", w) for w in words[1:])):
            written += args
        for word, gone in [(w, False) for w in written] + [(w, True) for w in removed]:
            for folder in dirs:
                path = os.path.normpath(os.path.join(folder, re.sub(r"^\w+=", "", word))).lower()
                if protected(path) or gone and re.search(STATE_DIR, path):
                    return "%s is written by the engine and the hooks only" % word
                into_epic |= not gone and bool(re.search(r"/\.epic(?:/|$)|/decision\.md$|/follow-ups/", path))
        if re.match(r"python[\d.]*$", name) and "-c" in words:
            code = " ".join(words)
            if re.search(r"memory/sde|\.runtime/sde/sessions", code) or (
                    re.search(r"state\.md|ship\.md|facts\.json", code)
                    and any(".epic" in part for part in [code] + dirs)):
                return "python -c may not name the engine's files; read them with cat"
    if into_epic and lib.has_secret(command):
        return ".epic/ is saved in git: take the secret or email address out of the text first"
    return None


def file_write(s, path):
    """Write, Edit, NotebookEdit."""
    base = os.path.realpath(s["root"])
    name = os.path.relpath(os.path.realpath(os.path.join(base, path)), base).lower()
    if re.match(r"\.epic/(?:.*/)?(?:state\.md|ship\.md|facts\.json)$|memory/sde/|context/\.runtime/sde/sessions/", name):
        return "%s is written by the engine and the hooks only; record a result with engine.py done" % path
    return None


# ---- agents ----

def stage_agents(stage):
    """The worker, check and helpers of a stage, from blueprint.yaml (the map engine.py runs on)."""
    c = lib.common()
    return c.stage_agents(c.load_yaml("blueprint.yaml"), stage)


def spawn(s, kind, prompt):
    h = lib.header(prompt)
    missing = [k for k in HEADER if k not in h or (k not in ("skills", "inputs") and not h[k])]
    if missing:
        return ("incomplete header for %s, missing: %s. Start the prompt with the output of "
                "`engine.py brief` and add goal and done-when." % (kind, ", ".join(missing)))
    if lib.epic_folder(s["root"], h["epic"]) != s["folder"]:
        return "this run is for %s, the header says epic %s." % (s["folder"], h["epic"])
    name, ticket, stage = kind[4:], h["ticket"], h["stage"]
    epic = lib.frontmatter(os.path.join(lib.state_dir(s), "state.md"))
    if epic.get("sessions") and epic["sessions"][-1] != s["sid"]:
        return "another chat runs %s now; start no more agents here." % s["epic"]
    if epic.get("status") in ("stopped", "done"):
        return "the run is %s; start no more agents." % epic["status"]
    if name == "executor":
        if s.get("mode") == "plan":
            return "this is a plan-only run; no executor."
        status = (epic.get("tickets") or {}).get(ticket)
        if not (status == "running" or (status == "todo" and epic.get("stage") == "tickets")):
            return ("no executor for %s now (ticket %s, epic stage %s). Ask `engine.py next`."
                    % (ticket, status, epic.get("stage")))
    else:
        if ticket == "-":
            open_stage = epic.get("stage")
        else:
            state = lib.frontmatter(os.path.join(lib.state_dir(s), os.path.basename(ticket), "state.md"))
            if state.get("status") in ("done", "blocked", "waiting"):
                return "%s is %s; no more agents for it." % (ticket, state["status"])
            open_stage = state.get("stage")
        if stage != open_stage:
            return "wrong stage: %s of %s is at %s, not %s." % (name, ticket, open_stage, stage)
        if name != "reader" and kind not in stage_agents(stage):
            return "wrong stage: %s is not a worker or check of stage %s." % (kind, stage)
    code, out = lib.engine(s["root"], "brief", h["epic"], ticket, stage, "--agent", kind)
    if code == 2:  # brief refuses what has no work here, and an executor over the budget
        return out
    need = re.search(r"(?m)^skills:(.*)$", out) if code == 0 else None
    lacking = [n for n in lib.skill_names(need.group(1) if need else "") if n not in lib.skill_names(h["skills"])]
    if lacking:
        return "the header of %s lacks required skills: %s." % (kind, ", ".join(lacking))
    return None


def hook(event):
    s = lib.session(event)
    if not s:
        return None
    args = event.get("tool_input") or {}
    tool = event.get("tool_name")
    by_sde = str(event.get("agent_type") or "").startswith("sde:")
    reason, row = None, {}
    if tool in ("Agent", "Task"):
        kind = str(args.get("subagent_type") or "")
        if kind.startswith("sde:"):
            reason = spawn(s, kind, str(args.get("prompt") or ""))
        elif by_sde:
            reason = "SDE agents start only sde:* agents, not %r." % kind
        # the engine takes a refused spawn off what is running
        head = lib.header(str(args.get("prompt") or ""))
        row = {"spawn": kind, "ticket": head.get("ticket"), "stage": head.get("stage")}
    elif tool in ("Write", "Edit", "NotebookEdit"):
        reason = file_write(s, str(args.get("file_path") or args.get("notebook_path") or ""))
    elif tool == "Bash":
        command = str(args.get("command") or "")
        reason = bash_write(command, str(event.get("cwd") or s["root"]))
        label = forbidden(command) if by_sde and not reason else None
        if label:
            reason = "SDE agents may not run %s; ship.py does the shipping." % label
    if not reason:
        return None
    lib.log(s, event, dict(row, event="refused", tool=tool, ok=False, reason=lib.redact(reason)))
    return deny(reason)


lib.run(hook)
