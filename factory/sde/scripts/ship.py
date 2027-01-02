"""Ship one accepted ticket: merge master, push, open the PR, wait for CI and the auto-merge, close
the issue. No model, never a force push.

    ship.py E2 E2-T1 [--dry-run]

Returns within 9 minutes: exit 3 and "PENDING: run the same command again" while it still waits.
Refuses (exit 2) unless the ticket is at stage ship, HEAD is the accepted commit and events.jsonl holds
a PASS of reviewer, tester and acceptance-checker on it. A stop or block turns auto-merge off. Otherwise it
writes .epic/.../<KEY>/ship.md with `result: pass|fail` (exit 0 / 1); engine.py done reads it.
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import worktree  # noqa: E402


class Failed(Exception):
    def __init__(self, slug, reason, body=""):
        super().__init__("%s: %s" % (slug, reason))
        self.body = body


def gh_json(*args):
    try:
        return json.loads(c.gh(*args).stdout or "null")
    except ValueError:
        return None


def logs(failed, repo):
    out = []
    for check in failed:
        run = next((p for p in (check.get("link") or "").split("/") if p.isdigit()), None)
        lines = c.gh("run", "view", run, "--log-failed", "--repo", repo).stdout.splitlines() if run else []
        out.append("## %s (%s)\n%s\n```\n%s\n```" % (check["name"], check["state"], check.get("link", ""),
                                                      c.redact("\n".join(lines[-60:]))))
    return "\n\n".join(out)


def wait(url, sha, minutes, repo, branch, running):
    """Until the PR is merged and no check is red or still runs. A red check, a conflict or the time limit fails."""
    deadline = time.time() + minutes * 60
    poll = float(os.environ.get("SDE_POLL_S", "30"))
    settled_before = False
    while True:
        pr = gh_json("pr", "view", url, "--repo", repo, "--json", "state,mergeable,headRefOid") or {}
        merged = pr.get("state") == "MERGED"
        checks = gh_json("pr", "checks", url, "--repo", repo, "--json", "name,state,bucket,link") or []
        # after the merge a cancelled job is a run that a newer one replaced; a cancelled gate proves nothing
        failed = [x for x in checks if x["bucket"] == "fail"
                  or (x["bucket"] == "cancel" and (not merged or x["name"].endswith("-gate")))]
        settled = bool(checks) and all(x["bucket"] != "pending" for x in checks)
        # auto-merge waits only for the checks that master requires, so a merge alone is no proof
        if merged and settled and not failed:
            # a job behind `needs` appears only after its dependencies end: one more look
            if settled_before:
                return
        elif merged and settled:
            raise Failed("merged-red", "the PR merged and these checks failed, so master can be broken: %s"
                         % ", ".join(x["name"] for x in failed), logs(failed, repo))
        settled_before = merged and settled
        # shortcut: pr-ticket turns auto-merge on a few seconds after the PR opens; a stop inside that
        # window can be undone by it. Check again here if that ever happens.
        if not merged and not running():
            raise c.Refuse(" ".join(["the run stopped or the ticket is blocked: nothing more ships"]
                                    + c.auto_merge_off(repo, branch)))
        if pr.get("state") == "CLOSED":
            raise Failed("pr-closed", "the PR was closed without a merge")
        if pr.get("mergeable") == "CONFLICTING":
            raise Failed("conflict", "the PR conflicts with master: merge origin/master and resolve it")
        # right after a push gh can still show the old head's checks
        if failed and pr.get("headRefOid") == sha and settled:
            raise Failed("ci-" + failed[0]["name"].replace(" ", "-").replace(":", ""),
                         "checks failed: %s" % ", ".join(x["name"] for x in failed), logs(failed, repo))
        if time.time() >= deadline:
            raise Failed("env-ci-timeout", "not merged with finished checks after %s min" % minutes,
                         "\n".join("- %s: %s" % (x["name"], x["state"]) for x in checks))
        time.sleep(poll)


def title(key, t):
    return "[Fin-E%dT%02d] %s" % (*c.num(key), t["title"])


def land(key, t, ts, path, running):
    """Returns (PR url, pushed sha)."""
    repo = t["issue"]["repo"]
    branch = c.git(path, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if branch != ts["branch"] or branch in ("master", "main"):
        raise Failed("wrong-branch", "the worktree is on %s, the ticket's branch is %s" % (branch, ts["branch"]))
    if c.git(path, "status", "--porcelain").stdout.strip():
        raise Failed("dirty-tree", "the worktree has uncommitted or untracked files")
    if c.git(path, "fetch", "origin", "master", check=False).returncode:
        raise Failed("env-fetch", "git fetch origin master failed")
    sha = c.git(path, "rev-parse", "HEAD").stdout.strip()
    for pause in (1, 2, None):  # a short gh outage must not use up the attempts of the ticket
        prs = gh_json("pr", "list", "--repo", repo, "--head", branch, "--base", "master", "--state", "all",
                      "--json", "url,state,headRefOid")
        if prs is not None or pause is None:
            break
        time.sleep(pause * float(os.environ.get("SDE_POLL_S", "30")))
    if prs is None:
        raise Failed("env-gh", "gh pr list gave no answer")
    limit = c.load_yaml("limits.yaml")["ci_timeout_min"]
    # a run that was cut off after the auto-merge. Before the merge of master: that could bring back a reverted change
    url = next((p["url"] for p in prs if p["state"] == "MERGED" and p["headRefOid"] == sha), None)
    if url:
        wait(url, sha, limit, repo, branch, running)
        return url, sha
    states = {p["state"] for p in prs}
    if "CLOSED" in states and "OPEN" not in states:
        raise Failed("pr-closed", "a person closed the PR of this branch: reopen it to ship the ticket")
    if c.git(path, "merge", "--no-edit", "origin/master", check=False).returncode:
        c.git(path, "merge", "--abort", check=False)
        raise Failed("conflict", "origin/master does not merge cleanly: merge it in the worktree and resolve it")
    sha = c.git(path, "rev-parse", "HEAD").stdout.strip()
    merged_prs = [p for p in prs if p["state"] == "MERGED"]
    # everything of this branch is in master already: nothing is left to push
    if merged_prs and c.git(path, "diff", "--quiet", "origin/master", "HEAD", check=False).returncode == 0:
        url = merged_prs[0]["url"]
        wait(url, sha, limit, repo, branch, running)
        return url, sha
    push = c.git(path, "push", "origin", "HEAD:refs/heads/" + branch, check=False)
    if push.returncode:
        slug = "push-rejected" if "rejected" in push.stderr else "env-push"
        raise Failed(slug, "git push failed (never forced): %s" % " ".join(push.stderr.split())[-200:])
    url = next((p["url"] for p in prs if p["state"] == "OPEN"), None)
    if url:
        # a stop, block or env-ci-timeout turned auto-merge off; with nothing new to push no workflow turns it on
        c.gh("pr", "merge", url, "--auto", "--squash", "--repo", repo)
    else:
        body = c.read(os.path.join(c.SDE, "templates", "pr_body.md")).format(
            title=t["title"], issue=t["issue"]["number"], sha=ts["results"]["accept"]["sha"])
        r = c.gh("pr", "create", "--repo", repo, "--base", "master", "--head", branch, "--title", title(key, t), "--body", body)
        if r.returncode or not r.stdout.strip():
            raise Failed("pr-create", " ".join((r.stderr or r.stdout).split())[-200:])
        url = r.stdout.split()[-1]
    wait(url, sha, limit, repo, branch, running)
    return url, sha


def merged(t, url, branch):
    """Close the issue and mark the ticket file."""
    notes = []
    number, repo = str(t["issue"]["number"]), t["issue"]["repo"]
    if (gh_json("issue", "view", number, "--repo", repo, "--json", "state") or {}).get("state") != "CLOSED":
        r = c.gh("issue", "close", number, "--repo", repo)
        if r.returncode:
            notes.append("Issue #%s is still open: %s" % (number, r.stderr.strip()[:200]))
    c.set_front(t["file"], status="done", pr=url, branch=branch)
    return notes


def ship(ref, key, dry_run=False, job=None):
    folder = c.resolve_epic(ref)
    t = c.ticket(key)
    base = os.path.join(c.epic_dir(folder), key)
    out = os.path.join(base, "ship.md")
    path = c.worktree_path(key)
    def running():
        return (c.front(os.path.join(c.epic_dir(folder), "state.md")).get("status") == "running"
                and c.front(os.path.join(base, "state.md")).get("status") == "running")

    with c.lock("ship"):
        if job:  # from here: waiting for another ship does not count
            grace = float(os.environ.get("SDE_GRACE_MIN", "10"))  # so env-ci-timeout is reported before the kill
            c.deadline(job, key, c.load_yaml("limits.yaml")["ci_timeout_min"] + grace)
        epic = c.front(os.path.join(c.epic_dir(folder), "state.md"))
        ts = c.front(os.path.join(base, "state.md"))
        if ts.get("stage") != "ship" or ts.get("status") != "running":
            raise c.Refuse("%s is %s at %s, not at ship" % (key, ts.get("status"), ts.get("stage")))
        if epic.get("status") != "running" or epic.get("mode") == "plan":
            raise c.Refuse("the run is not running: nothing ships")
        accepted = ts.get("results", {}).get("accept", {}).get("sha")
        lacking = c.unproven(folder, epic["run"], key, accepted) if accepted else list(c.PROOF)
        if lacking:
            raise c.Refuse("no PASS of %s on the accepted commit in events.jsonl: engine.py ticket sends it to review"
                           % ", ".join(lacking))
        if t.get("status") == "done":
            c.write_front(out, {"result": "pass", "pr": t.get("pr")}, "Already merged.")
            print(json.dumps({"result": "pass", "pr": t.get("pr"), "out": out}))
            return 0
        if not c.accepted_head(key, accepted):
            raise c.Refuse("HEAD %s is not the accepted commit %s: engine.py ticket sends it to review"
                           % (c.head(key), accepted))
        if dry_run:
            print("\n".join([
                "git -C %s fetch origin master" % path,
                "git -C %s merge --no-edit origin/master" % path,
                "git -C %s push origin HEAD:refs/heads/%s" % (path, ts["branch"]),
                'gh pr create --repo %s --base master --head %s --title "%s"' % (t["issue"]["repo"], ts["branch"], title(key, t)),
                "gh pr view / gh pr checks until merged",
                "gh issue close %s --repo %s" % (t["issue"]["number"], t["issue"]["repo"]),
            ]))
            return 0
        try:
            url, sha = land(key, t, ts, path, running)
        except Failed as e:
            failure = c.redact(str(e))
            held = c.auto_merge_off(t["issue"]["repo"], ts["branch"]) if failure.startswith("env-ci-timeout") else []
            c.write_front(out, {"result": "fail", "failure": failure, "sha": c.head(key)},
                          "\n\n".join(["# %s ship" % key, failure, e.body, *held]))
            print(json.dumps({"result": "fail", "failure": failure, "out": out}))
            return 1
        notes = merged(t, url, ts["branch"])
        c.write_front(out, {"result": "pass", "pr": url, "sha": sha}, "# %s ship\n\nMerged: %s\n%s" % (key, url, c.redact("\n".join(notes))))
    try:
        worktree.remove(key)
    except c.Refuse as e:
        print(e, file=sys.stderr)
    print(json.dumps({"result": "pass", "pr": url, "out": out}))
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("epic")
    ap.add_argument("ticket")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--job", help=argparse.SUPPRESS)
    a = ap.parse_args()
    try:
        c.ticket(a.ticket)
        if a.dry_run:
            return ship(a.epic, a.ticket, True)
        if a.job:
            return c.supervise(a.job, a.ticket, lambda: ship(a.epic, a.ticket, job=a.job))
        return c.job(a.ticket, "ship", lambda folder: [os.path.abspath(__file__), a.epic, a.ticket, "--job", folder])
    except c.Refuse as e:
        print(json.dumps({"error": str(e)}))
        return 2


if __name__ == "__main__":
    sys.exit(main())
