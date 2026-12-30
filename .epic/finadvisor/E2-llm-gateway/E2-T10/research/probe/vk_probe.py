"""Behaviour probe of valkey-py 6.2.0. Needs env PORT: a throwaway valkey with no password."""

import asyncio
import os
import random
import sys
import time

import valkey
from valkey.asyncio import Valkey
from valkey.asyncio.retry import Retry
from valkey.backoff import NoBackoff

PORT = int(os.environ["PORT"])
REAL = f"redis://127.0.0.1:{PORT}/0"


def build(url, t=0.05, **kw):
    return Valkey.from_url(
        url,
        socket_connect_timeout=0.05,
        socket_timeout=t,
        retry=Retry(NoBackoff(), 0),
        **kw,
    )


async def attempt(label, coro_fn):
    start = time.perf_counter()
    try:
        r = await coro_fn()
        out = f"OK {r!r}"
    except BaseException as e:  # probe: record everything
        mro = [c.__name__ for c in type(e).__mro__][:-1]
        out = f"RAISE {type(e).__module__}.{type(e).__name__} mro={mro} str={str(e)[:300]!r}"
    print(f"[{label}] {(time.perf_counter() - start) * 1000:.0f}ms {out}", flush=True)


class Fake:
    """Minimal RESP server. reply(args) -> (delay_s, bytes | None)."""

    def __init__(self, reply):
        self.reply, self.accepts, self.log = reply, 0, []

    async def handle(self, reader, writer):
        self.accepts += 1
        try:
            while True:
                line = await reader.readline()
                if not line:
                    break
                args = []
                for _ in range(int(line[1:])):
                    n = int((await reader.readline())[1:])
                    args.append((await reader.readexactly(n + 2))[:-2])
                self.log.append(b" ".join(args[:2]))
                delay, data = self.reply(args)
                await asyncio.sleep(delay)
                if data is not None:
                    writer.write(data)
                    await writer.drain()
        except Exception:
            pass
        finally:
            writer.close()

    async def __aenter__(self):
        self.srv = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.url = f"redis://127.0.0.1:{self.srv.sockets[0].getsockname()[1]}/0"
        return self

    async def __aexit__(self, *a):
        self.srv.close()


def bulk(b):
    return b"$%d\r\n%s\r\n" % (len(b), b)


def echo(slow=0.0):
    def reply(a):
        if a[0] == b"GET":
            return (slow if a[1].startswith(b"slow") else 0), bulk(b"v:" + a[1])
        return 0, b"+OK\r\n"

    return reply


