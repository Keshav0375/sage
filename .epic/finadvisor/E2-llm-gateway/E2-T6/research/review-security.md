verdict: PASS
sha: 22ef7edae6b25eacda476b88410e7bdd590b06e7

Merge-only security review (attempt 2). 621d918 passed before; the merge brings in README.md and docs/architecture.svg.

## Commands
`git rev-parse HEAD` -> `22ef7edae6b25eacda476b88410e7bdd590b06e7` (parents 621d918, 105f27f = origin/master)

`git diff --stat 621d918 22ef7ed`
```
 README.md             | 137 +++++++++++++++++++++++------
 docs/architecture.svg | 237 ++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 349 insertions(+), 25 deletions(-)
```
`git diff --stat 621d918 22ef7ed -- backend .github docker-compose.yml .env.example .env.integration .gitleaks.toml kong poetry.lock` -> empty (exit 0). The earlier evidence for these paths still holds.

`gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` (8.30.1) -> `3 commits scanned` / `no leaks found`, exit 0.

## Findings
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | README.md:143 | the new example passes the DB password as an inline env assignment | someone who can read the developer's shell history gets the local `fa_app` password | put `DB_USER`/`DB_PASSWORD` in `backend/.env` (gitignored, dockerignored) |
| note | README.md:142-143 | the host run of the api binds 0.0.0.0 (`backend/src/entrypoint.py:29`); the command was already in the old README, the merge makes it runnable | a host on the same LAN reaches the developer's api; only `/healthz` and `/readyz` are listed today | state it beside the command, or add a loopback setting before chat routes exist |

Neither blocks: both are local development, and both come from origin/master (105f27f), not from this ticket.

## Checked and fine
- SVG equals origin/master: blob `809d322e...` on both HEAD and origin/master.
- SVG active content: no `<script`, `on*=`, `javascript:`, `foreignObject`, `href`, `<image`, `data:`, `@import`, `<style`, `<!DOCTYPE/ENTITY`, `<?` or `&#`. Elements are only svg, defs, marker, path, rect, circle, text, tspan.
- SVG URLs: the one `http` hit is the XML namespace at line 1. All `url(...)` targets are local markers `#g` (26), `#b` (20), `#r` (1).
- SVG text (all text nodes read): component names only; no key, password, account id, ARN or host name. No match for a 12-digit id, `AKIA`, `sk-`, `arn:`, `amazonaws`, `password` or a private IP.
- README.md lines changed by the merge: no key, password value, token, account id or private host. Credential mentions are names or placeholders (e.g. README.md:110, :135, :143, :149). The only new URLs are the project's GitHub repo (README.md:60-63 of the added block).
- README.md instructions: compose ports are still stated as 127.0.0.1 only (README.md:120). Copying to `backend/.env` is safe: `git check-ignore` hits `.gitignore:47`, `backend/.dockerignore` excludes `**/.env`, and the Dockerfile copies named paths only.
- README.md HEAD against origin/master: 2 lines differ (the gateway bullet under "Where the code still differs from the design"), no secret or instruction in them. `gitleaks dir README.md` -> no leaks.

## Not checked
- gitleaks on the SVG: `gitleaks dir docs/architecture.svg` scanned 0 bytes (apparently skipped by an allowlist), and the file is master content outside origin/master..HEAD. Covered only by the searches above.
- Unchanged code, tests, pip-audit, trivy, npm audit: not run again; no lock file or Dockerfile changed since 621d918.
- Whether the linked sage repository is public or private: not checked.
