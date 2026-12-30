# E2-T4 diff-cover behaviour in the coverage gate

$S = /private/tmp/claude-501/s/498598513722/scratchpad/e2t4-cov/diffcover
Installed source cited below: `$S/venv/lib/python3.12/site-packages/diff_cover/` (version 12.1.1).

## Part 1: what does `poetry add --group dev diff-cover` do?
answer: It selects diff-cover 12.1.1 and writes `diff-cover = "^12.1.1"`. It adds chardet 7.8.0, diff-cover 12.1.1 and jinja2 3.1.6 (group dev); no other package version, group or marker changes. With Poetry 2.1.2 (the CI and Dockerfile version) and `diff-cover==12.1.1` the only other lock change is content-hash.
evidence: `POETRY_VIRTUALENVS_PATH=$S/venvs poetry add --group dev diff-cover --lock` (local Poetry 2.5.1) on a copy in $S/lockcopy:
```
Using version ^12.1.1 for diff-cover
> diff-cover = "^12.1.1"
added [('chardet', '7.8.0'), ('diff-cover', '12.1.1'), ('jinja2', '3.1.6')]
removed []
```
Poetry 2.5.1 also rewrites the header to "Poetry 2.5.1" and reformats constraint strings in botocore, google-cloud-dlp, moto, python-jose, s3transfer (e.g. `<2.2.0 || >2.2.0,<3` -> `!=2.2.0,<3`) and reorders two proto-plus marker entries (google-api-core, google-cloud-dlp). No marker text changed.
Poetry 2.1.2 (installed in $S/poetry212), `poetry add --group dev diff-cover==12.1.1 --lock`:
```
> diff-cover = "12.1.1"
added [('chardet', '7.8.0'), ('diff-cover', '12.1.1'), ('jinja2', '3.1.6')]
removed []
(no "changed" lines; diff shows the three new [[package]] blocks and content-hash)
```
diff-cover deps in the lock: chardet>=3.0.0, jinja2>=2.7.1, pluggy>=0.13.1,<2, pygments>=2.19.1,<3 (pluggy, pygments, markupsafe already locked).
evidence: .github/workflows/ci-backend.yml:21 `POETRY_VERSION: "2.1.2"`; backend/Dockerfile:8 "Poetry 2.1.2 is the version that generated poetry.lock".

## Part 1: licences
answer: diff-cover Apache-2.0 (ships LICENSE and NOTICE), chardet 0BSD, jinja2 BSD.
evidence: importlib.metadata in $S/venv
```
diff-cover 12.1.1 | License-Expression: Apache-2.0 | License-File: LICENSE, NOTICE
chardet 7.8.0     | License-Expression: 0BSD      | License-File: LICENSE
jinja2 3.1.6      | License-Expression: none      | Classifier: License :: OSI Approved :: BSD License
(already present) markupsafe BSD-3-Clause, pluggy MIT, pygments BSD-2-Clause
```

## Part 1: does the worktree use exact pins?
answer: Mixed. Older entries are ranges (`>=`), newer ones exact (`pytest-cov = "7.1.0"`, `moto` 5.2.7, `respx`, `confluent-kafka`); an exact line `diff-cover = "12.1.1"` follows the newer form. Plain `poetry add diff-cover` writes a caret, so the version must be given.
evidence: backend/pyproject.toml `pytest = ">=8.0.0"`, `pytest-cov = "7.1.0"`, `respx = "0.23.1"`.

## Part 2: coverage.xml with source=["src"], relative_files=true
answer: `<source>src</source>` (relative) and filenames relative to src (`mod.py`, not `src/mod.py`). diff-cover matches them only when cwd is backend/. At repo root every case reports "No lines with coverage information" and exits 0, including uncovered code. With relative_files=false the source is absolute and both cwds work.
evidence: run output below (cases c2, 4c).

