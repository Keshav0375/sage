verdict: PASS
sha: 4bf860d41a2120b97b4583ead51e6a457c9156e2

All runs are mine, at this sha, against a stub upstream. Logs: `/private/tmp/claude-501/s/498598513722/scratchpad/acc/` (`run.log`, `mut.log`, `u.log`, `i.log`).

| criterion | met / not met / after merge | evidence |
|---|---|---|
| 1. `run.sh` with no key: 14 PASS/FAIL lines, no container left, non-zero only if a check could not run | met | `env -u OPENAI_API_KEY bash backend/scripts/spikes/s_k1/run.sh`: exit 0, 14 lines (13 PASS, 1 FAIL `response_format`), label-filtered `docker ps -a` and network list empty. Could-not-run: unbound variable in a copy exits 2; `S_K1_KONG_IMAGE=kong:does-not-exist` exits 2; nothing left |
| 2. Note has all 14 rows with result and fallback, and the addendum | met | `pytest tests/spikes -v`: `test_s_k1_has_every_row` PASSED; its asserts (14 questions in order, non-empty cells, result, exact fallback, addendum) read, and its four bad copies must raise. `docs/spikes/S-K1.md` results agree with my run row by row |
| 3. A FAIL row has the decided fallback and the addendum names it | met | same test (`test_spike_result_files.py:129-133`); row 2 has the D4 fallback and the addendum line `FAIL response_format passes through ... (D4)` |
| 4. Six rate limit headers, two cache fields, `cache_write_tokens` print their own PASS/FAIL; missing prints FAIL | met | copy outside the worktree with one header, the breakpoint line and the non-streamed `cache_write_tokens` removed: exit 0; rows 9, 10, 11 FAIL and name what is missing (`x-ratelimit-reset-tokens=missing`, `prompt_cache_breakpoint ... =missing`, `cache_write_tokens=missing`); the other 11 lines unchanged. The test requires these rows by name |
| 5. `ruff check .` and `pytest tests/spikes` pass | met | ruff: All checks passed; 17 passed |

Also checked: worktree clean at the end; diff is 8 files, all of this ticket; gitleaks on `origin/master..HEAD` (4 commits) finds no leaks; no TODO, FIXME, noqa, type: ignore, skip or xfail added; no Claude attribution in commits.

Note cells against my run: all 14 agree. Values that vary: row 2 `sufficient` first 1 of 8 (note: 4 of 8, random); SSE times within 0.02 s. Statements the note marks "seen in review" (gzip, chunked 1100000, 12000 bytes) were not run by me and are not row results.

## Follow-ups (after merge, needs a human, or unverified with demo values)
- OpenAI behaviour is UNVERIFIED: the upstream is a stub, no key.
- Re-plan the chat routes (row 2): `.epic/finadvisor/E2-llm-gateway/follow-ups/E2-T1-chat-routes.md`.
- Paste the `## ADR-054 addendum` into the sage decision log.
- Arch 10.1 also lists trace export and the unlicensed plugin set for S-K1; this ticket has no row for them.
- CI is left to ship.py.
