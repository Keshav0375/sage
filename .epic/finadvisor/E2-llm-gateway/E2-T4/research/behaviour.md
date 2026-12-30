# E2-T4 coverage gate behaviour

Setup: python 3.12.16, pytest 9.2.0, pytest-cov 7.1.0, coverage 7.17.4, throwaway projects (src/, tests/, pyproject.toml with source=["src"], relative_files=true, fail_under=80, pythonpath=["."]).
Scripts and raw output: /private/tmp/claude-501/s/498598513722/scratchpad/e2t4-cov/behaviour/{exp.sh,exp.out,rest.sh,rest.out,d.sh,d.out,extra.sh}.
Source paths below are under that folder's venv/lib/python3.12/site-packages/.
All pytest commands are `pytest -q -p no:cacheprovider` + the flags shown. Worktree read at 38894fe; its backend/pyproject.toml has no [tool.coverage] section yet. Nothing written to the worktree.

## (a) Does pytest-cov take fail_under from [tool.coverage.report] with `--cov` only?
answer: Yes. A 60% suite exits 1, also with `--cov-report=` empty. `--cov-fail-under=0` turns it off (exit 0). Failing tests give exit 1 whether coverage passes or not; a collection error gives exit 2 with no coverage check. Without `--cov` nothing is checked. But see (c): pytest-cov rounds to precision 0, so 79.5-79.999 exits 0.
evidence: pytest_cov/plugin.py:270-271 "if self.options.cov_fail_under is None and hasattr(cov_config, 'fail_under'):  self.options.cov_fail_under = cov_config.fail_under"
evidence: pytest_cov/plugin.py:242-243 `--cov-report=` empty sets cov_report = {}; :319 "needed = self.options.cov_report or self.options.cov_fail_under"
evidence: pytest_cov/plugin.py:373-381 "if should_fail_under(...):" ... "session.testsfailed += 1"
evidence: pytest_cov/plugin.py:202 the plugin is registered only if cov_source is set

```
$ pytest --cov                      (60%)
ERROR: Coverage failure: total of 60 is less than fail-under=80
FAIL Required test coverage of 80.0% not reached. Total coverage: 60.00%
1 passed                                                        [exit=1]
$ pytest --cov --cov-report=        same two lines              [exit=1]
$ pytest --cov --cov-fail-under=0   TOTAL 100 40 60%, 1 passed  [exit=0]
$ pytest                            1 passed                    [exit=0]
(failing test added, 60%)
$ pytest --cov --cov-report=                    coverage ERROR + 1 failed  [exit=1]
$ pytest --cov --cov-fail-under=0 --cov-report= 1 failed, 1 passed         [exit=1]
$ pytest --cov --no-cov-on-fail                 1 failed, no coverage check [exit=1]
(failing test, 90%)
$ pytest --cov --cov-report=   "Required test coverage of 80.0% reached", 1 failed [exit=1]
$ pytest --cov  (test file with a bad import)   Interrupted: 1 error during collection [exit=2]
$ pytest --cov -k nothing                       total of 0 is less than 80   [exit=1]
```

Silent-pass cases found:
- Nothing under src imported: total 0, exit 1. Source name that does not exist: "Failed to generate report: No data to report", total set to 0, exit 1 (plugin.py:363-367). Both fail loudly, but only because fail_under > 0.
- Run from the parent directory (config in backend/pyproject.toml not found): no source, no fail_under, exit 0.
```
$ pytest --cov backend/tests          (from parent) TOTAL 2 0 100%   [exit=0]
$ pytest --cov --cov-report=term backend (from parent) TOTAL 7 3 57%  [exit=0]   (below 80, passes)
```
evidence: pytest_cov/plugin.py:128-131 "--cov-config ... default='.coveragerc'" (resolved from the current directory)

