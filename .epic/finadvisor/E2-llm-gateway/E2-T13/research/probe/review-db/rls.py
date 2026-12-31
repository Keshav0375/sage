from common import *
from datetime import date
from src.db.rls import EVAL_TENANT_ID, PUBLIC_TENANT_ID
async def main():
    c=await admin()
    await c.execute(TRIG)
    A=await new_tenant(c); Bt=await new_tenant(c)
    await new_tenant(c,tid=EVAL_TENANT_ID,kind="eval"); await new_tenant(c,tid=PUBLIC_TENANT_ID,kind="public")
    m=this_month()
    for t in (Bt,PUBLIC_TENANT_ID,EVAL_TENANT_ID):
        await c.execute("insert into tenant_budget values($1,$2,1) on conflict do nothing",t,m)
        await c.execute("insert into budget_reservation(turn_id,tenant_id,month,amount_usd) values(gen_random_uuid(),$1,$2,1)",t,m)
    for role,own in (("fa_app",A),("fa_worker",A),("fa_eval",EVAL_TENANT_ID)):
        r=await asyncpg.connect(host="127.0.0.1",port=PORT,user=role,password=f"demo-{role[3:]}-password",database=DB)
        for victim,vn in ((Bt,"B"),(PUBLIC_TENANT_ID,"public")):
            # own setting, and (eval only) a spoofed setting naming the victim
            for scope in ([own,victim] if role=="fa_eval" else [own]):
                for tbl,ins in (("tenant_budget",f"insert into tenant_budget values('{victim}','2020-01-01',0)"),("budget_reservation",f"insert into budget_reservation(turn_id,tenant_id,month,amount_usd) values(gen_random_uuid(),'{victim}','2020-01-01',1)")):
                    for op,sql in (("select",f"select * from {tbl} where tenant_id='{victim}'"),("insert",ins),("update",f"update {tbl} set month=month where tenant_id='{victim}'"),("delete",f"delete from {tbl} where tenant_id='{victim}'")):
                        tr=r.transaction(); await tr.start()
                        await r.execute("select set_config('app.tenant_id',$1,true)",str(scope))
                        try: out=(f"rows={len(await r.fetch(sql))}" if op=="select" else await r.execute(sql))
                        except Exception as e: out=type(e).__name__+": "+str(e)[:60]
                        await tr.rollback()
                        print(role,"scope="+("victim" if scope==victim else "own"),vn,tbl,op,"->",out)
        for sql in ("select * from tenant_budget","select * from budget_reservation"):
            try: print(role,"UNSET",sql,"-> rows",len(await r.fetch(sql)))
            except Exception as e: print(role,"UNSET",sql,"->",type(e).__name__)
        for sql in ("update tenants set monthly_budget_usd=999","update llm_ledger set cost_usd=0","delete from llm_ledger","delete from tenant_budget"):
            tr=r.transaction(); await tr.start(); await r.execute("select set_config('app.tenant_id',$1,true)",str(own))
            try: out=await r.execute(sql)
            except Exception as e: out=type(e).__name__
            await tr.rollback(); print(role,sql,"->",out)
        await r.close()
    for role,t in (("fa_worker",A),("fa_eval",EVAL_TENANT_ID),("fa_app",A)):
        s=Store(role)
        turn=uuid.uuid4()
        res=await s.budget.reserve(t,turn,Decimal("0.02"))
        top=await s.budget.top_up(t,turn,Decimal("0.01"))
        await s.call(t,turn); await s.call(t,turn,kind="timeout")
        await s.budget.settle(t,turn)
        rows=await c.fetch("select estimated,cost_usd from llm_ledger where turn_id=$1",turn)
        left=await c.fetchval("select count(*) from budget_reservation where turn_id=$1",turn)
        # dead-turn path as this role
        d=uuid.uuid4(); await s.budget.reserve(t,d,Decimal("0.02"))
        await c.execute("update budget_reservation set created_at=now()-interval '6 min' where turn_id=$1",d)
        await s.budget.reserve(t,uuid.uuid4(),Decimal("0.02"))
        dead=await c.fetchval("select count(*) from budget_reservation where turn_id=$1",d)
        print(role,"reserve",res is not None,"top_up",top,"left",left,"ledger",[(r[0],str(r[1])) for r in rows],"dead_left",dead)
        await s.close()
    s=Store("fa_eval"); print("fa_eval reserve on firm tenant:",await s.budget.reserve(A,uuid.uuid4(),Decimal("0.02"))); await s.close()
asyncio.run(main())
