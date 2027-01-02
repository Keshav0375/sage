"""The hooks as Claude Code runs them: a JSON event on stdin, against a fake engine.py in a temp sage root."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
FAKE = """import json, sys
from pathlib import Path
here = Path(__file__).parent
with open(here / "calls", "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
reply = json.loads((here / "reply.json").read_text()).get(sys.argv[1], [0, ""])
print(reply[1] if isinstance(reply[1], str) else json.dumps(reply[1]))
sys.exit(reply[0])
"""


def prompt(stage="research", ticket="E2-T1", skills="sde:research-code", done="- research.md exists"):
    return ("step: %s  attempt: 2\nmodel: opus  effort: high\nepic: E2\nticket: %s\nstage: %s\nskills: %s\n"
            "goal: do it\ninputs:\n- a.md: all\noutput: out.md\ndone-when:\n%s\n" % (stage, ticket, stage, skills, done))


class Hooks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "sage"
        self.plugin = Path(tmp.name) / "sde"
        shutil.copytree(PLUGIN / "hooks", self.plugin / "hooks")
        # the guard takes the stage map from the real blueprint
        shutil.copytree(PLUGIN / "scripts/_vendor", self.plugin / "scripts/_vendor")
        shutil.copy(PLUGIN / "blueprint.yaml", self.plugin)
        self.write(self.plugin / "scripts/common.py", (PLUGIN / "scripts/common.py").read_text())
        self.write(self.plugin / "scripts/engine.py", FAKE)
        self.write(self.plugin / "limits.yaml", "stop_hook_blocks: 2\n")
        self.reply({"brief": [0, "skills: sde:research-code"], "start": [0, {"ok": 1}],
                    "next": [0, {"status": "running", "actions": [{"do": "rundown"}]}]})
        (self.root / "context/finadvisor/epic/E2-llm-gateway").mkdir(parents=True)
        self.epic = self.root / ".epic/finadvisor/E2-llm-gateway"
        self.events = self.root / "memory/sde/E2-llm-gateway/r1/events.jsonl"

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def reply(self, value):
        self.write(self.plugin / "scripts/reply.json", json.dumps(value))

    def sde(self, mode="full", ticket_stage="research"):
        self.write(self.root / "context/.runtime/sde/sessions/s1.json", json.dumps({"epic": "E2", "run": "r1", "mode": mode}))
        self.write(self.epic / "state.md", '---\nstatus: "running"\nstage: "tickets"\ntickets: {"E2-T1": "running"}\n---\n')
        self.write(self.epic / "E2-T1/state.md", '---\nstatus: "running"\nstage: "%s"\n---\n' % ticket_stage)

    def hook(self, name, event, raw=None):
        event = dict({"session_id": "s1", "cwd": str(self.root)}, **event)
        done = subprocess.run([sys.executable, "-I", str(self.plugin / "hooks" / (name + ".py"))],
                              input=raw if raw is not None else json.dumps(event), capture_output=True, text=True,
                              env={"CLAUDE_PROJECT_DIR": str(self.root), "PATH": "/usr/bin:/bin"})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout.strip() else None

    def spawn(self, kind="sde:researcher", text=None):
        out = self.hook("guard", {"hook_event_name": "PreToolUse", "tool_name": "Agent",
                                  "tool_input": {"subagent_type": kind, "prompt": text or prompt()}})
        return out and out["hookSpecificOutput"]["permissionDecisionReason"]

    def bash(self, command, agent_type="sde:editor"):
        return self.hook("guard", {"hook_event_name": "PreToolUse", "tool_name": "Bash", "agent_id": "a1",
                                   "agent_type": agent_type, "tool_input": {"command": command}})

    def tool(self, name, agent_type=None, **tool_input):
        event = {"hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input}
        if agent_type:
            event.update(agent_id="a1", agent_type=agent_type)
        out = self.hook("guard", event)
        return out and out["hookSpecificOutput"]["permissionDecisionReason"]

    def calls(self):
        path = self.plugin / "scripts/calls"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def rows(self):
        return [json.loads(line) for line in self.events.read_text().splitlines()]

    def test_silent_in_a_normal_chat(self):
        stop = {"hook_event_name": "Stop"}
        for name in ("on_prompt", "guard", "record", "skill_check", "keep_going"):
            event = dict(stop, prompt="fix the SDE: thing", tool_name="Bash", agent_type="sde:editor",
                         tool_input={"command": "git push"})
            self.assertIsNone(self.hook(name, event), name)
        self.assertEqual(self.calls(), [])
        self.assertFalse((self.root / "memory").exists())

    def test_sde_prompt_in_any_case(self):
        for text, args in [("  sde: e2", ["start", "E2", "--session", "s1"]),
                           ("SDE: plan e2", ["start", "E2", "--session", "s1", "--plan"]),
                           ("Sde: status E2", ["status", "E2"]), ("sDe: stop e2", ["stop", "E2"])]:
            out = self.hook("on_prompt", {"hook_event_name": "UserPromptSubmit", "prompt": text})
            self.assertIn("SDE", out["hookSpecificOutput"]["additionalContext"])
            self.assertEqual(self.calls()[-1], args)
        self.reply({"start": [2, "no such epic"]})
        out = self.hook("on_prompt", {"hook_event_name": "UserPromptSubmit", "prompt": "SDE: E9"})
        self.assertIn("no such epic", out["hookSpecificOutput"]["additionalContext"])

    def test_good_spawn_passes(self):
        self.sde()
        self.assertIsNone(self.spawn())
        self.assertIsNone(self.spawn("sde:executor"))
        self.assertIsNone(self.spawn("general-purpose", "anything"))

    def test_incomplete_prompt_refused(self):
        self.sde()
        self.assertIn("incomplete header", self.spawn(text="research it"))
        self.assertIn("done-when", self.spawn(text=prompt(done="")))
        self.assertIn("sde:research-code", self.spawn(text=prompt(skills="sde:spike")))

    def test_wrong_stage_and_plan_mode_refused(self):
        self.sde()
        self.assertIn("wrong stage", self.spawn("sde:editor", prompt("build")))
        self.assertIn("wrong stage", self.spawn("sde:editor"))
        self.sde(mode="plan")
        self.assertIn("plan-only", self.spawn("sde:executor"))

    def test_sde_agent_may_not_ship(self):
        self.sde()
        for command in ("git push", "cd w && git -C x push origin HEAD", "gh pr merge 3 --auto", "gh issue close 4",
                        "terraform -chdir=infra apply", "aws s3 cp a s3://b", "aws --region x ecs update-service",
                        "bash -c 'git push'"):
            self.assertIsNotNone(self.bash(command), command)
        for command in ("git status", 'git commit -m "no git push here"', "terraform plan", "aws s3 ls",
                        "aws ecs describe-services", "gh pr view 3"):
            self.assertIsNone(self.bash(command), command)
        self.assertIsNone(self.bash("git push", agent_type="general-purpose"))

    def agent_stop(self, loaded, agent_type="sde:researcher"):
        main = self.root / "t/s1.jsonl"
        tx = self.root / "t/s1/subagents/agent-a1.jsonl"
        lines = [{"type": "user", "message": {"content": prompt(skills="sde:research-code, sde:spike")}}]
        lines += [{"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": n, "name": "Skill", "input": {"skill": n}}]}} for n in loaded]
        self.write(tx, "".join(json.dumps(line) + "\n" for line in lines))
        event = {"hook_event_name": "SubagentStop", "agent_id": "a1", "agent_type": agent_type,
                 "transcript_path": str(main), "agent_transcript_path": str(tx),
                 "last_assistant_message": "FAIL no-tests: password=hunter2\nmore"}
        self.hook("record", event)
        return self.hook("skill_check", event)

    def test_missing_skill_sent_back_at_most_twice(self):
        self.sde()
        self.assertIsNone(self.agent_stop(["sde:research-code", "spike"]))
        for _ in range(2):
            out = self.agent_stop(["sde:research-code"])
            self.assertEqual(out["decision"], "block")
            self.assertIn("sde:spike", out["reason"])
        self.assertIsNone(self.agent_stop(["sde:research-code"]))
        missing = [r for r in self.rows() if r["event"] == "skills_missing"]
        self.assertEqual([(r["agent"], r["ticket"], r["stage"]) for r in missing], [("a1", "E2-T1", "research")])
        stop = self.rows()[0]
        self.assertEqual((stop["ticket"], stop["stage"], stop["attempt"], stop["verdict"]), ("E2-T1", "research", 2, "FAIL"))
        self.assertNotIn("hunter2", self.events.read_text())

    def test_keep_going_stops_after_the_limit(self):
        self.sde()
        stop = {"hook_event_name": "Stop", "background_tasks": []}
        busy = {"type": "subagent", "status": "running", "agent_type": "sde:executor"}
        self.assertIsNone(self.hook("keep_going", dict(stop, background_tasks=[busy])))
        self.assertEqual([bool(self.hook("keep_going", stop)) for _ in range(3)], [True, True, False])
        self.write(self.epic / "E2-T1/state.md", '---\nstage: "plan"\n---\n')
        self.assertEqual(self.hook("keep_going", stop)["decision"], "block")
        self.reply({"next": [0, {"status": "done", "actions": []}]})
        self.assertIsNone(self.hook("keep_going", stop))

    def test_broken_input_exits_0(self):
        self.sde()
        for name in ("on_prompt", "guard", "record", "skill_check", "keep_going"):
            self.assertIsNone(self.hook(name, {}, raw="not json {"), name)
            self.assertIsNone(self.hook(name, {}, raw="[1]"), name)
        self.write(self.plugin / "scripts/engine.py", "print('not json')")
        self.assertIsNone(self.hook("keep_going", {"hook_event_name": "Stop"}))
        self.assertIn("error", self.rows()[-1])

    def test_secrets_redacted(self):
        self.sde()
        secrets = ["ghp_abcdefghij1234567890", "hunter2secret", "AKIAABCDEFGHIJKLMNOP", "tok.en-value123", "pa55word"]
        command = ("curl -H 'Authorization: Bearer %s' -d token=ghp_x %s API_KEY=%s %s postgres://u:%s@db"
                   % (secrets[3], secrets[0], secrets[1], secrets[2], secrets[4]))
        self.hook("record", {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}})
        self.hook("record", {"hook_event_name": "PreToolUse", "tool_name": "Write",
                             "tool_input": {"file_path": "/a/b.py", "content": "body-text"}})
        text = self.events.read_text()
        for secret in secrets + ["body-text"]:
            self.assertNotIn(secret, text)
        self.assertLessEqual(len(self.rows()[0]["cmd"]), 80)
        self.assertEqual(self.rows()[1]["path"], "/a/b.py")

    def test_only_the_engine_writes_its_files(self):  # point 2
        matcher = [e["matcher"] for e in json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]["PreToolUse"]
                   if "guard.py" in e["hooks"][0]["command"]][0]
        self.assertEqual(set(matcher.split("|")), {"Agent", "Task", "Bash", "Write", "Edit", "NotebookEdit"})
        self.sde()
        base = ".epic/finadvisor/E2-llm-gateway/"
        mine = [base + "state.md", str(self.root / base / "E2-T1/ship.md"), base + "facts.json", base + "E2-T1/State.md",
                "memory/sde/E2-llm-gateway/r1/events.jsonl", "x/../context/.runtime/sde/sessions/s1.json"]
        for agent in (None, "sde:editor", "general-purpose"):
            for path in mine:
                for tool in ("Write", "Edit"):
                    self.assertIn("engine", self.tool(tool, agent, file_path=path) or "", (tool, path, agent))
        self.assertTrue(self.tool("NotebookEdit", notebook_path=base + "state.md"))
        for path in (base + "decision.md", base + "rundown.md", base + "follow-ups/E2-T1-x.md", base + "E2-T1/plan.md",
                     "context/.runtime/sde/worktrees/E2-T1/facts.json", "context/finadvisor/arch/state.md"):
            self.assertIsNone(self.tool("Write", "sde:editor", file_path=path), path)

        state = base + "E2-T1/state.md"
        for command in ("echo x > " + state, "cat a >> " + state, "cd %sE2-T1 && printf x >ship.md" % base,
                        "tee %sfacts.json < a" % base, "sed -i '' s/a/b/ " + state, "cp /tmp/a " + state,
                        "mv %s /tmp/a" % state, "rm -f " + state, "rm -rf %sE2-T1" % base, "rm -rf .epic",
                        "rm memory/sde/E2-llm-gateway/r1/events.jsonl", "rm context/.runtime/sde/sessions/s1.json",
                        "python3 -c \"open('%s','w').write('x')\"" % state, "bash -c 'echo x > %s'" % state,
                        "cat <<'EOF' > %s\ndon't\nEOF" % state):
            for agent in (None, "sde:executor"):
                self.assertIsNotNone(self.bash(command, agent), command)
        for command in ("cat " + state, "grep -c done %s 2>/dev/null" % state, "printf 'x' >> %sdecision.md" % base,
                        "cat > %sfollow-ups/a.md <<EOF\nsee state.md\nEOF" % base, "cp %splan.md /tmp/a" % base,
                        "rm -rf %sE2-T1/ui-specs/test-results" % base,
                        "echo '{}' > context/.runtime/sde/worktrees/E2-T1/facts.json",
                        "python3 -I engine.py done E2 E2-T1 ship --result pass"):
            self.assertIsNone(self.bash(command, "sde:executor"), command)

    def test_a_secret_is_not_written_into_the_epic_folder_by_bash(self):  # point 7
        self.sde()
        note = "printf -- '- %s' >> .epic/finadvisor/E2-llm-gateway/decision.md"
        for secret in ("key ghp_abcdefghij1234567890", "ask ops@example.com", "password=hunter2"):
            self.assertIn("saved in git", self.bash(note % secret, "sde:executor")["hookSpecificOutput"]
                          ["permissionDecisionReason"])
        self.assertIsNone(self.bash(note % "set max_tokens=4096, image pkg@1.2.3", "sde:executor"))
        self.assertIsNone(self.bash("echo ops@example.com > /tmp/x", "sde:executor"))

    def test_hidden_shipping_commands_are_refused(self):  # point 8
        self.sde()
        for command in ("sh -c 'git push'", 'zsh -lc "cd w && git push origin x"', "bash -ec 'true; gh pr merge 3'",
                        '"git" "push"', "g'i't push", "git -c x push", "git -c 'a.b=c d' push", "eval 'git push'",
                        "python3 -I /s/worktree.py run E2-T1 -- git push",
                        "python3 -I /s/worktree.py run E2-T1 --slot integration -- bash -c 'git push'",
                        'echo "$(git push)"', "timeout 60 git push", "echo don't; git push",
                        "gh api -X POST repos/o/r/merges", "gh api --method=DELETE repos/o/r/git/refs/heads/x",
                        "gh api repos/o/r/pulls/1/merge -XPUT", "gh api repos/o/r/issues -f title=x",
                        "gh api graphql -F query='mutation { mergePullRequest }'", "gh api repos/o/r/pulls --input a.json"):
            self.assertIsNotNone(self.bash(command), command)
        for command in ("gh api repos/o/r/pulls", "gh api -X GET search/issues -f q=x",
                        "python3 -I /s/worktree.py run E2-T1 -- git status", "bash -c 'git log'",
                        'git commit -m "docs: how git push works"', "echo 'gh api -X POST'"):
            self.assertIsNone(self.bash(command), command)

    def test_quoted_text_is_no_command(self):  # round 2, D
        self.sde()
        base = ".epic/finadvisor/E2-llm-gateway/"
        for command in (
                "printf -- '- E2-T1 plan: never run `terraform apply` (arch)\\n' >> %sdecision.md" % base,
                "python3 -I engine.py done E2 E2-T1 test --result fail --failure 'red: `terraform apply` ran'",
                "echo 'never $(git push)'",
                "cat > %sE2-T1/tests.md <<'EOF'\nrun -> ship.md\n`git push` is not ours\nEOF" % base,
                'git commit -m "$(cat <<\'EOF\'\ndocs: it\'s `git push` that ships\nEOF\n)"',
                "echo x  # then `git push`"):
            self.assertIsNone(self.bash(command), command)
        for command in (
                "bash <<'EOF'\ngit push\nEOF", "cat <<'EOF' | sh\ngit push\nEOF", ". /dev/stdin <<'EOF'\ngit push\nEOF",
                '"$(bash <<\'EOF\'\ngit push\nEOF\n)"', 'echo "it\'s $(git push) y\'all"',
                'echo "$(echo "it\'s")"; echo "$(git push)"; echo \'x\'', "cat <<EOF\n$(git push)\nEOF",
                "cat <<'EOF'\nx\nEOF\ngit push", 'echo "<<\'EOF\'"\ngit push\nEOF', "# don't\necho `git push`\n# can't",
                "echo $'a\\'' ; echo `git push` ; echo ''", "bash -c 'echo `git push`'", "eval 'echo $(git push)'"):
            self.assertIsNotNone(self.bash(command), command)

    def test_the_engine_files_are_protected_only_under_epic(self):  # round 2, E
        self.sde()
        base = ".epic/finadvisor/E2-llm-gateway/"
        for command in ("echo x > context/finadvisor/arch/state.md", "cp /tmp/a docs/ship.md", "rm notes/facts.json",
                        "cd /tmp/w && echo x > state.md"):
            self.assertIsNone(self.bash(command, "sde:executor"), command)
        for command in ("cd .epic && cd finadvisor/E2-llm-gateway && echo x > state.md", "cd %s; rm facts.json" % base,
                        "echo x > $DIR/ship.md", "cd memory/sde/E2 && echo x > events.jsonl"):
            self.assertIsNotNone(self.bash(command, "sde:executor"), command)
        # the chat may already stand in the folder
        self.assertIsNotNone(self.hook("guard", {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                                                 "cwd": str(self.epic / "E2-T1"),
                                                 "tool_input": {"command": "echo x > state.md"}}))

    def test_a_named_secret_needs_a_digit(self):  # round 2, F
        self.sde()
        note = "echo '%s' >> .epic/finadvisor/E2-llm-gateway/decision.md"
        self.assertIsNone(self.bash(note % "tokens: counted from usage", "sde:executor"))
        for secret in ("password=hunter2", 'api_key: "two words 2"', "key ghp_abcdefghijklmnop"):
            self.assertIsNotNone(self.bash(note % secret, "sde:executor"), secret)
        # the log stays strict: there a secret with no digit is taken out too
        self.bash("login password=swordfish", "sde:executor")
        self.hook("record", {"hook_event_name": "PreToolUse", "tool_name": "Bash",
                             "tool_input": {"command": "login password=swordfish"}})
        self.assertNotIn("swordfish", json.dumps(self.rows()))

    def test_a_slug_named_like_a_secret_keeps_its_reason(self):  # round 2, G
        self.sde()
        self.hook("record", {"hook_event_name": "SubagentStop", "agent_id": "a1", "agent_type": "sde:tester",
                             "last_assistant_message": "FAIL lint-secret: line2 has an unused import"})
        self.assertEqual(self.rows()[0]["failure"], "lint-secret: line2 has an unused import")

    def test_a_redirect_number_is_no_argument(self):
        self.sde()
        base = ".epic/finadvisor/E2-llm-gateway/E2-T1/"
        for command in ("cp /tmp/a %sstate.md 2>/dev/null", "cp /tmp/a %sstate.md 2>&1", "cp /tmp/ship.md %s 2>/dev/null || true",
                        "echo ghp_abcdefghij1234567890 | cp /dev/stdin %snote.md 2>/dev/null"):
            self.assertIsNotNone(self.bash(command % base, "sde:executor"), command)
        self.assertIsNone(self.bash("mv /tmp/n.md %s 2>/dev/null" % base, "sde:executor"))

    def test_comments_and_continued_lines(self):
        self.sde()
        for command in ("# note \\\ngit push", "true # x\\\ngit push", "git pu\\\nsh", "git \\\n  push", "echo a\\ #b; git push"):
            self.assertIsNotNone(self.bash(command, "sde:executor"), command)
        self.assertIsNone(self.bash("git status # then git push", "sde:executor"))

    def test_words_about_login_are_no_secret(self):
        self.sde()
        note = "echo '%s' >> .epic/finadvisor/E2-llm-gateway/decision.md"
        for text in ("Bearer authentication", "basic validation", "authorization: Kong does it"):
            self.assertIsNone(self.bash(note % text, "sde:executor"), text)
        for text in ("Bearer abc123def456", "Authorization: Basic dXNlcjpwYXNz1"):
            self.assertIsNotNone(self.bash(note % text, "sde:executor"), text)

    def test_cp_and_mv_write_only_the_destination(self):  # round 2, J
        self.sde()
        base = ".epic/finadvisor/E2-llm-gateway/"
        for command in ("cp %sstate.md /tmp/a.md" % base, "cp %sE2-T1/state.md %sfollow-ups/old.md" % (base, base),
                        "mv /tmp/note.md %sE2-T1/" % base, "mv /tmp/note.md %sE2-T1" % base):
            self.assertIsNone(self.bash(command), command)
        for command in ("mv %sstate.md /tmp/a" % base, "mv %sE2-T1 /tmp/gone" % base, "mv /tmp/a %sstate.md" % base,
                        "cp /tmp/state.md %sE2-T1/" % base, "cp /tmp/state.md %sE2-T1" % base,
                        "cp -t %sE2-T1 /tmp/facts.json" % base, "cp /tmp/a /tmp/ship.md %sE2-T1" % base,
                        "mv /tmp/x memory/sde/"):
            self.assertIsNotNone(self.bash(command), command)

    def test_sde_agent_starts_only_sde_agents(self):  # point 9
        self.sde()
        for kind in ("general-purpose", "fork", "boss:executor", ""):
            self.assertIn("only sde:*", self.tool("Agent", "sde:executor", subagent_type=kind, prompt="x") or "", kind)
        self.assertIsNone(self.tool("Agent", "sde:researcher", subagent_type="sde:reader", prompt=prompt()))
        self.assertIsNone(self.tool("Agent", subagent_type="general-purpose", prompt="x"))

    def test_an_older_chat_may_not_spawn_and_is_not_kept_going(self):  # points 5 and 13
        self.sde()
        epic = '---\nstatus: "running"\nstage: "tickets"\nsessions: %s\ntickets: {"E2-T1": "running"}\n---\n'
        self.write(self.epic / "state.md", epic % '["s1", "s2"]')
        self.assertIn("another chat runs E2 now", self.spawn())
        self.assertIsNone(self.hook("keep_going", {"hook_event_name": "Stop", "background_tasks": []}))
        row = self.rows()[-1]
        self.assertEqual((row["event"], row["spawn"], row["ticket"], row["stage"]),
                         ("refused", "sde:researcher", "E2-T1", "research"))
        self.write(self.epic / "state.md", epic % '["s2", "s1"]')
        self.assertIsNone(self.spawn())

    def test_executor_over_budget_refused(self):  # point 14
        self.sde()
        self.reply({"brief": [2, {"error": "cost $601.00 reached the stop at $600: no new executor"}]})
        self.assertIn("no new executor", self.spawn("sde:executor"))

    def test_a_resumed_chat_tells_the_engine(self):  # point 1
        entries = json.loads((PLUGIN / "hooks/hooks.json").read_text())["hooks"]["SessionStart"]
        self.assertIn("on_prompt.py", [e for e in entries if e.get("matcher") == "resume"][0]["hooks"][0]["command"])
        self.sde()
        for source in ("startup", "compact"):
            self.hook("on_prompt", {"hook_event_name": "SessionStart", "source": source})
        self.assertEqual(self.calls(), [])
        self.assertIsNone(self.hook("on_prompt", {"hook_event_name": "SessionStart", "source": "resume"}))
        self.assertEqual(self.calls(), [["resume", "E2", "--session", "s1"]])

    def test_agent_stop_records_the_sha(self):  # point 2
        self.sde()
        tree = self.root / "context/.runtime/sde/worktrees/E2-T1"
        tree.mkdir(parents=True)
        git = ["git", "-C", str(tree), "-c", "user.name=t", "-c", "user.email=t@t"]
        for args in (["init", "-q"], ["commit", "-q", "--allow-empty", "-m", "x"]):
            subprocess.run(git + args, check=True)
        self.agent_stop([])
        sha = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        self.assertEqual(self.rows()[0]["sha"], sha)

    def test_the_research_check_records_what_it_read(self):
        sys.path.insert(0, str(PLUGIN / "scripts"))
        import common

        self.sde()
        research = self.epic / "E2-T1/research.md"
        self.write(research, "facts é\n")
        self.agent_stop([], agent_type="sde:research-checker")
        self.assertEqual(self.rows()[0]["checked"], common.file_hash(str(research)))


if __name__ == "__main__":
    unittest.main()
