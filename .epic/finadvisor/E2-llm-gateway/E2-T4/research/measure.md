# E2-T4 measured backend/src line coverage (worktree 38894fe, unchanged)

## What is the combined unit + integration line coverage?
answer: 99.11% (1568 statements, 14 missed) in the last run; the first run of the same commit gave 98.98% (16 missed). The difference is src/retrieval/retriever.py lines 152-153 (missed 8 then 6).
evidence: coverage 7.17.4 / pytest-cov 7.1.0 / pytest 9.0.3, Python 3.12.16. Full output of the combined run:
```
Name                            Stmts   Miss   Cover   Missing
--------------------------------------------------------------
src/__init__.py                     0      0 100.00%
src/api/__init__.py                 1      0 100.00%
src/api/probes.py                  74      0 100.00%
src/auth/__init__.py                0      0 100.00%
src/auth/jwt.py                   101      0 100.00%
src/auth/principal.py              93      1  98.92%   96
src/cache/__init__.py               0      0 100.00%
src/cache/answer_cache.py          65      0 100.00%
src/cache/valkey.py                11      0 100.00%
src/cells/__init__.py              23      1  95.65%   32
src/config.py                     181      2  98.90%   247-248
src/db/__init__.py                  0      0 100.00%
src/db/migration_guard.py          15      0 100.00%
src/db/rls.py                      54      0 100.00%
src/db/session.py                   6      0 100.00%
src/entrypoint.py                  64      1  98.44%   109
src/errors.py                       7      0 100.00%
src/ids.py                         30      0 100.00%
src/main.py                        96      2  97.92%   159-167
src/model_lifecycle.py             58      0 100.00%
src/observability/__init__.py       1      0 100.00%
src/observability/logging.py       22      0 100.00%
src/observability/tracing.py      173      1  99.42%   96
src/pii/__init__.py                 5      0 100.00%
src/pii/fallback.py                27      0 100.00%
src/pii/redactor.py                36      0 100.00%
src/retrieval/__init__.py           0      0 100.00%
src/retrieval/embeddings.py       163      0 100.00%
src/retrieval/gate.py              53      0 100.00%
src/retrieval/generations.py       92      0 100.00%
src/retrieval/interfaces.py        20      0 100.00%
src/retrieval/rerank.py            23      0 100.00%
src/retrieval/retriever.py         74      6  91.89%   121-124, 150-151
--------------------------------------------------------------
TOTAL                            1568     14  99.11%
```
First run (same commands, data files all in one directory):
```
Name                            Stmts   Miss   Cover   Missing
src/auth/principal.py              93      1  98.92%   96
src/cells/__init__.py              23      1  95.65%   32
src/config.py                     181      2  98.90%   247-248
src/entrypoint.py                  64      1  98.44%   109
src/main.py                        96      2  97.92%   159-167
src/observability/tracing.py      173      1  99.42%   96
src/retrieval/retriever.py         74      8  89.19%   121-124, 150-153
TOTAL                            1568     16  98.98%
```
(first-run table: only the files under 100% are listed here)

## Unit only
answer: 89.86% (1568 statements, 159 missed).
```
Name                            Stmts   Miss   Cover   Missing
--------------------------------------------------------------
src/__init__.py                     0      0 100.00%
src/api/__init__.py                 1      0 100.00%
src/api/probes.py                  74      0 100.00%
src/auth/__init__.py                0      0 100.00%
src/auth/jwt.py                   101      0 100.00%
src/auth/principal.py              93     19  79.57%   92-99, 122-125, 141-152, 159-161
src/cache/__init__.py               0      0 100.00%
src/cache/answer_cache.py          65      8  87.69%   114, 144, 167-172
src/cache/valkey.py                11      0 100.00%
src/cells/__init__.py              23      1  95.65%   32
src/config.py                     181      2  98.90%   247-248
src/db/__init__.py                  0      0 100.00%
src/db/migration_guard.py          15      0 100.00%
src/db/rls.py                      54     21  61.11%   77-103
src/db/session.py                   6      0 100.00%
src/entrypoint.py                  64      1  98.44%   109
src/errors.py                       7      0 100.00%
src/ids.py                         30      0 100.00%
src/main.py                        96      4  95.83%   104-105, 159-167
src/model_lifecycle.py             58      0 100.00%
src/observability/__init__.py       1      0 100.00%
src/observability/logging.py       22      0 100.00%
src/observability/tracing.py      173      1  99.42%   96
src/pii/__init__.py                 5      0 100.00%
src/pii/fallback.py                27      0 100.00%
src/pii/redactor.py                36      0 100.00%
src/retrieval/__init__.py           0      0 100.00%
src/retrieval/embeddings.py       163     12  92.64%   122-125, 135, 138, 146-151
src/retrieval/gate.py              53      0 100.00%
src/retrieval/generations.py       92     43  53.26%   111-112, 116-121, 126-128, 133-141, 145-147, 159-173, 178-180, 191-195
src/retrieval/interfaces.py        20      0 100.00%
src/retrieval/rerank.py            23      0 100.00%
src/retrieval/retriever.py         74     47  36.49%   82-85, 89, 96-98, 102-129, 134-144, 147-153
--------------------------------------------------------------
TOTAL                            1568    159  89.86%
```