## Part 2: all cases (diff-cover, no gate)
Script: $S/run.sh (repo built by $S/setup.sh), full output $S/run.out. Traceback frame lines, rules and blank lines are removed; exception lines are kept.
Case names: c1 covered; c2 uncovered; c3docs; c3comment; c5new (new file, no test imports it); c5pkg (new src/sub/deep.py, no __init__.py); c11tests (tests/ only); 4a-4d mismatched XML; 6 unknown base; 7 orphan; 8 uncommitted/untracked; 9 shallow; 10 missing/empty/classless XML; 11 origin/main vs main; 12 HEAD == base; 13 diff.relative.
```
repo=$S/run.Fhb7/repo
=================== c1
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (100%)
Total:   2 lines
Missing: 0 lines
Coverage: 100%
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c2
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="0.6" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c3docs
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c3comment
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c5new
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="newmod.py" filename="newmod.py" complexity="0" line-rate="0" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/newmod.py (0.0%): Missing lines 1-2
Total:   2 lines
Missing: 2 lines
Coverage: 0%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c5pkg
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== c11tests
pytest rc=0
coverage xml rc=0
[xml]
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 4a source+filename rewritten (c2)
		<source>/nowhere/app</source>
				<class name="__init__.py" filename="other/__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="other/mod.py" complexity="0" line-rate="0.6" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 4b only <source> rewritten (c2)
		<source>/nowhere/backend/src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="0.6" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 4c relative_files=false (c2)
		<source>$S/run.Fhb7/repo/backend/src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="0.6" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
=================== 4d <source> removed (c2)
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="0.6" branch-rate="0">
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 6 unknown base
--- cwd=backend: diff-cover coverage.xml --compare-branch=origin/nope --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'origin/nope...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'origin/nope' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=origin/nope --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'origin/nope...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'origin/nope' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
=================== 7 orphan
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: main...HEAD: no merge base
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: main...HEAD: no merge base
exit=1
=================== 8a unstaged uncovered change on c3docs
 M backend/src/mod.py
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (50.0%): Missing lines 6
Total:   2 lines
Missing: 1 line
Coverage: 50%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 8b staged
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (50.0%): Missing lines 6
Total:   2 lines
Missing: 1 line
Coverage: 50%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 8c untracked (on c3comment)
?? backend/src/untr.py
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- with --include-untracked (cwd=backend)
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged, unstaged and untracked changes
backend/src/untr.py (0.0%): Missing lines 1-2
Total:   2 lines
Missing: 2 lines
Coverage: 0%
exit=1
=================== 9 shallow clone --depth 1
e954861 c2
* c2
  remotes/origin/c2
--- cwd=backend: diff-cover coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'origin/main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'origin/main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'origin/main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'origin/main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- after: git fetch --depth 1 origin main:refs/remotes/origin/main
* c2
  remotes/origin/c2
  remotes/origin/main
--- cwd=backend: diff-cover coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: origin/main...HEAD: no merge base
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: origin/main...HEAD: no merge base
exit=1
--- 9b --depth 1 --no-single-branch
--- cwd=backend: diff-cover coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: origin/main...HEAD: no merge base
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=origin/main --fail-under=90
diff_cover.command_runner.CommandError: fatal: origin/main...HEAD: no merge base
exit=1
=================== 10 missing / empty (c2)
[missing]
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure: '[Errno 2] No such file or directory: 'coverage.xml''
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Failure: '[Errno 2] No such file or directory: 'backend/coverage.xml''
exit=1
[empty file]
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Failure: 'coverage.xml: no element found: line 1, column 0'
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Failure: 'backend/coverage.xml: no element found: line 1, column 0'
exit=1
[valid XML, no classes]
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 11 origin/main vs main (full clone, no local main)
* c2
  remotes/origin/HEAD -> origin/main
  remotes/origin/c1
  remotes/origin/c11tests
  remotes/origin/c2
  remotes/origin/c3comment
  remotes/origin/c3docs
  remotes/origin/c5new
  remotes/origin/c5pkg
  remotes/origin/c7
  remotes/origin/main
[origin/main]
--- cwd=backend: diff-cover coverage.xml --compare-branch=origin/main --fail-under=90
Failure. Coverage is below 90%.
Diff Coverage
Diff: origin/main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=origin/main --fail-under=90
Diff Coverage
Diff: origin/main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
[main, no local branch]
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
diff_cover.command_runner.CommandError: fatal: ambiguous argument 'main...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
ValueError: 
Could not find the branch to compare to. Does 'main' exist?
the `--compare-branch` argument allows you to set a different branch.
exit=1
[default compare-branch]
Failure. Coverage is below 90%.
Diff Coverage
Diff: origin/main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
=================== 12 HEAD == base (on main)
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
=================== 13 git config diff.relative=true (c2)
--- cwd=backend: diff-cover coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- cwd=root: diff-cover backend/coverage.xml --compare-branch=main --fail-under=90
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
```
Answers from the output:
- 5: coverage lists an unimported file in src/ (newmod.py, 0%), but does NOT list src/sub/deep.py when sub/ has no __init__.py: silent pass. With `[tool.coverage.report] include_namespace_packages = true` it is listed as `sub/deep.py` (gate output, last section). Every backend/src directory in the worktree that holds .py files has an __init__.py today (bash loop over find, no hit).
- 8: staged and unstaged tracked changes ARE included by default; untracked files are NOT (only with --include-untracked).
- 9: `--depth 1` single branch has no origin/main (exit 1); after fetching it, or with --no-single-branch, "no merge base" (exit 1). No silent pass.
- 11: in CI-like clones only origin/main exists; `--compare-branch=main` exits 1. Default compare branch is origin/main. FinAdvisor's build base is master (map skill), so the ref must be passed explicitly.

