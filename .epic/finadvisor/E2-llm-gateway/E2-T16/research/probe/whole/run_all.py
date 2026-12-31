"""E2-T16 throwaway probe: copy the worktree, apply the three parts, run the unit suite in stages.

Every run happens in a copy under the session scratchpad; one file per stage goes into its out/.
The only write outside that folder is the final edge.py and ping test, into research/probe/.
"""

from __future__ import annotations

import ast
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path

FILES = Path(__file__).resolve().parent
PROBE_DIR = FILES.parent
WORK = Path("/private/tmp/claude-501/s/498598513722/scratchpad/whole_edge")
SRC_TREE = Path("/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T16")
VENV = Path("/private/tmp/claude-501/s/498598513722/scratchpad/copy/backend/.venv")
PY = str(VENV / "bin/python")

RUN = WORK / f"run-{int(time.time())}"
OUT = RUN / "out"
REPO = RUN / "repo"  # gets the edits
ORIG = RUN / "orig"  # stays as the worktree is


def env_for(backend: Path) -> dict[str, str]:
    """A clean environment: no key of the host shell reaches a run."""
    return {
        "PATH": os.environ["PATH"],
        "HOME": str(RUN / "home"),
        "LANG": "en_US.UTF-8",
        "PYTHONPATH": str(backend),
        "PYTHONDONTWRITEBYTECODE": "1",
    }


def run(
    name: str,
    argv: list[str],
    backend: Path,
    limit_s: int = 240,
    extra: dict[str, str] | None = None,
) -> str:
    started = time.monotonic()
    proc = subprocess.Popen(
        argv,
        cwd=backend,
        env={**env_for(backend), **(extra or {})},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        out, _ = proc.communicate(timeout=limit_s)
        code: object = proc.returncode
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)  # only the group this run started
        out, _ = proc.communicate()
        code = f"KILLED after {limit_s}s"
    text = out.decode("utf-8", "replace")
    took = f"{time.monotonic() - started:.1f}s"
    (OUT / f"{name}.txt").write_text(
        f"$ {' '.join(argv)}\n[cwd {backend}]\n{text}\n[exit {code}] [{took}]\n"
    )
    last = [line for line in text.splitlines() if line.strip()][-1:]
    print(f"{name}: exit {code} {took} {last}", flush=True)
    return text


PYTEST = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short"]


def suite(name: str) -> None:
    # The paths and marker of `make test-unit`.
    run(name, [*PYTEST, "-m", "not integration", "-rfEs"], REPO / "backend")


def one_test(name: str, node: str) -> None:
    run(name, [*PYTEST, node], REPO / "backend", 60)


def sub(path: Path, old: str, new: str, count: int = 1) -> None:
    text = path.read_text()
    found = text.count(old)
    if found != count:
        raise SystemExit(f"EDIT FAILED {path}: {old!r} found {found} times, wanted {count}")
    path.write_text(text.replace(old, new))


def drop_def(path: Path, name: str) -> None:
    """Remove one top-level def or class with its decorators."""
    lines = path.read_text().split("\n")
    for node in ast.parse("\n".join(lines)).body:
        if getattr(node, "name", None) == name:
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)]) - 1
            end = node.end_lineno or first
            while end < len(lines) and not lines[end].strip():
                end += 1
            del lines[first:end]
            path.write_text("\n".join(lines).rstrip("\n") + "\n")
            return
    raise SystemExit(f"EDIT FAILED {path}: no def {name}")


FIVE = [
    ("rate_limit_fuse_chat_per_min", "RATE_LIMIT_FUSE_CHAT_PER_MIN", 600),
    ("rate_limit_fuse_resume_per_min", "RATE_LIMIT_FUSE_RESUME_PER_MIN", 600),
    ("rate_limit_fuse_other_per_min", "RATE_LIMIT_FUSE_OTHER_PER_MIN", 1200),
    ("request_max_bytes", "REQUEST_MAX_BYTES", 16384),
    ("api_workers", "API_WORKERS", 1),
]


