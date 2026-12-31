"""EXPLAIN (ANALYZE, BUFFERS) of the statements as fa_app under FORCE RLS.

usage: explain.py <label> <mode: before|after> [names...]
`before` runs the 0008 form (no deleted_at, steps, created_at). Each statement is PREPAREd, run
once to warm the cache, then explained; then again with plan_cache_mode = force_generic_plan.
Every transaction is rolled back.
"""

import asyncio
import hashlib
import os
import re
import sys
import uuid

import asyncpg
import queries as q

T = uuid.UUID("11111111-1111-1111-1111-111111111111")


def md5(value: str) -> uuid.UUID:
    return uuid.UUID(hashlib.md5(value.encode()).hexdigest())


HEAVY = md5("user1")
CONV = md5("conv25")  # user 1, 200 messages
TURN = md5("turn24")  # first turn of conv25
MSG_Q = "SELECT id FROM messages WHERE conversation_id = $1 AND role = 'assistant' ORDER BY id LIMIT 1"


def positional(sql: str, params: dict) -> tuple[str, list]:
    names: list[str] = []

    def sub(match: re.Match) -> str:
        name = match[1]
        if name not in names:
            names.append(name)
        return f"${names.index(name) + 1}"

    out = re.sub(r"(?<![:\w]):([a-z_]+)", sub, sql)
    return out, [params[n] for n in names]


def literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    return "'" + str(value) + "'"


def before(sql: str) -> str:
    sql = sql.replace("m.steps, m.created_at,", "")
    sql = sql.replace(" AND c.deleted_at IS NULL", "").replace(" AND deleted_at IS NULL", "")
    return sql


async def main() -> None:
    label, mode, *only = sys.argv[1:]
    port = int(os.environ["PROBE_PORT"])
    db = os.environ.get("PROBE_DB", "probe")
    admin = await asyncpg.connect(host="127.0.0.1", port=port, user="postgres", password="probe", database=db)
    msg = await admin.fetchval(MSG_Q, CONV)
    # cursor of the list: the 20th row of the heavy user
    cur = await admin.fetchrow(
        "SELECT updated_at, id FROM conversations WHERE user_id = $1 ORDER BY updated_at DESC, id DESC OFFSET 19 LIMIT 1",
        HEAVY,
    )
    after_msg = await admin.fetchval(
        "SELECT id FROM messages WHERE conversation_id = $1 ORDER BY id OFFSET 49 LIMIT 1", CONV
    )
    far, maxid, zero = "9999-12-31 00:00:00+00", uuid.UUID(int=2**128 - 1), uuid.UUID(int=0)
    cases = {
        "history": (q.HISTORY, {"t": T, "c": CONV}, HEAVY),
        "replay": (q.REPLAY, {"t": T, "turn": TURN}, HEAVY),
        "page_first": (q.PAGE, {"t": T, "c": CONV, "after": zero, "n": 51}, HEAVY),
        "page_next": (q.PAGE, {"t": T, "c": CONV, "after": after_msg, "n": 51}, HEAVY),
        "list_heavy_first": (q.LIST, {"t": T, "at": far, "id": maxid, "n": 21}, HEAVY),
        "list_heavy_next": (q.LIST, {"t": T, "at": cur["updated_at"].isoformat(), "id": cur["id"], "n": 21}, HEAVY),
        "list_typical": (q.LIST, {"t": T, "at": far, "id": maxid, "n": 21}, md5("user7")),
        "one": (q.ONE, {"t": T, "c": CONV}, HEAVY),
        "has_conversation": (q.HAS_CONVERSATION, {"t": T, "c": CONV}, HEAVY),
        "delete": (q.DELETE, {"t": T, "c": CONV}, HEAVY),
        "feedback_target": (q.FEEDBACK_TARGET, {"t": T, "m": msg}, HEAVY),
        "upsert": (q.UPSERT, {"t": T, "id": uuid.uuid4(), "m": msg, "u": HEAVY, "score": -1, "comment": "c"}, HEAVY),
        "display_name": (q.DISPLAY_NAME, {"t": T, "u": HEAVY}, HEAVY),
        "touch": (q.TOUCH, {"t": T, "c": CONV}, HEAVY),
    }
    if mode == "before":
        for name in ("delete", "upsert", "display_name"):
            cases.pop(name)
    app = await asyncpg.connect(
        host="127.0.0.1", port=port, user="fa_app", password=os.environ["APP_PASSWORD"], database=db,
        statement_cache_size=0,
    )
    for name, (sql, params, user) in cases.items():
        if only and name not in only:
            continue
        if mode == "before":
            sql = before(sql)
        statement, values = positional(sql, params)
        args = ", ".join(literal(v) for v in values)
        for plan_mode in ("force_custom_plan", "force_generic_plan"):
            tr = app.transaction()
            await tr.start()
            try:
                for key, value in (
                    ("app.tenant_id", str(T)), ("app.user_id", str(user)), ("app.role", "advisor"),
                    ("app.tier", "2"), ("app.jurisdictions", "US"), ("plan_cache_mode", plan_mode),
                ):
                    await app.execute("SELECT set_config($1, $2, true)", key, value)
                await app.execute("SET LOCAL statement_timeout = '120s'")
                await app.execute(f"PREPARE p AS {statement}")
                sp = app.transaction()
                await sp.start()
                await app.execute(f"EXECUTE p({args})")
                await sp.rollback()
                rows = await app.fetch(f"EXPLAIN (ANALYZE, BUFFERS) EXECUTE p({args})")
                print(f"===== {label} {name} {plan_mode} =====")
                print("\n".join(r[0] for r in rows))
            except Exception as exc:  # probe only
                print(f"===== {label} {name} {plan_mode} ERROR {type(exc).__name__}: {exc}")
            finally:
                await tr.rollback()
            try:
                await app.execute("DEALLOCATE p")
            except Exception:
                pass
    await app.close()
    await admin.close()


if __name__ == "__main__":
    asyncio.run(main())