## Options
evidence: `diff-cover --help`
```
  --compare-branch BRANCH   Branch to compare
  --fail-under SCORE        Returns an error code if coverage or quality score is below this value
  --diff-range-notation RANGE_NOTATION  Git diff range notation to use when comparing branches, defaults to '...'
  --src-roots DIRECTORY [DIRECTORY ...]  List of source directories (only for jacoco coverage reports)
  --include-untracked       Include untracked files
  --format FORMAT           Format to use
  --minimum-change LINES    Always pass if total lines of change is below this value
  --ignore-staged / --ignore-unstaged
```
There is no --json-report option; JSON is `--format json:<path>` (used by the gate). --src-roots does not help Cobertura XML. Defaults: diff_cover_tool.py:238-247 compare_branch "origin/main", fail_under 0, diff_range_notation "...".

## Why each silent pass happens (source)
- Path matching is exact string lookup: violationsreporters/violations_reporter.py, `_get_xml_classes` keys each class by `filename` and `os.path.join(source.strip(), f)`; `_get_classes` returns `cache.get(src_abs_path) or cache.get(src_rel_path)` (abs = git root + path, rel = path relative to cwd). A relative `<source>src</source>` gives `src/mod.py`, equal to the rel path only from backend/.
- No match is not an error: same file, `_cache_file`: `if line_nodes is None: continue`.
- Zero measured lines scores 100: report_generator.py:164 `total_percent_covered`: `if total_lines > 0: ...` else `return 100.0 if self._total_percent_float else 100`; `src_paths` keeps only files with `len(summary.measured_lines) > 0`.
- Exit: diff_cover_tool.py:488-491 `if percent_covered >= fail_under or (...): return 0`.
- diff.relative: git_diff.py:46-54 overrides only diff.mnemonicprefix and diff.noprefix, so `diff.relative=true` changes the paths (case 13).
- Untracked: diff_reporter.py `src_paths_changed` adds them only `if self._include_untracked`.
- Git errors are loud: command_runner.py:52-53 raises CommandError on non-zero exit; git_diff.py:74-81 turns "unknown revision" into ValueError; main() catches only OSError and ParseError (diff_cover_tool.py:481), so others are tracebacks with exit 1.

## Part 3: every case that exits 0 without checking anything
1. Run from repo root with backend/coverage.xml and relative_files=true: all cases (c2, c5new, 8a, 8b included).
2. New file in a subpackage without __init__.py (c5pkg), any cwd.
3. XML paths that match nothing: 4a, 4b, 4d.
4. Valid XML with no classes (10).
5. git `diff.relative=true` with cwd=backend (13).
6. Untracked new file without --include-untracked (8c; a local-run concern).
7. HEAD equal to base (12).
Exit 0 with nothing to check, and correct: c3docs, c3comment, c11tests.
Not exit 0 (loud): unknown base, orphan, shallow, missing or empty XML.