## (b) COVERAGE_FILE and `coverage combine`
answer: `COVERAGE_FILE=.coverage.unit pytest --cov` leaves exactly `.coverage.unit`. Plain `coverage combine` merges every `.coverage.*` and deletes the inputs, and exits 0 with only one of the two present, so it does not refuse a missing suite. `coverage combine .coverage.unit .coverage.integration` exits 1 when either is missing. Combine overwrites an existing `.coverage`. A corrupt input alongside a good one still exits 0.
evidence: coverage/cmdline.py:865-871 "if options.append: self.coverage.load()" / "data_paths = args or None" / "self.coverage.combine(data_paths, strict=True, ...)" / "self.coverage.save()"
evidence: coverage/data.py combinable_files "data_paths = data_paths or [data_dir]" / "pattern = glob.escape(os.path.join(os.path.abspath(p), local)) + \".*\"" / "raise NoDataError(f\"Couldn't combine from non-existent path '{p}'\")"
evidence: coverage/data.py combine_parallel_data "if strict and not combined_any: raise NoDataError(\"No usable data files\")"; on a read error "errored += 1 ... delete_this_one = False"
evidence: pytest_cov/engine.py:250-257 (combining_cov data_suffix "...combine"), :270-276 (finish combines the run's suffixed file into data_file)

```
$ COVERAGE_FILE=.coverage.unit pytest --cov --cov-report=         [exit=0]
$ ls -a   . .. .coverage.unit pyproject.toml src tests
$ COVERAGE_FILE=.coverage.integration pytest --cov --cov-report=  [exit=0]
$ ls -a   . .. .coverage.integration .coverage.unit pyproject.toml src tests
$ coverage combine          "Combined 1 file, skipped 1"          [exit=0]  ls: only .coverage
  ("skipped" = identical content; data.py DataFileClassifier)
-- only .coverage.unit present
$ coverage combine          "Combined 1 file"                     [exit=0]  ls: .coverage
-- no inputs (an old .coverage is there)
$ coverage combine          "No data to combine"                  [exit=1]  old .coverage stays
-- only .coverage.unit, no .coverage
$ coverage combine .coverage.unit .coverage.integration
  "Couldn't combine from non-existent path '.coverage.integration'" [exit=1]  .coverage.unit NOT deleted, no .coverage written
-- same with an old .coverage present: same message               [exit=1]  old .coverage stays
-- both present, named      "Combined 1 file, skipped 1"          [exit=0]  ls: only .coverage
-- overwrite: .coverage at 90%, .coverage.unit at 10%
$ coverage report           90%                                   [exit=0]
$ coverage combine          "Combined 1 file"                     [exit=0]
$ coverage report           10%, "total of 10 is less than fail-under=80" [exit=2]
-- .coverage.unit is junk text
$ coverage combine .coverage.unit .coverage.integration
  CoverageWarning: Couldn't use data file ... file is not a database
  "Combined 1 file, 1 file errored"                               [exit=0]  junk file stays
```
Script forms: the form that refuses a missing file is the one with both paths named, provided the script stops on non-zero exit (the old .coverage survives a failed combine, so a following `coverage report` would read it). `--append` (cmdline.py:866) would keep the old .coverage data; not run here.

## (c) `coverage report` with fail_under=80 near the line
answer: At the default precision 0 the total is rounded before the comparison, so 79.5, 79.6 and 79.995 pass (exit 0) and 79.4 fails (exit 2). With precision=2, 79.6 fails but 79.995 passes. pytest-cov uses the same function for its exit code, while its "FAIL ... not reached" line compares unrounded, so it can print FAIL and exit 0. No data: `coverage report` exits 1.
evidence: coverage/results.py:514 "return round(total, _fail_under_precision(fail_under, precision)) < fail_under"
evidence: coverage/results.py:489-492 the precision is raised only if fail_under has decimals: "if fail_under == int(fail_under): return precision"
evidence: coverage/results.py:511 "if fail_under == 100.0 and total != 100.0: return True"
evidence: coverage/cmdline.py:944-946 "if should_fail_under(total, fail_under, precision):" ... "return FAIL_UNDER"; :780 "OK, ERR, FAIL_UNDER = 0, 1, 2"
evidence: pytest_cov/plugin.py:373 (exit code, rounded) vs :413 "failed = self.cov_total < self.options.cov_fail_under" (message only)
evidence: coverage/report_core.py:97 "raise NoDataError(\"No data to report.\")"; cmdline.py:1176-1182 CoverageException -> status = ERR

| executed/total | exact | pytest --cov exit | pytest message | coverage report exit | shown total |
|---|---|---|---|---|---|
| 397/500 | 79.4 | 1 | FAIL 79.40% | 2 | 79% |
| 159/200 | 79.5 | 0 | FAIL 79.50% | 0 | 80% |
| 199/250 | 79.6 | 0 | FAIL 79.60% | 0 | 80% |
| 15999/20000 | 79.995 | 0 | FAIL 80.00% | 0 | 80% |
| 200/250 | 80.0 | 0 | reached 80.00% | 0 | 80% |
| 199/250, precision=2 | 79.6 | 1 | total of 79.60 < 80.00 | 2 | 79.60% |
| 15999/20000, precision=2 | 79.995 | 0 | FAIL 80.00% | 0 | 80.00% |
| 200/250, precision=2 | 80.0 | 0 | reached | not captured | |

```
$ coverage report --precision=1      (199/250) total of 79.6 is less than fail-under=80.0  [exit=2]
$ coverage report --fail-under=80.0  (199/250) [exit=0]   (80.0 == int, so no extra precision)
$ coverage report --fail-under=79.9  (199/250) total of 79.6 is less than fail-under=79.9  [exit=2]
$ coverage report                    (no data file) "No data to report."                   [exit=1]
should_fail_under(t, 80.0, p) called directly:
  79.4999,p=0 -> True   79.5,p=0 -> False   79.99,p=2 -> True   79.9949,p=2 -> True   79.995,p=2 -> False
```
A finer 79.9995-type case at precision=2 (2,000,000 statements) was stopped: the report took over 10 minutes. It is not needed for the answers above.

## (d) Subprocess coverage
answer: Not measured by default: pytest-cov 7.1.0 sets no subprocess environment, so every child stays at 0%. `patch = ["subprocess"]` measures `-m` and script-file children that inherit or copy the environment, including with another cwd; not a child given a from-scratch env, one ending in os._exit, or one stopped by terminate()/kill(). `patch=["subprocess","_exit"]` + `sigterm=true` also measured os._exit and terminate(). Under pytest, suffixed child files are merged into COVERAGE_FILE by pytest-cov's own combine; only `.coverage.unit` / `.coverage.integration` stayed and plain combine worked.
evidence: `grep -n "environ\|COV_CORE\|\.pth" pytest_cov/*.py` returned no lines (7.1.0)
evidence: a1_coverage.pth (installed by coverage) "if os.getenv(\"COVERAGE_PROCESS_START\") or os.getenv(\"COVERAGE_PROCESS_CONFIG\"): ... coverage.process_startup(slug=\"pth\")" — the hook exists but nothing sets the variables without patch
evidence: coverage/patch.py:114-118 _patch_subprocess "os.environ[\"COVERAGE_PROCESS_CONFIG\"] = config.serialize()"
evidence: coverage/config.py:574-575 "if \"subprocess\" in self.patch: self.parallel = True"; :592-607 serialize makes file paths absolute
evidence: coverage/control.py:716 apply_patches(self, self.config, self._debug)

```
                          no patch   patch=subprocess   +_exit, sigterm=true
python -m src.mod           0%          100%               100%
python src/file.py          0%          100%               100%
env={"PATH":...} only       0%            0%                 0%
env={**os.environ,...}      0%          100%               100%
cwd=tmp_path, env copy      0%          100%               100%
child ends with os._exit    0%            0%               100%
Popen.terminate()           0%            0%               100%
TOTAL                    16/16 missed   50%                88%
pytest exit                  0             0                  0     (fail_under=0 in this project)

Popen.kill() (SIGKILL), patch=subprocess: child 0%, no leftover data file. exit 0
ls -a after plain run: .coverage only. With COVERAGE_FILE: .coverage.unit / .coverage.integration only.
$ coverage combine   "Combined 1 file, skipped 1" [exit=0]; coverage report -m: same 50% (patch) / 0% (no patch)
```
Also printed in the parent run: "CoverageWarning: No data was collected" (the pytest process itself imported nothing from src in these projects).
Not tested: patch=subprocess when children run outside pytest, and branch coverage.

### backend/tests subprocess uses that run src or scripts (worktree 38894fe; paths relative to backend/tests)
| path:line | runs | env / cwd |
|---|---|---|
| conftest.py:205 | -m src.entrypoint jobs migrate | _migrate_env: os.environ copy minus Settings keys (:179); cwd=backend |
| test_entrypoint.py:224 | -m src.entrypoint jobs migrate | inherited; cwd=backend |
| test_migrations.py:134 (callers :141, :146) | -m src.entrypoint jobs migrate; -m alembic | _settings_env: os.environ copy (:113) |
| test_model_lifecycle.py:35 (_run_cli, :33) | -m src.model_lifecycle | {**os.environ, **env}; cwd=backend |
| test_model_lifecycle.py:167 | -m src.model_lifecycle | os.environ copy minus ANTHROPIC_API_KEY; cwd=tmp_path, PYTHONPATH=backend |
| test_settings.py:228 | -m uvicorn --app-dir backend src.main:app | os.environ copy (:224); cwd=tmp_path |
| integration/test_rls_roles.py:256 | -m src.entrypoint / alembic (list :247-) | env=_settings_env copy; cwd=backend |
| integration/test_rls_roles.py:285 (Popen) | -m src.entrypoint jobs migrate, 4 in parallel | _settings_env; cwd=backend; communicate(), not killed |
| integration/test_rls_roles.py:330 | -m <args> | _settings_env copy; cwd=backend |
| unit/test_gate.py:158 | scripts/check_gate_committed.py (outside source=["src"]) | inherited; cwd=backend |

Other subprocess uses that do not themselves run src/ or scripts via Python: test_service_gate.py:96 and helpers/test_http_replay.py:304 (child pytest; :300 strips COV_CORE* and PYTEST_ADDOPTS, not COVERAGE_*), test_service_gate.py:312/356/377 (make -n), test_check_no_litellm.py:19/42/52 (git, bash scripts/check_no_litellm.sh), test_tracing.py:665 (grep), test_migrations.py:153 (pg_dump), integration/test_rls_roles.py:277 (psql), helpers/kafka_control.py:72 (docker compose).
In process, not a subprocess (measured normally): test_model_lifecycle.py:211 runpy.run_module.

## Not found
- No pytest-cov code that sets up subprocess measurement (grep of pytest_cov/*.py above).
- backend/tests/docker/check_image.sh:75-96 runs docker from an embedded Python script; it is not part of the pytest run.
