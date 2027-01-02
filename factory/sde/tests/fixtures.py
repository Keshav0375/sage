"""A temp sage root, a temp FinAdvisor with a bare origin, a fake gh and a copy of the SDE scripts.
Nothing here reaches GitHub or the real clones."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
EPIC = "E2-llm-gateway"
FAKE_GH = '''#!%s
import json, subprocess, sys
from pathlib import Path
base = Path(__file__).resolve().parent.parent
state = json.loads((base / "gh.json").read_text())
args = sys.argv[1:]
state["calls"].append(args)
def opt(name):
    return args[args.index(name) + 1]
def head(branch):
    return subprocess.run(["git", "-C", str(base / "origin.git"), "rev-parse", branch], capture_output=True, text=True).stdout.strip()
out, code = "", 0
mode = (base / "mode").read_text()
if "--repo" not in args:
    sys.exit("fake gh: %%s without --repo" %% " ".join(args[:2]))
if args[:2] == ["issue", "list"]:
    out = json.dumps([{"number": 101, "state": "OPEN"}])
elif args[:2] == ["issue", "view"]:
    out = json.dumps({"state": "OPEN"})
elif args[:2] == ["pr", "list"]:
    prs = state["prs"]
    if "--head" in args:
        prs = [p for p in prs if p["headRefName"] == opt("--head")]
    if "--state" in args and opt("--state") == "open":
        prs = [p for p in prs if p["state"] == "OPEN"]
    out = json.dumps(prs)
elif args[:2] == ["pr", "merge"]:
    pr = next(p for p in state["prs"] if p["url"] == args[2])
    pr["auto"] = "--disable-auto" not in args
elif args[:2] == ["pr", "create"]:
    url = "https://github.com/o/r/pull/%%d" %% (len(state["prs"]) + 1)
    state["prs"].append({"url": url, "state": "OPEN", "headRefName": opt("--head"), "title": opt("--title"),
                         "headRefOid": head(opt("--head")), "auto": True})
    out = url
elif args[:2] == ["pr", "view"]:
    pr = next(p for p in state["prs"] if p["url"] == args[2])
    if pr["state"] == "OPEN":
        pr["headRefOid"] = head(pr["headRefName"])
        if mode in ("merge", "merged-red", "gate-cancelled"):
            pr["state"] = "MERGED"
        if mode == "close":
            pr["state"] = "CLOSED"
    out = json.dumps(dict(pr, mergeable="CONFLICTING" if mode == "conflict" else "MERGEABLE"))
elif args[:2] == ["pr", "checks"]:
    bucket = {"red": "fail", "merged-red": "fail", "gate-cancelled": "cancel", "pending": "pending"}.get(mode, "pass")
    out = json.dumps([{"name": "backend-gate" if mode == "gate-cancelled" else "backend-unit", "state": bucket, "bucket": bucket,
                       "link": "https://github.com/o/r/actions/runs/77/job/1"}])
    code = 1 if bucket == "fail" else 0
elif args[:2] == ["run", "view"]:
    out = "AssertionError: boom in run " + args[2]
(base / "gh.json").write_text(json.dumps(state))
print(out)
sys.exit(code)
'''


def front(**data):
    return "---\n%s---\nbody\n" % "".join("%s: %s\n" % (k, json.dumps(v)) for k, v in data.items())


class Sde(unittest.TestCase):
    TICKETS = {"E2-T1": {}, "E2-T2": {"depends_on": ["E2-T1"]}, "E2-T3": {}}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.root = self.tmp / "sage"
        self.sde = self.tmp / "sde"
        for name in ("scripts", "templates"):
            shutil.copytree(PLUGIN / name, self.sde / name, ignore=shutil.ignore_patterns("__pycache__"))
        for name in ("blueprint.yaml", "limits.yaml"):
            shutil.copy(PLUGIN / name, self.sde)
        self.set_limit("agents_without_cost", 100000)  # the fake agents cost nothing
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin/gh").write_text(FAKE_GH % sys.executable)
        (self.tmp / "bin/gh").chmod(0o755)
        (self.tmp / "gh.json").write_text(json.dumps({"prs": [], "calls": []}))
        self.gh_mode("merge")
        self.env = dict(os.environ, SDE_ROOT=str(self.root), PATH="%s:%s" % (self.tmp / "bin", os.environ["PATH"]),
                        SDE_POLL_S="0", GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t")
        self.env.pop("CLAUDE_PROJECT_DIR", None)
        self.repo = self.tmp / "FinAdvisor"
        self.git(self.tmp, "init", "-q", "--bare", "-b", "master", "origin.git")
        self.git(self.tmp, "clone", "-q", "origin.git", "FinAdvisor")
        (self.repo / "app.py").write_text("x = 1\n")
        (self.repo / ".env.integration").write_text("DB_PORT=15432\nPOSTGRES_HOST_PORT=15432\nKAFKA_HOST_PORT=29092\n")
        (self.repo / "docker-compose.yml").write_text('ports: ["${API_HOST_PORT:-8000}:8000"]\n')
        self.git(self.repo, "add", ".")
        self.git(self.repo, "commit", "-qm", "init")
        self.git(self.repo, "push", "-q", "origin", "HEAD:master")
        self.write(self.root / "context/registry.json",
                   json.dumps({"projects": {"finadvisor": {"repos": {"FinAdvisor": str(self.repo)}}}}))
        self.folder = self.root / "context/finadvisor/epic" / EPIC
        self.write(self.folder / "epic.md", front(key="E2", title="Gateway", status="todo", depends_on=[], arch_refs=[],
                                                  issue={"repo": "o/r", "number": 355}))
        for key, extra in self.TICKETS.items():
            self.ticket_file(key, **extra)
        self.state_dir = self.root / ".epic/finadvisor" / EPIC

    # ---- basics ----

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def git(self, cwd, *args):
        done = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, env=getattr(self, "env", None))
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout.strip()

    def gh_mode(self, mode):
        """merge | merged-red | gate-cancelled | red | pending | conflict | close: what the fake PR does next."""
        (self.tmp / "mode").write_text(mode)

    def gh(self):
        return json.loads((self.tmp / "gh.json").read_text())

    def ticket_file(self, key, type="story", depends_on=(), status="todo"):
        self.write(self.folder / "tickets" / (key + "-thing.md"),
                   front(key=key, title="Do " + key, type=type, status=status, depends_on=list(depends_on), arch_refs=[],
                         issue={"repo": "o/r", "number": 101}, branch=None, pr=None))

    def set_limit(self, name, value):
        path = self.sde / "limits.yaml"
        lines = ["%s: %s" % (name, value) if l.startswith(name + ":") else l for l in path.read_text().splitlines()]
        path.write_text("\n".join(lines) + "\n")

    def run_script(self, script, *args, env=None):
        return subprocess.run([sys.executable, "-I", "-B", str(self.sde / "scripts" / script), *args],
                              capture_output=True, text=True, env=env or self.env, cwd=str(self.root), timeout=120)

    def engine(self, *args, code=0):
        done = self.run_script("engine.py", *args)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout.strip() if args[0] in ("brief", "status") else json.loads(done.stdout)

    def state(self, key=""):
        text = (self.state_dir / key / "state.md").read_text().split("---")[1]
        return {k: json.loads(v) for k, v in (l.split(": ", 1) for l in text.strip().splitlines())}

    # ---- what the hooks would record ----

    def event(self, **row):
        path = self.root / "memory/sde" / EPIC / self.state()["run"] / "events.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(row) + "\n")

    def agent(self, agent_type, key, stage, verdict="DONE", failure=None):
        self.agents = getattr(self, "agents", 0) + 1
        ident = "a%d" % self.agents
        row = {"ts": "2026-12-29T10:00:00+00:00", "event": "SubagentStop", "agent": ident, "agent_type": agent_type,
               "ticket": key, "stage": stage, "verdict": verdict}
        if failure:
            row["failure"] = failure
        if (self.worktree(key) / ".git").exists():  # as record.py does
            row["sha"] = self.git(self.worktree(key), "rev-parse", "HEAD")
        self.event(**row)
        return ident

    # ---- drivers ----

    def plan_epic(self, areas=None, apart=None, planned_apart=None, start=True):
        """start, then epico and the plan, each with its agents."""
        if start:
            self.engine("start", "E2", "--session", "s1")
        keys = [k for k in self.TICKETS]
        epico = {"epic_ready": True, "reason": "", "done_proof": ["tests pass"],
                 "tickets": {k: {"area": (areas or {}).get(k, ["backend"]), "risk": "low", "extra_depends_on": [],
                                 "not_together_with": (apart or {}).get(k, []), "unclear": "", "demo_inputs": []}
                             for k in keys}}
        self.write(self.state_dir / "epico.md", "# epico\n```json\n%s\n```\n" % json.dumps(epico))
        self.agent("sde:epico", "-", "epico")
        self.engine("done", "E2", "-", "epico", "--result", "pass")
        self.write_execution(planned_apart)
        self.agent("sde:planner", "-", "epic_plan")
        self.agent("sde:plan-checker", "-", "epic_plan", "PASS")
        self.engine("done", "E2", "-", "epic_plan", "--result", "pass")

    def write_execution(self, apart=None):
        plan = {"order": list(self.TICKETS),
                "tickets": {k: {"depends_on": t.get("depends_on", []), "not_together_with": (apart or {}).get(k, [])}
                            for k, t in self.TICKETS.items()}}
        self.write(self.state_dir / "execution.md", "# plan\n```json\n%s\n```\n" % json.dumps(plan))

    def calls(self, *head):
        return [c for c in self.gh()["calls"] if c[:len(head)] == list(head)]

    def spawned(self, agent_type, key, stage, event="PreToolUse"):
        """The record of a spawn (or, with event="refused", the guard's refusal of one)."""
        self.event(event=event, spawn=agent_type, ticket=key, stage=stage, tool="Agent")

    def events_file(self):
        return self.root / "memory/sde" / EPIC / self.state()["run"] / "events.jsonl"

    def action(self, key):
        reply = self.engine("ticket", "E2", key)
        return reply["actions"][0] if reply["actions"] else None

    def worktree(self, key):
        return self.root / "context/.runtime/sde/worktrees" / key

    def commit(self, key, name="code.py", text=None):
        path = self.worktree(key) / name
        self.commits = getattr(self, "commits", 0) + 1
        path.write_text(text or "v = %d\n" % self.commits)
        self.git(self.worktree(key), "add", name)
        self.git(self.worktree(key), "commit", "-qm", "work %d" % self.commits)

    def work(self, key, agent, stage, verdict=None, failure=None):
        """The fake agent: writes its output, the editor commits, then it stops."""
        short = agent.split(":")[1]
        base = self.state_dir / key
        files = {"researcher": "research.md", "research-checker": "research-check.md", "edit-planner": "plan.md",
                 "plan-checker": "plan-check.md", "test-writer": "execution.md", "editor": "execution.md",
                 "reviewer": "review.md", "tester": "tests.md", "ui-tester": "ui-tests.md",
                 "acceptance-checker": "acceptance.md"}
        self.write(base / files[short], "%s by %s\n" % (stage, short))
        if short == "editor":
            self.commit(key)
        maker = short in ("researcher", "edit-planner", "test-writer", "editor")
        self.agent(agent, key, stage, verdict or ("DONE" if maker else "PASS"), failure)

    def sh(self, cmd):
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, env=self.env, cwd=str(self.root))

    def drive(self, key, until=None, fail=None):
        """Follow `engine ticket` like an executor. `fail` = {stage: ["slug: why", ...]} to say FAIL.
        Stops when the ticket is at stage `until` (before its agents) or has no action."""
        fail = fail or {}
        seen = []
        for _ in range(200):
            reply = self.engine("ticket", "E2", key)
            if not reply["actions"] or reply["stage"] == until:
                return reply, seen
            step = reply["actions"][0]
            if step["do"] == "spawn":
                stage = step["stage"]
                seen.append((stage, step["agent"]))
                checker = step["agent"] in ("sde:research-checker", "sde:plan-checker", "sde:reviewer", "sde:tester",
                                            "sde:ui-tester", "sde:acceptance-checker")
                if checker and fail.get(stage):
                    self.work(key, step["agent"], stage, "FAIL", fail[stage].pop(0))
                else:
                    self.work(key, step["agent"], stage)
            else:
                done = self.sh(step["cmd"])
                self.assertIn(done.returncode, (0, 1), step["cmd"] + done.stdout + done.stderr)
        self.fail("the ticket never settled")
