"""40 ledger writes against a paused or locked Postgres, with and without a cap and command_timeout.

usage: frozen.py <pause|lock> <cap: 0 none> <command_timeout: 0 none>
"""

from __future__ import annotations

import asyncio
import collections
import subprocess
import sys
import time
from decimal import Decimal

sys.path.insert(
    0, "/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13/backend"
)

import asyncpg  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from src.llm_gateway.meter import Ledger  # noqa: E402

DSN = "postgresql://postgres:probe@127.0.0.1:18432/postgres"
DDL = """
DROP TABLE IF EXISTS llm_ledger, other;
CREATE TABLE llm_ledger (id uuid primary key, ts timestamptz not null default now(), provider text,
 model text, tokens_in bigint, tokens_out bigint, cost_usd numeric, request_id text,
 tenant_id uuid, turn_id uuid, month date not null, estimated boolean not null default false);
CREATE TABLE other (x int);
"""


def docker(*args: str) -> None:
    subprocess.run(["docker", *args], check=True, timeout=45, capture_output=True)


async def main(mode: str, cap: int, command_timeout: int) -> None:
    admin = await asyncpg.connect(DSN)
    await admin.execute(DDL)
    connect_args: dict = {"server_settings": {"statement_timeout": "30000"}}
    if command_timeout:
        connect_args["command_timeout"] = command_timeout
    engine = create_async_engine(
        DSN.replace("postgresql://", "postgresql+asyncpg://"),
        pool_size=5,
        max_overflow=10,
        hide_parameters=True,
        connect_args=connect_args,
    )
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    ledger = Ledger(sessions)
    slots = asyncio.Semaphore(cap) if cap else None

    async def warm() -> None:
        async with sessions() as session:
            await session.execute(text("select pg_sleep(0.2)"))

    await asyncio.gather(*(warm() for _ in range(5)))

    async def write() -> str:
        try:
            async with asyncio.timeout(5):
                if slots:
                    async with slots:
                        await ledger.append("openai", "gpt-6-luna", 1, 1, Decimal("0.1"), "r")
                else:
                    await ledger.append("openai", "gpt-6-luna", 1, 1, Decimal("0.1"), "r")
            return "ok"
        except BaseException as exc:
            return type(exc).__name__

    async def other_query() -> str:
        start = time.monotonic()

        async def run() -> None:
            async with sessions() as session:
                await session.execute(text("select count(*) from other"))

        task = asyncio.create_task(run())
        done, _ = await asyncio.wait({task}, timeout=3)
        task.cancel()
        word = "ok" if done and not task.exception() else "NOT answered in 3s"
        return f"{word} ({time.monotonic() - start:.2f}s)"

    print(f"== mode={mode} cap={cap} command_timeout={command_timeout}")
    locker = None
    if mode == "pause":
        docker("pause", "t13-gap-pg")
    else:
        locker = await asyncpg.connect(DSN)
        await locker.execute("BEGIN; LOCK TABLE llm_ledger IN ACCESS EXCLUSIVE MODE")
    paused = True
    try:
        start = time.monotonic()
        tasks = [asyncio.create_task(write()) for _ in range(40)]
        marks = (1, 7, 15, 25) if mode == "pause" else (1, 7)
        for mark in marks:
            await asyncio.sleep(mark - (time.monotonic() - start))
            done = collections.Counter(t.result() for t in tasks if t.done())
            print(f"  t={mark:>2}s checked_out={engine.pool.checkedout()} done={dict(done)}")
            if mode == "lock" and mark == 1:
                print(f"  other table query at t=1s: {await other_query()}")
        if mode == "pause":
            docker("unpause", "t13-gap-pg")
        else:
            await locker.execute("ROLLBACK")
        paused = False
        await asyncio.wait(tasks, timeout=40)
        done = collections.Counter(t.result() for t in tasks if t.done())
        stuck = sum(not t.done() for t in tasks)
        rows = await admin.fetchval("select count(*) from llm_ledger")
        print(
            f"  released: done={dict(done)} still_pending={stuck} rows={rows} "
            f"checked_out={engine.pool.checkedout()}"
        )
        print(f"  a new write after release: {await asyncio.wait_for(write(), 10)}")
    finally:
        if paused and mode == "pause":
            docker("unpause", "t13-gap-pg")


asyncio.run(asyncio.wait_for(main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])), 110))
