"""The SDE state machine: says what is next, records what happened, refuses a step out of order.

    engine.py start <link|E2> --session <id> [--plan]
    engine.py next E2
    engine.py ticket E2 E2-T1
    engine.py brief E2 <ticket|-> <stage> [--agent sde:x]
    engine.py done E2 <ticket|-> <stage> --result pass|fail [--failure "<slug>: reason"]
    engine.py block E2 E2-T1 --reason "..."          # a failure no loop can fix
    engine.py resume E2 --session <id>               # the SessionStart hook, on a resumed chat
    engine.py status E2 | stop E2 | check

A fail slug that starts with env- (docker, port, network) repeats the same stage.

blueprint.yaml holds the stages, limits.yaml the bounds. Only this file writes state.md, under one lock.
"""

import argparse
import collections
import datetime
import json
import os
import re
import shlex
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import epic_facts  # noqa: E402

BP = c.load_yaml("blueprint.yaml")
LIMITS = c.load_yaml("limits.yaml")
EPIC, TICKET, AGENTS = BP["epic_stages"], BP["ticket_stages"], BP["agents"]
SHA_STAGES = [n for n, s in TICKET.items() if s.get("sha")]
CLOSED = ("done", "blocked", "waiting")


# ---- state files ----

def state_path(folder, key="-"):
    return os.path.join(c.epic_dir(folder), "" if key == "-" else key, "state.md")


def load(folder, key="-"):
    return c.front(state_path(folder, key)) or None


def save_ticket(folder, key, ts):
    body = "%s is %s at stage %s." % (key, ts["status"], ts["stage"])
    if ts["last_failures"]:
        last = ts["last_failures"][-1]
        body += " Last failure in %s: %s: %s" % (last["stage"], last["slug"], last["reason"])
    c.write_front(state_path(folder, key), ts, body)


def save_epic(folder, es):
    counts = list(es["tickets"].values())
    body = "Epic %s: %s, stage %s. %s" % (es["epic"], es["status"], es["stage"],
                                          ", ".join("%d %s" % (counts.count(s), s) for s in sorted(set(counts))))
    c.write_front(state_path(folder), es, body)


def clamp(folder, run, state):
    """events.jsonl shorter than a mark (a new clone, a cut file): the old marks point past its end."""
    size = c.events_size(folder, run)
    for field in ("mark", "session_mark"):
        if state.get(field, 0) > size:
            state[field] = 0


def need(folder):
    es = load(folder)
    if not es:
        raise c.Refuse("no run for %s yet: engine.py start %s --session <id>" % (folder, c.epic_key(folder)))
    clamp(folder, es["run"], es)
    return es


def need_ticket(folder, es, key):
    ts = load(folder, key) if key in es["tickets"] else None
    if not ts:
        raise c.Refuse("%s is not planned in this run" % key)
    clamp(folder, es["run"], ts)
    return ts


def archive(base, names):
    """Move older outputs into history/attempt-<n>/, so only the latest stays at the root."""
    found = [n for n in names if os.path.exists(os.path.join(base, n))]
    if not found:
        return
    n = 1
    while os.path.exists(os.path.join(base, "history", "attempt-%d" % n)):
        n += 1
    target = os.path.join(base, "history", "attempt-%d" % n)
    os.makedirs(target)
    for name in found:
        shutil.move(os.path.join(base, name), os.path.join(target, name))


def outputs(stage_def):
    return [n for n in [stage_def.get("output"), stage_def.get("check_output")] + stage_def.get("extra", []) if n]


def enter_epic(folder, es, stage):
    es["stage"] = stage
    es["attempt"].setdefault(stage, 1)
    es["mark"] = c.events_size(folder, es["run"])
    if stage in ("epico", "epic_plan"):
        archive(c.epic_dir(folder), outputs(EPIC[stage]))


def skip(stage, areas):
    """Follow `pass` over the stages this ticket's areas do not need."""
    while stage in TICKET and TICKET[stage].get("only_areas") and not set(TICKET[stage]["only_areas"]) & set(areas):
        stage = TICKET[stage]["pass"]
    return stage


def enter(folder, es, key, ts, stage):
    ts["stage"] = stage
    ts["attempt"].setdefault(stage, 1)
    ts["visits"][stage] = ts["visits"].get(stage, 0) + 1
    ts["mark"] = c.events_size(folder, es["run"])
    if stage in ("research", "build"):
        ts["results"] = {}
    if stage == "research":
        ts["tests_written"] = False  # a new plan needs new tests
    if TICKET[stage].get("sha"):
        ts["sha"] = c.head(key)
    archive(os.path.join(c.epic_dir(folder), key), outputs(TICKET[stage]))


def stale(folder, es, key, ts):
    """Results hold only for the commit they ran on. When HEAD moved past one, review it all again."""
    head = c.head(key)
    if not head or not (ts["stage"] in SHA_STAGES or ts["stage"] == "ship"):
        return False
    if ts["stage"] == "ship":
        accepted = ts["results"].get("accept", {}).get("sha")
        if accepted and c.accepted_head(key, accepted) and not c.unproven(folder, es["run"], key, accepted):
            return False
    elif all(ts["results"][s]["sha"] == head for s in SHA_STAGES if s in ts["results"]):
        return False
    ts["results"] = {}
    enter(folder, es, key, ts, SHA_STAGES[0])
    return True


# ---- the epic's plan files ----

def json_block(path):
    blocks = re.findall(r"(?ms)^```json[ \t]*\n(.*?)^```", c.read(path))
    if len(blocks) != 1:
        raise c.Refuse("%s needs exactly one fenced json block, found %d" % (os.path.basename(path), len(blocks)))
    try:
        data = json.loads(blocks[0])
    except ValueError as e:
        raise c.Refuse("the json block of %s is invalid: %s" % (os.path.basename(path), e))
    if not isinstance(data, dict):
        raise c.Refuse("the json block of %s is not an object" % os.path.basename(path))
    return data


def plan_of(folder, name):
    """The json block of epico.md or execution.md; {} when there is none (a failed re-plan)."""
    try:
        return json_block(os.path.join(c.epic_dir(folder), name))
    except c.Refuse:
        return {}


