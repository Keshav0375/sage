"""What the run is doing.

    report.py E2 [--watch]    table of tickets, last events, cost
    report.py E2 --write      report.md and the rundown.md skeleton (an existing rundown.md is kept)
"""

import argparse
import datetime
import glob
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import engine  # noqa: E402


def load(folder):
    es = engine.need(folder)
    states = {k: engine.load(folder, k) for k in sorted(es["tickets"], key=c.num)}
    return es, states, c.events(folder, es["run"])


def loops(ts):
    return sum(n - 1 for n in ts["attempt"].values())


def money(es):
    usd = c.cost(es["sessions"], es["run"])
    return "$%.2f" % usd if usd else "cost not recorded"


def elapsed(rows):
    stamps = [r["ts"] for r in rows if r.get("ts")]
    if not stamps:
        return "time not recorded"
    first, last = (datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) for s in (stamps[0], stamps[-1]))
    minutes = int((last - first).total_seconds() // 60)
    return "%d h %d min" % (minutes // 60, minutes % 60)


def line(row):
    return " ".join(str(row[k]) for k in ("ts", "event", "ticket", "stage", "agent_type", "spawn", "tool", "verdict") if row.get(k))


def silent_min(rows):
    """Minutes since the last event of these rows."""
    last = [r["ts"] for r in rows if r.get("ts")][-1:]
    if not last:
        return 0
    return (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(last[0])).total_seconds() / 60


def table(folder, tail=8):
    es, states, rows = load(folder)
    out = ["SDE %s: %s, stage %s, %s, %s, %s" % (es["epic"], es["status"], es["stage"], money(es), elapsed(rows), es["run"]),
           "", "%-8s %-8s %-9s %-22s %-6s %s" % ("ticket", "status", "stage", "agent", "loop", "last event")]
    for key, ts in states.items():
        mine = [r for r in rows if r.get("ticket") == key]
        agent = next((r["agent_type"] for r in reversed(mine) if str(r.get("agent_type")).startswith("sde:")), "")
        last = "%s %s" % (str(mine[-1].get("ts", ""))[11:19], mine[-1].get("event")) if mine else ""
        quiet = silent_min(mine) if ts["status"] == "running" else 0
        if quiet >= engine.LIMITS["silent_min"]:
            last += "  SILENT for %d min: its agent can be dead" % quiet
        n = loops(ts)
        out.append("%-8s %-8s %-9s %-22s %-6s %s" % (key, ts["status"], ts["stage"], agent,
                                                    "%d/%d" % (n, engine.LIMITS["loops"]), last))
    return "\n".join(out + [""] + [line(r) for r in rows[-tail:]])


def rundown(folder):
    es, states, rows = load(folder)
    base = c.epic_dir(folder)
    count = lambda status: sum(ts["status"] == status for ts in states.values())
    merged_rows, open_rows, depends = [], [], engine.graph(folder)[0]
    for key, ts in states.items():
        if ts["status"] == "done":
            merged_rows.append("| %s | %s | %d | |" % (key, ts.get("pr") or "", loops(ts)))
            continue
        last = ts["last_failures"][-1] if ts["last_failures"] else None
        why = "%s %s: %s" % (last["stage"], last["slug"], last["reason"]) if last else ""
        if ts["status"] == "waiting":
            why = "waits for " + ", ".join(engine.held_by(es, depends, key))
        tried = ", ".join("%s x%d" % (s, n - 1) for s, n in ts["attempt"].items() if n > 1)
        open_rows.append("| %s | %s | %s | %s | |" % (key, ts["status"], why.replace("|", "/"), tried))
    epico = engine.plan_of(folder, "epico.md")
    demo = []
    for key, t in epico.get("tickets", {}).items():
        if t.get("demo_inputs"):
            demo.append("- %s: %s" % (key, ", ".join(t["demo_inputs"])))
        if t.get("unclear"):
            demo.append("- %s unclear: %s" % (key, t["unclear"]))
    if epico.get("epic_ready") is False:
        demo.append("- epic not ready: %s" % epico.get("reason"))
    follow = ["- " + os.path.relpath(p, base) for p in sorted(glob.glob(os.path.join(base, "follow-ups", "*.md")))]
    return c.read(os.path.join(c.SDE, "templates", "rundown.md")).format(
        epic=es["epic"], merged=count("done"), total=len(states), blocked=count("blocked"), waiting=count("waiting"),
        time=elapsed(rows), cost=money(es), loops=sum(loops(ts) for ts in states.values()),
        merged_rows="\n".join(merged_rows), open_rows="\n".join(open_rows), follow_ups="\n".join(follow) or "- none",
        demo="\n".join(demo) or "- none recorded",
        decisions=c.read(os.path.join(base, "decision.md")).strip() or "- none recorded")


def write(folder):
    es = load(folder)[0]
    report = os.path.join(c.run_dir(folder, es["run"]), "report.md")
    c.write(report, "```\n%s\n```\n" % table(folder, tail=30))
    skeleton = os.path.join(c.epic_dir(folder), "rundown.md")
    kept = os.path.exists(skeleton)
    if not kept:
        c.write(skeleton, rundown(folder))
    return "%s\n%s%s" % (report, skeleton, " (kept, already there)" if kept else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("epic")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--watch", action="store_true")
    mode.add_argument("--write", action="store_true")
    a = ap.parse_args()
    try:
        folder = c.resolve_epic(a.epic)
        if a.write:
            print(write(folder))
        elif a.watch:
            while True:
                print("\033[2J\033[H" + table(folder), flush=True)
                if load(folder)[0]["status"] != "running":
                    break
                time.sleep(3)
        else:
            print(table(folder))
    except c.Refuse as e:
        print(e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
