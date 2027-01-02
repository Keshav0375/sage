"""ship.py against a temp bare origin and a fake gh."""

import json
import time
import unittest

from fixtures import PLUGIN, Sde


class Ship(Sde):
    def setUp(self):
        super().setUp()
        self.plan_epic()
        self.drive("E2-T1", until="ship")
        self.branch = "feat/E2-T1-thing"

    def ship(self, code=0, args=()):
        done = self.run_script("ship.py", "E2", "E2-T1", *args)
        self.assertEqual(done.returncode, code, done.stdout + done.stderr)
        return done.stdout

    def ship_md(self):
        return (self.state_dir / "E2-T1/ship.md").read_text()

    def origin(self, *args):
        return self.git(self.tmp / "origin.git", *args)

    def master_moves(self, name, text):
        (self.repo / name).write_text(text)
        self.git(self.repo, "add", name)
        self.git(self.repo, "commit", "-qm", "other work")
        self.git(self.repo, "push", "-q", "origin", "HEAD:master")

    def test_merge_closes_the_issue_and_marks_the_ticket(self):
        self.assertNotIn("force", self.ship(args=["--dry-run"]))
        self.assertEqual(self.origin("branch", "--list", self.branch), "")
        self.ship()
        create = self.calls("pr", "create")[0]
        self.assertEqual(create[create.index("--title") + 1], "[Fin-E2T01] Do E2-T1")
        self.assertIn("Refs #101", create[create.index("--body") + 1])
        self.assertEqual(self.calls("issue", "close")[0][2], "101")
        ticket = (self.folder / "tickets/E2-T1-thing.md").read_text()
        for line in ('status: "done"', 'branch: "%s"' % self.branch, 'pr: "https://github.com/o/r/pull/1"', "body"):
            self.assertIn(line, ticket)
        self.assertIn('result: "pass"', self.ship_md())
        self.assertFalse(self.worktree("E2-T1").exists())
        self.assertEqual(self.git(self.repo, "branch", "--list", self.branch), "")
        self.engine("done", "E2", "E2-T1", "ship", "--result", "pass")
        self.assertEqual(self.state("E2-T1")["status"], "done")

    def test_refuses_an_unaccepted_sha(self):
        self.commit("E2-T1")
        self.assertIn("not the accepted commit", self.ship(code=2))
        self.assertEqual(self.gh()["calls"].count(["pr", "create"]), 0)
        self.assertEqual(self.origin("branch", "--list", self.branch), "")
        self.assertFalse((self.state_dir / "E2-T1/ship.md").exists())
        self.assertEqual(self.engine("ticket", "E2", "E2-T1")["stage"], "review")
        self.assertIn("not at ship", self.ship(code=2))

    def test_an_evil_merge_is_not_accepted(self):
        self.master_moves("other.py", "1\n")
        self.git(self.worktree("E2-T1"), "fetch", "-q", "origin", "master")
        self.git(self.worktree("E2-T1"), "merge", "-q", "--no-commit", "--no-ff", "origin/master")
        self.commit("E2-T1", "app.py", "x = 2  # smuggled in\n")
        self.assertIn("not the accepted commit", self.ship(code=2))

    def test_never_forces_a_push(self):
        # somebody else's commit is already on the remote branch
        self.git(self.repo, "checkout", "-q", "-b", "theirs")
        self.commit_in_repo()
        theirs = self.git(self.repo, "rev-parse", "HEAD")
        self.git(self.repo, "push", "-q", "origin", "HEAD:refs/heads/" + self.branch)
        self.ship(code=1)
        self.assertIn("push-rejected", self.ship_md())
        self.assertEqual(self.origin("rev-parse", self.branch), theirs)
        self.engine("done", "E2", "E2-T1", "ship", "--result", "fail")
        self.assertEqual(self.state("E2-T1")["stage"], "build")

    def commit_in_repo(self):
        (self.repo / "theirs.py").write_text("1\n")
        self.git(self.repo, "add", "theirs.py")
        self.git(self.repo, "commit", "-qm", "theirs")

    def test_conflict_with_master_aborts_the_merge(self):
        self.master_moves("code.py", "other = True\n")
        self.ship(code=1)
        self.assertIn('failure: "conflict:', self.ship_md())
        self.assertEqual(self.git(self.worktree("E2-T1"), "status", "--porcelain"), "")
        self.assertEqual(self.calls("pr", "create"), [])

    def test_red_ci_writes_the_log_and_goes_to_build(self):
        self.gh_mode("red")
        self.ship(code=1)
        self.assertIn('failure: "ci-backend-unit: checks failed: backend-unit"', self.ship_md())
        self.assertIn("boom in run 77", self.ship_md())
        self.assertEqual(self.calls("issue", "close"), [])
        step = self.action("E2-T1")
        self.assertIn("--result fail", step["cmd"])
        self.sh(step["cmd"])
        self.assertEqual(self.state("E2-T1")["stage"], "build")
        self.assertIn("sde:ci-fix", self.engine("brief", "E2", "E2-T1", "build", "--agent", "sde:editor"))
        # the fix goes through review again and reuses the open PR
        self.gh_mode("merge")
        self.assertEqual(self.drive("E2-T1")[0]["status"], "done")
        self.assertEqual(len(self.calls("pr", "create")), 1)

    def test_a_merge_with_a_red_check_blocks_the_ticket(self):
        self.gh_mode("merged-red")
        self.ship(code=1)
        self.assertIn('failure: "merged-red:', self.ship_md())
        self.sh(self.action("E2-T1")["cmd"])
        self.assertEqual(self.state("E2-T1")["status"], "blocked")
        self.assertEqual(self.calls("issue", "close"), [])

    def test_a_cancelled_gate_after_the_merge_is_no_pass(self):
        self.gh_mode("gate-cancelled")
        self.ship(code=1)
        self.assertIn('failure: "merged-red:', self.ship_md())

    def test_a_pr_closed_while_no_ship_runs_is_not_replaced(self):
        self.gh_mode("red")
        self.ship(code=1)
        self.sh(self.action("E2-T1")["cmd"])
        data = self.gh()
        data["prs"][0]["state"] = "CLOSED"
        (self.tmp / "gh.json").write_text(json.dumps(data))
        self.gh_mode("merge")
        self.drive("E2-T1")
        self.assertEqual(self.state("E2-T1")["status"], "blocked")
        self.assertEqual(len(self.calls("pr", "create")), 1)

    def test_a_pr_that_a_person_closed_is_not_replaced(self):
        self.gh_mode("close")
        self.ship(code=1)
        self.sh(self.action("E2-T1")["cmd"])
        self.assertEqual(self.state("E2-T1")["status"], "blocked")
        self.assertIsNone(self.action("E2-T1"))
        self.assertEqual(len(self.calls("pr", "create")), 1)

    def test_timeout_then_run_again_on_the_merge_commit(self):
        self.master_moves("other.py", "1\n")
        self.set_limit("ci_timeout_min", 0.001)
        self.gh_mode("pending")
        self.ship(code=1)
        self.assertIn("env-ci-timeout", self.ship_md())
        # a cut-off ship leaves a clean merge of master on top of the accepted commit: still shippable
        (self.state_dir / "E2-T1/ship.md").unlink()
        self.set_limit("ci_timeout_min", 1)
        self.gh_mode("merge")
        self.ship()
        self.assertEqual(len(self.calls("pr", "create")), 1)

    def test_a_long_wait_is_pending_and_attaches_to_the_same_job(self):
        self.gh_mode("pending")
        self.env.update(SDE_WAIT_S="1", SDE_POLL_S="0.3")
        for _ in range(2):
            self.assertEqual(self.ship(code=3).strip(), "PENDING: run the same command again")
        self.assertFalse((self.state_dir / "E2-T1/ship.md").exists())
        self.gh_mode("merge")
        self.env["SDE_WAIT_S"] = "60"
        self.assertIn('"result": "pass"', self.ship())
        self.assertEqual(len(self.calls("pr", "create")), 1)
        self.assertEqual(list((self.root / "context/.runtime/sde/jobs").iterdir()), [])

    def test_a_forged_state_alone_cannot_ship(self):  # point 2
        rows = [json.loads(line) for line in self.events_file().read_text().splitlines()]
        kept = [r for r in rows if r.get("agent_type") != "sde:tester"]
        self.events_file().write_text("".join(json.dumps(r) + "\n" for r in kept))
        self.assertIn("no PASS of sde:tester", self.ship(code=2))
        self.assertEqual(self.gh()["calls"].count(["pr", "create"]), 0)
        # also when the ticket file was set to done
        self.ticket_file("E2-T1", status="done")
        self.assertIn("no PASS of sde:tester", self.ship(code=2))
        self.assertFalse((self.state_dir / "E2-T1/ship.md").exists())
        self.ticket_file("E2-T1")
        # the engine does not leave the ticket stuck: it reviews again
        self.assertEqual(self.engine("ticket", "E2", "E2-T1")["stage"], "review")

    def test_every_gh_call_names_the_repo(self):  # point 6
        self.gh_mode("red")
        self.ship(code=1)
        self.assertIn("boom in run 77", self.ship_md())  # the fake gh refuses a call without --repo
        self.assertTrue(self.calls("run", "view"))
        self.assertEqual([c for c in self.gh()["calls"] if "--repo" not in c], [])

    def test_the_log_tail_is_redacted(self):  # point 7
        gh = self.tmp / "bin/gh"
        gh.write_text(gh.read_text().replace("boom in run ", "ops@example.com ghp_abcdefghij1234567890 run "))
        self.gh_mode("red")
        self.ship(code=1)
        self.assertIn("[email] [redacted] run 77", self.ship_md())

    def test_ci_timeout_turns_auto_merge_off_and_the_next_ship_on(self):  # point 17
        self.set_limit("ci_timeout_min", 0.001)
        self.gh_mode("pending")
        self.ship(code=1)
        self.assertFalse(self.gh()["prs"][0]["auto"])
        self.set_limit("ci_timeout_min", 1)
        self.gh_mode("merge")
        self.ship()
        self.assertTrue(self.gh()["prs"][0]["auto"])

    def test_stop_turns_auto_merge_off_and_ends_the_waiting_job(self):  # point 17
        self.gh_mode("pending")
        self.env.update(SDE_WAIT_S="1", SDE_POLL_S="0.3")
        self.ship(code=3)
        self.engine("stop", "E2")
        self.assertFalse(self.gh()["prs"][0]["auto"])
        self.env["SDE_WAIT_S"] = "60"
        self.assertIn("nothing more ships", self.ship(code=2))
        self.assertFalse((self.state_dir / "E2-T1/ship.md").exists())

    def test_a_hung_ship_job_is_killed(self):  # point 16
        self.set_limit("ci_timeout_min", 0.05)
        gh = self.tmp / "bin/gh"
        gh.write_text(gh.read_text().replace('if args[:2] == ["issue", "list"]:',
                                             'if mode == "hang":\n    import time\n    time.sleep(60)\n'
                                             'if args[:2] == ["issue", "list"]:'))
        self.gh_mode("hang")
        self.env["SDE_GRACE_MIN"] = "0"
        started = time.time()
        self.assertIn("time limit", self.ship(code=124))
        self.assertLess(time.time() - started, 30)

    def test_the_conflict_slug_is_the_one_the_skills_name(self):  # point 18
        for name in ("ci-fix", "failure-triage"):
            text = (PLUGIN / "skills" / name / "SKILL.md").read_text()
            self.assertIn("`conflict`", text, name)
            self.assertNotIn("merge-conflict", text, name)
        self.master_moves("code.py", "other = True\n")
        self.ship(code=1)
        self.assertIn('failure: "conflict:', self.ship_md())

    def test_dirty_tree(self):
        (self.worktree("E2-T1") / "junk.txt").write_text("x")
        self.ship(code=1)
        self.assertIn("dirty-tree", self.ship_md())


if __name__ == "__main__":
    unittest.main()
