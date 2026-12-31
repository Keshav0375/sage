from common import *
import multiprocessing as mp
AMT=Decimal("0.02")
async def worker(tenant,n,seed):
    random.seed(seed); s=Store(); st=Counter()
    async def life():
        turn=uuid.uuid4()
        if not await s.budget.reserve(tenant,turn,AMT): st["refused"]+=1; return
        st["ok"]+=1
        await asyncio.gather(*(s.call(tenant,turn,kind=random.choice(["ok","timeout"])) for _ in range(random.randint(0,2))))
        if random.random()<0.5: st[f"top_up={await s.budget.top_up(tenant,turn,Decimal('0.01'))}"]+=1
        if random.random()<0.1: st["abandoned"]+=1; return
        await s.budget.settle(tenant,turn)
    c=await admin()
    for i in range(n):
        await asyncio.gather(*(life() for _ in range(8)))
        if i%5==0: await c.execute("update budget_reservation set created_at=now()-interval '6 min' where turn_id in (select turn_id from budget_reservation where tenant_id=$1 and random()<0.3)",tenant)
    await s.close(); return dict(st)
def proc(a): return asyncio.run(worker(*a))
async def setup(lim):
    c=await admin(); await c.execute(TRIG); return await new_tenant(c,lim)
async def check(t):
    c=await admin()
    print("open",await c.fetchval("select count(*) from budget_reservation where tenant_id=$1",t),"diffs",await invariant(c,t),"used",await c.fetchval("select used_usd from tenant_budget where tenant_id=$1",t),
      "dup_estimates",await c.fetchval("select count(*) from (select turn_id from llm_ledger where tenant_id=$1 and estimated group by 1 having count(*)>1)x",t),await health(c))
if __name__=="__main__":
    for lim in (Decimal(100),Decimal("0.15")):
        t=asyncio.run(setup(lim))
        with mp.get_context("spawn").Pool(2) as p: out=p.map_async(proc,[(t,100,1),(t,100,2)]).get(400)
        print("limit",lim,"2 processes x 800 turns:",out); asyncio.run(check(t))
