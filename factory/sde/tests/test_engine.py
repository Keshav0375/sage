"""The state machine, driven the way the SDE chat and the executors drive it."""

import hashlib
import json
import subprocess
import sys
import unittest

from fixtures import EPIC, PLUGIN, Sde, front


class Engine(Sde):
    def spawns(self):
        return [a["ticket"] for a in self.engine("next", "E2")["actions"] if a["do"] == "spawn"]

    def test_full_ticket_pass_to_rundown(self):
        out = self.engine("start", "https://github.com/o/r/issues/355", "--session", "s1")
        self.assertEqual((out["folder"], out["stage"], out["github"]), (EPIC, "epico", "ok"))
        self.assertEqual(json.loads((self.root / "context/.runtime/sde/sessions/s1.json").read_text())["epic"], "E2")
        self.assertEqual(self.engine("next", "E2")["actions"][0]["agent"], "sde:epico")
        self.plan_epic(start=False)
        self.assertEqual(self.spawns(), ["E2-T1", "E2-T3"])
        for key in ("E2-T1", "E2-T3", "E2-T2"):
            reply, seen = self.drive(key)
            self.assertEqual(reply["status"], "done")
        self.assertEqual([a for _, a in seen],
                         ["sde:researcher", "sde:research-checker", "sde:edit-planner", "sde:plan-checker",
                          "sde:test-writer", "sde:editor", "sde:reviewer", "sde:tester", "sde:acceptance-checker"])
        state = self.state("E2-T2")
        self.assertEqual((state["branch"], state["pr"]), ("feat/E2-T2-thing", "https://github.com/o/r/pull/3"))
        self.assertEqual(self.engine("next", "E2")["actions"], [{"do": "rundown"}])
        self.engine("done", "E2", "-", "rundown", "--result", "pass", code=2)
        written = self.run_script("report.py", "E2", "--write")
        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertIn("3 of 3 merged", (self.state_dir / "rundown.md").read_text())
        self.engine("done", "E2", "-", "rundown", "--result", "pass")
        self.assertEqual(self.state()["status"], "done")
        self.assertIn("E2 done", self.engine("status", "E2"))

    def test_frontend_ticket_runs_ui_test_and_its_specs_are_archived(self):
        self.plan_epic(areas={"E2-T1": ["frontend"]})
        self.drive("E2-T1", until="ui_test")
        self.write(self.state_dir / "E2-T1/ui-specs/a.spec.ts", "x")
        self.drive("E2-T1", until="ship", fail={"accept": ["no-proof: criterion 2"]})
        history = sorted(p.name for p in (self.state_dir / "E2-T1/history").rglob("*"))
        self.assertIn("ui-specs", history)
        for name in ("research.md", "research-check.md", "plan-check.md", "review.md"):
            self.assertTrue((self.state_dir / "E2-T1" / name).exists() or name in history, name)

    def test_review_fail_goes_back_to_build(self):
        self.plan_epic()
        reply, seen = self.drive("E2-T1", fail={"review": ["missing-test: no test for 2"]})
        self.assertEqual(reply["status"], "done")
        self.assertEqual([s for s, _ in seen].count("review"), 2)
        self.assertEqual([a for s, a in seen if s == "build"], ["sde:test-writer", "sde:editor", "sde:editor"])
        self.assertEqual(self.state("E2-T1")["attempt"]["review"], 2)
        self.assertTrue(list((self.state_dir / "E2-T1/history").rglob("review.md")))

    def test_ten_fails_block_and_dependants_wait(self):
        self.plan_epic()
        fails = ["bug-%d: still red" % i for i in range(10)]
        reply, seen = self.drive("E2-T1", fail={"test": fails})
        self.assertEqual(reply["status"], "blocked")
        self.assertEqual([s for s, _ in seen].count("test"), 10)
        self.assertEqual(self.state()["tickets"], {"E2-T1": "blocked", "E2-T2": "waiting", "E2-T3": "todo"})
        out = self.engine("next", "E2")
        self.assertEqual(out["waiting"], {"E2-T2": ["E2-T1"]})
        self.assertIn("bug-9", out["blocked"]["E2-T1"])
        self.assertEqual([a["ticket"] for a in out["actions"]], ["E2-T3"])
        self.drive("E2-T3")
        self.assertEqual(self.engine("next", "E2")["actions"], [{"do": "rundown"}])

    def test_same_slug_three_times_goes_to_research(self):
        self.plan_epic()
        self.drive("E2-T1", until="review")
        for i in range(3):
            self.work("E2-T1", "sde:reviewer", "review", "FAIL", "leak: tenant %d" % i)
            out = self.engine("done", "E2", "E2-T1", "review", "--result", "fail", "--failure", "leak: tenant")
            self.assertEqual(out["stage"], "research" if i == 2 else "build")
            if i < 2:
                self.drive("E2-T1", until="review")
        self.assertIn("previous: review failed with leak", self.engine("brief", "E2", "E2-T1", "research"))

    def test_moved_head_repeats_review(self):
        self.plan_epic()
        self.drive("E2-T1", until="accept")
        self.commit("E2-T1")
        reply = self.engine("ticket", "E2", "E2-T1")
        self.assertEqual(reply["stage"], "review")
        self.assertIn("stale", reply)
        self.assertEqual(self.state("E2-T1")["results"], {})
        # a commit while the reviewer works: its PASS is for another sha
        self.work("E2-T1", "sde:reviewer", "review")
        self.commit("E2-T1")
        out = self.engine("done", "E2", "E2-T1", "review", "--result", "pass")
        self.assertEqual((out["stale"], out["stage"]), (True, "review"))
        self.engine("done", "E2", "E2-T1", "review", "--result", "pass", code=2)

    def test_no_self_approval(self):
        self.plan_epic()

        def refused(stage, result="pass", *extra):
            return self.engine("done", "E2", "E2-T1", stage, "--result", result, *extra, code=2)["error"]

        self.action("E2-T1")
        self.assertIn("not at plan", refused("plan"))
        self.sh(self.action("E2-T1")["cmd"])
        self.assertIn("output missing", refused("research"))
        self.write(self.state_dir / "E2-T1/research.md", "x")
        self.assertIn("no finished sde:researcher", refused("research"))
        self.agent("sde:researcher", "E2-T3", "research")
        self.assertIn("no finished sde:researcher", refused("research"))
        self.agent("sde:researcher", "E2-T1", "research")
        self.assertIn("no finished sde:research-checker", refused("research"))
        self.agent("sde:research-checker", "E2-T1", "research", "FAIL", "gap: no callers")
        self.assertIn("said FAIL", refused("research"))
        checker = self.agent("sde:research-checker", "E2-T1", "research", "PASS")
        self.assertIn("said PASS", refused("research", "fail", "--failure", "gap: x"))
        self.event(event="skills_missing", agent=checker, agent_type="sde:research-checker")
        self.assertIn("did not load", refused("research"))
        self.assertEqual(self.action("E2-T1")["agent"], "sde:research-checker")
        ok = self.agent("sde:research-checker", "E2-T1", "research", "PASS")
        # sent back for a skill: still running, its first stop does not count
        self.event(event="skill_sent_back", agent=ok, agent_type="sde:research-checker")
        self.event(event="SubagentStop", agent=ok, agent_type="sde:research-checker", ticket="E2-T1",
                   stage="research", verdict="PASS")
        self.engine("done", "E2", "E2-T1", "research", "--result", "pass")
        self.assertIn("not at research", refused("research"))
        self.drive("E2-T1", until="review")
        self.write(self.state_dir / "E2-T1/review.md", "x")
        self.agent("sde:reviewer", "E2-T1", "review", "DONE")
        self.assertIn("said DONE", refused("review"))
        self.drive("E2-T1", until="ship")
        self.write(self.state_dir / "E2-T1/ship.md", '---\nresult: "pass"\n---\n')
        self.assertIn("not merged", refused("ship"))

    def epico_json(self, **extra_deps):
        return "```json\n%s\n```\n" % json.dumps(
            {"epic_ready": True, "reason": "", "done_proof": [], "tickets": {
                k: {"area": ["ai"], "risk": "low", "extra_depends_on": extra_deps.get(k.replace("-", "_"), []),
                    "not_together_with": [], "unclear": "", "demo_inputs": []} for k in self.TICKETS}})

    def refused_plan(self, stage, maker, text, check=None):
        """The agents finish, the file is wrong: `done` records a plan-invalid failure and the stage repeats."""
        name = "epico.md" if stage == "epico" else "execution.md"
        attempt = self.state()["attempt"][stage]
        self.agent(maker, "-", stage)
        if check:
            self.agent(check, "-", stage, "PASS")
        self.write(self.state_dir / name, text)
        out = self.engine("done", "E2", "-", stage, "--result", "pass")
        self.assertEqual((out["stage"], self.state()["attempt"][stage]), (stage, attempt + 1))
        self.assertFalse((self.state_dir / name).exists())
        self.assertEqual(self.state()["last_failures"][-1]["slug"], "plan-invalid")
        return out["failure"]

    def test_epic_plan_files_are_checked(self):  # point 3
        self.engine("start", "E2", "--session", "s1")
        self.write(self.state_dir / "epico.md", "no block")
        self.assertIn("no finished sde:epico", self.engine("done", "E2", "-", "epico", "--result", "pass", code=2)["error"])
        self.assertIn("exactly one", self.refused_plan("epico", "sde:epico", "no block"))
        self.assertIn("missing: E2-T1", self.refused_plan("epico", "sde:epico",
                      '```json\n{"epic_ready": true, "reason": "", "done_proof": [], "tickets": {}}\n```\n'))
        # E2-T2 depends on E2-T1 by its ticket file
        self.assertIn("cycle", self.refused_plan("epico", "sde:epico", self.epico_json(E2_T1=["E2-T2"])))
        self.assertIn("previous: epico failed with plan-invalid", self.engine("brief", "E2", "-", "epico"))

    def test_execution_keeps_dependencies_and_has_no_cycle(self):  # point 3
        self.engine("start", "E2", "--session", "s1")
        self.write(self.state_dir / "epico.md", self.epico_json())
        self.agent("sde:epico", "-", "epico")
        self.engine("done", "E2", "-", "epico", "--result", "pass")
        self.agent("sde:planner", "-", "epic_plan")
        self.assertEqual(self.engine("next", "E2")["actions"][0]["agent"], "sde:plan-checker")

        def refused(order, deps):
            plan = {"order": order, "tickets": {k: {"depends_on": deps.get(k, []), "not_together_with": []} for k in order}}
            return self.refused_plan("epic_plan", "sde:planner", "```json\n%s\n```\n" % json.dumps(plan),
                                     "sde:plan-checker")

        every = list(self.TICKETS)
        self.assertIn("exactly once", refused(every[:2], {"E2-T2": ["E2-T1"]}))
        self.assertIn("drops", refused(every, {}))
        self.assertIn("cycle", refused(every, {"E2-T2": ["E2-T1"], "E2-T1": ["E2-T2"]}))

    def test_replan_after_a_spike(self):
        self.ticket_file("E2-T1", type="spike")
        self.plan_epic()
        self.action("E2-T3")
        reply, seen = self.drive("E2-T1")
        self.assertEqual(reply["status"], "done")
        self.assertEqual(self.state("E2-T1")["branch"], "spike/E2-T1-thing")
        out = self.engine("next", "E2")
        self.assertEqual(out["stage"], "epic_plan")
        self.assertTrue(self.state()["replan"])
        # the running ticket goes on (its executor is gone), no new ticket starts
        self.assertEqual([(a["agent"], a["ticket"]) for a in out["actions"]],
                         [("sde:planner", "-"), ("sde:executor", "E2-T3")])
        self.assertIn("no new ticket", self.engine("ticket", "E2", "E2-T2", code=2)["error"])
        self.assertFalse((self.state_dir / "execution.md").exists())
        self.write_execution()
        self.agent("sde:planner", "-", "epic_plan")
        self.agent("sde:plan-checker", "-", "epic_plan", "PASS")
        self.engine("done", "E2", "-", "epic_plan", "--result", "pass")
        self.assertEqual(self.spawns(), ["E2-T3", "E2-T2"])

    def test_stop_and_continue(self):
        self.plan_epic()
        self.drive("E2-T1", until="plan")
        self.write(self.state_dir / "E2-T1/plan.md", "half")
        self.spawned("sde:edit-planner", "E2-T1", "plan")
        run = self.state()["run"]
        self.engine("stop", "E2")
        self.assertEqual(self.engine("next", "E2")["actions"], [])
        self.assertIsNone(self.action("E2-T1"))
        out = self.engine("start", "E2", "--session", "s2")
        self.assertEqual((out["continued"], out["run"]), (True, run))
        # the agent that never stopped is gone: its stage is repeated, its half output moved
        self.assertFalse((self.state_dir / "E2-T1/plan.md").exists())
        self.assertEqual(self.action("E2-T1")["agent"], "sde:edit-planner")
        self.assertEqual(self.drive("E2-T1")[0]["status"], "done")

    def test_epic_not_ready_gives_only_the_rundown(self):
        self.engine("start", "E2", "--session", "s1")
        self.write(self.state_dir / "epico.md",
                   '```json\n{"epic_ready": false, "reason": "E1 is not merged", "done_proof": [], "tickets": {}}\n```\n')
        self.agent("sde:epico", "-", "epico")
        self.engine("done", "E2", "-", "epico", "--result", "pass")
        out = self.engine("next", "E2")
        self.assertEqual(out["actions"], [{"do": "rundown"}])
        self.assertIn("E1 is not merged", out["reason"])
        self.assertIn("E1 is not merged", self.engine("status", "E2"))
        self.run_script("report.py", "E2", "--write")
        self.assertIn("E1 is not merged", (self.state_dir / "rundown.md").read_text())
        self.engine("done", "E2", "-", "rundown", "--result", "pass")

    def test_block_gives_a_ticket_up(self):
        self.plan_epic()
        self.drive("E2-T1", until="test")
        self.engine("block", "E2", "E2-T1", "--reason", " ", code=2)
        self.engine("block", "E2", "E2-T1", "--reason", "master is red")
        self.assertEqual(self.state()["tickets"], {"E2-T1": "blocked", "E2-T2": "waiting", "E2-T3": "todo"})
        self.assertIsNone(self.action("E2-T1"))
        self.assertIn("master is red", self.engine("next", "E2")["blocked"]["E2-T1"])
        self.drive("E2-T3")
        self.engine("block", "E2", "E2-T3", "--reason", "x", code=2)
        self.assertEqual(self.engine("next", "E2")["actions"], [{"do": "rundown"}])

    def test_environment_failures_repeat_the_stage(self):
        self.set_limit("loops", 4)
        self.plan_epic()
        self.drive("E2-T1", until="test")
        for i in range(4):
            self.work("E2-T1", "sde:tester", "test", "FAIL", "env-docker: daemon down")
            out = self.engine("done", "E2", "E2-T1", "test", "--result", "fail", "--failure", "env-docker: daemon down")
            self.assertEqual((out["status"], out["stage"]), ("blocked" if i == 3 else "running", "test"))
        state = self.state("E2-T1")
        self.assertEqual((state["attempt"]["test"], state["attempt"]["build"]), (1, 1))

    def test_build_takes_the_editor_alone_after_a_fail(self):
        self.plan_epic()
        self.drive("E2-T1", until="build")
        self.work("E2-T1", "sde:test-writer", "build")
        self.work("E2-T1", "sde:editor", "build", "FAIL", "red: still red")
        out = self.engine("done", "E2", "E2-T1", "build", "--result", "fail", "--failure", "red: still red")
        self.assertEqual(out["stage"], "build")
        self.assertEqual(self.action("E2-T1")["agent"], "sde:editor")
        self.work("E2-T1", "sde:editor", "build")
        self.engine("done", "E2", "E2-T1", "build", "--result", "pass")

    def test_a_failed_test_writer_runs_again(self):
        self.plan_epic()
        self.drive("E2-T1", until="build")
        self.work("E2-T1", "sde:test-writer", "build", "FAIL", "crash: x")
        self.engine("done", "E2", "E2-T1", "build", "--result", "fail", "--failure", "crash: x")
        self.assertEqual(self.action("E2-T1")["agent"], "sde:test-writer")
        self.assertIn('"event": "stage_done", "ticket": "E2-T1", "stage": "build", "result": "fail", "slug": "crash"',
                      self.events_file().read_text())

    def test_an_edit_after_the_research_check_needs_a_new_check(self):
        self.plan_epic()
        self.action("E2-T1")
        self.sh(self.action("E2-T1")["cmd"])
        path = self.state_dir / "E2-T1/research.md"
        self.write(path, "checked")
        self.agent("sde:researcher", "E2-T1", "research")
        self.event(ts="2026-12-29T10:00:00+00:00", event="SubagentStop", agent="chk", agent_type="sde:research-checker",
                   ticket="E2-T1", stage="research", verdict="PASS", checked=hashlib.sha1(b"checked").hexdigest())
        self.assertIn("--result pass", self.action("E2-T1")["cmd"])
        path.write_text("edited")
        self.assertEqual(self.action("E2-T1")["agent"], "sde:research-checker")
        self.engine("done", "E2", "E2-T1", "research", "--result", "pass", code=2)

    def test_past_a_limit_no_agent_of_any_kind_starts(self):
        self.plan_epic()
        self.drive("E2-T1", until="build")
        self.set_limit("agents_per_epic", 1)
        for agent, stage in (("sde:editor", "build"), ("sde:executor", "tickets")):
            self.engine_refuses("brief", "E2", "E2-T1", stage, "--agent", agent)

    def engine_refuses(self, *args):
        done = self.run_script("engine.py", *args)
        self.assertEqual(done.returncode, 2, done.stdout)

    def test_no_recorded_cost_stops_the_run(self):
        self.plan_epic()
        self.set_limit("agents_without_cost", 20)
        for _ in range(20):
            self.agent("sde:reader", "-", "epico")
        self.assertEqual(self.engine("next", "E2")["actions"], [{"do": "rundown"}])

    def test_limits_equal_the_policy(self):
        text = (PLUGIN / "limits.yaml").read_text()
        profile = json.loads((PLUGIN.parents[1] / "context/policy.json").read_text())["profiles"]["sde"]
        self.assertIn("\nloops: %d " % profile["max_attempts"], text)
        self.assertIn("\ntickets_together: %d " % profile["main_max_concurrent"], text)

    def test_first_build_needs_the_editor_also_after_an_env_fail(self):
        self.plan_epic()
        self.drive("E2-T1", until="build")
        self.work("E2-T1", "sde:test-writer", "build")
        self.assertIn("no finished sde:editor",
                      self.engine("done", "E2", "E2-T1", "build", "--result", "pass", code=2)["error"])
        self.work("E2-T1", "sde:test-writer", "build", "FAIL", "env-port: taken")
        self.engine("done", "E2", "E2-T1", "build", "--result", "fail", "--failure", "env-port: taken")
        self.assertEqual(self.action("E2-T1")["agent"], "sde:test-writer")

    def test_replan_fetches_master(self):
        self.ticket_file("E2-T1", type="spike")
        self.plan_epic()
        self.drive("E2-T1", until="ship")
        self.assertEqual(self.run_script("ship.py", "E2", "E2-T1").returncode, 0)
        self.git(self.tmp, "clone", "-q", "origin.git", "other")
        self.git(self.tmp / "other", "commit", "-q", "--allow-empty", "-m", "the merged spike")
        self.git(self.tmp / "other", "push", "-q", "origin", "HEAD:master")
        self.engine("done", "E2", "E2-T1", "ship", "--result", "pass")
        self.assertEqual(self.engine("next", "E2")["stage"], "epic_plan")
        self.assertEqual(self.git(self.repo, "rev-parse", "origin/master"),
                         self.git(self.tmp / "other", "rev-parse", "HEAD"))

    def test_plan_mode_has_no_executor(self):
        self.engine("start", "E2", "--session", "s1", "--plan")
        self.plan_epic(start=False)
        out = self.engine("next", "E2")
        self.assertEqual((out["actions"], out["planned"]), ([], True))
        self.assertIsNone(self.action("E2-T1"))
        self.engine("start", "E2", "--session", "s1")
        self.assertEqual(self.spawns(), ["E2-T1", "E2-T3"])

    def test_parallel_limit_and_not_together(self):
        self.set_limit("tickets_together", 2)
        self.TICKETS = {"E2-T%d" % i: {} for i in (1, 3, 4, 5, 6)}
        for key in self.TICKETS:
            self.ticket_file(key)
        (self.folder / "tickets/E2-T2-thing.md").unlink()
        self.plan_epic(apart={"E2-T1": ["E2-T3"]}, planned_apart={"E2-T4": ["E2-T1"]})
        self.assertEqual(self.spawns(), ["E2-T1", "E2-T5"])
        self.action("E2-T1")
        self.assertIn("not run together", self.engine("ticket", "E2", "E2-T3", code=2)["error"])
        self.action("E2-T5")
        self.assertIn("limit 2", self.engine("ticket", "E2", "E2-T6", code=2)["error"])
        self.assertEqual(self.engine("next", "E2")["running"], ["E2-T1", "E2-T5"])

    def test_a_live_executor_is_not_started_twice(self):
        self.plan_epic()
        for key, ident in (("E2-T1", "x1"), ("E2-T3", "x3")):
            self.event(event="PreToolUse", spawn="sde:executor", ticket=key, stage="tickets", tool="Agent")
            self.event(event="SubagentStart", agent=ident, agent_type="sde:executor")
        out = self.engine("next", "E2")
        self.assertEqual((out["actions"], out["running"]), ([], ["E2-T1", "E2-T3"]))
        self.action("E2-T1")
        self.event(event="SubagentStop", agent="x1", agent_type="sde:executor", ticket="E2-T1", stage="tickets")
        self.assertEqual(self.spawns(), ["E2-T1"])

    def test_cost_stop_gives_only_the_rundown(self):
        self.plan_epic()
        self.write(self.root / "memory/events/2026-12-29/s1.jsonl",
                   json.dumps({"type": "model.called", "data": {"cost_usd": 601}}) + "\n")
        out = self.engine("next", "E2")
        self.assertEqual(out["actions"], [{"do": "rundown"}])
        self.assertIsNone(self.action("E2-T1"))
        self.run_script("report.py", "E2", "--write")
        self.engine("done", "E2", "-", "rundown", "--result", "pass")

    def test_ten_processes_call_done_at_once(self):
        self.TICKETS = {"E2-T%d" % i: {} for i in range(1, 11)}
        for key in self.TICKETS:
            self.ticket_file(key)
        self.plan_epic()
        for key in self.TICKETS:
            self.action(key)
            self.work(key, "sde:researcher", "research")
            self.work(key, "sde:research-checker", "research")

        def together(keys):
            procs = [subprocess.Popen([sys.executable, "-I", "-B", str(self.sde / "scripts/engine.py"), "done", "E2", k,
                                       "research", "--result", "pass"], stdout=subprocess.PIPE, env=self.env,
                                      cwd=str(self.root)) for k in keys]
            for p in procs:
                p.communicate(timeout=120)
            return sorted(p.returncode for p in procs)

        self.assertEqual(together(list(self.TICKETS)[:1] * 10), [0] + [2] * 9)
        self.assertEqual(together(list(self.TICKETS)[1:]), [0] * 9)
        self.assertEqual(set(self.state()["tickets"].values()), {"running"})
        self.assertEqual({self.state(k)["stage"] for k in self.TICKETS}, {"plan"})

    def test_brief(self):
        self.plan_epic(areas={"E2-T1": ["ai", "database"]})
        self.action("E2-T1")
        text = self.engine("brief", "E2", "E2-T1", "research")
        for line in ("step: research  attempt: 1", "model: opus  effort: high", "epic: E2", "ticket: E2-T1",
                     "stage: research", "output: ", "done-when:"):
            self.assertIn(line, text)
        self.assertIn("E2-T1-thing.md", text)
        part = self.engine("brief", "E2", "E2-T1", "review", "--agent", "sde:review-part")
        self.assertIn("\nskills: sde:finadvisor-map\n", part)
        self.assertIn("area-skills: sde:review-code, sde:review-security, sde:review-ai, sde:review-database", part)
        reviewer = self.engine("brief", "E2", "E2-T1", "review")
        self.assertIn("sde:review-database", reviewer.split("skills:")[1].split("\n")[0])
        editor = self.engine("brief", "E2", "E2-T1", "build", "--agent", "sde:editor")
        self.assertIn("sde:code-ai, sde:code-database", editor)
        self.assertNotIn("sde:ci-fix", editor)
        self.assertIn("wrong stage", self.engine("brief", "E2", "E2-T1", "research", "--agent", "sde:editor", code=2))
        self.assertIn("ticket: -", self.engine("brief", "E2", "-", "epic_plan", "--agent", "sde:plan-checker"))
        self.engine("brief", "E2", "E2-T1", "research", "--agent", "sde:executor")

    def test_brief_passes_the_guard_and_record_feeds_done(self):
        """The real hooks: brief's header is accepted at the spawn and becomes the evidence of `done`."""
        self.plan_epic()
        self.action("E2-T1")
        self.sh(self.action("E2-T1")["cmd"])
        main = self.tmp / "t/s1.jsonl"

        def hook(name, event):
            event = dict({"session_id": "s1", "cwd": str(self.root), "transcript_path": str(main)}, **event)
            done = subprocess.run([sys.executable, "-I", "-B", str(PLUGIN / "hooks" / (name + ".py"))],
                                  input=json.dumps(event), capture_output=True, text=True,
                                  env=dict(self.env, CLAUDE_PROJECT_DIR=str(self.root)))
            self.assertEqual(done.returncode, 0, done.stderr)
            return done.stdout

        for n, (agent, reply) in enumerate((("sde:researcher", "DONE"), ("sde:research-checker", "PASS"))):
            header = self.engine("brief", "E2", "E2-T1", "research", "--agent", agent)
            spawn = {"hook_event_name": "PreToolUse", "tool_name": "Agent",
                     "tool_input": {"subagent_type": agent, "prompt": header}}
            self.assertEqual(hook("guard", spawn), "")
            self.write(main.parent / "s1/subagents" / ("agent-g%d.jsonl" % n),
                       json.dumps({"type": "user", "message": {"content": header}}) + "\n")
            hook("record", {"hook_event_name": "SubagentStop", "agent_id": "g%d" % n, "agent_type": agent,
                            "last_assistant_message": reply + "\ndone"})
        self.write(self.state_dir / "E2-T1/research.md", "x")
        self.engine("done", "E2", "E2-T1", "research", "--result", "pass")

    def test_blueprint_check(self):
        for name in ("agents", "skills"):
            (self.sde / name).symlink_to(PLUGIN / name)
        self.assertEqual(self.engine("check"), {"ok": True, "problems": []})
        path = self.sde / "blueprint.yaml"
        path.write_text(path.read_text().replace("sde:spike]", "sde:nope]"))
        self.assertIn("skills/nope/SKILL.md", str(self.engine("check", code=1)))

    def test_every_start_repeats_the_agents_that_never_stopped(self):  # point 1
        self.plan_epic()
        for key in ("E2-T1", "E2-T3"):
            self.drive(key, until="plan")
            self.write(self.state_dir / key / "plan.md", "x")
            self.spawned("sde:edit-planner", key, "plan")
            self.spawned("sde:executor", key, "tickets")
            self.event(event="SubagentStart", agent="x" + key, agent_type="sde:executor")
        self.agent("sde:edit-planner", "E2-T3", "plan")
        self.assertEqual(self.spawns(), [])
        for command in (("start", "E2", "--session", "s1"), ("resume", "E2", "--session", "s1")):
            self.spawned("sde:edit-planner", "E2-T1", "plan")
            self.write(self.state_dir / "E2-T1/plan.md", "x")
            self.engine(*command)
            self.assertEqual(self.spawns(), ["E2-T1", "E2-T3"], command)
            self.assertFalse((self.state_dir / "E2-T1/plan.md").exists(), command)
        # E2-T3's planner had stopped: its plan stays and goes to the check
        self.assertTrue((self.state_dir / "E2-T3/plan.md").exists())
        self.assertEqual(self.action("E2-T3")["agent"], "sde:plan-checker")
        self.engine("stop", "E2")
        self.engine("resume", "E2", "--session", "s1")
        self.assertEqual(self.state()["status"], "stopped")

    def test_two_runs_without_a_verdict_are_a_failure(self):  # point 4
        self.plan_epic()
        self.drive("E2-T1", until="review")
        for _ in range(2):
            self.assertEqual(self.action("E2-T1")["agent"], "sde:reviewer")
            self.write(self.state_dir / "E2-T1/review.md", "x")
            self.agent("sde:reviewer", "E2-T1", "review", None)
        step = self.action("E2-T1")
        self.assertIn("--result fail --failure 'no-verdict:", step["cmd"])
        self.assertEqual(self.sh(step["cmd"]).returncode, 0)
        self.assertEqual((self.state("E2-T1")["stage"], self.state("E2-T1")["attempt"]["review"]), ("build", 2))
        # the same for an epic stage, with a checker whose skills never load
        self.engine("start", "E2", "--session", "s2")
        self.ticket_file("E2-T1", type="spike", status="done")
        self.engine("start", "E2", "--session", "s2")
        self.agent("sde:planner", "-", "epic_plan")
        for _ in range(2):
            ident = self.agent("sde:plan-checker", "-", "epic_plan", "PASS")
            self.event(event="skills_missing", agent=ident, agent_type="sde:plan-checker")
        self.assertIn("no-verdict", self.engine("next", "E2")["actions"][0]["cmd"])

    def test_the_newest_session_is_last(self):  # point 5
        self.plan_epic()
        self.engine("start", "E2", "--session", "s2")
        self.assertEqual(self.state()["sessions"], ["s1", "s2"])
        self.engine("start", "E2", "--session", "s1")
        self.assertEqual(self.state()["sessions"], ["s2", "s1"])
        self.engine("resume", "E2", "--session", "s2")
        self.assertEqual(self.state()["sessions"], ["s1", "s2"])
        self.assertFalse(self.engine("resume", "E2", "--session", "other")["resumed"])

    def test_no_secret_reaches_the_epic_folder(self):  # point 7
        self.plan_epic()
        self.drive("E2-T1", until="test")
        secret = "ghp_abcdefghij1234567890"
        self.work("E2-T1", "sde:tester", "test", "FAIL", "red: x")
        self.engine("done", "E2", "E2-T1", "test", "--result", "fail", "--failure",
                    "red: %s from ops@example.com with max_tokens=4096" % secret)
        self.engine("block", "E2", "E2-T3", "--reason", "password=hunter2 is wrong")
        text = "".join(p.read_text() for p in self.state_dir.rglob("state.md"))
        for leak in (secret, "ops@example.com", "hunter2"):
            self.assertNotIn(leak, text)
        self.assertIn("max_tokens=4096", text)

    def test_the_check_must_finish_after_the_last_maker(self):  # point 10
        self.plan_epic()
        self.drive("E2-T1", until="plan")
        self.write(self.state_dir / "E2-T1/plan.md", "x")
        self.agent("sde:edit-planner", "E2-T1", "plan")
        self.agent("sde:plan-checker", "E2-T1", "plan", "PASS")
        self.agent("sde:edit-planner", "E2-T1", "plan")
        self.assertIn("after the last", self.engine("done", "E2", "E2-T1", "plan", "--result", "pass", code=2)["error"])
        self.assertEqual(self.action("E2-T1")["agent"], "sde:plan-checker")

    def test_the_latest_builder_is_the_editor(self):  # point 11
        self.plan_epic()
        self.drive("E2-T1", until="build")
        for agent in ("sde:test-writer", "sde:editor", "sde:test-writer"):
            self.work("E2-T1", agent, "build")
        self.assertIn("latest builder",
                      self.engine("done", "E2", "E2-T1", "build", "--result", "pass", code=2)["error"])
        self.assertEqual(self.action("E2-T1")["agent"], "sde:editor")

    def test_start_after_a_merged_spike_replans(self):  # point 12
        self.ticket_file("E2-T1", type="spike")
        self.plan_epic()
        self.action("E2-T1")
        self.ticket_file("E2-T1", type="spike", status="done")  # ship.py merged it, the chat died
        self.engine("start", "E2", "--session", "s2")
        state = self.state()
        self.assertEqual((state["tickets"]["E2-T1"], state["stage"], state["replan"]), ("done", "epic_plan", True))

    def test_a_refused_spawn_is_not_live(self):  # point 13
        self.plan_epic()
        self.action("E2-T1")
        self.action("E2-T3")
        self.spawned("sde:executor", "E2-T3", "tickets")
        self.event(event="SubagentStart", agent="x3", agent_type="sde:executor")
        self.spawned("sde:executor", "E2-T1", "tickets")
        self.spawned("sde:executor", "E2-T1", "tickets", "refused")
        self.assertEqual(self.spawns(), ["E2-T1"])

    def test_cost_counts_from_the_run_start(self):  # point 14
        self.plan_epic()
        rows = [{"type": "model.called", "ts": ts, "data": {"cost_usd": 601}}
                for ts in ("2020-01-01T00:00:00.000Z", "2099-01-01T00:00:00.000Z")]
        path = self.root / "memory/events/2026-12-29/s1.jsonl"
        self.write(path, json.dumps(rows[0]) + "\n")
        self.assertEqual([a["agent"] for a in self.engine("next", "E2")["actions"]], ["sde:executor"] * 2)
        self.engine("brief", "E2", "E2-T1", "tickets", "--agent", "sde:executor")
        self.write(path, json.dumps(rows[1]) + "\n")
        self.assertEqual(self.engine("next", "E2")["actions"], [{"do": "rundown"}])
        self.assertIn("no new agent",
                      self.engine("brief", "E2", "E2-T1", "tickets", "--agent", "sde:executor", code=2))

    def test_a_shorter_events_file_resets_the_marks(self):  # point 15
        self.plan_epic()
        self.drive("E2-T1", until="plan")
        self.events_file().write_text('[1]\n5\n"x"\n')  # a new clone: the marks point past the end
        self.assertEqual(self.action("E2-T1")["agent"], "sde:edit-planner")
        self.assertEqual(self.state("E2-T1")["mark"], 0)
        self.assertEqual(self.drive("E2-T1", until="build")[0]["stage"], "build")
        self.engine("next", "E2")

    def test_block_turns_auto_merge_off(self):  # point 17
        self.plan_epic()
        self.gh_mode("red")
        self.drive("E2-T1", until="ship")
        self.assertEqual(self.run_script("ship.py", "E2", "E2-T1").returncode, 1)
        self.sh(self.action("E2-T1")["cmd"])
        self.assertTrue(self.gh()["prs"][0]["auto"])
        self.engine("block", "E2", "E2-T1", "--reason", "master is red")
        self.assertFalse(self.gh()["prs"][0]["auto"])
        self.assertIn("--repo", self.calls("pr", "merge")[-1])

    def test_the_tenth_fail_turns_auto_merge_off(self):  # point 17
        self.set_limit("loops", 1)
        self.plan_epic()
        self.gh_mode("red")
        self.drive("E2-T1", until="ship")
        self.run_script("ship.py", "E2", "E2-T1")
        self.sh(self.action("E2-T1")["cmd"])
        self.assertEqual(self.state("E2-T1")["status"], "blocked")
        self.assertFalse(self.gh()["prs"][0]["auto"])

    def test_playwright_output_is_ignored(self):  # point 19
        repo = self.tmp / "ignore"
        repo.mkdir()
        self.git(repo, "init", "-q")
        (repo / ".gitignore").write_text((PLUGIN.parents[1] / ".gitignore").read_text())
        base = ".epic/finadvisor/%s/E2-T1/" % EPIC
        ignored = [base + "ui-specs/test-results/a/trace.png", base + "history/attempt-1/ui-specs/test-results/x.txt",
                   base + "ui-specs/playwright-report/index.html", base + "ui-specs/trace.zip"]
        for name in ignored + [base + "ui-specs/a.spec.ts"]:
            self.write(repo / name, "x")
        out = self.git(repo, "status", "--porcelain", "--untracked-files=all")
        self.assertIn("a.spec.ts", out)
        for name in ignored:
            self.assertNotIn(name, out)

    def only(self, **tickets):
        """The epic holds just these tickets: E2_T1={...}."""
        (self.folder / "tickets/E2-T3-thing.md").unlink()
        self.TICKETS = {key.replace("_", "-"): extra for key, extra in tickets.items()}
        for key, extra in self.TICKETS.items():
            self.ticket_file(key, **extra)

    def test_a_dependency_of_another_epic_waits_until_its_file_says_done(self):  # round 2, A
        other = self.root / "context/finadvisor/epic/E1-rag/tickets/E1-T1-thing.md"
        ticket = front(key="E1-T1", title="Rag", status="todo", depends_on=[])
        self.write(other, ticket)
        self.only(E2_T1={"depends_on": ["E1-T1"]}, E2_T2={"depends_on": ["E2-T1"]})
        self.plan_epic()
        self.assertEqual(self.state()["tickets"], {"E2-T1": "waiting", "E2-T2": "waiting"})
        out = self.engine("next", "E2")
        self.assertEqual(out["waiting"], {"E2-T1": ["E1-T1"], "E2-T2": ["E2-T1"]})
        self.assertEqual(out["actions"], [{"do": "rundown"}])
        self.assertIsNone(self.action("E2-T1"))
        self.run_script("report.py", "E2", "--write")
        self.assertIn("waits for E1-T1", (self.state_dir / "rundown.md").read_text())
        self.write(other, ticket.replace('"todo"', '"done"'))
        self.engine("start", "E2", "--session", "s1")
        self.assertEqual(self.spawns(), ["E2-T1"])
        self.assertFalse((self.state_dir / "rundown.md").exists())

    def test_a_pass_needs_the_output_that_a_repeated_start_moved(self):  # round 2, B
        self.plan_epic()
        self.sh(self.action("E2-T1")["cmd"])
        self.write(self.state_dir / "E2-T1/research.md", "x")
        self.spawned("sde:researcher", "E2-T1", "research")
        self.engine("start", "E2", "--session", "s1")
        self.assertFalse((self.state_dir / "E2-T1/research.md").exists())
        # the researcher was alive after all: it and its checker stop now
        self.agent("sde:research-checker", "E2-T1", "research", "PASS")
        self.agent("sde:researcher", "E2-T1", "research")
        self.assertEqual(self.action("E2-T1")["agent"], "sde:researcher")
        # a maker that never writes its file does not run for ever
        for _ in range(2):
            self.agent("sde:research-checker", "E2-T1", "research", "PASS")
            self.agent("sde:researcher", "E2-T1", "research")
        self.assertIn("no-output", self.action("E2-T1")["cmd"])
        self.sh(self.action("E2-T1")["cmd"])
        self.assertEqual(self.action("E2-T1")["agent"], "sde:researcher")

    def test_a_working_executor_is_not_offered_after_a_repeated_start(self):  # round 2, B
        self.plan_epic()
        for key, ident in (("E2-T1", "x1"), ("E2-T3", "x3")):
            self.action(key)
            self.spawned("sde:executor", key, "tickets")
            self.event(event="SubagentStart", agent=ident, agent_type="sde:executor")
        self.engine("start", "E2", "--session", "s1")
        # x1 works on; of E2-T3 only the stage agent under its executor does
        self.event(event="PreToolUse", agent="x1", agent_type="sde:executor", ticket="E2-T1", tool="Bash")
        self.event(event="PostToolUse", agent="r3", agent_type="sde:researcher", ticket="E2-T3", tool="Read")
        self.assertEqual(self.spawns(), [])
        self.event(event="SubagentStop", agent="x1", agent_type="sde:executor", ticket="E2-T1", stage="tickets")
        self.assertEqual(self.spawns(), ["E2-T1"])

    def test_a_blocked_ticket_merged_by_hand_frees_its_dependants(self):  # round 2, C
        self.only(E2_T1={"type": "spike"}, E2_T2={"depends_on": ["E2-T1"]})
        self.plan_epic()
        self.engine("block", "E2", "E2-T1", "--reason", "x")
        self.assertEqual(self.state()["stage"], "rundown")
        self.ticket_file("E2-T1", type="spike", status="done")
        self.engine("start", "E2", "--session", "s1")
        state = self.state()
        self.assertEqual((state["tickets"]["E2-T2"], state["stage"], state["replan"]), ("todo", "epic_plan", True))

    def test_a_failed_spawn_is_not_live(self):  # round 2, I
        self.plan_epic()
        self.action("E2-T1")
        self.action("E2-T3")
        self.spawned("sde:executor", "E2-T3", "tickets")
        self.event(event="SubagentStart", agent="x3", agent_type="sde:executor")
        self.spawned("sde:executor", "E2-T1", "tickets")
        self.spawned("sde:executor", "E2-T1", "tickets", "PostToolUseFailure")
        self.assertEqual(self.spawns(), ["E2-T1"])
        self.spawned("sde:executor", "E2-T1", "tickets")
        self.assertEqual(self.spawns(), [])


if __name__ == "__main__":
    unittest.main()
