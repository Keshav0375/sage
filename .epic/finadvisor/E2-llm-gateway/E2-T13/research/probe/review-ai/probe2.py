"""Abandoned stages: a top_up blocked on the month row past the turn deadline; an embed in flight
cancelled by a cache hit; a top_up that swallows the cancel (a driver behaviour, not observed)."""
import asyncio, sys
import probe
from probe import Env, FakeValkey, passages, turn, Stub, Spy


async def blocked_turn(env, name, plan, nth_top_up, deadline, ctrl=False):
    tenant = await env.tenant("100")
    hold = await env.admin.transaction().__aenter__() if False else None
    lock = await asyncio.wait_for(__import__("asyncpg").connect(
        host="127.0.0.1", port=28435, user="demo_user", password="demo-db-password",
        database="finadvisor_integration"), 5)
    real = Spy.top_up
    count = [0]
    tx = lock.transaction()

    async def top_up(self, t, turn_id, amount):
        count[0] += 1
        if count[0] == nth_top_up:
            await tx.start()
            await lock.execute("SELECT 1 FROM tenant_budget WHERE tenant_id=$1 FOR UPDATE", t)

            async def release():
                await asyncio.sleep(deadline + 0.3)
                await tx.rollback()

            self.release = asyncio.create_task(release())
        return await real(self, t, turn_id, amount)

    Spy.top_up = top_up
    try:
        kwargs = {"question": "\x01" * 16000, "docs": passages(15, 200)} if ctrl else {}
        await turn(env, name, plan, tenant=tenant, update={"turn_deadline_s": deadline}, **kwargs)
        await asyncio.sleep(0.5)
    finally:
        Spy.top_up = real
        await lock.close()


async def main():
    async with Env() as env:
        await blocked_turn(env, "rerank top_up blocked past the deadline", {}, 1, 0.5, ctrl=True)
        await blocked_turn(env, "answer top_up blocked past the deadline", {}, 1, 0.5)
        await blocked_turn(env, "retry top_up blocked past the deadline", {"answer": ["500", "ok"]}, 2, 0.5)

        vk, tenant, docs = FakeValkey(), await env.tenant("100"), passages()
        await turn(env, "fill", valkey=vk, tenant=tenant, docs=docs, quiet=True)
        vk.get_gate = asyncio.Event()

        async def open_gate():
            await asyncio.sleep(0.1)
            vk.get_gate.set()

        task = asyncio.create_task(open_gate())
        await turn(env, "cache hit while the embed is in flight", {"embeddings": ["hang"]},
                   valkey=vk, tenant=tenant, docs=docs, update={"embed_query_timeout_ms": 5000})
        await task

        # Stuck: the retry top_up commits, then eats the cancel and returns True after settle.
        real = Spy.top_up
        count = [0]

        async def stuck(self, t, turn_id, amount):
            count[0] += 1
            ok = await real(self, t, turn_id, amount)
            if count[0] == 2:
                end = asyncio.get_running_loop().time() + 2.0
                while (left := end - asyncio.get_running_loop().time()) > 0:
                    try:
                        await asyncio.sleep(left)
                    except asyncio.CancelledError:
                        pass
            return ok

        Spy.top_up = stuck
        await turn(env, "retry top_up swallows the cancel (hypothetical)", {"answer": ["500", "ok"]},
                   update={"turn_deadline_s": 0.5})
        Spy.top_up = real


asyncio.run(main())
