from common import *
from sqlalchemy import text
exec(open("cancel.py").read().split("async def main")[0].replace("from common import *",""))
async def main():
    s=Store()
    async def plain():
        async with s.sessions() as x, x.begin(): await x.execute(text("select 1"))
    for extra in (1,2):
        fails=[]; k=1
        while k<50:
            out,w=await run(plain(),{k,k+extra})
            await asyncio.sleep(0.05)
            for attempt in range(3):
                try: await plain(); break
                except Exception as e: fails.append((k,attempt,type(e).__name__))
            if not w.fired: break
            k+=1
        print(f"plain session (no budget code) second cancel +{extra}: points={k-1} next-call failures={fails}")
    await s.close()
asyncio.run(main())
