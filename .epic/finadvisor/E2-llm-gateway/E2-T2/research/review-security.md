verdict: PASS
sha: dff2f5fa0185bd3c07969ba49cd2cfd789e6b750

Security lens, attempt 3. Scope: `git diff b9d8964..dff2f5f` (4 files, +65 -22). The full ticket passed this lens at b9d8964.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| none | - | - | - | - |

## Changed files
"None" means the change touches no key, header, URL, outbound call, budget, or stub/--live check.

| file | what changed | security surface |
|---|---|---|
| backend/scripts/spikes/s_l1.py | `SAMPLE_FLOOR = 0.8` (:37-38), a `ttft_samples` count (:305), per-row sample gates in `_rows` (:472-524), one static note bullet (:625-628) | Logged/written text only: the note gains a fixed sentence with the constant, and the row results gain an integer count. No reply, prompt, key, header or URL text. Rest: none. |
| backend/tests/spikes/test_s_e1_script.py | one test of the rerank failures row at its limit | None. It builds `RerankStats` in memory and calls `_rows`; no request. |
| backend/tests/spikes/test_s_l1_script.py | sample-floor, speed-floor, first-delta and failed-call tests replace the old every-call test | None. Synthetic `AnswerResult` objects through `_rows`; no request, no secret. |
| docs/spikes/S-L1.md | one "Sample floor (ASSUMPTION)" bullet (:170) | Written text only: fixed prose, no key, header, URL or reply text. |

## Request, budget and stub-check path: not touched (no mock run needed)
The `s_l1.py` hunks are `@@ -34,6 +34,8` (the constant), `@@ -300,6 +302,7` (`summarize`), `@@ -466,9 +469,13` and `@@ -491,29 +498,29` (`_rows`), and `@@ -615,6 +622,10` (`_note`).
`_run_model` (:422-452: `budget.check`, `measure_answer`, `budget.charge`, the `--live reached the stub` and `NOT_THE_STUB` exits), `make_client`, `_out_path`, `emit` and `main` are in no hunk.
`Row.passed` is read only by `render_note`, after all calls (grep: s_l1.py:354, 355, 371, 375), so the looser gate cannot start, repeat or unblock a paid call. It changes only the PASS/FAIL text and the listed fallback.

## Checked and fine
- gitleaks `git --log-opts=origin/master..HEAD --config .gitleaks.toml --redact` -> "4 commits scanned", "no leaks found", exit 0.
- Callers of the new `ttft_samples` key: only `_rows` (s_l1.py:475, 478). `_records` reads `summarize` by named keys, so the key does not reach the note another way.
- `pytest tests/spikes`: 85 passed. `git status --short` in the worktree: empty afterwards.
- Lock files, Dockerfiles, compose, Kong config, `.env*`: not in the diff.

## Not checked
- Whether the 80% floor is the right measurement rule: not a security matter, left to the ai and code lenses.
- Mock `--live` run, running Kong, docker: not needed or not in this lens for these lines. Nothing was sent to OpenAI and no docker object was touched.
- The attempt-2 note (no test holds the `apikey` removal in s_k1/kong-live.yml; E2-T5 follow-up): outside this delta, not looked at again and not counted below.

Findings: 0 blocker, 0 fix, 0 note.
