verdict: PASS
sha: 940ce3cc90b5716af4840d1a8cd2d2a1313e2861

The last `fix` finding is closed and nothing else changed. No blocker or fix stands.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| note | README.md:82 | "model ids" in the readiness line covers only the four chat ids, not `EMBED_MODEL` or `RERANK_MODEL` | a reader may think the Voyage ids are checked too | ai |
| note | README.md:144 | the example puts the local `fa_app` password on the command line | it stays in the shell history of a developer machine; text from master | security |
| note | README.md:143-144 | a host run of the api binds 0.0.0.0 | reachable from the LAN; only the two health routes exist today; text from master | security |

All three are the notes of the 22ef7ed review, on unchanged text.

## The earlier finding
`readme-env-setup-missing-kong-key`: **closed**. README.md:135-136 now names `KONG_LLM_API_KEY` with `DB_*` and `FA_*_PASSWORD`.

The code part copied `.env.example` to a temp folder, filled only the keys the README names, and cleared the process environment:

| run | result |
|---|---|
| all named keys filled | settings load |
| api step: `DB_USER=fa_app` and its password from the environment | settings load, login is `fa_app` |
| control: `KONG_LLM_API_KEY` left `REPLACE_ME` | fails on that field only |
| control through `python -m src.entrypoint jobs migrate` | exit 1, `config_invalid`, field `KONG_LLM_API_KEY` |

The ai part repeated the load and its control with the same result. It also listed the required settings: every one is named in the README or already filled in `.env.example`.

## What changed
| check | result |
|---|---|
| HEAD, worktree | 940ce3c, clean |
| `git diff --stat 621d918 940ce3c` | only `README.md` and `docs/architecture.svg` |
| `git diff 22ef7ed 940ce3c` | one hunk, the setup paragraph (README.md:134-137) |
| backend, kong, .github, compose, env files, root lock, gitleaks config since 621d918 | no change |
| origin/master (local ref 105f27f) is an ancestor of HEAD | yes |

So the evidence of the 621d918 review (`history/attempt-4/review.md`), with its two notes, still holds for the code.

## Results per review skill
| skill | verdict | report | main evidence |
|---|---|---|---|
| sde:review-code | PASS | research/review-code.md | the setup runs above; each statement of the paragraph checked against the code; `test_workflow_rules.py` 8 OK |
| sde:review-security | PASS | research/review-security.md | gitleaks clean on origin/master..HEAD (4 commits); `backend/.env` is ignored by git (`.gitignore:47`) and kept out of the image (`backend/.dockerignore:3`) |
| sde:review-ai | PASS | research/review-ai.md | gateway, prompt, parser, settings and Kong unchanged; README statements on Kong, model ids and Voyage are true |

sde:handoff was used for the helper briefs; it has no review lens.

How confirmed: the reviewer read README.md, `.env.example`, `config.py` and the `.dockerignore` lines. The reviewer has no shell, so git output and runs are the parts' own.

## Dropped findings
- None. The parts raised no new finding.

## Not checked
- `jobs migrate` and `api` against a real Postgres. The runs stop at settings load; that the api refuses the admin login was read in code (`backend/src/db/rls.py:75-103`).
- origin/master was not fetched, so the ancestor check is against the local ref.
- Not run on 940ce3c: full unit and integration suites, ruff, mypy, compose, trivy, pip-audit, real OpenAI. The code is unchanged since 621d918.

## Follow-ups (real, but outside this ticket)
- The three README notes can go with any later README edit.
- The follow-ups of the 621d918 review (two for E2-T11) are still open; see `history/attempt-4/review.md`.
