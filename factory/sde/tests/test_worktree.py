"""worktree.py: one tree, one compose project and one set of ports per ticket."""

import fcntl
import subprocess
import sys
import time
import unittest
from pathlib import Path

from fixtures import Sde

SHOW = ("import os; v = ['COMPOSE_PROJECT_NAME', 'INTEGRATION_PROJECT', 'ENV_FILE', 'DB_PORT', 'POSTGRES_HOST_PORT', "
        "'KAFKA_HOST_PORT', 'API_HOST_PORT']; print('\\n'.join(k + '=' + os.environ[k] for k in v))")


class Worktree(Sde):
    def wt(self, *args, code=0):
        done = self.run_script("worktree.py", *args)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout + done.stderr

    def env_of(self, key):
        out = self.wt("run", key, "--slot", "integration", "--", sys.executable, "-c", SHOW)
        return dict(line.split("=", 1) for line in out.strip().splitlines())

    def test_create_and_remove(self):
        self.ticket_file("E2-T2", type="spike")
        for key, branch in (("E2-T1", "feat/E2-T1-thing"), ("E2-T2", "spike/E2-T2-thing")):
            self.wt("create", key)
            self.wt("create", key)
            self.assertEqual(self.git(self.worktree(key), "rev-parse", "--abbrev-ref", "HEAD"), branch)
        self.assertIn("not merged", self.wt("remove", "E2-T1", code=2))
        self.ticket_file("E2-T1", status="done")
        (self.worktree("E2-T1") / "left.txt").write_text("x")
        self.assertIn("uncommitted", self.wt("remove", "E2-T1", code=2))
        (self.worktree("E2-T1") / "left.txt").unlink()
        self.wt("remove", "E2-T1")
        self.assertFalse(self.worktree("E2-T1").exists())
        self.assertIn("not a ticket key", self.wt("create", "../../x", code=2))

    def test_two_tickets_never_share_a_project_or_a_port(self):
        for key in ("E2-T1", "E2-T2"):
            self.wt("create", key)
        one, two = self.env_of("E2-T1"), self.env_of("E2-T2")
        ports = ("POSTGRES_HOST_PORT", "KAFKA_HOST_PORT", "API_HOST_PORT")
        for name in ("COMPOSE_PROJECT_NAME", "INTEGRATION_PROJECT", "ENV_FILE"):
            self.assertNotEqual(one[name], two[name], name)
        self.assertEqual(len({env[p] for env in (one, two) for p in ports}), 6)
        self.assertEqual(one["DB_PORT"], one["POSTGRES_HOST_PORT"])
        text = Path(one["ENV_FILE"]).read_text()
        for name in ports + ("DB_PORT",):
            self.assertIn("%s=%s\n" % (name, one[name]), text)
        self.assertNotIn(str(self.worktree("E2-T1")), one["ENV_FILE"])
        self.assertEqual(self.git(self.worktree("E2-T1"), "status", "--porcelain"), "")

    def overlap(self, *runs):
        """Start the runs at once, each logging in/out; returns how many were inside together."""
        log = self.tmp / "slots.log"
        log.write_text("")
        procs = []
        for i, (key, slot) in enumerate(runs):
            cmd = "echo in >> %s; sleep 1.5; echo out >> %s; : %d" % (log, log, i)
            procs.append(subprocess.Popen(
                [sys.executable, "-I", "-B", str(self.sde / "scripts/worktree.py"), "run", key, "--slot", slot, "--",
                 "sh", "-c", cmd], env=self.env, cwd=str(self.root), stdout=subprocess.PIPE))
        for p in procs:
            p.communicate(timeout=60)
            self.assertEqual(p.returncode, 0)
        held = peak = 0
        for word in log.read_text().split():
            held += 1 if word == "in" else -1
            peak = max(peak, held)
        return peak

    def test_a_long_command_is_pending_and_runs_once(self):
        self.wt("create", "E2-T1")
        log = self.tmp / "runs.log"
        args = ("run", "E2-T1", "--", "sh", "-c", "echo ran >> %s; sleep 3; echo result; exit 7" % log)
        self.env["SDE_WAIT_S"] = "1"
        self.assertEqual(self.wt(*args, code=3).strip(), "PENDING: run the same command again")
        self.env["SDE_WAIT_S"] = "60"
        self.assertEqual(self.wt(*args, code=7).strip(), "result")
        self.assertEqual(log.read_text().split(), ["ran"])
        self.wt(*args, code=7)  # the result was handed out once: a new call runs again
        self.assertEqual(log.read_text().split(), ["ran", "ran"])

    def test_an_untracked_binary_file_or_repo_does_not_break_a_run(self):
        self.wt("create", "E2-T1")
        (self.worktree("E2-T1") / "shot.png").write_bytes(b"\x89PNG\xff\x00")
        self.git(self.worktree("E2-T1"), "init", "-q", "nested")
        self.assertEqual(self.wt("run", "E2-T1", "--", "echo", "fine").strip(), "fine")

    def test_a_result_of_older_code_is_not_returned(self):
        self.wt("create", "E2-T1")
        log = self.tmp / "runs.log"
        args = ("run", "E2-T1", "--", "sh", "-c", "echo ran >> %s; sleep 1" % log)
        self.env["SDE_WAIT_S"] = "0"
        self.wt(*args, code=3)
        time.sleep(2)
        self.commit("E2-T1")
        self.env["SDE_WAIT_S"] = "60"
        self.wt(*args)
        self.assertEqual(log.read_text().split(), ["ran", "ran"])

    def test_an_old_refusal_is_not_returned(self):  # round 2, H
        self.wt("create", "E2-T1")
        log = self.tmp / "runs.log"
        args = ("run", "E2-T1", "--", "sh", "-c", "echo ran >> %s; sleep 1; exit 2" % log)
        self.env["SDE_WAIT_S"] = "0"
        self.wt(*args, code=3)
        time.sleep(2)
        self.env["SDE_WAIT_S"] = "60"
        self.wt(*args, code=2)
        self.assertEqual(log.read_text().split(), ["ran", "ran"])

    def test_waiting_for_a_slot_is_pending(self):
        self.wt("create", "E2-T1")
        locks = self.root / "context/.runtime/sde/locks"
        locks.mkdir(parents=True, exist_ok=True)
        files = [open(locks / ("integration-%d.lock" % i), "w") for i in range(2)]
        for f in files:
            fcntl.flock(f, fcntl.LOCK_EX)
        self.env["SDE_WAIT_S"] = "1"
        args = ("run", "E2-T1", "--slot", "integration", "--", "echo", "got-it")
        self.wt(*args, code=3)
        for f in files:
            f.close()
        self.env["SDE_WAIT_S"] = "60"
        self.assertEqual(self.wt(*args).strip(), "got-it")

    def test_compose_slot_is_exclusive_and_keeps_the_fixed_ports(self):
        for key in ("E2-T1", "E2-T2"):
            self.wt("create", key)
        self.assertEqual(self.overlap(("E2-T1", "compose"), ("E2-T2", "compose")), 1)
        self.assertEqual(self.overlap(("E2-T1", "compose"), ("E2-T2", "integration")), 2)
        out = self.wt("run", "E2-T1", "--slot", "compose", "--", "sh", "-c",
                      'echo "$COMPOSE_PROJECT_NAME ${POSTGRES_HOST_PORT:-fixed} ${ENV_FILE:-none}"')
        self.assertEqual(out.strip(), "sde-e2-t1 fixed none")

    def test_a_hung_command_is_killed_with_its_children(self):  # point 16
        self.wt("create", "E2-T1")
        self.set_limit("job_timeout_min", 0.02)
        mark = self.tmp / "late"
        out = self.wt("run", "E2-T1", "--slot", "integration", "--", "sh", "-c", "(sleep 4; touch %s) & wait" % mark,
                      code=124)
        self.assertIn("time limit", out)
        time.sleep(5)
        self.assertFalse(mark.exists())
        self.assertEqual(list((self.root / "context/.runtime/sde/jobs").iterdir()), [])

    def test_exit_code_and_integration_slots(self):
        self.wt("create", "E2-T1")
        self.wt("run", "E2-T1", "--", "sh", "-c", "exit 3", code=3)
        self.wt("run", "E2-T3", "--", "true", code=2)
        self.assertEqual(self.overlap(*[("E2-T1", "integration")] * 3), 2)


if __name__ == "__main__":
    unittest.main()
