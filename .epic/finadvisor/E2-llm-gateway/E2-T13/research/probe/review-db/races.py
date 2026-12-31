from common import *
from datetime import timedelta
N=int(os.environ.get("N","300"))
AMT=Decimal("0.02")
async def jit(): await asyncio.sleep(random.random()*0.006)
async def later(coro):
    await jit(); return await coro
async def age(c,*turns): await c.execute("update budget_reservation set created_at=now()-interval '6 min' where turn_id=any($1::uuid[])",list(turns))
async def left(c,t): return await c.fetchval("select count(*) from budget_reservation where tenant_id=$1",t)
async def estimates(c,turn): return await c.fetchval("select count(*) from llm_ledger where turn_id=$1 and estimated",turn)
async def calls(s,t,turn,month=None):
    await asyncio.gather(*(s.call(t,turn,month,kind=random.choice(["ok","ok","timeout"])) for _ in range(random.randint(0,3))))
async def report(c,name,t,extra,*stores):
    for s in stores: await s.transport.drain(limit_s=10)
    print(f"{name}: rounds={N} {extra} open={await left(c,t)} diffs={await invariant(c,t)} {await health(c,*stores)}",flush=True)
async def main():
    c=await admin(); await c.execute(TRIG)
    s=Store(); s2=Store()
    # A reserve vs settle of the same turn
    t=await new_tenant(c); st=Counter()
    async def one():
        turn=uuid.uuid4()
        r,_=await asyncio.gather(later(s.budget.reserve(t,turn,AMT)),later(s.budget.settle(t,turn)))
        st["reserved" if r else "refused"]+=1
        if await c2(turn): st["open_after_race(settle ran first)"]+=1
        await s.budget.settle(t,turn)
    lock=asyncio.Lock()
    async def c2(turn):
        async with lock: return await c.fetchval("select 1 from budget_reservation where turn_id=$1",turn)
    for i in range(0,N,10): await asyncio.gather(*(one() for _ in range(10)))
    await report(c,"A reserve|settle",t,dict(st),s)
    # B two settles of one turn (same process, and a second process-like store with no entries)
    for label,other in (("B settle|settle same transport",s),("B2 settle|settle other transport",s2)):
        t=await new_tenant(c); st=Counter()
        async def one():
            turn=uuid.uuid4()
            assert await s.budget.reserve(t,turn,AMT)
            await calls(s,t,turn); await s.transport.drain(turn,limit_s=5)
            await asyncio.gather(later(s.budget.settle(t,turn)),later(other.budget.settle(t,turn)))
            s.transport.forget(turn)
        for i in range(0,N,10): await asyncio.gather(*(one() for _ in range(10)))
        dup=await c.fetchval("select count(*) from (select turn_id from llm_ledger where tenant_id=$1 and estimated group by 1 having count(*)>1) x",t)
        await report(c,label,t,f"turns_with_2_estimates={dup}",s,s2)
    # C dead-turn clean-up vs live settle of that turn
    t=await new_tenant(c); st=Counter()
    for i in range(N):
        turn=uuid.uuid4(); new=uuid.uuid4()
        assert await s.budget.reserve(t,turn,AMT); await calls(s,t,turn); await age(c,turn)
        store=random.choice([s,s2])
        await asyncio.gather(later(s.budget.settle(t,turn)),later(store.budget.reserve(t,new,AMT)))
        e=await estimates(c,turn); st[f"estimates={e}"]+=1
        tot=await c.fetchval("select coalesce(sum(cost_usd),0) from llm_ledger where turn_id=$1",turn)
        st["whole_amount(dead won)" if tot==AMT else "settle won(less)"]+=1
        assert await c.fetchval("select count(*) from budget_reservation where turn_id=$1",turn)==0
        await s.budget.settle(t,new)
    await report(c,"C dead|settle",t,dict(st),s,s2)
    # D top_up vs settle
    t=await new_tenant(c); st=Counter()
    async def one():
        turn=uuid.uuid4(); assert await s.budget.reserve(t,turn,AMT); await calls(s,t,turn)
        ok,_=await asyncio.gather(later(s.budget.top_up(t,turn,AMT)),later(s.budget.settle(t,turn))); st[f"top_up={ok}"]+=1
    for i in range(0,N,10): await asyncio.gather(*(one() for _ in range(10)))
    await report(c,"D top_up|settle",t,dict(st),s)
    # D2 top_up vs dead-turn clean-up
    t=await new_tenant(c); st=Counter()
    for i in range(N):
        turn=uuid.uuid4(); new=uuid.uuid4(); assert await s.budget.reserve(t,turn,AMT); await age(c,turn)
        ok,_=await asyncio.gather(later(s.budget.top_up(t,turn,AMT)),later(s2.budget.reserve(t,new,AMT)))
        tot=await c.fetchval("select coalesce(sum(cost_usd),0) from llm_ledger where turn_id=$1",turn)
        assert tot==(2*AMT if ok else AMT),(ok,tot); st[f"top_up={ok},estimate={tot:f}"]+=1
        await s.budget.settle(t,turn); await s.budget.settle(t,new)
    await report(c,"D2 top_up|dead",t,dict(st),s,s2)
    # D3 parallel reserve+top_up at a tight limit, some dead turns around
    t=await new_tenant(c,Decimal("0.1")); st=Counter()
    for i in range(N//3):
        turns=[uuid.uuid4() for _ in range(20)]
        async def one(turn):
            st2=(s,s2)[turn.int%2]
            if await later(st2.budget.reserve(t,turn,AMT)):
                st["ok"]+=1; st["top_up_%s"%await st2.budget.top_up(t,turn,Decimal("0.01"))]+=1
                u=await c3(); assert u<=Decimal("0.1"),u
            else: st["refused"]+=1
        async def c3():
            async with lock: return await c.fetchval("select coalesce(max(used_usd),0) from tenant_budget where tenant_id=$1",t)
        await asyncio.gather(*(one(x) for x in turns))
        await asyncio.gather(*(s.budget.settle(t,x) for x in turns))
    await report(c,"D3 20 parallel reserve+top_up at limit 0.1",t,dict(st),s,s2)
    # H last month's reservation closed while this month is reserved
    real=B.this_month; prev=(real()-timedelta(days=1)).replace(day=1)
    t=await new_tenant(c,Decimal(1000)); st=Counter()
    for i in range(N//2):
        a,b,d,new=(uuid.uuid4() for _ in range(4))
        B.this_month=lambda: prev
        try:
            for x in (a,b,d): assert await s.budget.reserve(t,x,AMT)
        finally: B.this_month=real
        for x in (a,b,d): await calls(s,t,x,prev)
        await age(c,d)
        await asyncio.gather(later(s.budget.settle(t,a)),later(s.budget.top_up(t,b,AMT)),later(s.budget.settle(t,b)),
            later(s.budget.reserve(t,new,AMT)),later(s2.budget.reserve(t,uuid.uuid4(),AMT)))
        assert await c.fetchval("select count(*) from budget_reservation where turn_id=any($1::uuid[])",[a,b,d])==0
        for r in await c.fetch("select turn_id from budget_reservation where tenant_id=$1",t): await s.budget.settle(t,r["turn_id"])
    wrong=await c.fetchval("select count(*) from llm_ledger where tenant_id=$1 and month not in ($2,$3)",t,prev,real())
    await report(c,"H last-month close|this-month reserve",t,f"rows_of_other_months={wrong}",s,s2)
    await s.close(); await s2.close()
asyncio.run(main())
