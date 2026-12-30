verdict: PASS
sha: b9d8964474381cb2d19e691c58bf1533e2387a87

Findings 4, 5, 6 and 7 are fixed. The fix commit brought in no blocker and no fix in the code lens.

`W` = context/.runtime/sde/worktrees/E2-T2. `S` = session scratchpad `/private/tmp/claude-501/s/498598513722/scratchpad/rc`. Own inputs: `$W/backend/.venv/bin/python -B $S/scripts/own.py $S/copy/backend` (httpx.MockTransport only). Mutations: `python3 -I $S/scripts/mut.py $S/copy <venv python>` (and mut2.py on copy2), each mutant followed by `pytest -q -x tests/spikes`.

| finding | state | command and output |
|---|---|---|
| 4 stub check without `--live` | fixed | own.py `[F4]`: real reply id and no id, s_l1 and s_e1: 1 request sent (`/llm/answer`, `/llm/aux`), no file, exit "no --live, but the reply is not from the stub (live Kong?); nothing was written". mut2.py: guard off in s_l1 and in s_e1: both killed |
| 5 a PASS needs a sample from every call | fixed | own.py `[F5]` through `measure_answer` and `_rows`: 20 good PASS all 4 terra rows (one delta, sentence object cut across deltas, empty first delta; usage only in the last chunk with `choices: []`). 19 good + 1 `sufficient=false`: ttft, sentence, full answer FAIL, `sentences=19/20`. 19 + 1 `delta.refusal`: all 4 FAIL. 19 + 1 without `completion_tokens`, or without the usage chunk: output rate FAIL, `speed samples=19/20`, other 3 PASS |
| 6 `--out` checked before the calls | fixed | own.py `[F6]`, both scripts: `nodir/x.md`, a folder, `''`, `afile/x.md`, `../docs/nodir/x.md`: `SystemExit 2`, sent=0. `bare.md`, `f6dir/rel.md`, `../backend/f6dir/rel2.md`: accepted and written. mut2.py: `is_dir` or parent check removed: killed. Residual in the table below |
| 7 row verdicts and limits are tested | fixed | mut.py, baseline `77 passed`. See the mutant list |

## Finding 7 mutants
- `passed = True` and `passed = False`: all 6 S-L1 rows killed (12 of 12). S-E1 embedding and latency killed (4 of 4), failures `True` killed, failures `False` SURVIVES.
- One step on each limit, all killed: ttft 699/701 and 1799/1801, sentence 349/351 and 699/701, rate 123/125 and `>`, full 7/9/7.99/8.01 and `<=`, tier 409,999/410,001 and 549,999/550,001, tier `and`->`or`, `_within` `<`, embedding 349/351/350.1 and `<`, latency 699/701 and `<=`, calls 999/1001, failures 2 or 4 per 1,000 and `<`.
- Survivors: (a) S-E1 failures `passed=False`; (b) S-L1 `complete` without `ok == calls` and (c) `all_speeds` without `ok == calls`: both equivalent, samples come only from ok calls; (d) strict-schema without the unanswerable call (older line); (e) `embed_ok` without `bool(run.embed_ms)` (differs only with `--n 0`).

## Findings
| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | backend/scripts/spikes/s_l1.py:386 | `--out` checks that the folder exists, not that it can be written. | `--live --out <folder mode 0500>/x.md`: sent=6 (s_l1) and 5 (s_e1) at `--n 1`, then PermissionError, note lost. Same for a read-only target file (by reading). Narrow: the documented path is writable. | in `emit`, on OSError write the note to stdout |
| note | backend/tests/spikes/test_s_e1_script.py:327 | `test_row_limits` has no rerank failures row, and no test asserts PASS for it through `_rows`. | `rerank_passes(...)` replaced by `False` at s_e1.py:353: 77 passed. It errs to FAIL, so no unearned PASS; `rerank_passes` itself is tested. | one case with `calls=1000, failures=3` -> True |
| note | backend/scripts/spikes/s_l1.py:470 | One legitimate `sufficient=false` on an answerable question now fails "terra first content delta" too, although all 20 calls have a ttft. | 19 good + 1: ttft row FAIL with p50 2 ms, and the note names the fallback "shorter quotes". The result shows `sentences=19/20`. This is what the first review asked for. | none needed; read the count before the fallback |

## Checked and fine
- `poetry run pytest tests/spikes` (worktree.py run) -> "77 passed in 1.34s"
- `poetry run ruff check .` -> "All checks passed!"
- `poetry run ruff format --check .` -> "114 files already formatted"
- docs/spikes/S-L1.md and S-E1.md against a render at HEAD (`main(["--out", "../docs/spikes/<n>.md"])`, mock stub, in the copy) -> `diff` empty for both
- callers of `arg_parser`, `_rows`, `summarize` (grep): only s_e1.py and the tests
- `trust_env=False`, live line with `up.sh down`, note text about `apikey`: read, no defect in the code lens
- worktree: `git status --short` empty, HEAD unchanged

## Not checked
- up.sh port check and kong-live.yml `apikey` removal at run time -> another reviewer owns docker and port 8100
- stub_openai.py with these scripts end to end -> needs the spike Kong; the render used an equivalent mock
- anything against OpenAI -> forbidden, UNVERIFIED until the live run
- mypy, make test-unit -> not in the brief