## Integration only
answer: 74.04% (1568 statements, 407 missed).
```
Name                            Stmts   Miss   Cover   Missing
--------------------------------------------------------------
src/__init__.py                     0      0 100.00%
src/api/__init__.py                 1      0 100.00%
src/api/probes.py                  74      7  90.54%   27, 50, 56, 60, 74-75, 86
src/auth/__init__.py                0      0 100.00%
src/auth/jwt.py                   101     18  82.18%   85, 91, 98-101, 104, 117-118, 121, 124, 140-141, 143, 146, 149, 152-153
src/auth/principal.py              93      4  95.70%   72, 96, 116, 118
src/cache/__init__.py               0      0 100.00%
src/cache/answer_cache.py          65      6  90.77%   76, 122-124, 155-156
src/cache/valkey.py                11      0 100.00%
src/cells/__init__.py              23      3  86.96%   32, 35-36
src/config.py                     181     20  88.95%   196, 211, 214, 216, 224, 233, 247-248, 250, 252, 254, 264-265, 267, 273, 275-285, 293, 295
src/db/__init__.py                  0      0 100.00%
src/db/migration_guard.py          15      6  60.00%   28-33
src/db/rls.py                      54      8  85.19%   112-119
src/db/session.py                   6      0 100.00%
src/entrypoint.py                  64     37  42.19%   33-39, 45-53, 63, 70-71, 75-92, 96-105, 109
src/errors.py                       7      0 100.00%
src/ids.py                         30     14  53.33%   29, 38-42, 47-50, 55-58
src/main.py                        96     15  84.38%   53-54, 88, 106-107, 142-152, 159-167, 181-191
src/model_lifecycle.py             58     25  56.90%   40, 43-44, 50-51, 53-56, 60, 86-90, 95-106, 110
src/observability/__init__.py       1      0 100.00%
src/observability/logging.py       22      1  95.45%   24
src/observability/tracing.py      173    123  28.90%   49-53, 57, 66-67, 70-79, 82-89, 92-96, 99-103, 106-114, 117-120, 131-133, 137, 148-161, 172-176, 179-182, 185, 193-195, 205-210, 222-223, 237-242, 247-249, 254-258, 261, 264, 279-281, 301-317, 327-335
src/pii/__init__.py                 5      0 100.00%
src/pii/fallback.py                27     10  62.96%   34-49
src/pii/redactor.py                36     16  55.56%   38-40, 43-70, 73-85
src/retrieval/__init__.py           0      0 100.00%
src/retrieval/embeddings.py       163     51  68.71%   60, 68-69, 72-74, 77-84, 179-189, 196-227, 265, 268, 270-271, 273, 291-292, 298-299
src/retrieval/gate.py              53     22  58.49%   52-62, 67, 72-84, 90-91
src/retrieval/generations.py       92      4  95.65%   84, 86, 88, 90
src/retrieval/interfaces.py        20      0 100.00%
src/retrieval/rerank.py            23     11  52.17%   29-41
src/retrieval/retriever.py         74      6  91.89%   121-124, 150-151
--------------------------------------------------------------
TOTAL                            1568    407  74.04%
```

## Test counts
answer:
- unit: 596 passed, 1 failed, 0 skipped, 126 deselected (same in both runs).
- integration: 126 passed, 0 failed, 0 skipped, 597 deselected (both runs; 106.88s and 103.45s).

The one failure: tests/test_service_gate.py::test_make_test_unit_deselects_integration, at tests/test_service_gate.py:338 "assert 'pytest -m \"not integration\"' in _make_dry_run(\"test-unit\")". It reads the make dry run, which inherits the PYTEST override, so the flags sit between "pytest" and "-m". Run alone without the override (`poetry -C backend run pytest tests/test_service_gate.py::test_make_test_unit_deselects_integration -q`): 1 passed.