async def main():
    print("python", sys.version, "valkey", valkey.__version__)
    admin = Valkey.from_url(REAL, socket_timeout=5)
    await admin.flushall()

    print("--- A config")
    c = build(REAL)
    conn = c.connection_pool.make_connection()
    print("kwargs", c.connection_pool.connection_kwargs)
    print("retries", conn.retry._retries, "retry_on_error", conn.retry_on_error, "retry_on_timeout", conn.retry_on_timeout, "hc", conn.health_check_interval, "st", conn.socket_timeout, "ct", conn.socket_connect_timeout, "decode", conn.encoder.decode_responses, "max", c.connection_pool.max_connections)
    d = Valkey.from_url(REAL).connection_pool.make_connection()
    print("DEFAULTS retries", d.retry._retries, "retry_on_error", d.retry_on_error, "retry_on_timeout", d.retry_on_timeout, "st", d.socket_timeout, "ct", d.socket_connect_timeout, "hc", d.health_check_interval)
    urls = ["redis://h/0", "rediss://u:secretpw@h:6379/0", "valkey://h", "http://x:secretpw@h",
            "redis://h/0?socket_timeout=9", "redis://u:secretpw@h:notaport/0", "redis://h/abc",
            "redis://[::1/0", "redis://u:secretpw@[bad/0"]
    for u in urls:
        try:
            cl = build(u)
            cn = cl.connection_pool.make_connection()
            extra = ""
            if "rediss" in u:
                ctx = cn.ssl_context.get()
                extra = f" check_hostname={ctx.check_hostname} verify_mode={ctx.verify_mode!r}"
            print(u, "->", type(cn).__name__, "st", cn.socket_timeout, repr(cl), extra)
        except Exception as e:
            print(u, "-> RAISE", type(e).__name__, e)
    cl = build("rediss://h/0", ssl_check_hostname=True)
    print("rediss check_hostname kw ->", cl.connection_pool.make_connection().ssl_context.get().check_hostname)
    bad = build(REAL, ssl_check_hostname=True)
    await attempt("A ssl kw on redis://", lambda: bad.get("k"))
    print("A in_use after TypeError", len(bad.connection_pool._in_use_connections))

    print("--- B build opens nothing")
    async with Fake(echo()) as f:
        x = build(f.url)
        await asyncio.sleep(0.05)
        print("accepts after build", f.accepts)
        await x.get("k")
        print("accepts after get", f.accepts, "handshake", f.log)
        await x.aclose()
        await attempt("N get after aclose", lambda: x.get("k"))
        print("accepts after reuse", f.accepts)

    print("--- C-G connect/read")
    await attempt("C refused", lambda: build("redis://u:secretpw@127.0.0.1:1/0").get("fa:secretkey"))
    await attempt("C refused localhost", lambda: build("redis://localhost:1/0").get("k"))
    await attempt("D dns", lambda: build("redis://u:secretpw@nonexistent.invalid:6379/0").get("k"))
    await attempt("E blackhole", lambda: build("redis://10.255.255.1:6379/0").get("k"))
    async with Fake(lambda a: (0, None)) as f:
        await attempt("F silent", lambda: build(f.url).get("k"))
        await asyncio.sleep(0.2)
        print("accepts", f.accepts, f.log)
    async with Fake(lambda a: (0.04, bulk(b"v") if a[0] == b"GET" else b"+OK\r\n")) as f:
        await attempt("G slow handshake 40ms each", lambda: build(f.url.replace("//", "//u:pw@")).get("k"))
        print(f.log)
    async with Fake(lambda a: (0.3, b"+OK\r\n")) as f:
        await attempt("G 300ms handshake replies, long client 1s", lambda: build(f.url.replace("//", "//u:pw@"), t=1.0).set("k", "v"))

    print("--- H-K server errors")

    def loading(a):
        if a[0] == b"GET":
            return 0, b"-LOADING Valkey is loading the dataset in memory\r\n"
        return 0, b"+OK\r\n"

    async with Fake(loading) as f:
        await attempt("H loading", lambda: build(f.url).get("k"))
    cur = (await admin.config_get("maxmemory"))["maxmemory"]
    await admin.config_set("maxmemory", "1mb")
    await admin.config_set("maxmemory-policy", "noeviction")
    await attempt("I oom", lambda: build(REAL, t=1).set("fa:secretkey", "secretvalue" * 100000))
    await admin.config_set("maxmemory", cur)
    await admin.execute_command("ACL", "SETUSER", "lim", "on", ">limpw", "~other:*", "+get")
    lim = f"redis://lim:limpw@127.0.0.1:{PORT}/0"
    await attempt("I noperm key", lambda: build(lim, t=1).get("fa:secretkey"))
    await attempt("I noperm cmd", lambda: build(lim, t=1).set("other:secretkey", "secretvalue"))
    await attempt("I wrongpass", lambda: build(f"redis://lim:secretpw@127.0.0.1:{PORT}/0", t=1).get("k"))
    await attempt("J unknown cmd", lambda: build(REAL, t=1).execute_command("NOSUCH", "fa:secretkey", "secretvalue"))
    await admin.lpush("fa:list", "x")
    await attempt("J wrongtype", lambda: build(REAL, t=1).get("fa:list"))

    async def pipe():
        async with build(REAL, t=1).pipeline(transaction=False) as p:
            p.set("fa:secretkey", "secretvalue")
            p.incr("fa:list")
            return await p.execute()

    await attempt("K pipeline error text", pipe)

    print("--- L decode")
    await admin.set("bin", b"\xff\xfe")
    await attempt("L decode_responses=True non-utf8", lambda: build(REAL, t=1, decode_responses=True).get("bin"))
    await attempt("L default non-utf8", lambda: build(REAL, t=1).get("bin"))
    await attempt("L encode surrogate", lambda: build(REAL, t=1).set("k", "\udcff"))
    await attempt("L bool value", lambda: build(REAL, t=1).set("k", True))

    print("--- M late replies")
    async with Fake(echo(slow=0.15)) as f:
        x = build(f.url)
        await attempt("M timeout", lambda: x.get("slow:tenantA"))
        await asyncio.sleep(0.25)
        await attempt("M next", lambda: x.get("tenantB"))
        print("accepts", f.accepts)
        y = build(f.url, t=1)
        await y.get("warm")
        task = asyncio.create_task(y.get("slow:tenantA"))
        await asyncio.sleep(0.05)
        task.cancel()
        await attempt("M cancelled", lambda: task)
        await asyncio.sleep(0.25)
        await attempt("M next after cancel", lambda: y.get("tenantB"))
        pool = y.connection_pool
        print("idle", len(pool._available_connections), "in use", len(pool._in_use_connections))
    print("M stress against real server: random cancel")
    for i in range(200):
        await admin.set(f"s:{i}", f"val:{i}")
    s = build(REAL, t=1)
    wrong = done = failed = 0

    async def one(n):
        nonlocal wrong, done, failed
        i = n % 200
        try:
            async with asyncio.timeout(random.random() * 0.02):
                v = await s.get(f"s:{i}")
        except (TimeoutError, valkey.exceptions.ValkeyError):
            failed += 1
            return
        done += 1
        wrong += v != f"val:{i}".encode()

    for _ in range(20):
        await asyncio.gather(*(one(random.randrange(10000)) for _ in range(200)))
    print(f"stress done={done} failed={failed} wrong={wrong} in_use={len(s.connection_pool._in_use_connections)}")
    bad_n = 0
    for i in range(200):
        bad_n += await s.get(f"s:{i}") != f"val:{i}".encode()
    print("after stress wrong", bad_n)

    print("--- O pool limit")
    one_c = build(REAL, t=1, max_connections=1)
    res = await asyncio.gather(one_c.get("a"), one_c.get("b"), return_exceptions=True)
    print([repr(r) for r in res])

    print("--- Q server closed the pooled connection")
    k = build(REAL, t=1)
    await k.set("k", "v")
    await admin.execute_command("CLIENT", "KILL", "TYPE", "normal", "SKIPME", "yes")
    await asyncio.sleep(0.05)
    await attempt("Q first get after kill", lambda: k.get("k"))
    await attempt("Q second get", lambda: k.get("k"))

    print("--- R types and xread")
    r = build(REAL, t=1)
    await attempt("R set", lambda: r.set("a", "1", ex=10))
    await attempt("R get", lambda: r.get("a"))
    await attempt("R missing", lambda: r.get("nope"))
    await attempt("R ttl", lambda: r.ttl("a"))
    await attempt("R incr", lambda: r.incr("ctr"))
    await attempt("R expire", lambda: r.expire("ctr", 120))
    await attempt("R xread block 200ms on 50ms client", lambda: build(REAL).xread({"st": "0"}, block=200))
    await attempt("R xread block 200ms on 1s client", lambda: r.xread({"st": "0"}, block=200))
    await attempt("R xread block == timeout", lambda: build(REAL, t=0.2).xread({"st": "0"}, block=200))


async def use(c):
    return await c.get("a")


asyncio.run(main())

print("--- P client reused on a second event loop")
shared = build(REAL, t=1)
for n in (1, 2, 3):
    try:
        print(n, "OK", asyncio.run(use(shared)))
    except BaseException as e:
        print(n, "RAISE", type(e).__name__, e)
