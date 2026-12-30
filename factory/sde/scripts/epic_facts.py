"""facts.json of one epic: tickets, dependencies, status, issue state, open PRs, earlier epics and the
base sha. No model. Without gh the facts come from the files and `github` is "unavailable".

    python3 -I epic_facts.py --epic E2
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402


def gh_json(*args):
    try:
        r = c.sh(["gh", *args], timeout=60)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, c.subprocess.TimeoutExpired):
        return None


def base_sha():
    """origin's master without touching the clone; offline: the last fetched one."""
    try:
        r = c.git(c.repo(), "ls-remote", "origin", "refs/heads/master", check=False)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.split()[0]
        r = c.git(c.repo(), "rev-parse", "origin/master", check=False)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, c.subprocess.TimeoutExpired):
        return None


def collect(folder):
    epic = c.front(os.path.join(c.epics_dir(), folder, "epic.md"))
    repo = (epic.get("issue") or {}).get("repo")
    issues = gh_json("issue", "list", "--repo", repo, "--state", "all", "--limit", "1000", "--json", "number,state") if repo else None
    prs = gh_json("pr", "list", "--repo", repo, "--state", "open", "--limit", "100", "--json", "number,title,headRefName,url") if repo else None
    states = {i["number"]: i["state"] for i in issues or []}
    tickets = {}
    for key, t in c.tickets(folder).items():
        number = (t.get("issue") or {}).get("number")
        tag = "[Fin-E%dT%02d]" % tuple(c.num(key))
        tickets[key] = {
            "title": t.get("title"), "type": t.get("type"), "size": t.get("size"), "status": t.get("status"),
            "depends_on": t.get("depends_on") or [], "file": t["file"], "issue": number,
            "issue_state": states.get(number), "branch": t.get("branch"), "pr": t.get("pr"),
            "open_pr": next((p["url"] for p in prs or [] if p["title"].startswith(tag)), None),
        }
    earlier = {}
    for key in epic.get("depends_on") or []:
        try:
            other = c.resolve_epic(key)
        except c.Refuse:
            earlier[key] = "missing"
            continue
        status = c.front(os.path.join(c.epics_dir(), other, "epic.md")).get("status")
        done = status == "done" or all(t.get("status") == "done" for t in c.tickets(other).values())
        earlier[key] = "done" if done else status
    return {
        "epic": c.epic_key(folder), "folder": folder, "title": epic.get("title"), "repo": repo,
        "issue": (epic.get("issue") or {}).get("number"), "base": "master", "base_sha": base_sha(),
        "github": "ok" if issues is not None and prs is not None else "unavailable",
        "earlier_epics": earlier, "tickets": tickets, "open_prs": prs or [],
    }


def save(folder):
    facts = collect(folder)
    c.write(os.path.join(c.epic_dir(folder), "facts.json"), json.dumps(facts, indent=1) + "\n")
    return facts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epic", required=True)
    a = ap.parse_args()
    try:
        print(json.dumps(save(c.resolve_epic(a.epic)), indent=1))
    except c.Refuse as e:
        print(json.dumps({"error": str(e)}))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
