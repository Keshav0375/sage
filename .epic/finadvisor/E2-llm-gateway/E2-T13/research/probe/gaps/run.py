"""Runs the three probes. Every subprocess has a timeout that kills it. Output: stdout.

usage: <venv python> -B run.py [httpx|kong|frozen ...]   (none = all)
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
KONG = Path("/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13/kong")
IMAGE = "kong:3.9.5@sha256:f39e2df1b00f104c8c430f423e6753b669a901da7bb420803524dafdf6594683"
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}


def run(args: list[str], timeout: int, **kw):  # type: ignore[no-untyped-def]
    return subprocess.run(args, timeout=timeout, capture_output=True, text=True, **kw)


def show(args: list[str], timeout: int) -> None:
    try:
        done = run(args, timeout, env=ENV)
    except subprocess.TimeoutExpired:
        print(f"TIMEOUT after {timeout}s: {args[-4:]}", flush=True)
        return
    print(done.stdout, end="", flush=True)
    if done.returncode:
        print(f"EXIT {done.returncode}: {done.stderr[-2500:]}", flush=True)


def stop(name: str) -> None:
    run(["docker", "stop", "-t", "2", name], 45)


def kong(upstream: str, port: int) -> str:
    out = HERE / f"kong-{port}.yml"
    env = {
        "PATH": os.environ["PATH"],
        "OPENAI_API_KEY": "sk-probe",
        "KONG_LLM_API_KEY": "probe-key",
        "OPENAI_UPSTREAM_URL": upstream,
        "KONG_LLM_RATE_LIMIT_PER_MINUTE": "30",
    }
    done = run(["sh", str(KONG / "entrypoint.sh"), "render", str(out)], 30, env=env)
    if done.returncode:
        raise SystemExit(f"render failed: {done.stderr}")
    out.write_text(out.read_text().replace("65000", "3000"))
    out.chmod(0o644)
    name = f"t13-gap-kong-{port}"
    pairs = {
        "KONG_DATABASE": "off",
        "KONG_DECLARATIVE_CONFIG": "/probe/kong.yml",
        "KONG_PLUGINS": "bundled,langfuse-tracer",
        "KONG_PROXY_LISTEN": "0.0.0.0:8000",
        "KONG_ADMIN_LISTEN": "off",
        "FA_OPENAI_AUTH": "Bearer sk-probe",
    }
    args = ["docker", "run", "-d", "--rm", "--name", name, "-p", "127.0.0.1:18431:8000"]
    for key, value in pairs.items():
        args += ["-e", f"{key}={value}"]
    args += [
        "-v", f"{out}:/probe/kong.yml:ro",
        "-v", f"{KONG}/plugins/langfuse-tracer:/usr/local/share/lua/5.1/kong/plugins/langfuse-tracer:ro",
        IMAGE,
    ]
    done = run(args, 300)
    if done.returncode:
        raise SystemExit(f"kong run failed: {done.stderr}")
    for _ in range(40):
        probe = run(["curl", "-s", "-m", "2", "-o", "/dev/null", "-w", "%{http_code}",
                     "http://127.0.0.1:18431/none"], 5)
        if probe.stdout == "404":
            return name
        time.sleep(1)
    print(run(["docker", "logs", "--tail", "30", name], 30))
    raise SystemExit("kong not ready")


def probe_kong() -> None:
    log = (HERE / "stub.log").open("w")
    stub = subprocess.Popen([sys.executable, "-B", str(HERE / "stub.py")], stdout=log, stderr=log)
    client = [sys.executable, "-B", str(HERE / "kong_client.py")]
    name = None
    try:
        print("## upstream = stub provider")
        name = kong("http://host.docker.internal:18435", 18431)
        show([*client, "main"], 200)
        show([*client, "ratelimit"], 60)
        stop(name)
        print("## upstream = closed port (connection refused, nothing forwarded)")
        name = kong("http://host.docker.internal:18439", 18434)
        show([*client, "refused"], 60)
        stop(name)
        print("## upstream = name that does not resolve (nothing forwarded)")
        name = kong("http://t13-gap-nohost.invalid:80", 18436)
        show([*client, "no_dns"], 60)
    finally:
        if name:
            stop(name)
        stub.kill()
        log.close()
        print("## stub.log (requests that REACHED the upstream)")
        print((HERE / "stub.log").read_text())


def probe_frozen() -> None:
    name = "t13-gap-pg"
    done = run(["docker", "run", "-d", "--rm", "--name", name, "-e", "POSTGRES_PASSWORD=probe",
                "-p", "127.0.0.1:18432:5432", "pgvector/pgvector:0.8.5-pg17"], 300)
    if done.returncode:
        raise SystemExit(f"postgres run failed: {done.stderr}")
    try:
        for _ in range(60):
            if run(["docker", "exec", name, "pg_isready", "-h", "127.0.0.1", "-U", "postgres"], 15).returncode == 0:
                break
            time.sleep(1)
        for mode, cap, command_timeout in (
            ("pause", 0, 0), ("pause", 5, 0), ("pause", 0, 3), ("pause", 5, 3),
            ("lock", 0, 0), ("lock", 5, 0),
        ):
            show([sys.executable, "-B", str(HERE / "frozen.py"), mode, str(cap), str(command_timeout)], 130)
            run(["docker", "unpause", name], 30)
    finally:
        run(["docker", "unpause", name], 30)
        stop(name)


try:
    info = run(["docker", "info", "--format", "{{.ServerVersion}}"], 60)
    docker_ok = info.returncode == 0
except subprocess.TimeoutExpired:
    docker_ok = False
wanted = sys.argv[1:] or ["httpx", "kong", "frozen"]
if "httpx" in wanted:
    print("# httpx classes")
    show([sys.executable, "-B", str(HERE / "httpx_classes.py")], 60)
if not docker_ok:
    raise SystemExit("DOCKER_UNAVAILABLE")
if "kong" in wanted:
    print("# kong 3.9.5")
    probe_kong()
if "frozen" in wanted:
    print("# frozen database")
    probe_frozen()
left = run(["docker", "ps", "-a", "--filter", "name=t13-gap-", "--format", "{{.Names}}"], 45)
print(f"# leftover t13-gap- containers: {left.stdout.split()}")
