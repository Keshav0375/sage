## Attempt 1

Fix of the review finding `closed-port-case-vacuous`. The first build is in `history/attempt-1/execution.md`.

sha: c0f6460 (on b4b1bbc; 2 files, both test scripts; tree clean). Plugin, image and backend unchanged.

### Edits

- `tests/kong/check_langfuse_tracer.sh`
  - After `run langfuse_failure closed` it polls the Kong log (up to 15 polls, 1 s apart) for
    `export failed: no response` and fails naming `langfuse_failure` without it. Every poll runs `kong_log b`,
    so the demo-key check covers that log too.
  - Note 3: the 401 check now looks for `langfuse_drop reason=status_401`.
- `tests/kong/langfuse_cases.py`, `timed_calls` (note 5): it also times one streamed `answer` call with the same
  1 s limit, **measured to the first chunk** (the stub's own stream takes 1.5 s). Status and the whole body are
  still compared with the stub's bytes. In mode `401` its request id is also checked for exactly one POST.

### Proof

Scratch copy (`git archive c0f6460` into the scratchpad), one line changed:
`export LANGFUSE_HOST=http://langfuse-stub:9` -> `export LANGFUSE_HOST=REPLACE_ME` on stack B. Exit 1:

```
FAIL: check_langfuse_tracer.sh::langfuse_failure: no export was tried against the closed port
```

Committed script at c0f6460, exit 0: `ok:` for generation_fields, cost_unknown, sample_flag, no_text_exported,
langfuse_failure, headers_stripped, bad_host.

### Commands (each through `worktree.py run E2-T15`)

| Command | Summary line |
|---|---|
| `--slot compose -- bash tests/kong/check_langfuse_tracer.sh` | exit 0, the seven `ok:` lines above |
| the same on the scratch copy | exit 1, the `FAIL:` line above |
| `unittest discover -s tests/kong` | `Ran 16 tests ... OK` |
| `unittest discover -s tests/ci` | `Ran 72 tests ... OK` |
| backend `ruff check .`, `ruff format --check .`, `mypy src/` | `All checks passed!`, `139 files already formatted`, `Success: no issues found in 41 source files` |

`check_kong.sh`, `check_compose.sh`, `make test-unit` and `make test-integration` were not rerun: no file they
read changed.

### Decisions

- `langfuse_cases.py` keeps its own format (ruff default, 88 columns). CI lints `backend/` only; `ruff check`
  on all of `tests/kong` reports 3 older findings in files this round did not touch (`stub_langfuse.py:26`,
  `stub_openai.py:7`, `test_render.py:277`).
