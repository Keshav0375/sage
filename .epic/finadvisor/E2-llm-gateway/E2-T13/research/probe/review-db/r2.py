# round 2 (9f5e6bc): largest reply values through the shipped classes, role fa_app
import asyncio, uuid
from decimal import Decimal
import httpx
import common as C
C.PORT = 28441
from src.llm_gateway.budget import recompute, this_month
MAX = 2**31 - 1
USAGE = {}
async def handler(req):
    return httpx.Response(200, json={"usage": USAGE["u"]})
def usage(i, o, d=None):
    d = i if d is None else d
    return {"prompt_tokens": i, "completion_tokens": o,
            "prompt_tokens_details": {"cached_tokens": d, "cache_write_tokens": d}}
async def call(s, t, turn, model):
    await s.transport.post_json("answer", {"model": model, "max_completion_tokens": 50}, 5,
                                tenant_id=t, turn_id=turn, month=this_month())
    await s.transport.drain(limit_s=10)
async def state(c, t):
    r = [(x["tokens_in"], x["tokens_out"], str(x["cost_usd"]), x["estimated"]) for x in await c.fetch(
        "SELECT * FROM llm_ledger WHERE tenant_id=$1", t)]
    u = await c.fetchval("SELECT used_usd FROM tenant_budget WHERE tenant_id=$1", t)
    o = await c.fetchval("SELECT count(*) FROM budget_reservation WHERE tenant_id=$1", t)
    return f"rows={r} used_usd={u} open={o}"
async def attempt(name, coro):
    try: print(name, "ok", await coro or "")
    except Exception as e: print(name, "RAISED", type(e).__name__, str(e.__cause__ or getattr(e, "orig", e))[:120])
async def main():
    c = await C.admin()
    s = C.Store()
    await s.http.aclose()
    s.http = s.transport._http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    m = this_month()
    print(await c.fetchval("SHOW server_version"), "alembic", await c.fetchval("SELECT version_num FROM alembic_version"))
    for model in ("gpt-6.1-terra", "gpt-6.2-sol"):
        print("== largest call", model)
        t, turn = await C.new_tenant(c, Decimal(5)), uuid.uuid4()
        await s.budget.reserve(t, turn, Decimal("0.015"))
        USAGE["u"] = usage(MAX, MAX)
        await call(s, t, turn, model)
        await attempt("settle", s.budget.settle(t, turn)); print(" ", await state(c, t))
        await attempt("recompute", recompute(s.sessions, t, m)); print(" ", await state(c, t))
    for name, u in (("prompt_tokens=2^31", usage(MAX + 1, 1)), ("completion_tokens=2^31", usage(100, MAX + 1, 0))):
        print("==", name)
        t, turn = await C.new_tenant(c, Decimal(5)), uuid.uuid4()
        await s.budget.reserve(t, turn, Decimal("0.015"))
        USAGE["u"] = u
        await call(s, t, turn, "gpt-6.1-terra")
        print("  missing_usd", s.transport.missing_usd(turn))
        await attempt("settle", s.budget.settle(t, turn)); print(" ", await state(c, t))
        await attempt("recompute", recompute(s.sessions, t, m)); print(" ", await state(c, t))
    print("== largest estimate: reservation of the largest limit, append fails")
    top = Decimal("999999.999999")
    t, turn = await C.new_tenant(c, top), uuid.uuid4()
    await s.budget.reserve(t, turn, top)
    USAGE["u"] = usage(MAX + 1, 1)
    await call(s, t, turn, "gpt-6.1-terra")
    await attempt("settle", s.budget.settle(t, turn)); print(" ", await state(c, t))
    await attempt("recompute", recompute(s.sessions, t, m))
    for model, n in (("gpt-6.1-terra", 64), ("gpt-6.2-sol", 32)):
        print("== limit 5,", n, "turns open at once, one largest call each", model)
        t = await C.new_tenant(c, Decimal(5))
        turns = [uuid.uuid4() for _ in range(n)]
        for turn in turns:
            assert await s.budget.reserve(t, turn, Decimal("0.015"))
        USAGE["u"] = usage(MAX, MAX)
        for turn in turns:
            await call(s, t, turn, model)
        for i, turn in enumerate(turns, 1):
            try: await s.budget.settle(t, turn)
            except Exception as e: print("  settle", i, "RAISED", type(e).__name__, str(e.orig)[:90])
            if i == 1: print("  after settle 1, a new reserve:", await s.budget.reserve(t, uuid.uuid4(), Decimal("0.015")))
        print("  used_usd", await c.fetchval("SELECT used_usd FROM tenant_budget WHERE tenant_id=$1", t),
              "open", await c.fetchval("SELECT count(*) FROM budget_reservation WHERE tenant_id=$1", t))
        await attempt("  recompute", recompute(s.sessions, t, m))
    await s.close(); await c.close()
asyncio.run(main())