def apply_src() -> None:
    be = REPO / "backend"
    shutil.copy(FILES / "edge.py", be / "src/api/edge.py")

    main = be / "src/main.py"
    sub(main, "import asyncio\nimport time\n", "import asyncio\n")
    sub(main, "import AsyncIterator, Callable, Coroutine\n", "import AsyncIterator\n")
    sub(main, "from typing import Any\n\nimport structlog", "\nimport structlog")
    sub(main, "import FastAPI, Request, Response\n", "import FastAPI, Request\n")
    sub(
        main,
        "from src.api.envelope import error_response\n",
        "from src.api.edge import EdgeMiddleware\nfrom src.api.envelope import error_response\n",
    )
    sub(main, "import RequestContextMiddleware, configure_logging\n", "import configure_logging\n")
    sub(
        main,
        "    app.add_middleware(RequestContextMiddleware)\n"
        '    app.middleware("http")(request_logging_middleware)\n',
        "    app.add_middleware(EdgeMiddleware)\n",
    )
    drop_def(main, "request_logging_middleware")

    logging = be / "src/observability/logging.py"
    drop_def(logging, "RequestContextMiddleware")
    sub(logging, "import uuid\n\nimport structlog\n", "import structlog\n")
    sub(
        logging,
        "from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint\n"
        "from starlette.requests import Request\nfrom starlette.responses import Response\n",
        "",
    )

    entry = be / "src/entrypoint.py"
    sub(entry, "HTTP API (one uvicorn process)", "HTTP API (API_WORKERS uvicorn processes)")
    sub(
        entry,
        '    uvicorn.run("src.main:app", host=API_HOST, port=settings.port, workers=1)\n',
        '    uvicorn.run(\n        "src.main:app",\n        host=API_HOST,\n'
        "        port=settings.port,\n        workers=settings.api_workers,\n"
        "        timeout_keep_alive=305,\n    )\n",
    )

    config = be / "src/config.py"
    anchor = (
        "    rate_limit_tenant_per_min: int = "
        '_env("RATE_LIMIT_TENANT_PER_MIN", default=120, gt=0)\n'
    )
    fields = "    # Edge fuse per task and minute, request body cap, API processes (arch 08 8.3).\n"
    for field, key, value in FIVE:
        fields += f'    {field}: int = _env("{key}", default={value}, gt=0)\n'
    sub(config, anchor, anchor + fields)

    pipeline = be / "src/chat_pipeline/pipeline.py"
    sub(pipeline, "MAX_MESSAGE_BYTES = 16_384\n", "")
    sub(pipeline, "> MAX_MESSAGE_BYTES:", "> deps.settings.request_max_bytes:")

    lines = "# Edge fuse per task and minute, request body cap, API processes\n" + "".join(
        f"{key}={value}\n" for _, key, value in FIVE
    )
    tenant = "RATE_LIMIT_TENANT_PER_MIN=120\n"
    sub(REPO / ".env.example", tenant, tenant + lines)
    passed = "  RATE_LIMIT_TENANT_PER_MIN:\n"
    sub(
        REPO / "docker-compose.yml",
        passed,
        passed + "".join(f"  {key}:\n" for _, key, _ in FIVE),
    )


RID = '"00000000-0000-4000-8000-000000000009"'


def apply_tests() -> None:
    tests = REPO / "backend/tests"

    built = "    app = build_app(calls=calls, store=store)\n"
    with_block = "    async with client_of(app) as client:\n"
    sub(
        tests / "unit/test_chat_route.py",
        built + with_block,
        built
        + "    # The edge reads app.state.settings: let the bytes through to the pipeline's cap.\n"
        + "    app.state.settings = app.state.chat.settings.model_copy(\n"
        + '        update={"request_max_bytes": 32768}\n    )\n'
        + with_block,
    )

    cell = tests / "unit/test_cell_directory.py"
    sub(cell, '"req-9"', "RID", 2)
    imports = [
        n for n in ast.parse(cell.read_text()).body if isinstance(n, (ast.Import, ast.ImportFrom))
    ]
    lines = cell.read_text().split("\n")
    lines.insert(max(n.end_lineno or 0 for n in imports), f"\nRID = {RID}")
    cell.write_text("\n".join(lines))

    jwt = tests / "unit/test_cognito_jwt.py"
    sub(jwt, '"req-9"', "RID", 2)
    sub(jwt, "async def _call(", f"RID = {RID}\n\n\nasync def _call(")
    sub(jwt, "from src import main\n", "from src import main\nfrom src.api import edge\n")
    patched = (
        '    monkeypatch.setattr(main, "log", structlog.get_logger())'
        "  # an uncached logger to capture\n"
    )
    sub(jwt, patched, patched + '    monkeypatch.setattr(edge, "log", structlog.get_logger())\n')

    logs = tests / "test_logging.py"
    drop_def(logs, "test_request_context_middleware_sets_request_id")
    drop_def(logs, "test_request_context_middleware_generates_request_id")

    sub(
        tests / "test_entrypoint.py",
        '{"host": "0.0.0.0", "port": 8000, "workers": 1})]',
        '{"host": "0.0.0.0", "port": 8000, "workers": 1, "timeout_keep_alive": 305})]',
    )


