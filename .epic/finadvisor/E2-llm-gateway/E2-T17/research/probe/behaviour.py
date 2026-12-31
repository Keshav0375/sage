"""Behaviour of the candidate SQL as fa_app under FORCE RLS, on PROBE_DB=beh at head 0009."""

import asyncio
import os
import subprocess
import sys
import uuid
from datetime import UTC, datetime, timedelta

import asyncpg
import queries as q
from explain import positional

PORT = int(os.environ["PROBE_PORT"])
DB = os.environ.get("PROBE_DB", "beh")
FAR = datetime(9999, 12, 31, tzinfo=UTC)
MAXID = uuid.UUID(int=2**128 - 1)
ZERO = uuid.UUID(int=0)
T, T2 = uuid.uuid4(), uuid.uuid4()
A1, A2, B = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


def check(name: str, ok: bool, detail: object = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail != "" else ""))


async def connect(user: str, password: str) -> asyncpg.Connection:
    return await asyncpg.connect(host="127.0.0.1", port=PORT, user=user, password=password, database=DB)


async def app() -> asyncpg.Connection:
    return await connect("fa_app", os.environ["APP_PASSWORD"])


async def scope(conn, tenant, user) -> None:
    for key, value in (
        ("app.tenant_id", str(tenant)), ("app.user_id", str(user)), ("app.role", "advisor"),
        ("app.tier", "2"), ("app.jurisdictions", "US"),
    ):
        await conn.execute("SELECT set_config($1, $2, true)", key, value)


async def run(conn, sql, tenant, user, fetch="fetch", **params):
    statement, values = positional(sql, params)
    async with conn.transaction():
        await scope(conn, tenant, user)
        return await getattr(conn, fetch)(statement, *values)


async def walk(conn, user, size):
    """All list pages of `user`, cursor = (updated_at, id) of the last row shown."""
    at, cid, seen = FAR, MAXID, []
    while True:
        rows = await run(conn, q.LIST, T, user, t=T, at=at, id=cid, n=size + 1)
        seen += [r["id"] for r in rows[:size]]
        if len(rows) <= size:
            return seen
        at, cid = rows[size - 1]["updated_at"], rows[size - 1]["id"]


