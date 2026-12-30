"""Same library under uvloop (uvicorn[standard] default). Env PORT: throwaway valkey, no password."""

import asyncio
import os
import random
from collections import Counter

import uvloop
from valkey.asyncio import Valkey
from valkey.asyncio.retry import Retry
from valkey.backoff import NoBackoff

PORT = int(os.environ["PORT"])
REAL = f"redis://127.0.0.1:{PORT}/0"


def build(url, t=0.05, **kw):
    return Valkey.from_url(url, socket_connect_timeout=0.05, socket_timeout=t, retry=Retry(NoBackoff(), 0), **kw)


async def attempt(label, coro_fn):
    try:
        print(f"[{label}] OK {await coro_fn()!r}")
    except BaseException as e:
        print(f"[{label}] RAISE {type(e).__module__}.{type(e).__name__}: {str(e)[:300]!r}")


async def main():
    print("loop", type(asyncio.get_running_loop()))
    admin = build(REAL, t=5)
    for i in range(200):
        await admin.set(f"s:{i}", f"val:{i}")
    s = build(REAL, t=1)
    seen, wrong = Counter(), 0

    async def one(i):
        nonlocal wrong
        try:
            async with asyncio.timeout(random.random() * 0.02):
                v = await s.get(f"s:{i}")
        except BaseException as e:
            seen[type(e).__name__] += 1
            return
        seen["ok"] += 1
        wrong += v != f"val:{i}".encode()

    async def killer():
        for _ in range(100):
            await asyncio.sleep(0.005)
            try:
                await admin.execute_command("CLIENT", "KILL", "TYPE", "normal", "SKIPME", "yes")
            except Exception as e:
                seen["admin " + type(e).__name__] += 1

    async def load():
        for _ in range(40):
            await asyncio.gather(*(one(random.randrange(200)) for _ in range(200)))

    await asyncio.gather(load(), killer())
    print("stress with server-side kills and cancels", dict(seen), "wrong", wrong)

    k = build(REAL, t=1)
    await k.set("k", "v")
    await admin.execute_command("CLIENT", "KILL", "TYPE", "normal", "SKIPME", "yes")
    await attempt("kill then get, no sleep", lambda: k.get("k"))

    x = build(REAL, t=2)
    await x.ping()
    pending = asyncio.create_task(x.blpop("nothing", timeout=1))
    await asyncio.sleep(0.05)
    await admin.execute_command("CLIENT", "KILL", "TYPE", "normal", "SKIPME", "yes")
    await attempt("killed while waiting for reply", lambda: pending)

    y = build(REAL, t=2)
    await y.ping()
    try:
        await admin.execute_command("SHUTDOWN", "NOSAVE")
    except Exception as e:
        print("shutdown reply:", type(e).__name__)
    await asyncio.sleep(0.5)
    await attempt("pooled conn, server gone", lambda: y.get("k"))
    await attempt("again, server gone", lambda: y.get("k"))
    await attempt("aclose, server gone", lambda: y.aclose())


uvloop.run(main())

print("--- second event loop, uvloop")


async def use(c):
    return await c.ping()


dead = build("redis://127.0.0.1:1/0")
for n in (1, 2):
    try:
        print(n, "OK", uvloop.run(use(dead)))
    except BaseException as e:
        print(n, "RAISE", type(e).__name__, str(e)[:200])

print("--- URL with an unencoded special char in the password")
for u in [
    "redis://user:SECRETpart/rest@host:6379/0",
    "redis://user:SECRETpart#rest@host:6379/0",
    "redis://user:SECRETpart?rest@host:6379/0",
    "redis://user:SECRETpart@rest@host:6379/0",
    "http://user:SECRET@host",
]:
    try:
        c = build(u)
        kw = c.connection_pool.connection_kwargs
        print(u, "-> OK host", kw.get("host"), "user set", "username" in kw, "pw set", "password" in kw)
    except Exception as e:
        print(u, "-> RAISE", type(e).__name__, e)
