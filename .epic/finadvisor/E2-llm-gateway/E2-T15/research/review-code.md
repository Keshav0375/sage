verdict: PASS
sha: f6c317df0ac66a408715e28b76e52e28067548d7

No blocker and no fix. The earlier "fix" (closed-port-case-vacuous) is closed in code; its Docker run is the infra reviewer's.

| severity (blocker, fix, note) | file:line | defect | how it fails | fix |
|---|---|---|---|---|
| note | tests/kong/langfuse_cases.py:401-405 | The streamed call is timed to its first chunk only | A plugin that holds back the end of a stream by seconds still passes (by reading; the rest is bounded only by the 30 s socket timeout) | Also require the whole stream under about 2.5 s (the stub's own takes 1.5 s) |

## Files of `git diff --stat b4b1bbc f6c317d` (23 files, +588 -390)

From master (E2-T9 and no other commit: merge base 0024905 -> f9f5fc3), 21 files:
`.env.example`, `README.md`, `backend/pyproject.toml`, `backend/scripts/gate_demo_set.json`, `backend/src/config.py`, `backend/src/retrieval/{embeddings.py, gate_thresholds.json, rerank.py}`, `backend/tests/fixtures/cassettes/{openai_rerank.json, voyage_rerank.json}`, `backend/tests/integration/test_rerank_stub_kong.py`, `backend/tests/llm_gateway/{test_cassettes.py, test_payload.py}`, `backend/tests/{test_model_lifecycle.py, test_probes.py, test_service_gate.py, test_settings.py}`, `backend/tests/unit/{test_gate.py, test_rerank.py}`, `docker-compose.yml`, `docs/testing.md`.

This ticket's own (c0f6460), 2 files: `tests/kong/check_langfuse_tracer.sh`, `tests/kong/langfuse_cases.py`.

- `git diff --quiet b4b1bbc f6c317d -- kong/` -> exit 0 (`kong=0`): byte-equal.
- `git diff --quiet b4b1bbc f6c317d -- backend/src/llm_gateway/transport.py` -> exit 0 (`transport=0`): byte-equal.
- `git show --stat c0f6460` -> only the two files under `tests/kong/`: tests only.

## Merge check
- Both sides changed since merge base 0024905: `.env.example`, `backend/src/config.py`, `backend/tests/test_settings.py`, `docker-compose.yml`.
- `git show --remerge-diff f6c317d` -> commit header only, no hunk: the result is git's own merge, with no hand edit.
- For each of the four (and `embeddings.py`), the +/- lines of base->c0f6460 equal those of f9f5fc3->merge, and base->f9f5fc3 equal c0f6460->merge: `ours-delta preserved`, `theirs-delta preserved`. No lost or doubled line.
- Every other file of each side is equal to its parent in the merge (no `DIFF` line). No duplicate key in `.env.example`, no duplicate Settings field.

## Rerank path (LunaRerankClient -> real KongTransport -> httpx.MockTransport)
Run with `worktree.py run E2-T15 -- ... poetry run python <scratchpad>/rr_run.py`:
```
unbound POST /llm/aux {'x-fa-trace-sample': '1'}
  ledger {'model': 'gpt-6-luna', 'request_id': None, 'tenant_id': None, 'estimated': False}
bound POST /llm/aux {'x-fa-trace-sample': '0', 'x-fa-request-id': 'req-1', 'x-fa-tenant-hash': '2b84bd9b5b76766c'}
expect hash 2b84bd9b5b76766c
uuid-tenant+traceparent POST /llm/aux {'x-fa-trace-sample': '1', 'x-fa-request-id': 'req-2', 'x-fa-tenant-hash': '2b84bd9b5b76766c', 'traceparent': '00-aaaa...-bbbb...-01'}
```
- "bound" had request_id, tenant_id (string, as principal.py:128-132 binds it) and trace_sample=False. No `X-FA-Prompt-Version` in any call; transport.py:64 would drop it for `aux` anyway.
- Model label and price on the aux route stay true: config.py:332-333 refuses RERANK_MODEL != AUX_MODEL; kong.yml.tmpl:37 names AUX_MODEL with luna prices.
- No product code builds LunaRerankClient yet (grep), so the headers come from whatever context the later caller has bound.

## Check script, lines 130-142
- `kong_log` in the `until` condition: `set -e` is off there, but every failure in it goes through `fail`, which calls `exit 1`. Its success status is 0 (`no_keys` ends in an `if` without else).
- Loop run as written (kong_log, fail, no_keys extracted by sed, `compose` stubbed, bash 3.2.57): line at read 3 -> `passed polls=2`; never -> `FAIL ... no export was tried against the closed port`, exit 1; line at read 16 -> `passed polls=15`; `compose logs` failing -> `FAIL: cannot read the kong log (b)`, exit 1. So the limit ends the loop.
- Old log: `restart_kong` uses `--force-recreate` and `kong_log b` overwrites b.log, so stack A's log cannot satisfy the grep. The text is that of handler.lua:105.
- Export off on stack B: handler.lua `record` returns before enqueue, so the line never appears and the loop fails (by reading; not run under Docker).
- Overlap: the streamed call lasts 1.5 s, longer than the 1 s coalescing delay, so the embeddings call is timed after the first POST attempt.
- `langfuse_drop reason=status_401` (line 127) matches handler.lua's `langfuse_drop reason=status_<n> count=<n>`.

## timed_calls with the streamed call
- Run 10 times against the real `stub_openai.StubHandler` (paths mapped to `/v1/*`, no Kong): `10 runs of timed_calls ok`.
- With a stand-in that buffers the whole reply: `FAIL ... the streamed answer reply took 1.524 s`. The limit is real: a buffered stream takes at least 1.5 s against the 1.0 s bound, and the first chunk is sent with no delay.

## Old findings (history/attempt-2/review.md)
| Item | State at f6c317d |
|---|---|
| fix: closed port never proven | closed by c0f6460 (above) |
| 1 client X-Request-Id reaches Langfuse | open (logging.py:42 unchanged; follow-up E2-T16) |
| 2 docker stop loses queued records | open (kong/ unchanged; follow-up E7) |
| 3 any drop reason accepted | closed: greps `reason=status_401` |
| 4 TTFC = request start passes | open (langfuse_cases.py:200-207 unchanged) |
| 5 no streamed call timed | closed, first chunk only (note above) |
| 6 untested unknown counts, pcalls, queue_full | open |
| 7 gzip buffer rebuilt per chunk | open (kong/ unchanged) |
| 8 no `u@host` value in test_render | open (only `u:p@host`, test_render.py:247) |
| 9 `ft:` model name stops Kong | open (entrypoint.sh unchanged) |
| 10 fixed prices, cut stream | by design |

## Checked and fine
- `make test-unit` -> `912 passed, 132 deselected, 4 warnings in 26.54s`
- `python3 -m unittest discover -s tests/ci -p 'test_*.py'` -> `Ran 72 tests in 3.376s` `OK`
- same for tests/kong -> `Ran 16 tests in 0.753s` `OK`
- `poetry run ruff check .` -> `All checks passed!`; `ruff format --check .` -> `140 files already formatted`; `mypy src/` -> `Success: no issues found in 41 source files`
- `bash -n` -> exit 0; `shellcheck tests/kong/check_langfuse_tracer.sh` -> no output
- The 14 criteria: product code and unit tests are unchanged or re-run green; the mapping made at b4b1bbc holds. c0f6460 only tightens `langfuse_failure` and removes no assert (status, time and body checks are all kept).
- Worktree left unchanged (`git status --short` empty).

## Not checked
- check_langfuse_tracer.sh, check_kong.sh, check_compose.sh, `make test-integration` (with E2-T9's test_rerank_stub_kong.py) -> no Docker stacks in this review.
- The quality of E2-T9's rerank and gate code -> reviewed under E2-T9; here only its meeting points with E2-T15.
- Real Langfuse and OpenAI -> UNVERIFIED until E9-T3.
