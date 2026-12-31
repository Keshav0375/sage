import asyncio, json, os, random, sys, uuid, logging
from collections import Counter
from decimal import Decimal, ROUND_CEILING
BACKEND="/Users/keshav/Projects/sage/context/.runtime/sde/worktrees/E2-T13/backend"
sys.path.insert(0,BACKEND)
import asyncpg, httpx, structlog
from pydantic import SecretStr
from src.config import Settings
from src.db.session import build_engine, dispose_engine
from src.llm_gateway import budget as B
from src.llm_gateway.budget import TenantBudget, this_month
from src.llm_gateway.meter import Ledger
from src.llm_gateway.transport import KongTransport

PORT=28433
DB=os.environ.get("PDB","fin")
structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL))
async def admin(db=DB):
    return await asyncpg.connect(host="127.0.0.1",port=PORT,user="demo_user",password="demo-db-password",database=db)
def settings(role="fa_app",db=DB,**kw):
    return Settings(_env_file=None).model_copy(update=dict(db_host="127.0.0.1",db_port=PORT,db_name=db,db_user=role,db_password=SecretStr(f"demo-{role[3:]}-password"),**kw))
MODE={"delay":0.004}
async def handler(req):
    await asyncio.sleep(random.random()*MODE["delay"])
    if b'"kind":"timeout"' in req.content: raise httpx.ReadTimeout("x",request=req)
    return httpx.Response(200,json={"usage":{"prompt_tokens":100,"completion_tokens":20}})
class Store:
    def __init__(s,role="fa_app",db=DB,**kw):
        s.settings=settings(role,db,**kw)
        s.sessions=build_engine(s.settings)
        s.http=httpx.AsyncClient(transport=httpx.MockTransport(handler))
        s.transport=KongTransport(s.settings,s.http,Ledger(s.sessions))
        s.budget=TenantBudget(s.sessions,s.transport)
    async def call(s,tenant,turn,month=None,kind="ok"):
        body={"model":s.settings.aux_model,"max_completion_tokens":50,"kind":kind}
        try: await s.transport.post_json("aux",body,5,tenant_id=tenant,turn_id=turn,month=month or this_month())
        except httpx.ReadTimeout: pass
    @property
    def checkedout(s): return s.sessions.kw["bind"].pool.checkedout()
    async def close(s):
        await s.transport.drain(limit_s=10); await s.http.aclose(); await dispose_engine(s.sessions)
def ceil6(v): return v.quantize(Decimal("0.000001"),rounding=ROUND_CEILING)
async def new_tenant(c,limit=Decimal(100),tid=None,kind="firm"):
    tid=tid or uuid.uuid4()
    await c.execute("INSERT INTO tenants (id,slug,kind) VALUES ($1,$2,$3) ON CONFLICT DO NOTHING",tid,tid.hex,kind)
    await c.execute("UPDATE tenants SET monthly_budget_usd=$2 WHERE id=$1",tid,limit)
    return tid
async def invariant(c,tenant,show=True):
    """used_usd vs (open amounts + per closed turn ceil6(sum ledger))."""
    exp=Counter()
    async with c.transaction(isolation="repeatable_read"):
        open_={r["turn_id"]:r for r in await c.fetch("SELECT * FROM budget_reservation WHERE tenant_id=$1",tenant)}
        rows=await c.fetch("SELECT coalesce(turn_id,id) t, month, sum(cost_usd) s FROM llm_ledger WHERE tenant_id=$1 GROUP BY 1,2",tenant)
        used={r["month"]:r["used_usd"] for r in await c.fetch("SELECT month,used_usd FROM tenant_budget WHERE tenant_id=$1",tenant)}
    for r in open_.values(): exp[r["month"]]+=r["amount_usd"]
    for r in rows:
        if r["t"] not in open_: exp[r["month"]]+=ceil6(r["s"])
    diffs=[(str(m),str(used.get(m,0)),str(exp.get(m,0))) for m in set(used)|set(exp) if used.get(m,Decimal(0))!=exp.get(m,Decimal(0))]
    if diffs and show:
        for r in await c.fetch("SELECT turn_id,month,estimated,model,cost_usd,ts FROM llm_ledger WHERE tenant_id=$1 ORDER BY ts DESC LIMIT 12",tenant): print("    row",dict(r))
    return diffs
async def health(c,*stores):
    await asyncio.sleep(0.05)
    idle=await c.fetchval("SELECT count(*) FROM pg_stat_activity WHERE datname=current_database() AND state LIKE 'idle in transaction%'")
    dead=await c.fetchval("SELECT deadlocks FROM pg_stat_database WHERE datname=current_database()")
    viol=await c.fetchval("SELECT count(*) FROM probe_viol")
    return f"idle_in_tx={idle} deadlocks={dead} limit_violations={viol} pool_checkedout={[s.checkedout for s in stores]}"
TRIG="""CREATE TABLE IF NOT EXISTS probe_viol(tenant_id uuid,month date,old numeric,new numeric);
CREATE OR REPLACE FUNCTION probe_f() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER AS $$ BEGIN
 IF NEW.used_usd > OLD.used_usd AND NEW.used_usd > (SELECT monthly_budget_usd FROM tenants WHERE id=NEW.tenant_id)
 THEN INSERT INTO probe_viol VALUES (NEW.tenant_id,NEW.month,OLD.used_usd,NEW.used_usd); END IF; RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER probe_t AFTER UPDATE ON tenant_budget FOR EACH ROW EXECUTE FUNCTION probe_f();"""