## src/entrypoint.py and files under 60%
answer: combined: entrypoint.py misses line 109 only (the `sys.exit(main())` line); no file is under 60%.
- Unit only: entrypoint.py misses 109 (98.44%). Under 60%: retrieval/retriever.py 36.49% (82-85, 89, 96-98, 102-129, 134-144, 147-153), retrieval/generations.py 53.26% (111-112, 116-121, 126-128, 133-141, 145-147, 159-173, 178-180, 191-195).
- Integration only: entrypoint.py 42.19% (33-39, 45-53, 63, 70-71, 75-92, 96-105, 109). Other files under 60%: ids.py 53.33, model_lifecycle.py 56.90, observability/tracing.py 28.90, pii/redactor.py 55.56, retrieval/gate.py 58.49, retrieval/rerank.py 52.17, db/migration_guard.py is 60.00 (not under). Ranges are in the table above.

## Which tests run src code in a subprocess?
answer: these (paths under backend/tests). The coveragerc used has no subprocess patch or concurrency setting, so these child processes were not configured to be measured.
- conftest.py:205-206 "-m src.entrypoint jobs migrate"
- test_entrypoint.py:224-225 "-m src.entrypoint jobs migrate"
- test_migrations.py:134-146 _run / _migrate: "-m src.entrypoint jobs migrate" (141) and "-m alembic" (146); also subprocess.run at 153
- test_model_lifecycle.py:35-36 and 167-168 "-m src.model_lifecycle" (line 211 is runpy, in process)
- test_settings.py:228 "-m uvicorn ... src.main:app"
- unit/test_gate.py:158-159 "scripts/check_gate_committed.py", which imports src.config, src.model_lifecycle, src.retrieval.gate (scripts/check_gate_committed.py:15-17)
- integration/test_rls_roles.py:256, 285-286, 330 "-m <alembic ... / src.entrypoint jobs migrate / args>"
- test_service_gate.py:96-97 and helpers/test_http_replay.py:304 run a nested "-m pytest"
- Not running src: test_service_gate.py:312/356/377 (make -n), test_tracing.py:665 (grep), test_check_no_litellm.py (git/bash script), helpers/kafka_control.py:72 (docker compose)

## Exact commands
cwd is the worktree root (worktree.py sets it). S=/private/tmp/claude-501/s/498598513722/scratchpad/e2t4-cov/measure
- W = `python3 -I /Users/keshav/Projects/sage/factory/sde/scripts/worktree.py run E2-T4`
- E = `env PYTHONDONTWRITEBYTECODE=1 POETRY_VIRTUALENVS_PATH=$S/venvs POETRY_VIRTUALENVS_IN_PROJECT=false` (PYTHONDONTWRITEBYTECODE was not set in the first run)
- P = `poetry run pytest -rfEs --cov --cov-config=$S/coveragerc --cov-fail-under=0 --cov-report=`
- coveragerc: `[run] source = src; relative_files = true`
1. `W -- E poetry -C backend install --with dev`
2. `W -- E make test-unit "PYTEST=env COVERAGE_FILE=$S/u/.coverage.unit P"`
3. `W --slot integration -- E make test-integration "PYTEST=env COVERAGE_FILE=$S/i/.coverage.integration P"`
4. `W -- E sh $S/report.sh`, which in backend/ runs:
   `poetry run coverage combine --rcfile=$S/coveragerc --data-file=$S/c/.coverage --keep $S/u/.coverage.unit $S/i/.coverage.integration`
   then `poetry run coverage report --rcfile=$S/coveragerc --data-file=<c/.coverage | u/.coverage.unit | i/.coverage.integration> --precision=2 -m`

Note for reuse: if the combined data file is in the same directory as .coverage.unit / .coverage.integration, `coverage report` auto-combines and removes them (seen in the first run: "Combined 2 files", then "No data to report"). Keep the three in separate directories.

## State before and after
- docker ps before: 4 containers, all k8s_* (local-path-provisioner, coredns, two pause). After the integration runs: the same 4; the sde-e2-t4-it stack and its volumes were removed by the make trap.
- git status --short before: empty. After: empty.
- The test runs created ignored caches in the worktree (backend/.pytest_cache and __pycache__ directories, all timestamped after the start of this run). They were moved to $S/moved-caches; `git status --short --ignored` is empty.

## Not found
- No failing or skipped test other than the one above. Nothing was written to GitHub.
- Subprocess search: grep for subprocess|sys.executable|runpy|multiprocessing over backend/tests/*.py.
