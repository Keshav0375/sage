"""E2-T16 research probe: do two processes sharing one stdout pipe glue structlog lines together?

PrintLogger (today, src/observability/logging.py) against WriteLogger, PYTHONUNBUFFERED=1 as in
backend/Dockerfile:62. Starts only its own children.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

CHILD = """
import sys, structlog
factory = getattr(structlog, sys.argv[1])()
structlog.configure(processors=[structlog.processors.JSONRenderer()], logger_factory=factory)
log = structlog.get_logger()
for i in range(5000):
    log.info("http_request", i=i, path="/v1/chat", request_id="x" * 36)
"""

for factory in ("PrintLoggerFactory", "WriteLoggerFactory"):
    read, write = os.pipe()
    env = {**os.environ, "PYTHONUNBUFFERED": "1"}
    procs = [subprocess.Popen([sys.executable, "-c", CHILD, factory], stdout=write, env=env) for _ in range(2)]
    os.close(write)
    with os.fdopen(read) as pipe:
        lines = pipe.read().splitlines()
    for proc in procs:
        proc.wait(timeout=60)
    bad = 0
    for line in lines:
        try:
            json.loads(line)
        except ValueError:
            bad += 1
    print(factory, "lines", len(lines), "expected 10000", "| lines that are not one JSON object:", bad)
