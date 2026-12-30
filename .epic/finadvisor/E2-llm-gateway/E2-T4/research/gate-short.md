# E2-T4 short coverage_gate.sh, end to end

G = /private/tmp/claude-501/s/498598513722/scratchpad/e2t4-cov/gate (coverage_gate.sh, test.sh, out2.txt full output; out3.txt same suite without the combine line)

## Does the shorter script handle the cases?
answer: Yes for the listed cases, after one change. Every listed false-pass probe exits non-zero; the one pass with uncovered code is an untracked file (limit 1).
evidence: `/bin/bash test.sh coverage_gate.sh` (bash 3.2.57, git 2.56.0, coverage 7.17.4, pytest-cov 7.1.0, diff-cover 12.1.1). Each case is a fresh clone with two real pytest runs and `bash backend/scripts/coverage_gate.sh <base>` from repo root.

Change to the candidate: the `<source>src</source>` grep now prints a message. Before, it exited 1 with no output (XML rewritten and relative_files=false cases). Exit codes did not change.

## Final script (backend/scripts/coverage_gate.sh)
```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
coverage combine .coverage.unit .coverage.integration
coverage report
coverage xml
[ -n "${1:-}" ] || exit 0
files=$(git diff --name-only --relative --diff-filter=d "$1...HEAD" -- 'src/*.py')
grep -qF '<source>src</source>' coverage.xml || { echo "coverage_gate: coverage.xml <source> is not src" >&2; exit 1; }
for f in $files; do
  grep -qF "filename=\"${f#src/}\"" coverage.xml || { echo "coverage_gate: $f is not in coverage.xml" >&2; exit 1; }
done
GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=diff.relative GIT_CONFIG_VALUE_0=false diff-cover coverage.xml --compare-branch="$1" --fail-under=90
```

## Cases
Base is `main` unless stated. "alone" totals (unit/integration) are each below 80 wherever both suites run; see each output block.

| case | exit | result | correct? |
|---|---|---|---|
| covered change | 0 | diff 100% | yes |
| uncovered change, total 95.35 | 1 | diff-cover 33% | yes |
| total 75.00 | 2 | `coverage report` fail_under | yes |
| docs only | 0 | no lines in diff | yes |
| comment only | 0 | no lines in diff | yes |
| tests only | 0 | no lines in diff | yes |
| new file no test imports | 1 | diff-cover 0% | yes |
| new subpackage, no `__init__.py`, uncovered (1 and 3 levels) | 1 | diff-cover 0% | yes |
| same, covered | 0 | diff 100%, XML has `sub/deep.py` | yes |
| new empty file / docstring-only file, in src/ and in new subpackage | 0 | listed in XML, no lines | yes |
| deleted file | 0 | no lines in diff | yes |
| renamed file, unchanged | 0 | no lines in diff | yes |
| renamed file + uncovered edit | 1 | diff-cover 33% | yes |
| `src/__init__.py` changed, covered | 0 | diff 100% | yes |
| new `sub/__init__.py` with untested code / empty | 1 / 0 | diff-cover 0% / no lines | yes |
| XML `<source>` and filenames rewritten, `<source>` only, `<source>` removed, relative_files=false | 1 | "<source> is not src" | yes, fails closed |
| XML filenames only rewritten (`src/` prefix) | 1 | "src/ua.py is not in coverage.xml" | yes, fails closed |
| unknown base | 128 | `fatal: bad revision` | yes |
| orphan base | 128 | `no merge base` | yes |
| no argument, and empty argument (uncovered change present) | 0 | only total gate runs, by design | yes |
| no changed src files (`$files` empty, set -u) | 0 | no unbound-variable error | yes |
| HEAD == base | 0 | | yes |
| only unit / only integration / no data file | 1 | `Couldn't combine from non-existent path` | yes |
| second run on the same data | 1 | combine consumed both files | fails closed (limit 4) |
| stale `.coverage` covering the change, then fresh data | 1 | stale data not merged | yes |
| diff.relative=true, covered / uncovered | 0 / 1 | env override works | yes |
| diff.noprefix, diff.mnemonicprefix, color.ui=always, diff.external, diff.renames=copies, core.quotePath=false, GIT_EXTERNAL_DIFF (uncovered change) | 1 | diff-cover 33% | yes |
| diff.srcPrefix / diff.dstPrefix set | 1 | diff-cover traceback `Could not parse source path` | fails closed (limit 5) |
| uncommitted tracked uncovered change | 1 | diff-cover includes it | yes |
| untracked uncovered new file | 0 | in total, not in diff gate | no (limit 1) |
| `src/a b.py`, `src/é.py` (uncovered) | 1 | "... is not in coverage.xml" | fails, wrong reason (limit 2) |
| `skip_empty = true` + new empty file; `omit` of a new file | 1 | "... is not in coverage.xml" | false fail (limit 3) |
| `src/my-dir/x.py` uncovered | 1 | diff-cover 0% | yes |
| invoked from backend/ (`bash scripts/coverage_gate.sh main`) | 1 | same as from root | yes |

