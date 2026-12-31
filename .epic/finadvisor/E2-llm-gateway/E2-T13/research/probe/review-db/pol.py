from common import *
from src.db.rls import EXPECTED_POLICIES
async def main():
    c=await admin()
    got={r[0] for r in await c.fetch("select tablename||'.'||policyname from pg_policies where schemaname='public'")}
    print("missing",sorted(EXPECTED_POLICIES-got),"extra",sorted(got-EXPECTED_POLICIES))
asyncio.run(main())
