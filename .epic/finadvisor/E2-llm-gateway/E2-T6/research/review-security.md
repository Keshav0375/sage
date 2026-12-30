PASS
verdict: PASS
sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861

The one new commit changes one README paragraph. It adds no secret and gives no unsafe setup advice. No security-relevant file changed since 621d918.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | README.md:144 | old note, text from master: the example puts the local `fa_app` password on the command line | another person with access to the developer's shell history reads the local DB password | none needed for this ticket |
| note | README.md:143-144 | old note, text from master: a host run of the api binds 0.0.0.0 | a host on the same LAN reaches the api; only the health routes exist today | none needed for this ticket |

## Checked and fine
- No new secret: the added lines name `KONG_LLM_API_KEY` only, with no value. It is the key a caller of `/llm/*` sends, not the OpenAI key (`.env.example:59`).
- Setup advice: the reader puts the key in `backend/.env`, which git ignores: `git check-ignore -v backend/.env` -> `.gitignore:47:.env	backend/.env`.
- Image: `backend/.dockerignore:3` `**/.env` (and `:4` `**/.env.*`) excludes it from the `backend` build context (`docker-compose.yml:161`, `:178`, `.github/workflows/ci-security.yml:107`). `backend/Dockerfile:50-54` and `:67-71` also copy only named paths.
- Security-relevant files: `git diff --stat 621d918 940ce3c -- backend kong .github docker-compose.yml .env.example .env.integration poetry.lock .gitleaks.toml .gitignore` is empty.
- gitleaks: `gitleaks git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` -> 4 commits scanned, ~89.14 KB, no leaks found, exit 0.

## Git output

`git rev-parse HEAD`
```
940ce3cc90b5716af4840d1a8cd2d2a1313e2861
```
`git diff --stat 621d918 940ce3c`
```
 README.md             | 138 +++++++++++++++++++++++------
 docs/architecture.svg | 237 ++++++++++++++++++++++++++++++++++++++++++++++++++
 2 files changed, 350 insertions(+), 25 deletions(-)
```
`git diff 22ef7ed 940ce3c`
```diff
diff --git a/README.md b/README.md
index 777e060..11378ab 100644
--- a/README.md
+++ b/README.md
@@ -132,8 +132,9 @@ or first dump the data with the old `pgvector/pgvector:0.8.5-pg16` image.
 ## Entrypoints and migrations
 
 Outside compose, the settings come from the environment or from `backend/.env`, not from the `.env` in
-the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first. `migrate`
-uses the admin login of that file. The api refuses that login, so give it `fa_app`.
+the repo root. Copy `.env.example` to `backend/.env` and fill `DB_*`, `FA_*_PASSWORD` and
+`KONG_LLM_API_KEY` first. `migrate` uses the admin login of that file. The api refuses that login, so
+give it `fa_app`.
 
 ```bash
 cd backend && poetry install --with dev
```

## Not checked
- Unchanged code: out of scope, reviewed at 621d918 (`history/attempt-4/review.md`).
- Image build and trivy: not run; no Dockerfile or `.dockerignore` changed, so the exclusion was checked by reading.
- pip-audit, npm audit: not run; no lock file changed since 621d918.
- No tests, no running stack, no paid or live call.