## What does `coverage report` alone do without the combine line?
answer: It combines `.coverage.*` implicitly, so it also accepts one data file alone and judges only that file (exit 2 here only because one suite is below 80; inference: a suite alone at 80 or more would pass). On a second run it silently reuses the leftover `.coverage` and exits 0. The explicit combine line fails in both situations.
evidence: coverage/cmdline.py:886-887 `self.coverage.load()` / `self.coverage.combine(strict=False, keep=bool(options.keep_combined))`; out3.txt below.
```
##### only_unit
$ bash backend/scripts/coverage_gate.sh main
Combined 1 file
Name              Stmts   Miss   Cover
src/__init__.py       0      0 100.00%
src/ib.py            20     20   0.00%
src/ua.py            23      2  91.30%
TOTAL                43     22  48.84%
Coverage failure: total of 48.84 is less than fail-under=80.00
exit=2
-- coverage report alone, no combine line
.coverage
Name              Stmts   Miss   Cover
--------------------------------------
src/__init__.py       0      0 100.00%
src/ib.py            20     20   0.00%
src/ua.py            23      2  91.30%
--------------------------------------
TOTAL                43     22  48.84%
Coverage failure: total of 48.84 is less than fail-under=80.00
exit=2
.coverage

##### second_run
-- second run, same data
$ bash backend/scripts/coverage_gate.sh main
Name              Stmts   Miss    Cover
src/__init__.py       0      0  100.00%
src/ib.py            20      0  100.00%
src/ua.py            20      0  100.00%
TOTAL                40      0  100.00%
Wrote XML report to coverage.xml
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
.coverage

```

## Known limits
1. Untracked files are not in the diff gate (diff-cover without `--include-untracked`, and the `$1...HEAD` file list is committed only). A clean CI checkout has none.
2. A changed src path with a space or non-ASCII character fails even when covered (word splitting; git quotes non-ASCII). Run here only with uncovered files; the message comes from the XML check, before coverage is looked at.
3. Any config that drops a changed file from coverage.xml (`omit`, `skip_empty`) makes the gate fail for that file.
4. Data files are consumed: rerunning the gate needs rerunning both suites.
5. A user's `diff.srcPrefix`/`diff.dstPrefix` breaks diff-cover (fails closed, traceback).
6. The script sets `GIT_CONFIG_COUNT=1`, which replaces any `GIT_CONFIG_*` entries already in the caller's environment for that command (from git's env format; not run).
7. The base needs history: shallow clones give unknown revision or no merge base (diffcover.md case 9).
8. Not run: bash 5 / Linux (the `sed -i ''` is only in test.sh), GitHub Actions, the real FinAdvisor suite and pyproject.