## Part 3: the gate check, tested
answer: After the normal diff-cover run, run diff-cover once more against the empty tree and require every changed backend/src .py file that has code (not only docstrings/comments) to appear in src_stats. It uses diff-cover's own path matching, so it needs no XML parsing. In the list above it fails items 2-5, removes item 1 by always running from backend/, and passes docs-only, comment-only, tests-only, docstring-only/empty new files and deletions.
evidence: $S/coverage_gate.sh (tested as written)
```bash
#!/usr/bin/env bash
# usage: coverage_gate.sh <base-ref>   (backend/coverage.xml must already exist)
set -euo pipefail
base=$1
root=$(git rev-parse --show-toplevel)
cd "$root/backend" # relative <source> in coverage.xml only matches from here
changed=$(git diff --no-relative --name-only --diff-filter=d "$base...HEAD" -- ':/backend/src/*.py')
diff-cover coverage.xml --compare-branch="$base" --fail-under=90
[ -n "$changed" ] || exit 0
# Diff against the empty tree: every file diff-cover can match to coverage.xml shows in src_stats.
all=$(mktemp)
diff-cover coverage.xml --compare-branch="$(git hash-object -t tree /dev/null)" \
    --diff-range-notation=.. --format "json:$all" -q
python - "$all" "$root" "$changed" <<'PY'
import ast, json, sys

seen = json.load(open(sys.argv[1]))["src_stats"]
bad = [
    f
    for f in sys.argv[3].splitlines()
    if f not in seen
    and any(  # comments, docstrings and empty files have nothing to measure
        not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))
        for n in ast.parse(open(f"{sys.argv[2]}/{f}", "rb").read()).body
    )
]
if bad:
    sys.exit("coverage_gate: changed files with code that coverage.xml does not match: " + ", ".join(bad))
PY
```
`set -e`: the `changed=$(git diff ...)` assignment makes a git failure abort with git's code 128 (unknown base, orphan, shallow); a process substitution or `local x=$(...)` would not carry that status. A diff-cover failure aborts with 1 before the second check; the python `sys.exit(message)` exits 1.
evidence: $S/gate_test.sh output ($S/gate.out; each run is `| tail -12`, exit from PIPESTATUS)
```
repo=$S/run.FjBg/repo
--- gate main [c1]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (100%)
Total:   2 lines
Missing: 0 lines
Coverage: 100%
exit=0
--- gate main [c2]
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (33.3%): Missing lines 6-7
Total:   3 lines
Missing: 2 lines
Coverage: 33%
exit=1
--- gate main [c3docs]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- gate main [c3comment]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- gate main [c5new]
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/newmod.py (0.0%): Missing lines 1-2
Total:   2 lines
Missing: 2 lines
Coverage: 0%
exit=1
--- gate main [c5pkg]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/sub/deep.py
exit=1
--- gate main [c11tests]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- gate main [x_doc_only_code]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- gate main [x_delete]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
exit=0
--- gate main [x_pkg_init]
Failure. Coverage is below 90%.
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/sub/deep.py (0.0%): Missing lines 1-2
Total:   2 lines
Missing: 2 lines
Coverage: 0%
exit=1
--- gate main [x_mixed]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (100%)
Total:   2 lines
Missing: 0 lines
Coverage: 100%
coverage_gate: changed files with code that coverage.xml does not match: backend/src/sub/deep.py
exit=1
--- gate main [c1, invoked from backend/]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
backend/src/mod.py (100%)
Total:   2 lines
Missing: 0 lines
Coverage: 100%
exit=0
--- gate main [4a c1 rewritten]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate main [4b source rewritten]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate main [4d no source]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate main [no classes]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate main [missing xml]
Failure: '[Errno 2] No such file or directory: 'coverage.xml''
exit=1
--- gate main [empty xml]
Failure: 'coverage.xml: no element found: line 1, column 0'
exit=1
--- gate origin/nope [unknown base]
fatal: bad revision 'origin/nope...HEAD'
exit=128
--- gate main [orphan]
fatal: main...HEAD: no merge base
exit=128
--- gate main [c2 diff.relative=true]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate main [c1 diff.relative=true]
Diff Coverage
Diff: main...HEAD, staged and unstaged changes
No lines with coverage information in this diff.
coverage_gate: changed files with code that coverage.xml does not match: backend/src/mod.py
exit=1
--- gate origin/main [shallow]
fatal: bad revision 'origin/main...HEAD'
exit=128
=== include_namespace_packages (c5pkg)
		<source>src</source>
				<class name="__init__.py" filename="__init__.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="mod.py" filename="mod.py" complexity="0" line-rate="1" branch-rate="0">
				<class name="deep.py" filename="sub/deep.py" complexity="0" line-rate="0" branch-rate="0">
=== set -e demo
fatal: ambiguous argument 'nope...HEAD': unknown revision or path not in the working tree.
Use '--' to separate paths from revisions, like this:
'git <command> [<revision>...] -- [<file>...]'
exit=128
```
Limits of the check (not tested unless named):
- Not covered: HEAD equal to base (still exit 0), untracked files (the changed list is `base...HEAD`), .py files outside backend/src (outside source=["src"]).
- It does not detect a coverage.xml that is stale but has matching paths.
- A changed file with code that the coverage config excludes entirely (omit, file-wide `# pragma: no cover`) would be reported as unmatched (not tested).
- Needs `python` >= 3.12 syntax support and `diff-cover` on PATH (e.g. run under `poetry run`).

## Worktree unchanged
evidence: `git -C /Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T4 status --short` printed nothing (rc=0), branch feat/E2-T4-coverage-gate-and-epic-order at 38894fe. backend/pyproject.toml has no [tool.coverage] section today.

## Not found
- A diff-cover option that fails on "no coverage information": looked in `diff-cover --help` and diff_cover_tool.py main(); none seen.
- Behaviour on GitHub Actions itself was not run; all runs are local macOS, Python 3.12.16, coverage 7.17.4, pytest-cov 7.1.0, pytest 9.2.0, diff-cover 12.1.1.
