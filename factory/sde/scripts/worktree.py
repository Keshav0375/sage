"""One git worktree of FinAdvisor per ticket.

    worktree.py create E2-T1
    worktree.py run E2-T1 [--slot integration|compose] -- <cmd>
    worktree.py remove E2-T1                               # only when merged and clean

`run` gives the ticket its own compose project name and ports. It returns within 9 minutes: exit 3 and
"PENDING: run the same command again" while the command (or the wait for a slot) still goes on.
A command that runs longer than `job_timeout_min` (limits.yaml) is killed: exit 124.
`--slot compose` is one exclusive slot for checks with fixed ports (tests/compose/check_compose.sh).
"""

import argparse
import contextlib
import fcntl
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402


def create(key):
    t = c.ticket(key)
    path, repo, branch = c.worktree_path(key), c.repo(), t.get("branch") or c.branch(t)
    with c.lock("worktree"):
        if os.path.exists(os.path.join(path, ".git")):
            return path
        c.git(repo, "fetch", "origin", "master", check=False)
        c.git(repo, "worktree", "prune")
        if c.git(repo, "rev-parse", "--verify", "--quiet", "refs/heads/" + branch, check=False).returncode == 0:
            c.git(repo, "worktree", "add", path, branch)
        else:
            c.git(repo, "worktree", "add", "--no-track", "-b", branch, path, "origin/master")
    install(path)
    return path


def install(path):
    """The backend dependencies, so that the first test of an agent runs. npm ci stays with the frontend commands."""
    backend = os.path.join(path, "backend")
    if not os.path.exists(os.path.join(backend, "poetry.lock")):
        return
    try:
        r = c.sh(["poetry", "install", "--no-interaction"], cwd=backend, timeout=480)
        problem = (r.stderr or r.stdout).strip()[-300:] if r.returncode else ""
    except (OSError, subprocess.TimeoutExpired) as e:
        problem = type(e).__name__
    if problem:
        print("the dependencies are not installed: run `poetry install` in backend/. %s" % problem, file=sys.stderr)


def remove(key):
    t = c.ticket(key)
    path, repo = c.worktree_path(key), c.repo()
    if t.get("status") != "done":
        raise c.Refuse("%s is not merged: the worktree stays" % key)
    with c.lock("worktree"):
        if os.path.exists(path):
            if c.git(path, "status", "--porcelain").stdout.strip():
                raise c.Refuse("%s has uncommitted work: the worktree stays" % path)
            branch = c.git(path, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
            c.git(repo, "worktree", "remove", path)
            # -D: the PR is squash-merged, so git cannot see the branch as merged
            if branch not in ("HEAD", "master", "main"):
                c.git(repo, "branch", "-D", branch, check=False)


def environment(key, ports_too=True):
    """The ticket's own compose project names and host ports, so two stacks never collide."""
    epic, n = c.num(key)
    base = 20000 + (epic * 100 + n) * 10
    name = "sde-" + key.lower()
    env = dict(os.environ, COMPOSE_PROJECT_NAME=name, INTEGRATION_PROJECT=name + "-it", UI_PORT=str(base + 9))
    if not ports_too:
        return env
    path = c.worktree_path(key)
    files = [os.path.join(path, ".env.integration"), os.path.join(path, ".env.example")]
    text = "".join(c.read(f) for f in files + sorted(glob.glob(os.path.join(path, "docker-compose*.yml"))))
    names = sorted(set(re.findall(r"\b[A-Z][A-Z0-9_]*_HOST_PORT\b", text)))
    ports = {p: str(base + i) for i, p in enumerate(names)}
    if "POSTGRES_HOST_PORT" in ports:
        ports["DB_PORT"] = ports["POSTGRES_HOST_PORT"]
    env.update(ports)
    source = c.read(files[0])
    if source:
        for port, value in ports.items():
            source, found = re.subn(r"(?m)^%s=.*$" % port, "%s=%s" % (port, value), source)
            if not found:
                source = source.rstrip("\n") + "\n%s=%s\n" % (port, value)
        # the Makefile reads ports from ENV_FILE; the copy lives outside the worktree, so git never sees it
        copy = c.runtime("env", key + ".env")
        c.write(copy, source)
        env["ENV_FILE"] = copy
    return env


@contextlib.contextmanager
def slot(count):
    """Hold one of `count` integration slots; wait while all are taken."""
    os.makedirs(c.runtime("locks"), exist_ok=True)
    files = [open(c.runtime("locks", "integration-%d.lock" % i), "w") for i in range(count)]
    try:
        while True:
            for f in files:
                try:
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    continue
                yield
                return
            time.sleep(1)
    finally:
        for f in files:
            f.close()


def run(key, slot_name, cmd, job):
    """In the job process: hold the slot, run the command in the worktree."""
    if slot_name == "integration":
        held = slot(c.load_yaml("limits.yaml")["integration_slots"])
    else:
        # the ticket ports are 20000-29999, the fixed ones of check_compose.sh are not: no overlap with integration
        held = c.lock("compose") if slot_name == "compose" else contextlib.nullcontext()
    with held:
        c.deadline(job, key, c.load_yaml("limits.yaml")["job_timeout_min"])
        sys.stdout.flush()
        # exported ports would win over the env files the compose check writes itself
        return subprocess.run(cmd, cwd=c.worktree_path(key), env=environment(key, slot_name != "compose")).returncode


def main():
    argv = sys.argv[1:]
    cmd = []
    if "--" in argv:
        argv, cmd = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=("create", "remove", "run"))
    ap.add_argument("ticket")
    ap.add_argument("--slot", choices=("integration", "compose"))
    ap.add_argument("--job", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    try:
        c.ticket(a.ticket)  # also refuses anything that is not a ticket key before it becomes a path
        if a.action == "create":
            print(create(a.ticket))
        elif a.action == "remove":
            remove(a.ticket)
            print("removed %s" % c.worktree_path(a.ticket))
        else:
            if not cmd:
                raise c.Refuse("run needs -- <cmd>")
            if not c.head(a.ticket):
                raise c.Refuse("no worktree for %s: worktree.py create %s" % (a.ticket, a.ticket))
            slot_name = "compose" if any("check_compose" in word for word in cmd) else a.slot
            if a.job:
                return c.supervise(a.job, a.ticket, lambda: run(a.ticket, slot_name, cmd, a.job))
            name = "run-" + hashlib.sha1(json.dumps([slot_name, cmd]).encode()).hexdigest()[:10]
            options = ["--slot", slot_name] if slot_name else []
            return c.job(a.ticket, name, lambda folder: [os.path.abspath(__file__), "run", a.ticket, "--job", folder,
                                                         *options, "--", *cmd])
    except c.Refuse as e:
        print(e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
