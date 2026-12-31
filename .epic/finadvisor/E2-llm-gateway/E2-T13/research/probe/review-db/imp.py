from common import *
import boto3
from moto import mock_aws
from src.llm_gateway.ledger_export import export_ledger, import_ledger, reservation_row_id
AMT=Decimal("0.02")
async def main():
    os.environ.update(AWS_ACCESS_KEY_ID="x",AWS_SECRET_ACCESS_KEY="x",AWS_DEFAULT_REGION="us-east-1")
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket="probe-bucket")
        c=await admin(); await c.execute(TRIG); s=Store(); s2=Store()
        for variant in ("with calls in every turn","also turns with no ledger row"):
            await c.execute("truncate llm_ledger, budget_reservation, tenant_budget, probe_viol")
            ts=[await new_tenant(c,Decimal(1000)) for _ in range(3)]
            st=Counter(); stop=asyncio.Event()
            async def life():
                t=random.choice(ts); turn=uuid.uuid4()
                if not await s.budget.reserve(t,turn,AMT): st["refused"]+=1; return
                lo=1 if variant.startswith("with") else 0
                for _ in range(random.randint(lo,3)):
                    await s.call(t,turn,kind=random.choice(["ok","ok","timeout"]) if not variant.startswith("with") else "ok")
                    await asyncio.sleep(random.random()*0.02)
                if random.random()<0.5: await s.budget.top_up(t,turn,AMT)
                await s.budget.settle(t,turn); st["turns"]+=1
            async def turns():
                for _ in range(150): await asyncio.gather(*(life() for _ in range(6)))
                stop.set()
            async def loop():
                while not stop.is_set():
                    try:
                        await export_ledger(s2.sessions,s2.settings,"probe-bucket","k",this_month()); st["exports"]+=1
                        await asyncio.sleep(random.random()*0.05)
                        await import_ledger(s2.sessions,s2.settings,"probe-bucket","k"); st["imports"]+=1
                    except Exception as e: st["err "+type(e).__name__+str(e)[:80]]+=1
            await asyncio.gather(turns(),loop(),loop() if False else asyncio.sleep(0))
            await s.transport.drain(limit_s=10)
            ghosts=0; diffs=[]
            for t in ts:
                diffs+=await invariant(c,t)
                for r in await c.fetch("select id,turn_id from llm_ledger where tenant_id=$1 and model='estimated' and estimated",t):
                    if r["id"]==reservation_row_id(r["turn_id"]): ghosts+=1
            print(variant,dict(st),"imported_open_reservation_rows",ghosts,"open",await c.fetchval("select count(*) from budget_reservation"),"diffs",diffs,await health(c,s,s2),flush=True)
            # a second import of the same object changes nothing
            before=await c.fetch("select * from tenant_budget order by 1,2"); n=await c.fetchval("select count(*) from llm_ledger")
            await import_ledger(s2.sessions,s2.settings,"probe-bucket","k")
            a2=await c.fetch("select * from tenant_budget order by 1,2"); n2=await c.fetchval("select count(*) from llm_ledger")
            await import_ledger(s2.sessions,s2.settings,"probe-bucket","k")
            print(" after final import rows",n,"->",n2,"->",await c.fetchval("select count(*) from llm_ledger"),"used changed",before!=a2,"stable",a2==await c.fetch("select * from tenant_budget order by 1,2"))
        await s.close(); await s2.close()
asyncio.run(main())