def strings(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def open_keys(folder, es):
    return [k for k, t in c.tickets(folder).items() if t.get("status") != "done" and es["tickets"].get(k) != "done"]


def no_cycle(depends, keys, name):
    left = set(keys)
    while left:
        free = {k for k in left if not depends[k] & left}
        if not free:
            raise c.Refuse("%s: dependency cycle among %s" % (name, ", ".join(sorted(left, key=c.num))))
        left -= free


def check_epico(folder, es):
    data = json_block(os.path.join(c.epic_dir(folder), "epico.md"))
    if not isinstance(data.get("epic_ready"), bool) or not isinstance(data.get("reason"), str):
        raise c.Refuse("epico: epic_ready (bool) and reason (text) are required")
    if not data["epic_ready"]:
        if not data["reason"].strip():
            raise c.Refuse("epico: epic_ready false needs a reason")
        return data
    if not strings(data.get("done_proof")) or not isinstance(data.get("tickets"), dict):
        raise c.Refuse("epico: done_proof (list of text) and tickets (object) are required")
    missing = [k for k in open_keys(folder, es) if k not in data["tickets"]]
    if missing:
        raise c.Refuse("epico: open tickets missing: %s" % ", ".join(missing))
    for key, t in data["tickets"].items():
        ok = (isinstance(t, dict) and strings(t.get("area")) and t["area"] and set(t["area"]) <= set(BP["areas"])
              and t.get("risk") in ("low", "high") and isinstance(t.get("unclear"), str)
              and all(strings(t.get(f)) for f in ("extra_depends_on", "not_together_with", "demo_inputs")))
        if not ok:
            raise c.Refuse("epico: %s needs area (from %s), risk low|high, unclear (text), and the lists "
                           "extra_depends_on, not_together_with, demo_inputs" % (key, ", ".join(BP["areas"])))
    no_cycle(graph(folder, {})[0], open_keys(folder, es), "epico")
    return data


def find_ticket(key):
    """The ticket file of a key of any epic, or None."""
    try:
        return c.ticket(key)
    except c.Refuse:
        return None


def held_by(es, depends, key):
    """What keeps a ticket waiting: blocked or waiting here, or of another epic (graph drops those once done)."""
    return sorted((d for d in depends.get(key, ())
                   if es["tickets"].get(d) in ("blocked", "waiting") or d.split("-")[0] != es["epic"]), key=c.num)


def graph(folder, execution=None):
    """(depends, apart, order) from the ticket files, epico and execution.md together. A ticket of another
    epic is a dependency for as long as its file is not done."""
    files = c.tickets(folder)
    execution = plan_of(folder, "execution.md") if execution is None else execution
    epico = plan_of(folder, "epico.md").get("tickets", {})
    planned = execution.get("tickets", {})
    depends = {k: set() for k in files}
    apart = {k: set() for k in files}
    for k, t in files.items():
        for source, field in ((t, "depends_on"), (planned.get(k, {}), "depends_on"), (epico.get(k, {}), "extra_depends_on")):
            for d in source.get(field) or []:
                if d in files:
                    depends[k] |= {d} - {k}
                    continue
                other = find_ticket(d)  # of this epic it is not: it would be in files
                if other and other.get("status") != "done":
                    depends[k].add(d)
        for source in (planned.get(k, {}), epico.get(k, {})):
            for other in source.get("not_together_with") or []:
                if other in files and other != k:
                    apart[k].add(other)
                    apart[other].add(k)
    order = [k for k in execution.get("order", []) if k in files]
    order += [k for k in files if k not in order]
    return depends, apart, order


def check_execution(folder, es):
    data = json_block(os.path.join(c.epic_dir(folder), "execution.md"))
    order, planned = data.get("order"), data.get("tickets")
    if not strings(order) or not isinstance(planned, dict):
        raise c.Refuse("execution: order (list) and tickets (object) are required")
    files = c.tickets(folder)
    opened = open_keys(folder, es)
    if len(order) != len(set(order)) or set(opened) - set(order) or set(order) - set(files) or set(order) != set(planned):
        raise c.Refuse("execution: order and tickets must hold every open ticket exactly once: %s" % ", ".join(opened))
    for key, t in planned.items():
        if not isinstance(t, dict) or not strings(t.get("depends_on")) or not strings(t.get("not_together_with")):
            raise c.Refuse("execution: %s needs the lists depends_on and not_together_with" % key)
        unknown = {d for d in t["depends_on"] if d not in files and not find_ticket(d)}
        if unknown:
            raise c.Refuse("execution: %s depends on unknown %s" % (key, ", ".join(sorted(unknown))))
        dropped = {d for d in files[key].get("depends_on") or [] if d in opened} - set(t["depends_on"])
        if dropped:
            raise c.Refuse("execution: %s drops the ticket file's dependency %s" % (key, ", ".join(sorted(dropped))))
    no_cycle(graph(folder, data)[0], opened, "execution")


def init_tickets(folder, es):
    areas = plan_of(folder, "epico.md").get("tickets", {})
    for key, t in c.tickets(folder).items():
        if key in es["tickets"]:
            continue
        done = t.get("status") == "done"
        ts = {"status": "done" if done else "todo", "stage": "research", "attempt": {}, "visits": {}, "last_failures": [],
              "area": areas.get(key, {}).get("area") or ["backend"], "branch": t.get("branch") or c.branch(t),
              "sha": None, "results": {}, "pr": t.get("pr"), "mark": 0}
        es["tickets"][key] = ts["status"]
        save_ticket(folder, key, ts)


def set_status(folder, es, key, ts, status):
    ts["status"] = es["tickets"][key] = status
    save_ticket(folder, key, ts)


def settle(folder, es):
    """Work out anew what waits (on a blocked ticket, or on another epic); go to the rundown when nothing is
    left to run, and back when something is."""
    if not es["tickets"]:
        return
    depends = graph(folder)[0]
    for key, status in list(es["tickets"].items()):
        if status == "waiting":
            set_status(folder, es, key, load(folder, key), "todo")
    changed = True
    while changed:
        changed = False
        for key, status in list(es["tickets"].items()):
            if status == "todo" and held_by(es, depends, key):
                set_status(folder, es, key, load(folder, key), "waiting")
                changed = True
    if es["stage"] == "rundown" and "todo" in es["tickets"].values():
        es["stage"] = "tickets"
        archive(c.epic_dir(folder), ["rundown.md"])  # report.py writes a new one at the next end
    elif es["stage"] in ("tickets", "epic_plan") and not {"todo", "running"} & set(es["tickets"].values()):
        es["replan"] = False
        enter_epic(folder, es, "rundown")


# ---- budget and liveness ----


def agent_count(folder, es):
    return len({r.get("agent") for r in c.events(folder, es["run"])
                if str(r.get("agent_type")).startswith("sde:") and r.get("agent")})


def over_budget(folder, es):
    spent = c.cost(es["sessions"], es["run"])
    agents = agent_count(folder, es)
    if not spent and agents >= LIMITS["agents_without_cost"]:
        return "%d agents ran and the boss plugin recorded no cost, so the money limit cannot work" % agents
    if spent >= LIMITS["epic_stop_usd"]:
        return "cost $%.2f reached the stop at $%s" % (spent, LIMITS["epic_stop_usd"])
    if agents >= LIMITS["agents_per_epic"]:
        return "%d agents reached the limit %s" % (agents, LIMITS["agents_per_epic"])
    return None


def live(folder, es, agent, key):
    """An agent of this type was started for this ticket in this session and has not ended."""
    # shortcut: after a repeated `SDE:` an executor started before it shows only once it, or an agent of
    # its ticket, uses a tool again; until then it is offered again. A heartbeat would close this.
    rows = c.events(folder, es["run"], es["session_mark"])
    ended = {r.get("agent") for r in c.finished(rows)}
    running = {r.get("agent") for r in rows if r.get("event") == "SubagentStart" and r.get("agent_type") == agent} - ended
    spawned, busy = 0, False  # busy: an agent that did not end used a tool since the last start
    for r in rows:
        mine, event, kind = (r.get("ticket") or "-") == key, r.get("event"), str(r.get("agent_type"))
        if r.get("spawn") == agent and mine:
            if event == "PostToolUseFailure":  # it comes after its PreToolUse: the agent is gone
                spawned, busy = max(0, spawned - 1), False
            else:
                # the guard's refusal and the record of the spawn come from parallel hooks: count, in any order
                spawned += {"PreToolUse": 1, "refused": -1}.get(event, 0)
        elif event == "SubagentStop" and r.get("agent") in ended and kind == agent and mine:
            spawned, busy = 0, False
        if (mine and event in ("PreToolUse", "PostToolUse") and r.get("agent") and r.get("agent") not in ended
                # an executor is alive while anything of its ticket works
                and (kind == agent or agent == "sde:executor" and kind.startswith("sde:"))
                and r.get("session") in (None, es["sessions"][-1])):
            busy = True
    return busy or spawned > 0 and bool(running)


def evidence(folder, es, key, stage, mark):
    rows = c.events(folder, es["run"], mark)
    return [r for r in c.finished(rows) if (r.get("ticket") or "-") == key and r.get("stage") == stage]


def dead(folder, es, key, stage, mark):
    """An agent of this stage was started and never stopped."""
    open_ = collections.Counter()
    for r in c.events(folder, es["run"], mark):
        if str(r.get("spawn")).startswith("sde:") and (r.get("ticket") or "-") == key and r.get("stage") == stage:
            open_[r["spawn"]] += {"PreToolUse": 1, "refused": -1}.get(r.get("event"), 0)
    open_.subtract(r.get("agent_type") for r in evidence(folder, es, key, stage, mark))
    return any(n > 0 for n in open_.values())


def revive(folder, es):
    """The chat was started or resumed: its agents are gone. Repeat the stages with an agent that never
    stopped; what finished still counts."""
    if es["stage"] in ("epico", "epic_plan") and dead(folder, es, "-", es["stage"], es["mark"]):
        enter_epic(folder, es, es["stage"])
    for key, status in es["tickets"].items():
        if status == "running":
            ts = need_ticket(folder, es, key)
            if dead(folder, es, key, ts["stage"], ts["mark"]):
                ts["mark"] = c.events_size(folder, es["run"])
                archive(os.path.join(c.epic_dir(folder), key), outputs(TICKET[ts["stage"]]))
            save_ticket(folder, key, ts)
    es["session_mark"] = c.events_size(folder, es["run"])


def newest(es, session):
    """Only the last session of the list may start agents (guard.py) or is kept going (keep_going.py)."""
    es["sessions"] = [s for s in es["sessions"] if s != session] + [session]


def silent(ran, stage_def):
    """The stage's agent whose last 2 runs gave no usable verdict, or None."""
    check = stage_def.get("check")
    for name in c.workers(stage_def) + ([check] if check else []):
        ok = ("PASS",) if name == check or stage_def.get("verdict") else ("PASS", "DONE")
        last = [r for r in ran if r.get("agent_type") == name][-2:]
        if len(last) == 2 and all(r.get("verdict") != "FAIL" and (r["skills_missing"] or r.get("verdict") not in ok)
                                  for r in last):
            return name
    return None


def no_output(folder, key, stage_def, work):
    """True after 3 finished makers of the stage left no output file."""
    base = os.path.join(c.epic_dir(folder), "" if key == "-" else key)
    makers = [r for r in work if r.get("agent_type") == c.workers(stage_def)[-1]]
    return len(makers) > 2 and not c.read(os.path.join(base, stage_def["output"])).strip()


def stage_rows(folder, es, key, stage, stage_def, mark):
    """(all, makers, checkers) that finished since the stage began."""
    ran = evidence(folder, es, key, stage, mark)
    work = [r for r in ran if r.get("agent_type") in c.workers(stage_def)]
    checks = [r for r in ran if r.get("agent_type") == stage_def.get("check")]
    if stage in ("plan", "epic_plan") and work:
        # a plan check that ended before the last maker did read an older plan
        checks = [r for r in checks if ran.index(r) > ran.index(work[-1])]
    # a verdict holds for the text the checker read (record.py keeps its hash), not for a later edit
    now = c.file_hash(os.path.join(c.epic_dir(folder), "" if key == "-" else key, stage_def["output"]))
    checks = [r for r in checks if r.get("checked") in (None, now)]
    return ran, work, checks


def done_cmd(folder, key, stage, result, failure=""):
    cmd = "%s done %s %s %s --result %s" % (c.script("engine.py"), c.epic_key(folder), shlex.quote(key), stage, result)
    return {"do": "script", "cmd": cmd + (" --failure " + shlex.quote(failure) if failure else "")}


def failure_of(row):
    text = str(row.get("failure") or "").strip()
    return text if ":" in text else "%s: %s" % (text or "agent-failed", "no reason given by %s" % row.get("agent_type"))


def agent_action(folder, es, key, stage, stage_def, mark, first_visit):
    """What the stage still needs: an agent to start, or the `done` call that records its verdict."""
    spawn = lambda agent: {"do": "spawn", "agent": agent, "ticket": key, "stage": stage}
    ran, work, checks = stage_rows(folder, es, key, stage, stage_def, mark)
    names, check = c.workers(stage_def), stage_def.get("check")
    mute = silent(ran, stage_def)
    if mute:
        return done_cmd(folder, key, stage, "fail", "no-verdict: %s ended twice without a usable verdict" % mute)
    if work and work[-1].get("verdict") == "FAIL":
        judge_row = checks[-1] if checks and checks[-1].get("verdict") == "FAIL" else work[-1]
        return done_cmd(folder, key, stage, "fail", failure_of(judge_row))
    # a pass needs every skill of the header loaded; an agent that skipped one runs again
    good = [r for r in work if not r["skills_missing"]]
    have = {r.get("agent_type") for r in good}
    # a first build is test-writer then editor; a fix loop is the editor alone
    wanted = names if first_visit else ([] if good else names[-1:])
    for name in wanted:
        if name not in have:
            return spawn(name)
    if good[-1:] and good[-1]["agent_type"] != names[-1]:
        return spawn(names[-1])  # the latest builder must be the editor
    if check:
        if not checks or (checks[-1]["skills_missing"] and checks[-1].get("verdict") != "FAIL"):
            return spawn(check)
        judge_row = checks[-1]
    else:
        judge_row = good[-1]
    if judge_row.get("verdict") == "FAIL":
        return done_cmd(folder, key, stage, "fail", failure_of(judge_row))
    accepted = ("PASS",) if check or stage_def.get("verdict") else ("PASS", "DONE")
    if judge_row.get("verdict") in accepted:
        base = os.path.join(c.epic_dir(folder), "" if key == "-" else key)
        if not c.read(os.path.join(base, stage_def["output"])).strip():
            if no_output(folder, key, stage_def, work):
                return done_cmd(folder, key, stage, "fail", "no-output: %s left no %s" % (names[-1], stage_def["output"]))
            return spawn(names[-1])  # a start repeated while it ran moved its file to history/
        return done_cmd(folder, key, stage, "pass")
    return spawn(judge_row.get("agent_type"))


# ---- commands ----

def start(ref, session, plan):
    if not re.fullmatch(r"[\w-]+", session):
        raise c.Refuse("bad session id")
    folder = c.resolve_epic(ref)
    facts = epic_facts.save(folder)
    with c.lock("state"):
        es = load(folder)
        continued = bool(es) and es["status"] != "done"
        if not continued:
            run = datetime.datetime.now().strftime("r%Y%m%d-%H%M%S-%f")[:-3]
            es = {"epic": c.epic_key(folder), "status": "running", "mode": "full", "stage": "facts", "run": run,
                  "sessions": [session], "replan": False, "tickets": {}, "attempt": {}, "last_failures": [],
                  "mark": 0, "session_mark": 0, "sage": c.git(c.root(), "rev-parse", "HEAD", check=False).stdout.strip()}
            archive(c.epic_dir(folder), ["rundown.md", "execution.md", "execution-check.md", "follow-ups"])
            enter_epic(folder, es, "epico")
        else:
            clamp(folder, es["run"], es)
            newest(es, session)
            revive(folder, es)
        es["status"], es["mode"] = "running", "plan" if plan else "full"
        merged = []
        for key, t in c.tickets(folder).items():
            if t.get("status") == "done" and es["tickets"].get(key) not in (None, "done"):
                set_status(folder, es, key, load(folder, key), "done")
                merged.append(t)  # merged while no chat was there to record it
        settle(folder, es)  # first: a replan needs to see what is free again
        for t in merged:
            replan_after(folder, es, t)
        save_epic(folder, es)
        os.makedirs(c.run_dir(folder, es["run"]), exist_ok=True)
        c.write(c.runtime("sessions", session + ".json"), json.dumps(
            {"epic": es["epic"], "run": es["run"], "mode": es["mode"], "folder": folder}))
        c.log(folder, es["run"], event="run_started", session=session, stage=es["stage"], mode=es["mode"], sage=es.get("sage"))
    return {"epic": es["epic"], "folder": folder, "run": es["run"], "mode": es["mode"], "status": es["status"],
            "stage": es["stage"], "continued": continued, "github": facts["github"],
            "tickets": {k: t["status"] for k, t in facts["tickets"].items()}}


def resume(ref, session):
    folder = c.resolve_epic(ref)
    with c.lock("state"):
        es = need(folder)
        mine = es["status"] != "done" and session in es["sessions"]
        if mine:
            newest(es, session)
            revive(folder, es)
            save_epic(folder, es)
    return {"epic": es["epic"], "status": es["status"], "resumed": mine}


def next_actions(ref):
    folder = c.resolve_epic(ref)
    es = need(folder)
    depends, apart, order = graph(folder)
    tickets = es["tickets"]
    out = {"status": es["status"], "stage": es["stage"], "actions": [], "running": [], "waiting": {}, "blocked": {}}
    for key, status in tickets.items():
        if status == "waiting":
            out["waiting"][key] = held_by(es, depends, key)
        elif status == "blocked":
            last = load(folder, key)["last_failures"][-1]
            out["blocked"][key] = "%s %s: %s" % (last["stage"], last["slug"], last["reason"])
        elif status == "running" or (status == "todo" and live(folder, es, "sde:executor", key)):
            out["running"].append(key)
    if es["status"] != "running":
        return out
    spent = c.cost(es["sessions"], es["run"])
    if spent >= LIMITS["epic_warn_usd"]:
        out["warning"] = "cost $%.2f passed the warning at $%s" % (spent, LIMITS["epic_warn_usd"])
    stop_reason = over_budget(folder, es)
    if stop_reason:
        out.update(over_budget=stop_reason, actions=[{"do": "rundown"}])
        return out
    stage = es["stage"]
    if stage == "rundown":
        out["actions"] = [{"do": "rundown"}]
        if es.get("reason"):
            out["reason"] = es["reason"]
        return out
    if stage in ("epico", "epic_plan"):
        action = agent_action(folder, es, "-", stage, EPIC[stage], es["mark"], False)
        if not (action["do"] == "spawn" and live(folder, es, action["agent"], "-")):
            out["actions"].append(action)
    if es["mode"] == "plan":
        out["planned"] = stage == "tickets"
        return out
    spawn = lambda key: {"do": "spawn", "agent": "sde:executor", "ticket": key, "stage": "tickets"}
    # an executor that ended before its ticket did gets a new one
    out["actions"] += [spawn(k) for k in out["running"] if tickets[k] == "running" and not live(folder, es, "sde:executor", k)]
    if stage == "tickets" and not es["replan"]:
        busy = set(out["running"])
        for key in order:
            if len(busy) >= LIMITS["tickets_together"]:
                break
            if tickets.get(key) == "todo" and key not in busy and not apart[key] & busy \
                    and all(tickets.get(d) == "done" for d in depends[key]):
                busy.add(key)
                out["actions"].append(spawn(key))
    return out


def start_ticket(folder, es, key, ts):
    """todo -> running, with the order rules of `next`."""
    depends, apart, _ = graph(folder)
    running = {k for k, s in es["tickets"].items() if s == "running"}
    waits = [d for d in depends[key] if es["tickets"].get(d) != "done"]
    clash = apart[key] & running
    if waits:
        raise c.Refuse("%s waits for %s" % (key, ", ".join(sorted(waits, key=c.num))))
    if clash:
        raise c.Refuse("%s may not run together with %s" % (key, ", ".join(sorted(clash, key=c.num))))
    if len(running) >= LIMITS["tickets_together"]:
        raise c.Refuse("%d tickets already run (limit %s)" % (len(running), LIMITS["tickets_together"]))
    if es["stage"] != "tickets" or es["replan"]:
        raise c.Refuse("no new ticket now: the epic is at %s" % es["stage"])
    ts["status"] = es["tickets"][key] = "running"
    enter(folder, es, key, ts, "research")


def ticket_action(ref, key):
    folder = c.resolve_epic(ref)
    with c.lock("state"):
        es = need(folder)
        ts = need_ticket(folder, es, key)

        def reply(action=None, **more):
            return dict({"status": ts["status"], "ticket": key, "stage": ts["stage"],
                         "actions": [action] if action else []}, **more)

        if es["status"] != "running":
            return reply(reason="the run is %s: end now" % es["status"])
        if ts["status"] in CLOSED:
            return reply()
        if es["mode"] == "plan":
            return reply(reason="plan-only run: no ticket work")
        stop_reason = over_budget(folder, es)
        if stop_reason:
            return reply(reason=stop_reason + ": end now")
        if ts["status"] == "todo":
            start_ticket(folder, es, key, ts)
        was_stale = stale(folder, es, key, ts)
        save_ticket(folder, key, ts)
        save_epic(folder, es)
    stage = ts["stage"]
    if stage == "ship":
        ship = c.front(os.path.join(c.epic_dir(folder), key, "ship.md"))
        if ship.get("result") in ("pass", "fail"):
            return reply(done_cmd(folder, key, "ship", ship["result"], ship.get("failure") or ""))
        return reply({"do": "script", "cmd": "%s %s %s" % (c.script("ship.py"), es["epic"], key)})
    if not c.head(key):
        return reply({"do": "script", "cmd": "%s create %s" % (c.script("worktree.py"), key)})
    action = agent_action(folder, es, key, stage, TICKET[stage], ts["mark"], first_build(ts, stage))
    return reply(action, **({"stale": "HEAD moved after a result: review again"} if was_stale else {}))


def first_build(ts, stage):
    """Until the test-writer wrote the tests of this plan, a build takes test-writer and editor; then the editor alone."""
    # a state.md from before `tests_written` has no such field: there a review means that the tests exist
    return stage == "build" and not ts.get("tests_written", "review" in ts["visits"])


def judge(folder, es, key, stage, stage_def, mark, result):
    """Refuse a `done` that no agent's own verdict backs. Returns the deciding agent id."""
    ran, work, checks = stage_rows(folder, es, key, stage, stage_def, mark)
    names, check = c.workers(stage_def), stage_def.get("check")
    where = "%s %s since the stage began" % (key, stage)
    if not work:
        raise c.Refuse("no finished %s for %s" % (" or ".join(names), where))
    decider = (checks or work)[-1]
    verdict = decider.get("verdict")
    if result == "pass":
        if work[-1]["agent_type"] != names[-1]:
            raise c.Refuse("no finished %s for %s as the latest builder" % (names[-1], where))
        if check and not checks:
            raise c.Refuse("no finished %s for %s, after the last %s" % (check, where, names[-1]))
        accepted = ("PASS",) if check or stage_def.get("verdict") else ("PASS", "DONE")
        if verdict not in accepted or work[-1].get("verdict") == "FAIL":
            raise c.Refuse("%s said %s, not pass" % (decider.get("agent_type"), verdict))
        for row in (decider, work[-1]):
            if row["skills_missing"]:
                raise c.Refuse("%s did not load the skills of its header: run it again" % row.get("agent_type"))
    elif not silent(ran, stage_def) and not no_output(folder, key, stage_def, work):
        own_fail = work[-1].get("verdict") == "FAIL"
        if not own_fail and (verdict == "PASS" or (verdict == "DONE" and (stage_def.get("verdict") or check))):
            raise c.Refuse("%s said %s, not fail" % (decider.get("agent_type"), verdict))
    return decider.get("agent")


# ship.md says so: a person closed the PR, or master has the change and a red check
FOR_A_PERSON = ("pr-closed", "merged-red")


def parse_failure(failure):
    slug, _, reason = str(failure or "").partition(":")
    if not slug.strip():
        raise c.Refuse('a fail needs --failure "<slug>: reason"')
    # apart, so a slug like lint-secret does not make its reason look like a secret value
    return c.redact(slug.strip())[:60], " ".join(c.redact(reason).split())[:300]


def need_output(base, stage_def):
    path = os.path.join(base, stage_def["output"])
    if not c.read(path).strip():
        raise c.Refuse("output missing or empty: %s" % path)


def done_epic(folder, es, stage, result, failure):
    over = stage == "rundown" and over_budget(folder, es)
    if stage not in EPIC or (stage != es["stage"] and not over):
        raise c.Refuse("the epic is at %s, not %s" % (es["stage"], stage))
    stage_def, base = EPIC[stage], c.epic_dir(folder)
    if stage == "tickets":
        raise c.Refuse("tickets end through their own stages")
    if stage == "rundown":
        if result != "pass":
            raise c.Refuse("the rundown has no fail: write rundown.md and record pass")
        need_output(base, stage_def)
        es["stage"], es["status"] = stage, "done"
        return
    if result == "pass":
        need_output(base, stage_def)
    judge(folder, es, "-", stage, stage_def, es["mark"], result)
    extra = {}
    if result == "pass":
        try:
            data = check_epico(folder, es) if stage == "epico" else check_execution(folder, es)
        except c.Refuse as e:
            # the agents finished and their file is wrong: a try of the stage, not a call to repeat
            result, failure = "fail", "plan-invalid: %s" % e
            extra = {"failure": failure}
    if result == "fail":
        slug, reason = parse_failure(failure)
        es["last_failures"] = (es["last_failures"] + [{"stage": stage, "slug": slug, "reason": reason}])[-10:]
        es["attempt"][stage] += 1
        if es["attempt"][stage] <= LIMITS["loops"]:
            enter_epic(folder, es, stage)
        elif es["replan"]:
            # the old plan is in history/: go on with the ticket files' dependencies
            es["replan"], es["stage"] = False, "tickets"
            settle(folder, es)
        else:
            enter_epic(folder, es, "rundown")
        return extra
    es["last_failures"] = []
    if stage == "epico":
        if not data["epic_ready"]:
            es["reason"] = "epic not ready: " + c.redact(data["reason"])
        enter_epic(folder, es, "epic_plan" if data["epic_ready"] else "rundown")
    else:
        es["replan"], es["stage"] = False, "tickets"
        es["attempt"]["epic_plan"] = 1
        init_tickets(folder, es)
        settle(folder, es)
    return extra


def replan_after(folder, es, t):
    """A merged spike changes what is known: plan the rest again before a new ticket starts."""
    if t.get("type") != "spike" or es["stage"] != "tickets" or "todo" not in es["tickets"].values():
        return
    es["replan"] = True
    es["attempt"]["epic_plan"] = 1
    try:
        c.git(c.repo(), "fetch", "origin", "master", check=False)  # the planner reads the merged spike
    except (OSError, c.subprocess.TimeoutExpired):
        pass
    enter_epic(folder, es, "epic_plan")


def done_ticket(folder, es, key, stage, result, failure):
    ts = need_ticket(folder, es, key)
    if ts["status"] in CLOSED:
        raise c.Refuse("%s is %s" % (key, ts["status"]))
    if stage != ts["stage"] or ts["status"] != "running":
        raise c.Refuse("%s is %s at %s, not at %s" % (key, ts["status"], ts["stage"], stage))
    stage_def, base = TICKET[stage], os.path.join(c.epic_dir(folder), key)
    agent = None
    if stage == "ship":
        ship = c.front(os.path.join(base, "ship.md"))
        if ship.get("result") != result:
            raise c.Refuse("ship.md says %s, not %s: run ship.py" % (ship.get("result"), result))
        if result == "pass" and c.ticket(key).get("status") != "done":
            raise c.Refuse("the ticket file is not done: the PR is not merged")
        failure = ship.get("failure")
    else:
        if result == "pass":
            need_output(base, stage_def)
        agent = judge(folder, es, key, stage, stage_def, ts["mark"], result)
    if stage == "build":
        writers = [r for r in stage_rows(folder, es, key, stage, stage_def, ts["mark"])[1] if r.get("agent_type") == "sde:test-writer"]
        if writers and writers[-1].get("verdict") in ("DONE", "PASS"):
            ts["tests_written"] = True
    if result == "pass" and stage_def.get("sha"):
        head = c.head(key)
        if not head:
            raise c.Refuse("no worktree for %s" % key)
        moved = head != ts["sha"]
        if stale(folder, es, key, ts) or moved:
            if moved and ts["stage"] == stage:
                ts["results"] = {}
                enter(folder, es, key, ts, SHA_STAGES[0])
            save_ticket(folder, key, ts)
            return {"stale": True}
    if result == "fail":
        slug, reason = parse_failure(failure)
        ts["last_failures"] = (ts["last_failures"] + [{"stage": stage, "slug": slug, "reason": reason}])[-20:]
        if slug.startswith("env-"):
            # the machine failed, not the code: same stage again, counted on its own
            count = ts.setdefault("env", {})
            count[stage] = count.get(stage, 0) + 1
            spent, target = count[stage] >= LIMITS["loops"], stage
        else:
            ts["attempt"][stage] += 1
            same = 0
            for item in reversed([f for f in ts["last_failures"] if not f["slug"].startswith("env-")]):
                if item["slug"] != slug:
                    break
                same += 1
            spent = ts["attempt"][stage] > LIMITS["loops"]
            target = "research" if same % LIMITS["same_failure"] == 0 else stage_def["fail"]
        if spent or slug in FOR_A_PERSON:
            set_status(folder, es, key, ts, "blocked")
            settle(folder, es)
        else:
            enter(folder, es, key, ts, target)
            save_ticket(folder, key, ts)
        return {}
    ts["results"][stage] = {"result": "pass", "sha": c.head(key), "agent": agent}
    target = skip(stage_def["pass"], ts["area"])
    if target != "done":
        enter(folder, es, key, ts, target)
        save_ticket(folder, key, ts)
        return {}
    t = c.ticket(key)
    ts["pr"], ts["branch"] = t.get("pr"), t.get("branch") or ts["branch"]
    set_status(folder, es, key, ts, "done")
    settle(folder, es)
    replan_after(folder, es, t)
    return {}


def done(ref, key, stage, result, failure):
    folder = c.resolve_epic(ref)
    with c.lock("state"):
        es = need(folder)
        if es["status"] == "done":
            raise c.Refuse("the run is done")
        slug = parse_failure(failure)[0] if failure else None
        before = load(folder, key)["stage"] if key in es["tickets"] else es["stage"]
        extra = {}
        if key == "-":
            extra = done_epic(folder, es, stage, result, failure) or {}
        else:
            extra = done_ticket(folder, es, key, stage, result, failure)
        save_epic(folder, es)
        ts = load(folder, key) if key != "-" else es
        c.log(folder, es["run"], event="stage_done", ticket=key, stage=before,
              result="stale" if extra.get("stale") else "fail" if extra.get("failure") else result, slug=slug,
              to=ts["stage"], status=ts["status"])
    if key != "-" and ts["status"] == "blocked":
        extra.update(hold_prs(folder, [key]))
    return dict({"ok": True, "ticket": key, "status": ts["status"], "stage": ts["stage"], "epic_stage": es["stage"]}, **extra)


def hold_prs(folder, keys):
    """Turn auto-merge off for the open PRs of tickets that were shipped before; {} or what is still on."""
    left = []
    for key in keys:
        ts = load(folder, key)
        if ts["visits"].get("ship"):
            left += c.auto_merge_off(c.ticket(key)["issue"]["repo"], ts["branch"])
    return {"warnings": left} if left else {}


def block(ref, key, reason):
    """Give a ticket up without its 10 loops: master is red, CI gives no answer."""
    folder = c.resolve_epic(ref)
    reason = " ".join(c.redact(reason).split())[:300]
    with c.lock("state"):
        es = need(folder)
        ts = need_ticket(folder, es, key)
        if es["status"] == "done" or ts["status"] == "done":
            raise c.Refuse("%s is done" % key)
        if not reason:
            raise c.Refuse("block needs a --reason")
        ts["last_failures"] = (ts["last_failures"] + [{"stage": ts["stage"], "slug": "blocked", "reason": reason}])[-20:]
        set_status(folder, es, key, ts, "blocked")
        settle(folder, es)
        save_epic(folder, es)
        c.log(folder, es["run"], event="ticket_blocked", ticket=key, stage=ts["stage"], reason=reason)
    return dict({"ok": True, "ticket": key, "status": "blocked", "epic_stage": es["stage"]}, **hold_prs(folder, [key]))


def brief(ref, key, stage, agent):
    """The header of a spawn. Refuses an agent that has no work at this stage (the guard relies on it)."""
    folder = c.resolve_epic(ref)
    es = need(folder)
    ts, t = None, {}
    if key == "-":
        if stage not in EPIC or stage == "facts":
            raise c.Refuse("unknown epic stage %s" % stage)
        stage_def, base = EPIC[stage], c.epic_dir(folder)
    else:
        ts, t = need_ticket(folder, es, key), c.ticket(key)
        if stage not in TICKET and stage != "tickets":
            raise c.Refuse("unknown ticket stage %s" % stage)
        stage_def, base = TICKET.get(stage, EPIC["tickets"]), os.path.join(c.epic_dir(folder), key)
    agent = agent or c.workers(stage_def)[0]
    allowed = c.stage_agents(BP, stage) | {"sde:reader"} | ({"sde:executor"} if key != "-" else set())
    if agent not in AGENTS or agent not in allowed:
        raise c.Refuse("wrong stage: %s is not a worker, check or helper of stage %s" % (agent, stage))
    spent = over_budget(folder, es)
    if spent:
        raise c.Refuse("%s: no new agent" % spent)
    a, owner = AGENTS[agent], ts or es
    failures = owner["last_failures"]
    areas = (ts or {}).get("area", [])

    def by(field):
        return [s for area in areas for s in a.get(field, {}).get(area, [])]

    skills = a["skills"] + a.get("by_stage", {}).get(stage, []) + by("by_area") + a.get("by_type", {}).get(t.get("type"), [])
    if a.get("ci_fix") and failures and failures[-1]["stage"] == "ship":
        skills.append(BP["ci_fix_skill"])
    skills = list(dict.fromkeys(skills))
    pick = [s for s in dict.fromkeys(a.get("pick", []) + by("pick_by_area")) if s not in skills]
    names = {"key": key if key != "-" else es["epic"], "epic": es["epic"], "stage": stage, "title": t.get("title", "")}
    epic = c.epic_dir(folder)
    if a["output"] == "check":
        output = os.path.join(base, stage_def.get("check_output") or "%s-check.md" % stage)
    elif a["output"] == "research_dir":
        output = os.path.join(base, "research") + os.sep
    else:
        output = os.path.join(base, a["output"])

    def in_base(name, what):
        return [(os.path.join(base, name), what)]

    arch = (t if ts else c.front(os.path.join(c.epics_dir(), folder, "epic.md"))).get("arch_refs") or []
    paths = {
        "facts": [(os.path.join(epic, "facts.json"), "tickets, issue state, open PRs, earlier epics, base sha")],
        "epic_md": [(os.path.join(c.epics_dir(), folder, "epic.md"), "goal, scope, exit criteria")],
        "tickets": [(os.path.join(c.epics_dir(), folder, "tickets"), "every ticket file")],
        "ticket": [(t.get("file"), "summary, description, tests, acceptance criteria")],
        "epico": [(os.path.join(epic, "epico.md"), "the epic's answers and risks")],
        "execution": [(os.path.join(epic, "execution.md"), "order and dependencies")],
        "decision": [(os.path.join(epic, "decision.md"), "decisions already taken")],
        "arch": [(os.path.join(c.root(), "context", "finadvisor", "arch", ref_), "binding design") for ref_ in arch],
        "worktree": [(c.worktree_path(key) if ts else None, "the ticket's code")],
        "history": in_base("history", "older outputs of earlier tries"),
        "research": in_base("research.md", "checked facts and files to change"),
        "plan": in_base("plan.md", "edits and tests"),
        "review": in_base("review.md", "standing findings"),
        "tests": in_base("tests.md", "commands and results"),
        "ui_tests": in_base("ui-tests.md", "browser results"),
        "acceptance": in_base("acceptance.md", "criteria not met"),
        "ship": in_base("ship.md", "failed CI jobs and log tails"),
    }
    lines = [
        "step: %s  attempt: %d" % (stage, owner["attempt"].get(stage, 1)),
        "model: %s  effort: %s" % (a["model"], a["effort"]),
        "epic: %s" % es["epic"],
        "ticket: %s" % key,
        "stage: %s" % stage,
        "skills: %s" % ", ".join(skills),
    ]
    if pick:
        lines.append("area-skills: %s" % ", ".join(pick))
    lines += ["goal: %s" % a["goal"].format(**names), "inputs:"]
    for token in a["inputs"]:
        lines += ["- %s: %s" % (p, what) for p, what in paths[token] if p and os.path.exists(p.split("#")[0])]
    lines += ["output: %s" % output, "done-when:"] + ["- " + d.format(**names) for d in a["done_when"]]
    if failures:
        last = failures[-1]
        lines.append("previous: %s failed with %s: %s" % (last["stage"], last["slug"], last["reason"]))
    return "\n".join(lines)


def stop(ref):
    folder = c.resolve_epic(ref)
    with c.lock("state"):
        es = need(folder)
        if es["status"] == "running":
            es["status"] = "stopped"
            save_epic(folder, es)
            c.log(folder, es["run"], event="run_stopped", stage=es["stage"])
    held = hold_prs(folder, [k for k, s in es["tickets"].items() if s == "running"])
    return dict({"epic": es["epic"], "status": es["status"], "stage": es["stage"], "tickets": es["tickets"],
                 "continue": "SDE: %s" % es["epic"]}, **held)


def status(ref):
    folder = c.resolve_epic(ref)
    es = need(folder)
    lines = ["%s %s, stage %s, run %s, %s mode, $%.2f, %d agents"
             % (es["epic"], es["status"], es["stage"], es["run"], es["mode"], c.cost(es["sessions"], es["run"]),
                agent_count(folder, es))]
    if es.get("reason"):
        lines.append(es["reason"])
    for key in sorted(es["tickets"], key=c.num):
        ts = load(folder, key)
        note = ""
        if ts["last_failures"] and ts["status"] != "done":
            last = ts["last_failures"][-1]
            note = "  last fail %s: %s" % (last["stage"], last["slug"])
        where = ts["stage"] if ts["status"] in ("running", "blocked") else ""
        lines.append("%-8s %-8s %-9s %s%s" % (key, ts["status"], where, ts.get("pr") or "", note))
    return "\n".join(lines)


def check():
    problems = []
    for name in ("tickets_together", "loops", "same_failure", "integration_slots", "epic_warn_usd", "epic_stop_usd",
                 "agents_per_epic", "agents_without_cost", "ci_timeout_min", "job_timeout_min", "silent_min", "stop_hook_blocks"):
        if not isinstance(LIMITS.get(name), (int, float)) or LIMITS[name] <= 0:
            problems.append("limits.yaml: %s must be a number above 0" % name)
    for stages in (EPIC, TICKET):
        for name, s in stages.items():
            for field in ("pass", "fail"):
                if field in s and s[field] != "done" and s[field] not in stages:
                    problems.append("blueprint.yaml: %s.%s names unknown stage %s" % (name, field, s[field]))
            for agent in c.stage_agents(BP, name) - set(AGENTS):
                problems.append("blueprint.yaml: %s names unknown agent %s" % (name, agent))
    gates = BP.get("gates") or []
    if not gates:
        problems.append("blueprint.yaml: no gates")
    for g in gates:
        if g.get("before") not in list(EPIC) + list(TICKET) + ["done"]:
            problems.append("blueprint.yaml: gate %s stands before unknown stage %s" % (g.get("name"), g.get("before")))
        script, _, function = str(g.get("code")).partition(":")
        if not re.search(r"(?m)^def %s\(" % re.escape(function or "-"), c.read(os.path.join(c.SDE, "scripts", script))):
            problems.append("blueprint.yaml: gate %s names missing code %s" % (g.get("name"), g.get("code")))
    skills = {BP["ci_fix_skill"]}
    for agent, a in AGENTS.items():
        for field in ("model", "effort", "skills", "inputs", "output", "goal", "done_when"):
            if not a.get(field):
                problems.append("blueprint.yaml: %s has no %s" % (agent, field))
        if not os.path.isfile(os.path.join(c.SDE, "agents", agent.split(":")[1] + ".md")):
            problems.append("missing agent file: agents/%s.md" % agent.split(":")[1])
        skills |= set(a.get("skills", []) + a.get("pick", []))
        for field in ("by_stage", "by_area", "by_type", "pick_by_area"):
            skills |= {s for names in a.get(field, {}).values() for s in names}
        unknown = (set(a.get("by_area", {})) | set(a.get("pick_by_area", {}))) - set(BP["areas"])
        if unknown:
            problems.append("blueprint.yaml: %s has unknown area %s" % (agent, ", ".join(sorted(unknown))))
    for skill in sorted(skills):
        if not os.path.isfile(os.path.join(c.SDE, "skills", skill.split(":")[1], "SKILL.md")):
            problems.append("missing skill: skills/%s/SKILL.md" % skill.split(":")[1])
    return {"ok": not problems, "problems": problems}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("start")
    p.add_argument("epic")
    p.add_argument("--session", required=True)
    p.add_argument("--plan", action="store_true")
    p = sub.add_parser("resume")
    p.add_argument("epic")
    p.add_argument("--session", required=True)
    for name in ("next", "status", "stop"):
        sub.add_parser(name).add_argument("epic")
    for name in ("ticket", "block"):
        p = sub.add_parser(name)
        p.add_argument("epic")
        p.add_argument("ticket")
        if name == "block":
            p.add_argument("--reason", required=True)
    for name in ("brief", "done"):
        p = sub.add_parser(name)
        p.add_argument("epic")
        p.add_argument("ticket")
        p.add_argument("stage")
        if name == "brief":
            p.add_argument("--agent")
        else:
            p.add_argument("--result", required=True, choices=("pass", "fail"))
            p.add_argument("--failure")
    sub.add_parser("check")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "brief":
            print(brief(a.epic, a.ticket, a.stage, a.agent))
        elif a.cmd == "status":
            print(status(a.epic))
        else:
            out = {"start": lambda: start(a.epic, a.session, a.plan), "next": lambda: next_actions(a.epic),
                   "resume": lambda: resume(a.epic, a.session),
                   "ticket": lambda: ticket_action(a.epic, a.ticket), "stop": lambda: stop(a.epic),
                   "block": lambda: block(a.epic, a.ticket, a.reason),
                   "done": lambda: done(a.epic, a.ticket, a.stage, a.result, a.failure), "check": check}[a.cmd]()
            print(json.dumps(out))
            if a.cmd == "check" and not out["ok"]:
                return 1
    except c.Refuse as e:
        print(json.dumps({"error": str(e)}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
