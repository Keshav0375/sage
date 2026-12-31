"""The merged (pre-T17) TurnStore and startup check on schema 0009, as fa_app. PROBE_DB=old."""

import asyncio
import os
import uuid

import asyncpg

from src.auth.principal import Principal
from src.chat_pipeline.sse import SseEvent
from src.chat_pipeline.store import SavedTurn, TurnStore
from src.config import Settings
from src.db.rls import assert_role_safe
from src.db.session import build_engine


async def main() -> None:
    admin = await asyncpg.connect(
        host="127.0.0.1", port=int(os.environ["PROBE_PORT"]), user="postgres", password="probe",
        database=os.environ["PROBE_DB"],
    )
    t, u = uuid.uuid4(), uuid.uuid4()
    await admin.execute("INSERT INTO tenants (id, slug, kind) VALUES ($1, $2, 'firm')", t, t.hex)
    await admin.execute(
        "INSERT INTO users (tenant_id, id, idp_sub, role, tier, jurisdictions) VALUES ($1,$2,'s','advisor',2,'{US}')", t, u
    )
    settings = Settings()
    db = build_engine(settings)
    async with db() as session:
        await assert_role_safe(session)
    print("PASS old code: startup role and policy check on 0009")
    store = TurnStore(db, settings)
    principal = Principal(t, u, "s", "advisor", 2, ("US",))
    turn, mid = uuid.uuid4(), uuid.uuid4()
    opened = await store.open_turn(principal, turn_id=turn, message_id=mid, conversation_id=None, request_hash="h")
    events = [SseEvent(1, "delta", {"sentence": 0, "text": "A."}), SseEvent(2, "done", {})]
    await store.save(
        principal,
        SavedTurn(turn, opened.conversation_id, uuid.uuid4(), mid, "complete", "q?", events, model="m"),
    )
    context = await store.context(principal, opened.conversation_id)
    replay = await store.replay(principal, turn, 0)
    print("PASS old code: save, history, replay on 0009", [m.content for m in context.history], replay and len(replay))
    row = await admin.fetchrow(
        "SELECT count(*), count(created_at) AS c, count(steps) AS s FROM messages WHERE tenant_id = $1", t
    )
    print("rows, with created_at, with steps:", tuple(row))
    moved = await admin.fetchval("SELECT updated_at > created_at FROM conversations WHERE tenant_id = $1", t)
    print("old code moves updated_at:", moved)


asyncio.run(main())
