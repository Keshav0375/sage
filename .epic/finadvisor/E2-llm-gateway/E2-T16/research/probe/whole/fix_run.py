"""Second round, on the copy that run_all.py left: two fixes for WriteLoggerFactory under pytest.

Run with the run folder as argument. Also applies `ruff format` to the edited tests of the copy.
"""

from __future__ import annotations

import sys
from pathlib import Path

import run_all as r

r.RUN = Path(sys.argv[1])
r.OUT = r.RUN / "out"
r.REPO = r.RUN / "repo"
BE = r.REPO / "backend"
LOGGING = BE / "src/observability/logging.py"
JWT = BE / "tests/unit/test_cognito_jwt.py"
EDGE_PATCH = '    monkeypatch.setattr(edge, "log", structlog.get_logger())\n'
EDGE_IMPORT = "from src.api import edge\n"

PROXY = '''class _Stdout:
    """`sys.stdout` looked up at each write: a cached WriteLogger keeps the file it was made with."""

    def write(self, text: str) -> int:
        return sys.stdout.write(text)

    def flush(self) -> None:
        sys.stdout.flush()


def configure_logging('''


def main() -> None:
    ruff = str(r.VENV / "bin/ruff")
    for spare in ("test_whole_ping.py", "test_whole_ping_buffered.py"):
        (BE / "tests/unit" / spare).rename(r.RUN / "probe" / spare)
    r.run("20_tests_format_apply", [ruff, "format", "--no-cache", "."], BE)
    r.lint("21_tests")

    plain = LOGGING.read_text()
    assert "structlog.WriteLoggerFactory()" in plain

    r.sub(LOGGING, "cache_logger_on_first_use=True", "cache_logger_on_first_use=False")
    r.suite("22_nocache_write")
    patched = JWT.read_text()
    r.sub(JWT, EDGE_PATCH, "")
    r.sub(JWT, EDGE_IMPORT, "")
    r.suite("23_nocache_write_without_edge_patch")
    JWT.write_text(patched)

    LOGGING.write_text(plain)
    r.sub(LOGGING, "def configure_logging(", PROXY)
    r.sub(
        LOGGING,
        "structlog.WriteLoggerFactory()",
        "structlog.WriteLoggerFactory(file=cast(TextIO, _Stdout()))",
    )
    r.sub(
        LOGGING,
        "import structlog\n",
        "import sys\nfrom typing import TextIO, cast\n\nimport structlog\n",
    )
    r.suite("24_proxy_write")
    r.lint("25_proxy")
    r.run("26_logging_diff", ["git", "diff", "--", "src/observability/logging.py"], BE)
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
