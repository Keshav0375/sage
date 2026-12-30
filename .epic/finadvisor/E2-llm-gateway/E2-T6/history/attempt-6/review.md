verdict: FAIL readme-env-setup-missing-kong-key
sha: 22ef7edae6b25eacda476b88410e7bdd590b06e7

The merge is clean and the code is the code that passed at 621d918. One README setup sentence that came in from master is false on this branch. It is a one-line fix.

| severity | file:line | defect | how it fails | lens |
|---|---|---|---|---|
| fix | README.md:135 | "Copy `.env.example` to `backend/.env` and fill `DB_*` and `FA_*_PASSWORD` first" leaves out `KONG_LLM_API_KEY`. This ticket makes that key required with no default (`backend/src/config.py:122`) and rejects `REPLACE_ME` (`config.py:233-250`), which is what `.env.example:63` holds | Followed as written, `jobs migrate` (README.md:141) exits 1 with `config_invalid`, field `KONG_LLM_API_KEY`. Run by the code and ai parts. With the key filled, the settings load. On origin/master the same file loads | code, ai |
| note | README.md:82 | "model ids" in the readiness line covers only the four chat ids, not `EMBED_MODEL` or `RERANK_MODEL` | a reader may think the Voyage ids are checked too | ai |
| note | README.md:143 | the example puts the local `fa_app` password on the command line | it stays in the shell history of a developer machine; text from master | security |
| note | README.md:142-143 | a host run of the api binds 0.0.0.0 | reachable from the LAN; only the two health routes exist today; text from master | security |

Smallest fix for README.md:135: "fill `DB_*`, `FA_*_PASSWORD` and `KONG_LLM_API_KEY` first."

## The merge
| check | result |
|---|---|
| `git diff --stat 621d918 22ef7ed` | only `README.md` and `docs/architecture.svg` |
| `docs/architecture.svg` | equals origin/master (blob 809d322e on both) |
| origin/master (105f27f) is an ancestor of 22ef7ed | yes |
| conflict markers in the tree | none |
| README.md against origin/master | one hunk: the "api does not call Kong yet ... Anthropic model ids" bullet became lines 92-93, which are true |
| old vendor wording in README.md and the svg | none. README.md:91 (Voyage) is true today; E2-T8 and E2-T9 replace it |
| README.md on what the api does today | true, except line 135 |

So the evidence of the 621d918 review (`history/attempt-4/review.md`), with its two notes, still holds for every other file.

## Results per review skill
| skill | verdict | report | main evidence |
|---|---|---|---|
| sde:review-code | FAIL | research/review-code.md | setup failure reproduced; lines lost from both parents listed with reasons; tests/ci 71 OK, tests/kong/test_render.py 9 passed, spike result files 4 passed |
| sde:review-security | PASS | research/review-security.md | backend, kong, workflows, compose, env files and root lock unchanged; gitleaks clean on origin/master..HEAD; no active content or external link in the svg |
| sde:review-ai | FAIL | research/review-ai.md | gateway, config, prompt and kong unchanged; README model statements checked one by one; same finding as code |

sde:handoff was used for the helper briefs; it has no review lens.

How confirmed: the reviewer read README.md, `config.py` and `.env.example`, and saw that `main.py:116` mounts only the probes router and that nothing outside `llm_gateway/` names the gateway. The reviewer has no shell, so git output and runs are the parts' own.

## Dropped findings
- None dropped. The code and ai parts reported the same README.md:135 defect; it is listed once.

## Not checked
- Not run on 22ef7ed: full unit and integration suites, ruff, mypy, compose, a running Kong, real OpenAI, pip-audit, trivy.
- gitleaks skipped the svg (0 bytes scanned); it was covered by pattern search and a read of its text.
- README links to the sage repository were not opened.

## Follow-ups (real, but outside this ticket)
- The three notes above can go with any later README edit. None needs a ticket now.
- The follow-ups of the 621d918 review (two for E2-T11) are still open; see `history/attempt-4/review.md`.
