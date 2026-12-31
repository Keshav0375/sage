from common import *
import warnings, gc, logging as L
AMT=Decimal("0.02")
class Cancel:
    """Drive `coro` and cancel its own task at the yield points in `ks` (1-based)."""
    def __init__(s,coro,ks): s.coro,s.ks,s.n,s.fired=coro,ks,0,0
    def __await__(s):
        it=s.coro.__await__(); val=exc=None
        while True:
            try: y=it.send(val) if exc is None else it.throw(exc)
            except StopIteration as e: return e.value
            s.n+=1
            if s.n in s.ks: asyncio.current_task().cancel(); s.fired+=1
            try: val=yield y; exc=None
            except BaseException as e: exc=e
async def drive(w): return await w
async def run(coro,ks):
    w=Cancel(coro,ks); task=asyncio.create_task(drive(w))
    done,_=await asyncio.wait({task},timeout=20)
    if not done: return "HUNG",w
    if task.cancelled(): return "cancelled",w
    if task.exception(): return "raised "+type(task.exception()).__name__,w
    return f"returned {task.result()!r}"[:40],w
errors=Counter()
class H(L.Handler):
    def emit(s,r): errors[r.getMessage()[:110]]+=1
L.getLogger().addHandler(H()); L.getLogger().setLevel(L.ERROR)
async def main():
    c=await admin(); await c.execute(TRIG)
    s=Store(); MODE["delay"]=0
    async def idle():
        for _ in range(40):
            n=await c.fetchval("select count(*) from pg_stat_activity where datname=current_database() and state<>'idle' and pid<>pg_backend_pid()")
            if not n and not s.checkedout: return "ok"
            await asyncio.sleep(0.05)
        return f"STUCK active={n} checkedout={s.checkedout} "+str([(r[0],r[1][:60]) for r in await c.fetch("select state,query from pg_stat_activity where datname=current_database() and state<>'idle' and pid<>pg_backend_pid()")])
    async def tenant_with(method):
        t=await new_tenant(c); turn=uuid.uuid4(); extra=[]
        if method=="reserve+2dead":
            for _ in range(2):
                d=uuid.uuid4(); await s.budget.reserve(t,d,AMT); await s.call(t,d); extra.append(d)
            await s.transport.drain(limit_s=5)
            await c.execute("update budget_reservation set created_at=now()-interval '6 min' where tenant_id=$1",t)
            for d in extra: s.transport.forget(d)
        if method in ("top_up","settle"):
            assert await s.budget.reserve(t,turn,AMT); await s.call(t,turn); await s.call(t,turn,kind="timeout"); await s.transport.drain(limit_s=5)
        return t,turn
    for method in ("reserve","reserve+2dead","top_up","settle"):
        for extra in ((),(1,),(2,),(3,)):   # second cancel that many awaits after the first
            k=1; st=Counter(); bad=[]
            while k<400:
                for attempt in range(3):
                    try: t,turn=await tenant_with(method); break
                    except Exception as e: bad.append((k,'next setup failed',attempt,type(e).__name__))
                coro={"top_up":lambda:s.budget.top_up(t,turn,AMT),"settle":lambda:s.budget.settle(t,turn)}.get(method,lambda:s.budget.reserve(t,turn,AMT))()
                out,w=await run(coro,{k,*[k+e for e in extra]})
                h=await idle()
                res=await c.fetchrow("select amount_usd from budget_reservation where turn_id=$1",turn)
                st[(out, "no-row" if not res else f"open {res[0]:f}")]+=1
                if h!="ok": bad.append((k,h))
                d0=await invariant(c,t,show=False)
                if d0: bad.append((k,"after cancel",d0))
                for attempt in range(3):
                    try: await s.budget.settle(t,turn); break
                    except Exception as e: bad.append((k,'next call failed',attempt,type(e).__name__))
                if method=="reserve+2dead":   # the next reserve finishes what the cancelled one left
                    t2=uuid.uuid4(); r2=await s.budget.reserve(t,t2,AMT); await s.budget.settle(t,t2)
                    if r2 is None: bad.append((k,'next reserve refused'))
                n=await c.fetchval("select count(*) from budget_reservation where tenant_id=$1",t)
                d1=await invariant(c,t,show=False)
                if n or d1: bad.append((k,"after settle",n,d1))
                if not w.fired: break
                k+=1
            print(f"{method} second_cancel=+{extra}: cancel points={k-1} outcomes={dict(st)} bad={bad[:6]} n_bad={len(bad)}",flush=True)
    # the same with a real lock wait, cancelled while the statement is blocked in Postgres
    for method in ("reserve","top_up","settle"):
        t,turn=await tenant_with(method)
        if method=="reserve": await c.execute("insert into tenant_budget values($1,$2,0)",t,this_month())
        h=await admin(); tr=h.transaction(); await tr.start()
        await h.execute("select 1 from tenant_budget where tenant_id=$1 for update",t)
        task=asyncio.create_task({"reserve":lambda:s.budget.reserve(t,turn,AMT),"top_up":lambda:s.budget.top_up(t,turn,AMT),"settle":lambda:s.budget.settle(t,turn)}[method]())
        await asyncio.sleep(0.4)
        w=await c.fetchval("select count(*) from pg_stat_activity where wait_event_type='Lock' and datname=current_database()")
        task.cancel(); await asyncio.wait({task},timeout=10); await tr.rollback(); await h.close()
        hh=await idle(); d=await invariant(c,t)
        await s.budget.settle(t,turn)
        print(f"{method} cancelled in lock wait (waiters={w}): cancelled={task.cancelled()} state={hh} diffs={d} then settle diffs={await invariant(c,t)} open={await c.fetchval('select count(*) from budget_reservation where tenant_id=$1',t)}")
    gc.collect(); await asyncio.sleep(0.2)
    for i in range(50):
        t=await new_tenant(c); u=uuid.uuid4(); assert await s.budget.reserve(t,u,AMT); await s.budget.settle(t,u)
    print("50 more reserves ok;", await health(c,s)); print("log errors:",dict(errors))
    await s.close()
asyncio.run(main())
