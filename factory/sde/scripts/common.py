"""What engine.py, epic_facts.py, worktree.py, ship.py, report.py and the guard hook share: paths,
YAML, frontmatter, locks, events, cost, git, gh and redaction (the hooks use it too). Stdlib plus the
vendored PyYAML."""

import contextlib
import datetime
import fcntl
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
SDE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "_vendor"))

KEY = re.compile(r"E\d+-T\d+")
# who must have said PASS on the accepted commit before it ships
PROOF = ("sde:reviewer", "sde:tester", "sde:acceptance-checker")

AUTH = r"(?i)(authorization[\"']?\s*[:=]\s*[\"']?)(?:(?:bearer|basic|token)\s+)?[^\s\"',]+"
BEARER = r"(?i)\b(bearer|basic)\s+[\w.~+/=-]{8,}"
NAMED = (r"(?i)((?:api[_-]?key|token|secret|passw(?:or)?d|passphrase|pwd|credential|access[_-]?key|private[_-]?key)"
         r"[\w-]*[\"']?\s*[:=]\s*)(?![\"']?\d+(?![\w-]))(\"[^\"]*\"?|'[^']*'?|[^\s\"',;&]+)")
# shortcut: known token shapes, emails and secret-named keys only; an unnamed random string passes. Add its shape here.
SECRETS = [
    (r"-----BEGIN [A-Z ]*PRIVATE KEY[\s\S]*", "[redacted]"),
    (r"\b(?:sk-[\w-]{8,}|(?:sk|rk)_(?:live|test)_\w{8,}|whsec_[\w+/=]{8,}|npm_\w{10,}|hf_\w{10,}|gh[pousr]_\w{10,}"
     r"|github_pat_\w{10,}|xox[abprs]-[\w-]{8,}|A[KS]IA[0-9A-Z]{12,}|AIza[\w-]{20,}|eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]+)",
     "[redacted]"),
    (r"(//[^/\s:@\"']*:)[^/\s\"']*@", r"\1[redacted]@"),
    (r"((?:^|\s)(?:-u|--user)(?:\s+|=)[\"']?[^\s:\"']+:)[^\s\"']+", r"\1[redacted]"),
    (AUTH, r"\1[redacted]"),
    (BEARER, r"\1 [redacted]"),
    (r"(?i)(--(?:password|passwd|token|secret|api-?key)[ =])(\"[^\"]*\"?|'[^']*'?|\S+)", r"\1[redacted]"),
    # a value that is only digits stays: max_tokens=4096 is no secret
    (NAMED, r"\1[redacted]"),
    (r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b", "[email]"),
]


def redact(text):
    for pattern, to in SECRETS:
        text = re.sub(pattern, to, text)
    return text


def has_secret(text):
    """Refuse a note that holds one. Unlike redact, a value with no digit after these names is prose:
    `tokens: counted from usage`, `Bearer authentication`."""
    return any(pattern not in (AUTH, BEARER, NAMED) or re.search(r"\d", m.group()[len(m.group(1)):])
               for pattern, _ in SECRETS for m in re.finditer(pattern, text))


class Refuse(Exception):
    """A step that is not allowed now. Exit 2 with the reason."""


def root():
    """The sage root: SDE_ROOT, the hook's project dir, or the first parent with context/registry.json."""
    for start in (os.environ.get("SDE_ROOT"), os.environ.get("CLAUDE_PROJECT_DIR"), os.getcwd(), SDE):
        path = os.path.abspath(start) if start else None
        while path:
            if os.path.isfile(os.path.join(path, "context", "registry.json")):
                return path
            path = os.path.dirname(path) if os.path.dirname(path) != path else None
    raise Refuse("no sage root: no context/registry.json above %s" % os.getcwd())


def script(name):
    return "python3 -I %s" % os.path.join(HERE, name)


def load_yaml(name):
    import yaml  # here, so a hook that only redacts does not pay for it

    with open(os.path.join(SDE, name), encoding="utf-8") as f:
        return yaml.safe_load(f)


def workers(stage_def):
    w = stage_def["worker"]
    return w if isinstance(w, list) else [w]


def stage_agents(blueprint, stage):
    """The worker, check and helpers of a stage: who may be started at it."""
    s = blueprint["epic_stages"].get(stage) or blueprint["ticket_stages"].get(stage)
    names = workers(s) + [s.get("check")] + s.get("helpers", []) if s else []
    return {n for n in names if n and n != "script"}


def read(path, default=""):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return default


def write(path, text):
    """Atomic replace, so a reader never sees half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = "%s.tmp%d" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def front(path):
    """`key: <json value>` lines between the first two `---`. {} when there is no file."""
    lines = read(path).split("\n")
    out = {}
    if lines[0].strip() != "---":
        return out
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, colon, value = line.partition(":")
        if colon:
            try:
                out[key.strip()] = json.loads(value)
            except ValueError:
                out[key.strip()] = value.strip()
    return out


def write_front(path, data, body):
    head = "".join("%s: %s\n" % (k, json.dumps(v)) for k, v in data.items())
    write(path, "---\n%s---\n%s\n" % (head, body))


def set_front(path, **values):
    """Change keys of an existing frontmatter and leave every other line as it is."""
    head, sep, rest = read(path)[4:].partition("\n---")
    for key, value in values.items():
        line = "%s: %s" % (key, json.dumps(value))
        head, found = re.subn(r"(?m)^%s:.*$" % re.escape(key), lambda _: line, head)
        if not found:
            head += "\n" + line
    write(path, "---\n" + head + sep + rest)


def epics_dir():
    return os.path.join(root(), "context", "finadvisor", "epic")


def resolve_epic(ref):
    """`E2`, the folder name, or the epic's issue URL -> the folder name under context/finadvisor/epic."""
    names = sorted(n for n in os.listdir(epics_dir()) if re.match(r"E\d+-", n))
    issue = re.search(r"github\.com/([\w.-]+/[\w.-]+)/issues/(\d+)", ref)
    for name in names:
        if issue:
            have = front(os.path.join(epics_dir(), name, "epic.md")).get("issue") or {}
            if have.get("repo") == issue.group(1) and have.get("number") == int(issue.group(2)):
                return name
        elif ref.upper() == name.split("-")[0] or ref == name:
            return name
    raise Refuse("no epic for %r under context/finadvisor/epic" % ref)


def epic_key(folder):
    return folder.split("-")[0]


def num(key):
    return [int(n) for n in re.findall(r"\d+", key)]


def tickets(folder):
    """{key: frontmatter plus `file`} of the epic's ticket files, in build order."""
    out = {}
    for path in glob.glob(os.path.join(epics_dir(), folder, "tickets", "*.md")):
        data = front(path)
        if KEY.fullmatch(str(data.get("key"))):
            out[data["key"]] = dict(data, file=path)
    return {k: out[k] for k in sorted(out, key=num)}


def ticket(key):
    if not KEY.fullmatch(key):
        raise Refuse("not a ticket key: %r" % key)
    found = tickets(resolve_epic(key.split("-")[0])).get(key)
    if not found:
        raise Refuse("no ticket file for %s" % key)
    return found


def epic_dir(folder):
    return os.path.join(root(), ".epic", "finadvisor", folder)


def runtime(*parts):
    return os.path.join(root(), "context", ".runtime", "sde", *parts)


@contextlib.contextmanager
def lock(name):
    os.makedirs(runtime("locks"), exist_ok=True)
    with open(runtime("locks", name + ".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def run_dir(folder, run):
    return os.path.join(root(), "memory", "sde", folder, run)


def events_path(folder, run):
    return os.path.join(run_dir(folder, run), "events.jsonl")


def events_size(folder, run):
    try:
        return os.path.getsize(events_path(folder, run))
    except OSError:
        return 0


def events(folder, run, offset=0):
    """The rows written after byte `offset`; a half-written line or one that is no object is skipped.
    An offset past the end is from a longer file that is gone: everything is read."""
    try:
        with open(events_path(folder, run), "rb") as f:
            f.seek(offset if offset <= os.fstat(f.fileno()).st_size else 0)
            raw = f.read()
    except OSError:
        return []
    rows = []
    for line in raw.splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict):
            rows.append(row)
    return rows


def log(folder, run, **row):
    """Append one line to the run's events; empty fields are left out."""
    row = dict(ts=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="milliseconds"), **row)
    os.makedirs(run_dir(folder, run), exist_ok=True)
    fd = os.open(events_path(folder, run), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        # one write call, so lines of parallel agents do not mix
        os.write(fd, (json.dumps({k: v for k, v in row.items() if v is not None}) + "\n").encode())
    finally:
        os.close(fd)


def file_hash(path):
    """The same as file_hash in hooks/record.py."""
    return hashlib.sha1(read(path).encode()).hexdigest()


def finished(rows):
    """Agents that ended, one dict each, in the order of their last stop. A stop that skill_check
    sent back does not count: the agent is still running."""
    stops, back, last, missing = {}, {}, {}, set()
    for i, row in enumerate(rows):
        agent = row.get("agent")
        if row.get("event") == "SubagentStop":
            stops[agent] = stops.get(agent, 0) + 1
            last[agent] = (i, row)
        elif row.get("event") == "skill_sent_back":
            back[agent] = back.get(agent, 0) + 1
        elif row.get("event") == "skills_missing":
            missing.add(agent)
    return [dict(row, skills_missing=agent in missing)
            for agent, (i, row) in sorted(last.items(), key=lambda kv: kv[1][0])
            if stops[agent] > back.get(agent, 0)]


def unproven(folder, run, key, sha):
    """The PROOF agents whose last verdict on `sha` in the run's events is not PASS. A state.md alone
    proves nothing."""
    passed = {r.get("agent_type"): r.get("verdict") == "PASS" and not r["skills_missing"]
              for r in finished(events(folder, run)) if r.get("ticket") == key and r.get("sha") == sha}
    return [agent for agent in PROOF if not passed.get(agent)]


def cost(sessions, run):
    """USD of the sessions since the run began, from the boss events memory/events/<date>/<session>.jsonl
    and its later parts <session>.<n>.jsonl."""
    began = datetime.datetime.strptime(run, "r%Y%m%d-%H%M%S-%f").astimezone(datetime.timezone.utc)
    since = began.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
    total = 0.0
    for session in sessions:
        base = os.path.join(root(), "memory", "events", "*", os.path.basename(session))
        for path in glob.glob(base + ".jsonl") + glob.glob(base + ".[0-9]*.jsonl"):
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if '"model.called"' in line:
                        try:
                            row = json.loads(line)
                            if str(row.get("ts") or since) >= since:
                                total += float(row["data"].get("cost_usd") or 0)
                        except (ValueError, KeyError, TypeError):
                            continue
    return round(total, 2)


def repo():
    with open(os.path.join(root(), "context", "registry.json"), encoding="utf-8") as f:
        path = json.load(f)["projects"]["finadvisor"]["repos"]["FinAdvisor"]
    return os.path.expanduser(path)


def sh(args, cwd=None, check=False, timeout=180):
    r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if check and r.returncode:
        raise Refuse("%s: %s" % (" ".join(args), (r.stderr or r.stdout).strip()[:400]))
    return r


def git(cwd, *args, check=True):
    return sh(["git", "-C", cwd, *args], check=check)


def gh(*args):
    try:
        return sh(["gh", *args])
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 124, "", "gh did not run: %s" % type(e).__name__)


def auto_merge_off(repo, branch):
    """Turn auto-merge off for the open PR of `branch`. Returns what could not be done."""
    found = gh("pr", "list", "--repo", repo, "--head", branch, "--state", "open", "--json", "url")
    try:
        urls = [p["url"] for p in json.loads(found.stdout or "[]")] if not found.returncode else None
    except ValueError:
        urls = None
    if urls is None:
        return ["auto-merge of %s may still be on: gh pr list failed" % branch]
    return ["auto-merge of %s may still be on: %s" % (url, redact(r.stderr.strip())[:200]) for url in urls
            for r in [gh("pr", "merge", url, "--disable-auto", "--repo", repo)] if r.returncode]


def worktree_path(key):
    return runtime("worktrees", key)


def head(key):
    """HEAD of the ticket's worktree, or None when there is no worktree."""
    path = worktree_path(key)
    if not os.path.exists(os.path.join(path, ".git")):
        return None
    return git(path, "rev-parse", "HEAD").stdout.strip()


def accepted_head(key, sha):
    """True when HEAD is the accepted commit, or only clean merges of origin/master sit on top of it
    (ship.py makes those; an interrupted ship must be able to run again)."""
    path = worktree_path(key)
    at = head(key)
    while at and at != sha:
        parents = git(path, "rev-list", "--parents", "-n", "1", at).stdout.split()[1:]
        if len(parents) != 2 or git(path, "merge-base", "--is-ancestor", parents[1], "origin/master", check=False).returncode:
            return False
        clean = git(path, "merge-tree", "--write-tree", *parents, check=False)
        if clean.returncode or clean.stdout.split()[0] != git(path, "rev-parse", at + "^{tree}").stdout.strip():
            return False
        at = parents[0]
    return bool(at)


# ---- jobs: a Bash call lives 10 minutes at most, so long work runs detached ----

PENDING = "PENDING: run the same command again"


def fingerprint(key):
    """What the worktree holds now; a result counts only for the code it ran on."""
    at = head(key)
    if not at:
        return ""
    path = worktree_path(key)
    digest = hashlib.sha1(subprocess.run(["git", "-C", path, "diff", "HEAD"], capture_output=True).stdout)
    for name in git(path, "ls-files", "-z", "--others", "--exclude-standard").stdout.split("\0"):
        digest.update(name.encode() + b"\0")
        if os.path.isfile(os.path.join(path, name)):  # "" and a nested repo are folders
            with open(os.path.join(path, name), "rb") as f:
                digest.update(f.read())
    return at + digest.hexdigest()


def alive(folder):
    """The job process holds a lock on `alive` for as long as it lives."""
    with open(os.path.join(folder, "alive"), "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


def spawn_job(folder, argv):
    os.makedirs(folder)
    with open(os.path.join(folder, "alive"), "w") as held, open(os.path.join(folder, "log"), "w") as log:
        fcntl.flock(held, fcntl.LOCK_EX)  # the child inherits the file and with it the lock
        subprocess.Popen([sys.executable, "-I", *argv], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         start_new_session=True, pass_fds=(held.fileno(),), cwd=root())


def job(key, name, argv):
    """Start `python3 -I argv(<job dir>)` detached, or attach to the running one, and wait up to 9 minutes.
    Prints its output and returns its exit code once; 3 while it still runs."""
    folder = runtime("jobs", "%s-%s" % (key, name))
    deadline = time.time() + float(os.environ.get("SDE_WAIT_S", "540"))
    first = True
    while True:
        with lock("jobs"):
            done = read(os.path.join(folder, "exit"))
            if done:
                done, output = json.loads(done), read(os.path.join(folder, "log"))
                shutil.rmtree(folder)
                # an old result is dropped and the command runs again when the code changed since, or when it
                # was a refusal (2): what refused it may be gone
                if not first or done["code"] != 2 and done["fingerprint"] == fingerprint(key):
                    print(output, end="", flush=True)
                    return done["code"]
            if first:
                if os.path.isdir(folder) and not alive(folder):
                    shutil.rmtree(folder)  # killed before it wrote a result
                if not os.path.isdir(folder):
                    spawn_job(folder, argv(folder))
                first = False
            elif os.path.isdir(folder) and not alive(folder) and not os.path.exists(os.path.join(folder, "exit")):
                print(read(os.path.join(folder, "log")) + "the job died without a result")
                shutil.rmtree(folder)
                return 1
        if time.time() >= deadline:
            print(PENDING)
            return 3
        time.sleep(0.2)


def deadline(folder, key, minutes):
    """In the detached job: after `minutes`, kill it and everything it started, and leave exit 124."""
    def expire(*_):
        print(json.dumps({"error": "the job passed its time limit of %s min and was stopped" % minutes}), flush=True)
        write(os.path.join(folder, "exit"), json.dumps({"code": 124, "fingerprint": fingerprint(key)}))
        if os.getpgrp() == os.getpid():  # the job leads its own group (start_new_session)
            os.killpg(os.getpid(), signal.SIGKILL)
        os._exit(124)

    signal.signal(signal.SIGALRM, expire)
    signal.setitimer(signal.ITIMER_REAL, minutes * 60)


def supervise(folder, key, work):
    """Inside the detached job: run, then leave the exit code behind."""
    try:
        code = work()
    except Refuse as e:
        print(json.dumps({"error": str(e)}))
        code = 2
    except Exception:
        traceback.print_exc()
        code = 1
    signal.setitimer(signal.ITIMER_REAL, 0)
    sys.stdout.flush()
    write(os.path.join(folder, "exit"), json.dumps({"code": code, "fingerprint": fingerprint(key)}))
    return code


def branch(t):
    """feat/E2-T1-<slug> or spike/E2-T1-<slug>, the slug from the ticket's file name."""
    stem = os.path.basename(t["file"])[:-3]
    return "%s/%s" % ("spike" if t.get("type") == "spike" else "feat", stem)
