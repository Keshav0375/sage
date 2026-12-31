from common import *
from sqlalchemy import text
from src.llm_gateway import ledger_export as E
async def main():
    c=await admin()
    await c.execute("truncate llm_ledger, budget_reservation, tenant_budget")
    ts=[await new_tenant(c) for _ in range(20)]
    await c.execute("""insert into llm_ledger(id,provider,model,tokens_in,tokens_out,cost_usd,tenant_id,turn_id,month)
      select gen_random_uuid(),'openai','m',1,1,0.0001,($1::uuid[])[1+(g/4)%20],md5((g/4)::text)::uuid,(date_trunc('month',now())::date - ((g%6)||' month')::interval)::date from generate_series(0,199999) g""",ts)
    await c.execute("insert into budget_reservation(turn_id,tenant_id,month,amount_usd,created_at) select gen_random_uuid(),($1::uuid[])[1+g%20],date_trunc('month',now())::date,0.02,now()-(g||' sec')::interval from generate_series(1,400) g",ts)
    await c.execute("insert into tenant_budget select unnest($1::uuid[]),date_trunc('month',now())::date,8 on conflict do nothing",ts)
    await c.execute("analyze")
    t=str(ts[0]); turn=str(uuid.uuid5(uuid.NAMESPACE_OID,"x")); turn=str(await c.fetchval("select turn_id from llm_ledger where tenant_id=$1 limit 1",ts[0])); m=this_month()
    r=await asyncpg.connect(host="127.0.0.1",port=PORT,user="fa_app",password="demo-app-password",database=DB)
    lits={":amount":"0.02",":missing":"0.01",":turn":f"'{turn}'",":t":f"'{t}'",":m":f"'{m}'"}
    import re
    for name,q in (("settle SUM/_ESTIMATE",B._ESTIMATE),("_SETTLE",B._SETTLE),("_RECOMPUTE",B._RECOMPUTE),("_DEAD_TURNS",B._DEAD_TURNS),("_INSERT_RESERVATION",B._INSERT_RESERVATION),("export _TENANTS",E._TENANTS),("export _TENANT_ROWS",E._TENANT_ROWS),("export _SPENT",E._SPENT),("export NULL-tenant",E._NO_TENANT_ROWS)):
        sql=q.text
        for k in sorted(lits,key=len,reverse=True): sql=re.sub(k+r"\b",lits[k],sql)
        tr=r.transaction(); await tr.start(); await r.execute("select set_config('app.tenant_id',$1,true)",t)
        plan=[x[0] for x in await r.fetch("explain (analyze, buffers off) "+sql)]
        await tr.rollback()
        print("##",name); print("\n".join(l for l in plan if "Scan" in l or "Time" in l or "Rows Removed" in l))
asyncio.run(main())
