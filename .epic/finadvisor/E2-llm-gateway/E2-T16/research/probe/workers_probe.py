"""E2-T16 research probe: uvicorn 0.47.0 with workers=2 and timeout_keep_alive=305.

Run from a copy of backend/ with PYTHONPATH=<copy>:<this probe copied there>. It starts its own
child processes only and signals only them. No container, no real key.
"""

from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import threading
import time

from tests.conftest import TEST_ENV

APP = '''
import asyncio, os, time
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

def say(*a):
    print(f"{time.time():.2f} pid={os.getpid()} ppid={os.getppid()}", *a, flush=True)

@asynccontextmanager
async def lifespan(app):
    say("LIFESPAN startup")
    if os.environ.get("FAIL_STARTUP"):
        raise RuntimeError("boot refused")
    yield
    wait = float(os.environ.get("SHUTDOWN_WAIT", "0"))
    say("LIFESPAN shutdown begins, waiting", wait)
    await asyncio.sleep(wait)
    say("LIFESPAN shutdown done")

app = FastAPI(lifespan=lifespan)

@app.get("/pid")
async def pid():
    return {"pid": os.getpid()}
'''

RUNNER = '''
import sys, uvicorn
if __name__ == "__main__":
    if sys.argv[3] == "object":
        import probeapp
        uvicorn.run(probeapp.app, host="127.0.0.1", port=int(sys.argv[2]), workers=2, timeout_keep_alive=305)
    else:
        kw = {} if sys.argv[3] == "default_keepalive" else {"timeout_keep_alive": 305}
        uvicorn.run(sys.argv[1], host="127.0.0.1", port=int(sys.argv[2]), workers=2, **kw)
    print("uvicorn.run returned", flush=True)
'''

open("probeapp.py", "w").write(APP)
open("proberunner.py", "w").write(RUNNER)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def children(pid: int) -> list[tuple[int, str]]:
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout
    rows = [line.split(None, 2) for line in out.splitlines()]
    return [(int(r[0]), r[2][-110:]) for r in rows if len(r) == 3 and int(r[1]) == pid]


class Run:
    def __init__(self, target: str, mode: str = "string", **env: str) -> None:
        self.port = free_port()
        self.lines: list[str] = []
        self.t0 = time.time()
        full = {**os.environ, **TEST_ENV, **env, "PYTHONUNBUFFERED": "1"}
        self.proc = subprocess.Popen(
            [sys.executable, "proberunner.py", target, str(self.port), mode],
            env=full, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True,
        )  # fmt: skip
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self) -> None:
        assert self.proc.stdout
        for line in self.proc.stdout:
            self.lines.append(f"[t+{time.time() - self.t0:6.2f}] {line.rstrip()[:300]}")

    def wait_for(self, text: str, count: int, limit: float) -> bool:
        end = time.time() + limit
        while time.time() < end:
            if sum(text in line for line in self.lines) >= count:
                return True
            time.sleep(0.1)
        return False

    def dump(self, last: int = 60) -> None:
        for line in self.lines[-last:]:
            print("   ", line)

    def stop(self) -> None:
        """Kill only the process group this run created."""
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        self.proc.wait(timeout=10)


def get(sock: socket.socket) -> str:
    sock.sendall(b"GET /pid HTTP/1.1\r\nHost: t\r\n\r\n")
    try:
        return sock.recv(4096).decode().split("\r\n\r\n")[-1] or "<closed>"
    except OSError as exc:
        return f"<{type(exc).__name__}>"


def keepalive(mode: str) -> None:
    run = Run("probeapp:app", mode)
    try:
        run.wait_for("LIFESPAN startup", 2, 30)
        time.sleep(1)
        with socket.create_connection(("127.0.0.1", run.port), timeout=5) as s:
            first = get(s)
            time.sleep(8)
            print(f"  [{mode}] first={first} after 8 s idle={get(s)}")
    finally:
        run.stop()


def main() -> None:
    import uvicorn

    print("uvicorn", uvicorn.__version__, "python", sys.version.split()[0])

    print("\n=== 1. import string, workers=2, real src.main:app (own lifespan, configure_logging)")
    run = Run("src.main:app")
    try:
        run.wait_for("app_startup_complete", 2, 60)
        time.sleep(1)
        print("  parent", run.proc.pid, "children:", children(run.proc.pid))
        os.kill(run.proc.pid, signal.SIGTERM)
        t = time.time()
        code = run.proc.wait(timeout=60)
        print(f"  SIGTERM to parent only: parent exit code {code} after {time.time() - t:.2f} s")
        time.sleep(0.5)
        run.dump()
    finally:
        run.stop()

    print("\n=== 2. SHUTDOWN_WAIT=73, SIGTERM to the parent, one idle keep-alive connection open")
    run = Run("probeapp:app", SHUTDOWN_WAIT="73")
    try:
        run.wait_for("LIFESPAN startup", 2, 30)
        time.sleep(1)
        kids = children(run.proc.pid)
        print("  children:", kids)
        s = socket.create_connection(("127.0.0.1", run.port), timeout=5)
        print("  request:", get(s))
        os.kill(run.proc.pid, signal.SIGTERM)
        t = time.time()
        for at in (3, 8, 20, 40, 60, 70):
            time.sleep(max(0, at - (time.time() - t)))
            print(f"  t+{at}s parent alive={run.proc.poll() is None} children={[k for k, _ in children(run.proc.pid)]}")
        code = run.proc.wait(timeout=30)
        print(f"  parent exit code {code} after {time.time() - t:.2f} s")
        s.close()
        time.sleep(0.5)
        run.dump()
    finally:
        run.stop()

    print("\n=== 3. a worker is SIGKILLed, then one is SIGTERMed on its own")
    run = Run("probeapp:app")
    try:
        run.wait_for("LIFESPAN startup", 2, 30)
        time.sleep(1)
        for sig in (signal.SIGKILL, signal.SIGTERM):
            workers = [k for k, c in children(run.proc.pid) if "spawn_main" in c]
            print(f"  workers={workers}; sending {sig.name} to {workers[0]}")
            os.kill(workers[0], sig)
            time.sleep(5)
            print("  workers now:", [k for k, c in children(run.proc.pid) if "spawn_main" in c])
        run.dump()
    finally:
        run.stop()

    print("\n=== 4. every worker fails its startup (FAIL_STARTUP=1), watch 12 s")
    run = Run("probeapp:app", FAIL_STARTUP="1")
    try:
        time.sleep(12)
        print("  parent still running:", run.proc.poll() is None, "| startup attempts:", sum("LIFESPAN startup" in x for x in run.lines))
        print("  distinct messages:", sorted({x.split("] ", 1)[1].split("[")[0][:90] for x in run.lines if "INFO" in x or "ERROR" in x})[:14])
        run.dump(14)
    finally:
        run.stop()

    print("\n=== 4b. real src.main:app with an unknown HOME_CELL, watch 20 s")
    run = Run("src.main:app", HOME_CELL="no-such-cell")
    try:
        time.sleep(20)
        print("  parent still running:", run.proc.poll() is None, "| refusals:", sum("startup_refused_unknown_cell" in x for x in run.lines))
        run.dump(8)
    finally:
        run.stop()

    print("\n=== 5. app object with workers=2")
    run = Run("-", "object")
    try:
        code = run.proc.wait(timeout=30)
        time.sleep(0.5)
        print("  exit code", code)
        run.dump()
    finally:
        run.stop()

    print("\n=== 6. keep-alive: idle 8 s then reuse")
    keepalive("string")
    keepalive("default_keepalive")


main()