def factory(name: str) -> None:
    path = REPO / "backend/src/observability/logging.py"
    other = "PrintLoggerFactory" if name == "WriteLoggerFactory" else "WriteLoggerFactory"
    sub(path, f"structlog.{other}()", f"structlog.{name}()")


def lint(name: str) -> None:
    be = REPO / "backend"
    ruff = str(VENV / "bin/ruff")
    run(f"{name}_ruff_check", [ruff, "check", "--no-cache", "."], be)
    run(f"{name}_ruff_format", [ruff, "format", "--no-cache", "--diff", "."], be)
    cache = str(RUN / "mypy-cache")
    run(f"{name}_mypy", [PY, "-m", "mypy", "--cache-dir", cache, "src/"], be)


def main() -> None:
    OUT.mkdir(parents=True)
    (RUN / "home").mkdir()
    print(f"RUN DIR {RUN}", flush=True)
    skip = shutil.ignore_patterns(
        ".git", ".venv", "__pycache__", ".env", ".mypy_cache", ".ruff_cache", ".pytest_cache"
    )
    for tree in (REPO, ORIG):
        shutil.copytree(SRC_TREE, tree, ignore=skip)
        # Its own throwaway index: scripts/check_no_litellm.sh uses `git grep`.
        for argv in (["git", "init", "-q"], ["git", "add", "-A"]):
            subprocess.run(argv, cwd=tree, env=env_for(tree / "backend"), check=True, timeout=60)
    show = (
        "import src, structlog, starlette, fastapi, uvicorn; print(src.__file__); "
        "print(structlog.__version__, starlette.__version__, fastapi.__version__, "
        "uvicorn.__version__)"
    )
    run("00_src_file", [PY, "-c", show], REPO / "backend", 60)

    suite("01_baseline_print")
    factory("WriteLoggerFactory")
    suite("02_baseline_write")
    factory("PrintLoggerFactory")

    apply_src()
    lint("03_src")
    suite("04_src_print")
    jwt_test = (
        "tests/unit/test_cognito_jwt.py::test_logs_name_the_caller_by_tenant_and_user_hash_only"
    )
    one_test("05_src_print_alone_without_patch", jwt_test)
    factory("WriteLoggerFactory")
    suite("06_src_write")
    one_test("06b_src_write_alone_without_patch", jwt_test)
    factory("PrintLoggerFactory")

    apply_tests()
    suite("07_tests_print")
    one_test("08_tests_print_alone_with_patch", jwt_test)
    factory("WriteLoggerFactory")
    suite("09_tests_write")
    lint("09_tests")
    run("09_diff_stat", ["git", "diff", "--stat"], REPO / "backend")
    run("09_diff_tests", ["git", "diff", "--", "tests"], REPO / "backend")

    unit = REPO / "backend/tests/unit"
    shutil.copy(FILES / "test_whole_ping.py", unit)
    shutil.copy(FILES / "test_whole_ping_buffered.py", unit)
    ruff = str(VENV / "bin/ruff")
    ping = "tests/unit/test_whole_ping.py"
    run("10_ping_ruff", [ruff, "check", "--no-cache", ping], REPO / "backend")
    run("10_ping_format", [ruff, "format", "--no-cache", "--diff", ping], REPO / "backend")
    one_test("10_ping", ping)
    one_test("11_ping_buffered_must_fail", "tests/unit/test_whole_ping_buffered.py")

    probe = RUN / "probe"
    probe.mkdir()
    shutil.copy(FILES / "socket_probe.py", probe)
    for name, tree in (("12_socket_today", ORIG), ("13_socket_edge", REPO)):
        argv = [PY, str(probe / "socket_probe.py")]
        run(name, argv, tree / "backend", 60, {"PYTHONUNBUFFERED": "1"})

    shutil.copy(REPO / "backend/src/api/edge.py", PROBE_DIR / "whole_edge.py.txt")
    shutil.copy(unit / "test_whole_ping.py", PROBE_DIR / "whole_ping_test.py.txt")
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
