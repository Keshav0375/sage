verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

All commands below were run by the acceptance checker through `worktree.py run E2-T2`.

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. `test_s_l1_script.py` and `test_s_e1_script.py` pass with no network; request bodies, metrics, over-budget abort | met | Run with outbound IP denied (`sandbox-exec`): 67 passed. `-v` run: `test_request_body` (both files), `test_metrics`, `test_over_budget_aborts` PASSED. Asserts read: `test_s_l1_script.py:64-93` (full body, breakpoint), `:135-178` (TTFT, tok/s, full-answer estimate, quote accuracy), `:214-231` (exit non-zero, nothing sent); `test_s_e1_script.py:51-87` (explicit cache mode, no breakpoint); unknown ids at `:90-96` |
| 2. `test_rerank_failure_rate` | met | 6 cases PASSED: 1000/3 pass, 1000/4 fail, 999/0 no pass, each at 15 and 30; canned timeout, 500, missing ids (`:136-155`). Hedge: `test_rerank_hedge` `:170-173` (one good of two counts as success), in the same passing run |
| 3. Stub run without `--live`: notes all UNVERIFIED, no `Verdict: PASS` | met | `test_s_l1_s_e1_notes` PASSED; it breaks a copy to `Verdict: PASS` and requires failure. Own stub run: s_l1.py 25 results and s_e1.py 11 results all `UNVERIFIED (stub, no OpenAI key)`, 0 PASS lines. Committed notes: 0 `Verdict: PASS` in both, no other `Result:` value |
| Optional: `--live` run with a key | after merge | D5: belongs to E9. Not run. UNVERIFIED |
| 4. One `KONG_LLM_RATE_LIMIT_PER_MINUTE` line in `S-L1.md` | met | `grep -c` = 1; `docs/spikes/S-L1.md:145` `KONG_LLM_RATE_LIMIT_PER_MINUTE: TBD`; same test asserts it |
| 5. `up.sh stub` answers on four routes; `up.sh live` refuses without key; `up.sh down` leaves no container | met | Output below |

## Other checks

- HEAD equals the sha in tests.md and review.md; `git status --porcelain` empty.
- `git diff --stat origin/master...HEAD`: 11 files, all `backend/scripts/spikes/`, `backend/tests/spikes/`, `docs/spikes/`; no `.env`.
- Key search (`sk-`, `AKIA`, private key) over HEAD (`git grep`) and over `git log -p origin/master..HEAD`: no match.
- `kong-live.yml`: llm-answer, llm-degrade, llm-aux are plain services on exact paths (`~/llm/answer$` etc.) with `request-transformer`; only llm-embeddings has `ai-proxy`, `route_type: preserve`, `header_value: "{vault://env/s-k1-auth-header}"`; `retries: 0` on all four. Chat auth is a placeholder rendered in the container (D4, D12).
- No new `skip`, `xfail`, `type: ignore`, `TODO`, `FIXME` found; `ruff check .` passes. The added `noqa: E402` (import after a module-level skip) follows existing tests on master. No Claude attribution in the 4 commits.
- The 8 containers labelled `fa.spike=rc-e2t2-12153` are still there.

## For the PR (up.sh output)

```
$ up.sh stub
up.sh: Kong is ready on http://127.0.0.1:8100/llm (stub)        exit 0
containers: fa-s-k1-live-kong (127.0.0.1:8100->8000), fa-s-k1-live-stub
POST /llm/answer     -> 200 345 bytes
POST /llm/degrade    -> 200 345 bytes
POST /llm/aux        -> 200 345 bytes
POST /llm/embeddings -> 200 5291 bytes
POST /llm/answer/x   -> 404 103 bytes
$ up.sh down                                                    exit 0
containers and networks labelled fa.spike=s-k1-live: none
$ up.sh live   (OPENAI_API_KEY unset)
up.sh: OPENAI_API_KEY is blank; nothing was started             exit 2
containers and networks labelled fa.spike=s-k1-live: none
```

## Follow-ups (after merge, needs a human, or unverified with demo values)

- E9: the live S-L1 and S-E1 run. Every latency, quote accuracy, failure rate and rate tier is UNVERIFIED (stub, no OpenAI key); keep `--n` at 20 or more and read sample counts before a fallback.
- Sage decision log: the S-L1 (ADR-057) and S-E1 (ADR-056) addendum lines; both only say "not measured".
- E2-T5: use 600 for `KONG_LLM_RATE_LIMIT_PER_MINUTE` while TBD; every `/llm` route drops `apikey` before OpenAI, with a Kong test.
- Leftover `fa.spike=rc-e2t2-12153` containers and networks on this machine.