async def main() -> None:
    admin = await connect("postgres", "probe")
    db = await app()
    for t, slug in ((T, "t" + T.hex[:8]), (T2, "t" + T2.hex[:8])):
        await admin.execute("INSERT INTO tenants (id, slug, kind) VALUES ($1, $2, 'firm')", t, slug)
    for t, u in ((T, A1), (T, A2), (T2, B)):
        await admin.execute(
            "INSERT INTO users (tenant_id, id, idp_sub, role, tier, jurisdictions) VALUES ($1,$2,$3,'advisor',2,'{US}')",
            t, u, u.hex,
        )

    async def conversation(t, u, updated=None, title=None):
        cid = uuid.uuid4()
        await admin.execute(
            "INSERT INTO conversations (tenant_id, id, user_id, updated_at, title) VALUES ($1,$2,$3,COALESCE($4, now()),$5)",
            t, cid, u, updated, title,
        )
        return cid

    async def message(t, cid, role, content, mid=None, turn=None):
        sys.path.insert(0, os.getcwd())
        from src.ids import new_id, to_uuid

        mid = mid or to_uuid(new_id())
        await admin.execute(
            "INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status) VALUES ($1,$2,$3,$4,$5,$6,'complete')",
            t, mid, cid, turn or uuid.uuid4(), role, content,
        )
        return mid

    # --- cursor: 25 rows with one equal updated_at (microseconds kept) ---
    base = datetime(2026, 1, 1, 12, 0, 0, 123456, tzinfo=UTC)
    equal = [await conversation(T, A1, base) for _ in range(25)]
    micro = [await conversation(T, A1, base + timedelta(microseconds=i)) for i in (1, 2, 3)]
    everything = set(equal + micro)
    for size in (1, 3, 20):
        seen = await walk(db, A1, size)
        check(f"cursor size {size}: every row once", len(seen) == 28 and set(seen) == everything, len(seen))
    expected = [r["id"] for r in await admin.fetch(
        "SELECT id FROM conversations WHERE user_id=$1 ORDER BY updated_at DESC, id DESC", A1)]
    check("cursor order equals ORDER BY", await walk(db, A1, 3) == expected)
    # truncating the cursor to milliseconds loses or repeats rows
    at, cid, seen = FAR, MAXID, []
    for _ in range(60):
        rows = await run(db, q.LIST, T, A1, t=T, at=at, id=cid, n=2)
        if not rows:
            break
        seen.append(rows[0]["id"])
        at, cid = rows[0]["updated_at"], rows[0]["id"]
        at = at.replace(microsecond=at.microsecond // 1000 * 1000)
    check("a millisecond cursor would break it", set(seen) != everything or len(seen) != 28, f"{len(set(seen))} of 28 seen")

    # --- a turn moves a conversation between two page reads ---
    page1 = await run(db, q.LIST, T, A1, t=T, at=FAR, id=MAXID, n=21)
    shown = [r["id"] for r in page1[:20]]
    unread = [i for i in expected if i not in shown][0]
    read = shown[5]
    await run(db, q.TOUCH, T, A1, "execute", t=T, c=unread)
    await run(db, q.TOUCH, T, A1, "execute", t=T, c=read)
    rest = [r["id"] for r in await run(db, q.LIST, T, A1, t=T, at=page1[19]["updated_at"], id=page1[19]["id"], n=21)]
    check("moved unread row is skipped by this walk", unread not in rest)
    check("moved read row is not repeated", read not in rest)
    check("both are on a fresh page 1", {unread, read} <= set((await walk(db, A1, 20))[:2]))
    check("touch by another user changes 0 rows", await run(db, q.TOUCH, T, A2, "execute", t=T, c=read) == "UPDATE 0")

    # --- title ---
    c = await conversation(T, A1)
    check("no message: title is null", (await run(db, q.ONE, T, A1, "fetchrow", t=T, c=c))["title"] is None)
    turn = uuid.uuid4()
    long = "é" * 100
    q_id = await message(T, c, "user", long, turn=turn)
    a_id = await message(T, c, "assistant", "answer", turn=turn)
    title = (await run(db, q.ONE, T, A1, "fetchrow", t=T, c=c))["title"]
    check("title is 80 characters of the first user message", title == "é" * 80, len(title))

    # --- page order and cursor ---
    for i in range(3):
        tn = uuid.uuid4()
        await message(T, c, "user", f"q{i}", turn=tn)
        await message(T, c, "assistant", f"a{i}", turn=tn)
    after, got = ZERO, []
    while True:
        rows = await run(db, q.PAGE, T, A1, t=T, c=c, after=after, n=4)
        got += [r["content"][:2] for r in rows[:3]]
        if len(rows) <= 3:
            break
        after = rows[2]["id"]
    check("messages page walk: oldest first, question before answer", got == ["éé", "an", "q0", "a0", "q1", "a1", "q2", "a2"], got)

    # --- others ---
    for who, (t, u) in {"same tenant": (T, A2), "other tenant": (T2, B)}.items():
        check(f"{who}: list omits", c not in await walk_other(db, t, u))
        check(f"{who}: one is empty", await run(db, q.ONE, t, u, "fetchrow", t=t, c=c) is None)
        check(f"{who}: page is empty", await run(db, q.PAGE, t, u, t=t, c=c, after=ZERO, n=51) == [])
        check(f"{who}: delete returns no row", await run(db, q.DELETE, t, u, "fetchrow", t=t, c=c) is None)
        check(f"{who}: feedback target is empty", await run(db, q.FEEDBACK_TARGET, t, u, "fetchrow", t=t, m=a_id) is None)
        for label, author in (("own user_id", u), ("the victim's user_id", A1)):
            try:
                await run(db, q.UPSERT, t, u, "execute", t=t, id=uuid.uuid4(), m=a_id, u=author, score=1, comment=None)
                check(f"{who}: upsert with {label} refused", False)
            except asyncpg.PostgresError as exc:
                check(f"{who}: upsert with {label} refused", True, f"{exc.sqlstate} {exc}")
    check("others wrote nothing", await admin.fetchval("SELECT count(*) FROM feedback WHERE message_id=$1", a_id) == 0)
    check("others deleted nothing", await admin.fetchval("SELECT deleted_at FROM conversations WHERE id=$1", c) is None)

    # --- feedback ---
    check("target: own assistant message", await run(db, q.FEEDBACK_TARGET, T, A1, "fetchval", t=T, m=a_id) == 1)
    check("target: a user message is refused", await run(db, q.FEEDBACK_TARGET, T, A1, "fetchval", t=T, m=q_id) is None)
    for score, comment in ((1, "first"), (-1, "second")):
        await run(db, q.UPSERT, T, A1, "execute", t=T, id=uuid.uuid4(), m=a_id, u=A1, score=score, comment=comment)
    rows = await admin.fetch("SELECT score, comment FROM feedback WHERE message_id=$1", a_id)
    check("upsert twice: one row, last wins", [tuple(r) for r in rows] == [(-1, "second")], [tuple(r) for r in rows])
    page = await run(db, q.PAGE, T, A1, t=T, c=c, after=ZERO, n=51)
    check("page: feedback_score on the answer only", [r["feedback_score"] for r in page[:2]] == [None, -1] and len(page) == 8)

    # parallel: the second post waits on the first and updates it
    await admin.execute("DELETE FROM feedback WHERE message_id=$1", a_id)
    one, two = await app(), await app()
    statement, v1 = positional(q.UPSERT, dict(t=T, id=uuid.uuid4(), m=a_id, u=A1, score=1, comment="one"))
    _, v2 = positional(q.UPSERT, dict(t=T, id=uuid.uuid4(), m=a_id, u=A1, score=-1, comment="two"))
    tr1, tr2 = one.transaction(), two.transaction()
    await tr1.start()
    await tr2.start()
    await scope(one, T, A1)
    await scope(two, T, A1)
    await one.execute(statement, *v1)
    second = asyncio.create_task(two.execute(statement, *v2))
    await asyncio.sleep(0.5)
    check("parallel: second post blocks on the first", not second.done())
    await tr1.commit()
    await second
    await tr2.commit()
    rows = await admin.fetch("SELECT score, comment FROM feedback WHERE message_id=$1", a_id)
    check("parallel: one row", [tuple(r) for r in rows] == [(-1, "two")], [tuple(r) for r in rows])

    # --- soft delete ---
    count = await admin.fetchval("SELECT count(*) FROM messages WHERE conversation_id=$1", c)
    check("delete returns the id", await run(db, q.DELETE, T, A1, "fetchval", t=T, c=c) == c)
    check("second delete returns no row", await run(db, q.DELETE, T, A1, "fetchval", t=T, c=c) is None)
    check("deleted: list omits", c not in await walk(db, A1, 20))
    check("deleted: one is empty", await run(db, q.ONE, T, A1, "fetchrow", t=T, c=c) is None)
    check("deleted: has_conversation is empty", await run(db, q.HAS_CONVERSATION, T, A1, "fetchrow", t=T, c=c) is None)
    check("deleted: feedback target is empty", await run(db, q.FEEDBACK_TARGET, T, A1, "fetchval", t=T, m=a_id) is None)
    check("deleted: message rows stay", await admin.fetchval("SELECT count(*) FROM messages WHERE conversation_id=$1", c) == count)

    # --- display_name ---
    check("display_name null when not set", (await run(db, q.DISPLAY_NAME, T, A1, "fetchrow", t=T, u=A1))["display_name"] is None)
    await admin.execute("UPDATE users SET display_name='Ann' WHERE id=$1", A1)
    check("display_name read as fa_app", await run(db, q.DISPLAY_NAME, T, A1, "fetchval", t=T, u=A1) == "Ann")
    check("display_name of another user is hidden", await run(db, q.DISPLAY_NAME, T, A2, "fetchrow", t=T, u=A1) is None)

    # --- an old-image insert (no created_at, no steps) still works as fa_app ---
    c2 = await conversation(T, A1)
    async with db.transaction():
        await scope(db, T, A1)
        await db.execute(
            "INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status) VALUES ($1,$2,$3,$4,'user','x','complete')",
            T, uuid.uuid4(), c2, uuid.uuid4(),
        )
        tu = uuid.uuid4()
        for _ in range(2):
            await db.execute(
                "INSERT INTO messages (tenant_id, id, conversation_id, turn_id, role, content, status) VALUES ($1,$2,$3,$4,'user','x','complete')",
                T, uuid.uuid4(), c2, tu,
            )
    same = await admin.fetchval("SELECT count(DISTINCT created_at) FROM messages WHERE turn_id=$1", tu)
    check("two rows of one transaction share created_at", same == 1, same)

    # --- ids: two processes ---
    code = "import sys; from src.ids import new_id\nfor _ in range(20000): print(new_id())"
    procs = [subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True) for _ in range(2)]
    lists = [p.communicate()[0].split() for p in procs]
    from src.ids import to_uuid

    check("ids increase inside each process", all(l == sorted(l) and len(set(l)) == len(l) for l in lists))
    ids = lists[0] + lists[1]
    await admin.execute("CREATE TEMP TABLE ids (id uuid, s text)")
    await admin.executemany("INSERT INTO ids VALUES ($1, $2)", [(to_uuid(i), i) for i in ids])
    by_uuid = [r["s"] for r in await admin.fetch("SELECT s FROM ids ORDER BY id")]
    check("PostgreSQL uuid order equals ULID string order", by_uuid == sorted(ids))
    ms = lambda s: to_uuid(s).int >> 80
    check("merged order never goes back in milliseconds", all(ms(a) <= ms(b) for a, b in zip(by_uuid, by_uuid[1:])))
    owner = {i: n for n, l in enumerate(lists) for i in l}
    shared = {ms(i) for i in lists[0]} & {ms(i) for i in lists[1]}
    switches = sum(1 for a, b in zip(by_uuid, by_uuid[1:]) if owner[a] != owner[b] and ms(a) == ms(b))
    print(f"INFO milliseconds used by both processes: {len(shared)}; order switches inside one ms: {switches}")


async def walk_other(db, t, u):
    return [r["id"] for r in await run(db, q.LIST, t, u, t=t, at=FAR, id=MAXID, n=100)]


asyncio.run(main())
