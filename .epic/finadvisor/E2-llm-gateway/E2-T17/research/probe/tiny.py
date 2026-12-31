"""Can a repo test prove the index use? PROBE_DB at head 0009, empty of rows for this tenant.

usage: tiny.py <conversations> <messages_per_conversation> <analyze:0|1> <seqscan:on|off>
Prints the index names of each plan as fa_app.
"""

import asyncio
import json
import os
import sys
import uuid

import asyncpg
import queries as q
from explain import positional


def nodes(plan: dict) -> list[str]:
    found = []
    if "Index Name" in plan:
        found.append(f"{plan['Node Type']}:{plan['Index Name']}")
    if plan["Node Type"] == "Seq Scan":
        found.append(f"Seq Scan:{plan['Relation Name']}")
    for child in plan.get("Plans", []):
        found += nodes(child)
    return found


async def main() -> None:
    conversations, per, analyze, seqscan = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] == "1", sys.argv[4]
    port, db = int(os.environ["PROBE_PORT"]), os.environ["PROBE_DB"]
    admin = await asyncpg.connect(host="127.0.0.1", port=port, user="postgres", password="probe", database=db)
    await admin.execute("TRUNCATE feedback, eval_scores, messages, turn_events, conversations")
    t, u = uuid.uuid4(), uuid.uuid4()
    await admin.execute("INSERT INTO tenants (id, slug, kind) VALUES ($1, $2, 'firm')", t, t.hex)
    await admin.execute(
        "INSERT INTO users (tenant_id, id, idp_sub, role, tier, jurisdictions) VALUES ($1,$2,'s','advisor',2,'{US}')", t, u
    )
    cids = [uuid.uuid4() for _ in range(conversations)]
    await admin.executemany(
        "INSERT INTO conversations (tenant_id, id, user_id) VALUES ($1,$2,$3)", [(t, c, u) for c in cids]
    )
    turn = uuid.uuid4()
    await admin.executemany(
        "INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status) VALUES ($1,$2,$3,$4,$5,'x','complete')",
        [(t, uuid.uuid4(), c, turn if (n == 0 and i < 2) else uuid.uuid4(), "user" if i % 2 == 0 else "assistant")
         for n, c in enumerate(cids) for i in range(per)],
    )
    await admin.execute(
        "INSERT INTO turn_events (tenant_id, turn_id, seq, user_id, event, data, expires_at) VALUES ($1,$2,0,$3,'turn','{\"status\":\"done\",\"events\":[]}',now())",
        t, turn, u,
    )
    if analyze:
        await admin.execute("ANALYZE")
    app = await asyncpg.connect(host="127.0.0.1", port=port, user="fa_app", password=os.environ["APP_PASSWORD"], database=db)
    far, maxid = "9999-12-31 00:00:00+00", uuid.UUID(int=2**128 - 1)
    cases = {
        "history": (q.HISTORY, {"t": t, "c": cids[0]}),
        "replay": (q.REPLAY, {"t": t, "turn": turn}),
        "page": (q.PAGE, {"t": t, "c": cids[0], "after": uuid.UUID(int=0), "n": 51}),
        "list": (q.LIST, {"t": t, "at": far, "id": maxid, "n": 21}),
    }
    print(f"--- conversations={conversations} per={per} analyze={analyze} seqscan={seqscan}")
    for name, (sql, params) in cases.items():
        statement, values = positional(sql, params)
        args = ", ".join(str(v) if isinstance(v, int) else f"'{v}'" for v in values)
        async with app.transaction():
            for key, value in (
                ("app.tenant_id", str(t)), ("app.user_id", str(u)), ("app.role", "advisor"),
                ("app.tier", "2"), ("app.jurisdictions", "US"), ("enable_seqscan", seqscan),
                ("plan_cache_mode", "force_generic_plan"),
            ):
                await app.execute("SELECT set_config($1, $2, true)", key, value)
            await app.execute(f"PREPARE p_{name} AS {statement}")
            raw = await app.fetchval(f"EXPLAIN (FORMAT JSON) EXECUTE p_{name}({args})")
        print(name, nodes(json.loads(raw)[0]["Plan"]))


asyncio.run(main())