## Output per case (table rows and traceback frames removed)
```
##### covered
alone: unit=53.49 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      0  100.00%
backend/src/ua.py (100%)
Coverage: 100%
exit=0
##### uncovered
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
Failure. Coverage is below 90%.
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### total_low
alone: unit=43.75 integration=31.25
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                64     16  75.00%
Coverage failure: total of 75.00 is less than fail-under=80.00
exit=2
##### docs
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### comment
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### tests_only
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### new_unimported
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
TOTAL                43      3  93.02%
Failure. Coverage is below 90%.
backend/src/newmod.py (0.0%): Missing lines 3-5
Coverage: 0%
exit=1
##### nspkg_uncovered
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
TOTAL                43      3  93.02%
Failure. Coverage is below 90%.
backend/src/sub/deep.py (0.0%): Missing lines 3-5
Coverage: 0%
exit=1
##### nspkg_covered
alone: unit=53.49 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      0  100.00%
backend/src/sub/deep.py (100%)
Coverage: 100%
exit=0
filename="__init__.py"
filename="ib.py"
filename="ua.py"
filename="sub/deep.py"
##### nspkg_deeper
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
TOTAL                  43      3  93.02%
Failure. Coverage is below 90%.
backend/src/p/q/r/deep.py (0.0%): Missing lines 3-5
Coverage: 0%
exit=1
##### empty_new
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### docstring_new
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### nspkg_empty
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                 40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### nspkg_docstring
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                 40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### deleted
alone: unit=100.00 integration=0.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                20      0  100.00%
No lines with coverage information in this diff.
exit=0
##### renamed
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### renamed_uncovered_edit
alone: unit=46.51 integration=48.84
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
Failure. Coverage is below 90%.
backend/src/ic.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### root_init
alone: unit=51.22 integration=51.22
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                41      0  100.00%
backend/src/__init__.py (100%)
Coverage: 100%
exit=0
##### sub_init_uncovered
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
TOTAL                    43      3  93.02%
Failure. Coverage is below 90%.
backend/src/sub/__init__.py (0.0%): Missing lines 3-5
Coverage: 0%
exit=1
##### sub_init_empty
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                    40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### xml_1
sed: s#<source>.*</source>#<source>/nowhere/app</source>#;s#filename="#filename="other/#
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
coverage_gate: coverage.xml <source> is not src
exit=1
##### xml_2
sed: s#<source>.*</source>#<source>/nowhere/backend/src</source>#
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
coverage_gate: coverage.xml <source> is not src
exit=1
##### xml_3
sed: s#filename="#filename="src/#
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
coverage_gate: src/ua.py is not in coverage.xml
exit=1
##### xml_4
sed: /<source>/d
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
coverage_gate: coverage.xml <source> is not src
exit=1
##### abs_paths
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
coverage_gate: coverage.xml <source> is not src
exit=1
##### unknown_base
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh origin/nope
Combined 2 files
TOTAL                43      2  95.35%
fatal: bad revision 'origin/nope...HEAD'
exit=128
##### orphan_base
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh lonely
Combined 2 files
TOTAL                43      2  95.35%
fatal: lonely...HEAD: no merge base
exit=128
##### no_arg
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh 
Combined 2 files
TOTAL                43      2  95.35%
exit=0
-- truly no argument
$ bash backend/scripts/coverage_gate.sh 
Combined 2 files
TOTAL                43      2  95.35%
exit=0
##### no_src_files_set_u
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### head_equals_base
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
No lines with coverage information in this diff.
exit=0
##### only_unit
$ bash backend/scripts/coverage_gate.sh main
Couldn't combine from non-existent path '.coverage.integration'
exit=1
-- coverage report alone, no combine line
.coverage.unit
Combined 1 file
TOTAL                43     22  48.84%
Coverage failure: total of 48.84 is less than fail-under=80.00
exit=2
.coverage
##### only_integration
$ bash backend/scripts/coverage_gate.sh main
Couldn't combine from non-existent path '.coverage.unit'
exit=1
##### neither
$ bash backend/scripts/coverage_gate.sh main
Couldn't combine from non-existent path '.coverage.unit'
exit=1
##### report_alone_both
.coverage.integration
.coverage.unit
Combined 2 files
TOTAL                40      0  100.00%
exit=0
.coverage
##### second_run
-- second run, same data
$ bash backend/scripts/coverage_gate.sh main
Couldn't combine from non-existent path '.coverage.unit'
exit=1
.coverage
##### stale_dotcoverage
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
Failure. Coverage is below 90%.
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### diff_relative_cov
alone: unit=53.49 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      0  100.00%
backend/src/ua.py (100%)
Coverage: 100%
exit=0
##### diff_relative_uncov
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
Failure. Coverage is below 90%.
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_diff.noprefix
diff.noprefix=true
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_diff.mnemonicprefix
diff.mnemonicprefix=true
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_color.ui
color.ui=always
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_diff.external
diff.external=/usr/bin/true
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_diff.renames
diff.renames=copies
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_core.quotePath
core.quotePath=false
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### cfg_diff.srcPrefix
diff.srcPrefix=x/
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
diff_cover.git_diff.GitDiffError: Could not parse source path in line 'diff --git x/backend/src/ua.py b/backend/src/ua.py'
exit=1
##### cfg_diff.dstPrefix
diff.dstPrefix=y/
alone: unit=48.84 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
diff_cover.git_diff.GitDiffError: Could not parse source path in line 'diff --git a/backend/src/ua.py y/backend/src/ua.py'
exit=1
##### env_diff_opts
$ bash backend/scripts/coverage_gate.sh main
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### uncommitted_tracked
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      2  95.35%
Failure. Coverage is below 90%.
backend/src/ua.py (33.3%): Missing lines 44-45
Coverage: 33%
exit=1
##### untracked_new
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      3  93.02%
No lines with coverage information in this diff.
exit=0
##### space_name
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      3  93.02%
coverage_gate: src/a is not in coverage.xml
exit=1
##### nonascii_name
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                43      3  93.02%
coverage_gate: "src/\303\251.py" is not in coverage.xml
exit=1
##### skip_empty_cfg
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL          40      0  100.00%
2 empty files skipped.
coverage_gate: src/empty.py is not in coverage.xml
exit=1
##### omit_cfg
alone: unit=50.00 integration=50.00
$ bash backend/scripts/coverage_gate.sh main
Combined 2 files
TOTAL                40      0  100.00%
coverage_gate: src/gen.py is not in coverage.xml
exit=1
##### new_non_py_dir
alone: unit=46.51 integration=46.51
$ bash backend/scripts/coverage_gate.sh main
TOTAL                43      3  93.02%
Failure. Coverage is below 90%.
backend/src/my-dir/x.py (0.0%): Missing lines 3-5
Coverage: 0%
exit=1
##### invoked_from_backend
Coverage: 33%
exit=1
```

## Not found
Nothing asked for was left unanswered. Items not run are in limit 8 and limit 6.
