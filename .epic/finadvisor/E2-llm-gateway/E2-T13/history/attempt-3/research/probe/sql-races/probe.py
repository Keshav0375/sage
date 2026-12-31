"""E2-T13 probe: the budget SQL under real races, as fa_app with FORCE RLS, on Postgres 17.

Run from the worktree's backend/ after `alembic upgrade head`: python probe.py <port>.
The SQL constants in the first block are the text proposed for budget.py and ledger_export.py.
"""

from __future__ import annotations

import asyncio
import logging
import random
import sys
import time
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from decimal import ROUND_CEILING, Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

# ---------------------------------------------------------------- proposed SQL
SCOPE = text("SELECT set_config('app.tenant_id', :t, true)")
LOCK_TURN = text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))")
ENSURE_MONTH = text(
    "INSERT INTO tenant_budget (tenant_id, month, used_usd) VALUES (:t, :m, 0) "
    "ON CONFLICT (tenant_id, month) DO NOTHING"
)
LOCK_MONTH = text("SELECT used_usd FROM tenant_budget WHERE tenant_id = :t AND month = :m FOR UPDATE")
INSERT_RESERVATION = text(
    """INSERT INTO budget_reservation (turn_id, tenant_id, month, amount_usd)
    SELECT CAST(:turn AS uuid), b.tenant_id, b.month, CAST(:amount AS numeric)
    FROM tenant_budget b JOIN tenants t ON t.id = b.tenant_id
    WHERE b.tenant_id = :t AND b.month = :m
        AND b.used_usd + CAST(:amount AS numeric) <= t.monthly_budget_usd
        AND NOT EXISTS (SELECT 1 FROM llm_ledger WHERE turn_id = CAST(:turn AS uuid))
    ON CONFLICT (turn_id) DO NOTHING
    RETURNING turn_id"""
)
CHARGE = text(
    "UPDATE tenant_budget SET used_usd = used_usd + CAST(:amount AS numeric) "
    "WHERE tenant_id = :t AND month = :m"
)
DEAD_TURNS = text(
    "SELECT turn_id FROM budget_reservation "
    "WHERE tenant_id = :t AND created_at < now() - interval '5 minutes' ORDER BY created_at"
)
MONTH_OF = text("SELECT month FROM budget_reservation WHERE turn_id = :turn AND tenant_id = :t")
CLOSE = text(
    "DELETE FROM budget_reservation WHERE turn_id = :turn AND tenant_id = :t RETURNING amount_usd"
)
ESTIMATE = text(
    """INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd,
        tenant_id, turn_id, month, estimated)
    SELECT gen_random_uuid(), 'openai', 'estimated', 0, 0,
        LEAST(CAST(:amount AS numeric) - s.cost, CAST(:missing AS numeric)),
        CAST(:t AS uuid), CAST(:turn AS uuid), CAST(:m AS date), true
    FROM (SELECT coalesce(sum(cost_usd), 0) AS cost FROM llm_ledger
          WHERE turn_id = :turn AND tenant_id = :t) s
    WHERE LEAST(CAST(:amount AS numeric) - s.cost, CAST(:missing AS numeric)) > 0"""
)
SETTLE = text(
    """UPDATE tenant_budget SET used_usd = used_usd - CAST(:amount AS numeric) + (
        SELECT ceil(coalesce(sum(cost_usd), 0) * 1000000) * 0.000001 FROM llm_ledger
        WHERE turn_id = :turn AND tenant_id = :t)
    WHERE tenant_id = :t AND month = :m"""
)
TOP_UP = text(
    """UPDATE budget_reservation r SET amount_usd = r.amount_usd + CAST(:amount AS numeric)
    FROM tenant_budget b JOIN tenants t ON t.id = b.tenant_id
    WHERE r.turn_id = :turn AND r.tenant_id = :t
        AND b.tenant_id = r.tenant_id AND b.month = r.month
        AND b.used_usd + CAST(:amount AS numeric) <= t.monthly_budget_usd
    RETURNING r.turn_id"""
)
IMPORT_OPEN_ROW = text(
    """INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd,
        tenant_id, turn_id, month, estimated)
    SELECT CAST(:id AS uuid), 'openai', 'estimated', 0, 0, CAST(:cost AS numeric),
        CAST(:t AS uuid), CAST(:turn AS uuid), CAST(:m AS date), true
    WHERE NOT EXISTS (SELECT 1 FROM budget_reservation WHERE turn_id = :turn AND tenant_id = :t)
        AND NOT EXISTS (SELECT 1 FROM llm_ledger WHERE turn_id = :turn)
    ON CONFLICT (id) DO NOTHING"""
)
RECOMPUTE = text(
    """UPDATE tenant_budget SET used_usd = (
        SELECT coalesce(sum(ceil(g.cost * 1000000)), 0) * 0.000001 FROM (
            SELECT sum(l.cost_usd) AS cost FROM llm_ledger l
            WHERE l.tenant_id = :t AND l.month = :m AND NOT EXISTS (
                SELECT 1 FROM budget_reservation r
                WHERE r.tenant_id = :t AND r.turn_id = l.turn_id)
            GROUP BY coalesce(l.turn_id, l.id)) g
    ) + (
        SELECT coalesce(sum(amount_usd), 0) FROM budget_reservation
        WHERE tenant_id = :t AND month = :m
    )
    WHERE tenant_id = :t AND month = :m"""
)
APPEND = text(
    "INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, tenant_id, "
    "turn_id, month, estimated) VALUES (:id, 'openai', 'm', 1, 1, :cost, :t, :turn, :m, false)"
)

MIN_AMOUNT = Decimal("0.015")


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)


# ---------------------------------------------------------------- operations
@asynccontextmanager
async def tx(S, tenant):
    async with S() as s, s.begin():
        await s.execute(SCOPE, {"t": str(tenant)})
        yield s


async def cleanup(S, t, lock=True):
    async with tx(S, t) as s:
        turns = (await s.execute(DEAD_TURNS, {"t": t})).scalars().all()
    for turn in turns:
        await close(S, t, turn, None, lock=lock)
    return len(turns)


async def reserve(S, t, turn, amount=MIN_AMOUNT, month=None, lock=True):
    await cleanup(S, t)
    m = month or THIS
    p = {"t": t, "m": m, "turn": turn, "amount": money(max(amount, MIN_AMOUNT))}
    async with tx(S, t) as s:
        if lock:
            await s.execute(LOCK_TURN, {"key": str(turn)})
        await s.execute(ENSURE_MONTH, p)
        await s.execute(LOCK_MONTH, p)
        if (await s.execute(INSERT_RESERVATION, p)).first() is None:
            return None
        await s.execute(CHARGE, p)
    return m


async def close(S, t, turn, missing=Decimal(0), lock=True, pause_before_commit=0.0):
    """Settle (missing = bound of what has no ledger row) and dead turn (missing = None: all)."""
    async with tx(S, t) as s:
        if lock:
            await s.execute(LOCK_TURN, {"key": str(turn)})
        p = {"t": t, "turn": turn}
        month = (await s.execute(MONTH_OF, p)).scalar_one_or_none()
        if month is None:
            return False
        p["m"] = month
        await s.execute(LOCK_MONTH, p)
        amount = (await s.execute(CLOSE, p)).scalar_one_or_none()
        if amount is None:
            return False
        p["amount"] = amount
        await s.execute(ESTIMATE, {**p, "missing": missing})
        await s.execute(SETTLE, p)
        if pause_before_commit:
            await asyncio.sleep(pause_before_commit)
    return True


async def top_up(S, t, turn, amount):
    p = {"t": t, "turn": turn, "amount": money(amount)}
    async with tx(S, t) as s:
        month = (await s.execute(MONTH_OF, p)).scalar_one_or_none()
        if month is None:
            return False
        p["m"] = month
        await s.execute(LOCK_MONTH, p)
        if (await s.execute(TOP_UP, p)).first() is None:
            return False
        await s.execute(CHARGE, p)
    return True


async def append(S, t, turn, m, cost):
    async with tx(S, t) as s:
        await s.execute(APPEND, {"id": uuid.uuid4(), "cost": cost, "t": t, "turn": turn, "m": m})


async def import_month(S, t, m, open_rows=(), rows=()):
    async with tx(S, t) as s:
        p = {"t": t, "m": m}
        await s.execute(ENSURE_MONTH, p)
        await s.execute(LOCK_MONTH, p)
        for turn, cost in open_rows:  # before the other rows: "known" means before this file
            await s.execute(IMPORT_OPEN_ROW, {**p, "id": uuid.uuid5(NS, str(turn)), "turn": turn, "cost": cost})
        for row_id, turn, cost in rows:
            await s.execute(
                text(str(APPEND) + " ON CONFLICT (id) DO NOTHING"),
                {"id": row_id, "cost": cost, "t": t, "turn": turn, "m": m},
            )
        await s.execute(RECOMPUTE, p)


# ---------------------------------------------------------------- harness
NS = uuid.UUID("11111111-1111-4111-8111-111111111111")
THIS = datetime.now(UTC).date().replace(day=1)
LAST = (THIS - timedelta(days=1)).replace(day=1)
RESULTS: list[tuple[str, bool]] = []
PORT = int(sys.argv[1])
ENGINES = []


def make(user, password, timeout_ms=30000, extra=None, **kw):
    engine = create_async_engine(
        f"postgresql+asyncpg://{user}:{password}@127.0.0.1:{PORT}/finadvisor_integration",
        pool_size=30,
        max_overflow=10,
        connect_args={"server_settings": {"statement_timeout": str(timeout_ms), **(extra or {})}},
        **kw,
    )
    ENGINES.append(engine)
    return async_sessionmaker(engine, expire_on_commit=False)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok)))
    print(f"{'PASS' if ok else 'FAIL'} | {name} | {detail}", flush=True)


async def q(sql, **p):
    async with ADMIN() as s, s.begin():
        r = await s.execute(text(sql), p)
        return r.all() if r.returns_rows else []


async def q1(sql, **p):
    rows = await q(sql, **p)
    return rows[0][0] if rows else None


async def tenant(limit="100"):
    t = uuid.uuid4()
    await q(
        "INSERT INTO tenants (id, slug, kind, monthly_budget_usd) VALUES (:i, :s, 'firm', :b)",
        i=t, s=str(t), b=Decimal(limit),
    )
    return t


async def used(t, m=None):
    return await q1("SELECT used_usd FROM tenant_budget WHERE tenant_id=:t AND month=:m", t=t, m=m or THIS)


async def nres(t):
    return await q1("SELECT count(*) FROM budget_reservation WHERE tenant_id=:t", t=t)


async def ledger(turn):
    return (await q("SELECT count(*), coalesce(sum(cost_usd),0), count(*) FILTER (WHERE estimated) "
                    "FROM llm_ledger WHERE turn_id=:u", u=turn))[0]


async def age(turn):
    await q("UPDATE budget_reservation SET created_at = now() - interval '6 minutes' WHERE turn_id=:u", u=turn)


async def busy_backends():
    return await q(
        "SELECT usename, state, wait_event_type, wait_event, left(query, 50) FROM pg_stat_activity "
        "WHERE usename = 'fa_app' AND state <> 'idle'"
    )


def state_of(exc):
    orig = getattr(exc, "orig", None)
    return getattr(orig, "sqlstate", None) or getattr(orig, "pgcode", None) or type(exc).__name__


DDL = [
    "ALTER TABLE tenants ADD COLUMN monthly_budget_usd numeric(12,6) NOT NULL DEFAULT 0",
    "GRANT SELECT (monthly_budget_usd) ON tenants TO fa_worker",
    """CREATE TABLE tenant_budget (tenant_id uuid NOT NULL REFERENCES tenants (id), month date NOT NULL,
        used_usd numeric(12,6) NOT NULL DEFAULT 0, PRIMARY KEY (tenant_id, month))""",
    """CREATE TABLE budget_reservation (turn_id uuid PRIMARY KEY,
        tenant_id uuid NOT NULL REFERENCES tenants (id), month date NOT NULL,
        amount_usd numeric(12,6) NOT NULL, created_at timestamptz NOT NULL DEFAULT now())""",
    *[
        s.format(t=t)
        for t in ("tenant_budget", "budget_reservation")
        for s in (
            "ALTER TABLE {t} OWNER TO fa_owner",
            "ALTER TABLE {t} ENABLE ROW LEVEL SECURITY",
            "ALTER TABLE {t} FORCE ROW LEVEL SECURITY",
            "CREATE POLICY {t}_tenant ON {t} FOR ALL TO fa_app, fa_worker, fa_eval "
            "USING (tenant_id = current_setting('app.tenant_id')::uuid) "
            "WITH CHECK (tenant_id = current_setting('app.tenant_id')::uuid)",
        )
    ],
    "GRANT SELECT, INSERT, UPDATE ON tenant_budget TO fa_app, fa_worker, fa_eval",
    "GRANT SELECT, INSERT, UPDATE, DELETE ON budget_reservation TO fa_app, fa_worker, fa_eval",
    "GRANT SELECT, INSERT ON llm_ledger TO fa_worker",
    "CREATE POLICY llm_ledger_read_worker ON llm_ledger FOR SELECT TO fa_worker USING (true)",
    "CREATE POLICY llm_ledger_insert_worker ON llm_ledger FOR INSERT TO fa_worker WITH CHECK (true)",
]
SLOW = [
    """CREATE FUNCTION probe_slow() RETURNS trigger LANGUAGE plpgsql AS $f$
    DECLARE s float := coalesce(nullif(current_setting('probe.sleep', true), ''), '0')::float;
    BEGIN
      IF s > 0 THEN
        IF current_setting('probe.hard', true) = '1' THEN
          BEGIN PERFORM pg_sleep(s); EXCEPTION WHEN query_canceled THEN NULL; END;
        ELSE PERFORM pg_sleep(s); END IF;
      END IF;
      RETURN NULL;
    END $f$""",
    """CREATE CONSTRAINT TRIGGER probe_slow AFTER INSERT OR DELETE ON budget_reservation
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION probe_slow()""",
]


# ---------------------------------------------------------------- scenarios
async def s_index():
    await q(
        """INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, tenant_id, turn_id, month)
        SELECT gen_random_uuid(), 'openai', 'm', 1, 1, 0.000123,
            md5('tenant' || (g % 5))::uuid, md5('turn' || (g / 4))::uuid, date_trunc('month', now())::date
        FROM generate_series(1, 500000) g"""
    )
    async with ADMIN.kw["bind"].execution_options(isolation_level="AUTOCOMMIT").connect() as c:
        await c.execute(text("VACUUM ANALYZE llm_ledger"))
    turn = await q1("SELECT md5('turn100')::uuid")
    t = await q1("SELECT md5('tenant0')::uuid")
    sql = ("EXPLAIN (ANALYZE, BUFFERS) SELECT coalesce(sum(cost_usd),0) FROM llm_ledger "
           "WHERE turn_id = :turn AND tenant_id = :t")

    async def explain(label):
        async with tx(APP, t) as s:
            plan = [r[0] for r in (await s.execute(text(sql), {"turn": turn, "t": t})).all()]
        print(f"--- SUM by turn_id, 500000 rows, {label}\n" + "\n".join(plan), flush=True)

    await explain("no index (first)")
    await explain("no index (warm)")
    started = time.perf_counter()
    await q("CREATE INDEX llm_ledger_turn_idx ON llm_ledger (turn_id)")
    print(f"CREATE INDEX took {time.perf_counter() - started:.3f}s", flush=True)
    await explain("with index")
    await explain("with index (warm)")
    print("index size", await q1("SELECT pg_size_pretty(pg_relation_size('llm_ledger_turn_idx'))"))
    async with tx(APP, t) as s:
        await s.execute(ENSURE_MONTH, {"t": t, "m": THIS}) if await q1(
            "SELECT 1 FROM tenants WHERE id=:t", t=t) else None
    await q("INSERT INTO tenants (id, slug, kind) VALUES (:t, 'idx', 'firm')", t=t)
    started = time.perf_counter()
    await import_month(APP, t, THIS)
    print(f"RECOMPUTE over 100000 ledger rows of one tenant-month: {time.perf_counter() - started:.3f}s")
    await q("TRUNCATE llm_ledger, budget_reservation, tenant_budget")


async def s_env():
    for name in ("server_version", "default_transaction_isolation", "client_connection_check_interval",
                 "deadlock_timeout"):
        print(name, "=", await q1(f"SHOW {name}"))
    async with tx(APP, await tenant()) as s:
        iso = (await s.execute(text("SHOW transaction_isolation"))).scalar()
        who = (await s.execute(text("SELECT current_user"))).scalar()
        stmt = (await s.execute(text("SHOW statement_timeout"))).scalar()
    check("app session", iso == "read committed" and who == "fa_app", f"{who} {iso} statement_timeout={stmt}")


async def s_on_conflict():
    a, b = await tenant(), await tenant()
    ins = text("INSERT INTO budget_reservation (turn_id, tenant_id, month, amount_usd) "
               "VALUES (:turn, :t, :m, 1) ON CONFLICT (turn_id) DO NOTHING RETURNING turn_id")

    async def second(t, turn):
        async with tx(APP, t) as s:
            return (await s.execute(ins, {"turn": turn, "t": t, "m": THIS})).first()

    for label, other, rollback in (("same tenant commit", a, False), ("same tenant rollback", a, True),
                                   ("OTHER tenant commit", b, False)):
        turn = uuid.uuid4()
        async with APP() as s:
            await s.begin()
            await s.execute(SCOPE, {"t": str(a)})
            await s.execute(ins, {"turn": turn, "t": a, "m": THIS})
            task = asyncio.create_task(second(other, turn))
            await asyncio.sleep(0.5)
            waited = not task.done()
            await (s.rollback() if rollback else s.commit())
        row = await task
        check(f"ON CONFLICT DO NOTHING waits for uncommitted row: {label}",
              waited and (row is not None) == rollback, f"waited={waited} inserted={row is not None}")
    async with APP() as s:
        await s.begin()
        t = await tenant()
        await s.execute(SCOPE, {"t": str(t)})
        await s.execute(ENSURE_MONTH, {"t": t, "m": THIS})

        async def other_month():
            async with tx(APP, t) as s2:
                await s2.execute(ENSURE_MONTH, {"t": t, "m": THIS})

        task = asyncio.create_task(other_month())
        await asyncio.sleep(0.5)
        waited = not task.done()
        await s.commit()
    await task
    check("ON CONFLICT DO NOTHING waits: tenant_budget row", waited, f"waited={waited}")


async def s_fk_rls():
    t = await tenant()
    for label, S in (("fa_app", APP), ("fa_worker", WORKER)):
        try:
            got = await reserve(S, t, uuid.uuid4())
            check(f"reserve with FK to tenants as {label}", got == THIS, str(got))
        except Exception as exc:
            check(f"reserve with FK to tenants as {label}", False, f"{state_of(exc)} {exc}"[:300])
    ghost = uuid.uuid4()
    try:
        async with tx(APP, ghost) as s:
            await s.execute(ENSURE_MONTH, {"t": ghost, "m": THIS})
        check("FK refuses unknown tenant as fa_app", False, "inserted")
    except Exception as exc:
        check("FK refuses unknown tenant as fa_app", state_of(exc) == "23503", state_of(exc))
    other = await tenant()
    async with tx(APP, other) as s:
        seen = (await s.execute(text("SELECT count(*) FROM budget_reservation WHERE tenant_id=:t"), {"t": t})).scalar()
    check("RLS hides another tenant's reservations", seen == 0, f"seen={seen}")
    try:
        async with tx(APP, other) as s:
            await s.execute(text("SELECT monthly_budget_usd FROM tenants WHERE id=:t FOR UPDATE"), {"t": other})
        check("fa_app cannot FOR UPDATE tenants", False, "locked")
    except Exception as exc:
        check("fa_app cannot FOR UPDATE tenants", state_of(exc) == "42501", state_of(exc))


async def s_parallel():
    bad = []
    for _ in range(20):
        t = await tenant("0.045")
        got = await asyncio.gather(*(reserve(APP, t, uuid.uuid4()) for _ in range(20)))
        row = (sum(g is not None for g in got), await used(t), await nres(t))
        if row != (3, Decimal("0.045000"), 3):
            bad.append(row)
    check("20 parallel reserves, room for 3 (x20)", not bad, f"bad={bad}")
    errors: dict[str, int] = {}
    t = await tenant("0.045")
    for r in await asyncio.gather(*(reserve(RR, t, uuid.uuid4()) for _ in range(20)), return_exceptions=True):
        key = "ok" if isinstance(r, type(THIS)) else "None" if r is None else state_of(r)
        errors[key] = errors.get(key, 0) + 1
    print(f"control REPEATABLE READ: {errors}, used={await used(t)}")


async def s_reserve_vs_settle():
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    await close(APP, t, turn)
    check("reserve commits BEFORE settle", (await used(t), await nres(t)) == (0, 0), f"{await used(t)} {await nres(t)}")
    for lock in (True, False):
        t = await tenant()
        turn = uuid.uuid4()
        task = asyncio.create_task(reserve(HARD, t, turn, lock=lock))
        await asyncio.sleep(0.4)
        started = time.perf_counter()
        settled = await close(APP, t, turn, lock=lock)
        waited = time.perf_counter() - started
        await task
        state = (await used(t), await nres(t))
        if lock:
            check("reserve commits DURING settle (turn lock)", settled and state == (0, 0),
                  f"settled={settled} waited={waited:.2f}s used,res={state}")
        else:
            check("control without turn lock orphans the reservation", not settled and state[1] == 1,
                  f"settled={settled} waited={waited:.2f}s used,res={state}")
    t = await tenant()
    turn = uuid.uuid4()
    await close(APP, t, turn)
    got = await reserve(APP, t, turn)
    check("reserve AFTER settle, turn never reserved and no ledger row: accepted as new", got == THIS, str(got))
    for label, S in (("commit lands", HARD), ("commit aborted", SOFT)):
        t = await tenant()
        turn = uuid.uuid4()
        task = asyncio.create_task(reserve(S, t, turn))
        await asyncio.sleep(0.4)
        task.cancel()  # never awaited, as store.bounded does
        started = time.perf_counter()
        settled = await close(APP, t, turn)
        waited = time.perf_counter() - started
        await asyncio.wait({task}, timeout=5)
        await asyncio.sleep(1.5)
        state = (await used(t) or 0, await nres(t))
        check(f"reserve cancelled during COMMIT then settle: {label}", state == (0, 0),
              f"settled={settled} waited={waited:.2f}s used,res={state} task_cancelled={task.cancelled()} "
              f"busy={await busy_backends()}")
    # cancelled while waiting for the month row
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, uuid.uuid4())
    async with tx(ADMIN, t) as s:
        await s.execute(LOCK_MONTH, {"t": t, "m": THIS})
        task = asyncio.create_task(reserve(APP, t, turn))
        await asyncio.sleep(0.4)
        task.cancel()
        await asyncio.sleep(0.5)
        busy = await busy_backends()
    await asyncio.sleep(0.5)
    await close(APP, t, turn)
    check("reserve cancelled while waiting for the month row", (await used(t), await nres(t)) == (Decimal("0.015"), 1),
          f"used={await used(t)} res={await nres(t)} busy_while_blocked={busy} busy_after={await busy_backends()}")


async def s_topup():
    bad, outcomes = [], {True: 0, False: 0}
    for i in range(100):
        t = await tenant()
        turn = uuid.uuid4()
        await reserve(APP, t, turn)
        await append(APP, t, turn, THIS, Decimal("0.002"))
        ops = [top_up(APP, t, turn, Decimal("0.01")), close(APP, t, turn)]
        if i % 2:
            ops.reverse()
        results = await asyncio.gather(*ops)
        outcomes[results[1] if i % 2 else results[0]] += 1
        state = (await used(t), await nres(t))
        if state != (Decimal("0.002"), 0):
            bad.append(state)
    check("top_up against settle (x100)", not bad, f"top_up outcomes={outcomes} bad={bad[:5]}")
    bad, outcomes = [], {True: 0, False: 0}
    for i in range(100):
        t = await tenant()
        turn = uuid.uuid4()
        await reserve(APP, t, turn)
        await age(turn)
        ops = [top_up(APP, t, turn, Decimal("0.01")), cleanup(APP, t)]
        if i % 2:
            ops.reverse()
        results = await asyncio.gather(*ops)
        ok = results[1] if i % 2 else results[0]
        outcomes[ok] += 1
        want = Decimal("0.025") if ok else Decimal("0.015")
        state = (await used(t), await nres(t), (await ledger(turn))[1])
        if state != (want, 0, want):
            bad.append((ok, state))
    check("top_up against dead-turn clean-up (x100)", not bad, f"top_up outcomes={outcomes} bad={bad[:5]}")
    t = await tenant("0.02")
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    got = await top_up(APP, t, turn, Decimal("0.01"))
    check("top_up over the limit changes nothing", not got and await used(t) == Decimal("0.015"), f"{got} {await used(t)}")


async def s_double():
    for label, dead in (("two clean-ups of one dead turn", True), ("settle twice in parallel", False)):
        bad = []
        for _ in range(100):
            t = await tenant()
            turn = uuid.uuid4()
            await reserve(APP, t, turn)
            await append(APP, t, turn, THIS, Decimal("0.001"))
            if dead:
                await age(turn)
                await asyncio.gather(cleanup(APP, t), cleanup(APP, t))
                want = (Decimal("0.015"), 0, (2, Decimal("0.015"), 1))
            else:
                await asyncio.gather(close(APP, t, turn), close(APP, t, turn))
                want = (Decimal("0.001"), 0, (1, Decimal("0.001"), 0))
            state = (await used(t), await nres(t), tuple(await ledger(turn)))
            if state != want:
                bad.append(state)
        check(f"{label} (x100)", not bad, f"bad={bad[:3]}")
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    await age(turn)
    await cleanup(APP, t)
    late = await close(APP, t, turn)
    check("late settle of a dead turn changes nothing", not late and await used(t) == Decimal("0.015"), f"{late} {await used(t)}")


async def s_settle_cancel():
    async def setup():
        t = await tenant()
        turn = uuid.uuid4()
        await reserve(APP, t, turn)
        await append(APP, t, turn, THIS, Decimal("0.004"))
        return t, turn

    async def state(t, turn):
        return (await used(t), await nres(t), (await ledger(turn))[0])

    open_state = (Decimal("0.015"), 1, 1)
    t, turn = await setup()
    async with tx(ADMIN, t) as s:
        await s.execute(LOCK_MONTH, {"t": t, "m": THIS})
        task = asyncio.create_task(close(APP, t, turn))
        await asyncio.sleep(0.4)
        task.cancel()
        await asyncio.sleep(0.5)
        busy = await busy_backends()
    await asyncio.sleep(0.5)
    before = await state(t, turn)
    await close(APP, t, turn)
    check("settle cancelled while waiting for the month row", before == open_state and await state(t, turn) == (Decimal("0.004"), 0, 1),
          f"before_retry={before} after={await state(t, turn)} busy_while_blocked={busy} busy_after={await busy_backends()}")
    t, turn = await setup()
    task = asyncio.create_task(close(APP, t, turn, None, pause_before_commit=3))
    await asyncio.sleep(0.5)
    task.cancel()
    await asyncio.sleep(0.5)
    before = await state(t, turn)
    busy = await busy_backends()
    await close(APP, t, turn, None)
    check("settle cancelled BEFORE COMMIT (idle in transaction)", before == open_state and await state(t, turn) == (Decimal("0.015"), 0, 2),
          f"before_retry={before} after={await state(t, turn)} busy_after_cancel={busy}")
    for label, S, want in (("commit lands", HARD, (Decimal("0.004"), 0, 1)), ("commit aborted", SOFT, open_state)):
        t, turn = await setup()
        task = asyncio.create_task(close(S, t, turn))
        await asyncio.sleep(0.4)
        task.cancel()
        started = time.perf_counter()
        second = await close(APP, t, turn)
        waited = time.perf_counter() - started
        await asyncio.wait({task}, timeout=5)
        await asyncio.sleep(1.5)
        final = await state(t, turn)
        check(f"settle cancelled during COMMIT, then settle again: {label}", final == (Decimal("0.004"), 0, 1),
              f"second_settled={second} waited={waited:.2f}s final={final} task_cancelled={task.cancelled()} busy={await busy_backends()}")


async def s_import():
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    rows = [(uuid.uuid4(), turn, Decimal("0.003"))]
    await append_row(t, rows[0])
    opened = [(turn, Decimal("0.012"))]
    await import_month(APP, t, THIS, opened, rows)
    check("import while the turn is open (same db)", await used(t) == Decimal("0.015") and (await ledger(turn))[0] == 1,
          f"used={await used(t)} ledger={await ledger(turn)}")
    await close(APP, t, turn)
    check("settle after that import", await used(t) == Decimal("0.003"), str(await used(t)))
    await import_month(APP, t, THIS, opened, rows)
    check("import of the old file after settle (same db, no new row at settle)",
          await used(t) == Decimal("0.003") and (await ledger(turn))[0] == 1, f"used={await used(t)} ledger={await ledger(turn)}")
    fresh, turn2 = await tenant(), uuid.uuid4()
    await import_month(APP, fresh, THIS, [(turn2, Decimal("0.012"))], [(uuid.uuid4(), turn2, Decimal("0.003"))])
    check("import into a db that does not know the turn", await used(fresh) == Decimal("0.015"), str(await used(fresh)))
    bad = []
    for i in range(100):
        t = await tenant()
        turn = uuid.uuid4()
        await reserve(APP, t, turn)
        row = (uuid.uuid4(), turn, Decimal("0.003"))
        await append_row(t, row)
        ops = [import_month(APP, t, THIS, [(turn, Decimal("0.012"))], [row]), close(APP, t, turn)]
        if i % 2:
            ops.reverse()
        await asyncio.gather(*ops)
        state = (await used(t), await nres(t), (await ledger(turn))[0])
        if state != (Decimal("0.003"), 0, 1):
            bad.append(state)
    check("import against settle (x100)", not bad, f"bad={bad[:5]}")
    bad = []
    for _ in range(50):
        t = await tenant()
        turn = uuid.uuid4()
        await asyncio.gather(import_month(APP, t, THIS, rows=[(uuid.uuid4(), None, Decimal("0.01"))]), reserve(APP, t, turn))
        if await used(t) != Decimal("0.025"):
            bad.append(await used(t))
    check("import against reserve (x50)", not bad, f"bad={bad[:5]}")


async def append_row(t, row):
    await q("INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, tenant_id, turn_id, month) "
            "VALUES (:i, 'openai', 'm', 1, 1, :c, :t, :u, :m)", i=row[0], c=row[2], t=t, u=row[1], m=THIS)


async def s_months_and_second():
    t = await tenant()
    old, new = uuid.uuid4(), uuid.uuid4()
    await reserve(APP, t, old, month=LAST)
    await reserve(APP, t, new)
    check("last-month reservation next to today's", (await used(t, LAST), await used(t)) == (Decimal("0.015"), Decimal("0.015")), "")
    await top_up(APP, t, old, Decimal("0.01"))
    check("top_up of a last-month reservation changes last month", (await used(t, LAST), await used(t)) == (Decimal("0.025"), Decimal("0.015")), f"{await used(t, LAST)} {await used(t)}")
    await append(APP, t, old, LAST, Decimal("0.004"))
    await age(old)
    third = uuid.uuid4()
    await reserve(APP, t, third)
    check("dead turn of last month settled by a reserve of today",
          (await used(t, LAST), await used(t), await nres(t)) == (Decimal("0.025"), Decimal("0.030"), 2),
          f"last={await used(t, LAST)} this={await used(t)} res={await nres(t)} ledger={await ledger(old)}")
    before = await used(t)
    got = await reserve(APP, t, new)
    check("second reserve, open turn_id", got is None and await used(t) == before, f"{got} {await used(t)}")
    got = await asyncio.gather(*(reserve(APP, t, x) for x in [uuid.uuid4()] * 10))
    check("10 parallel reserves of one turn_id", sum(g is not None for g in got) == 1 and await used(t) == before + Decimal("0.015"),
          f"ok={sum(g is not None for g in got)} used={await used(t)}")
    await append(APP, t, new, THIS, Decimal("0.001"))
    await close(APP, t, new)
    before = await used(t)
    got = await reserve(APP, t, new)
    check("second reserve, closed turn_id with ledger rows", got is None and await used(t) == before, f"{got} {await used(t)}")
    await close(APP, t, third)
    before = await used(t)
    got = await reserve(APP, t, third)
    check("second reserve, closed turn_id with no spend", got == THIS and await used(t) == before + Decimal("0.015"), f"{got} {await used(t)}")


async def s_rounding():
    for cost in ("0.0000004", "0.0000005", "0.0147004"):
        print(f"CAST({cost} AS numeric(12,6)) =", await q1(f"SELECT CAST(CAST('{cost}' AS numeric) AS numeric(12,6))"))
    print("money(0.0000004) =", money(Decimal("0.0000004")), " money(0.0147004) =", money(Decimal("0.0147004")))
    async with ADMIN() as s, s.begin():
        await s.execute(text("CREATE TEMP TABLE r (v numeric(12,6)) ON COMMIT DROP"))
        await s.execute(text("INSERT INTO r VALUES (:v)"), {"v": Decimal("0.0147004999")})
        print("bound Decimal 0.0147004999 stored as", (await s.execute(text("SELECT v FROM r"))).scalar())
    for n in (1, 10):
        t = await tenant()
        turns = []
        for _ in range(n):
            turn = uuid.uuid4()
            turns.append(turn)
            await reserve(APP, t, turn)
            await append(APP, t, turn, THIS, Decimal("0.0000004"))
            await close(APP, t, turn)
        settled = await used(t)
        await import_month(APP, t, THIS)
        imported = await used(t)
        exact = await q1("SELECT sum(cost_usd) FROM llm_ledger WHERE tenant_id=:t", t=t)
        check(f"{n} turn(s) of 0.0000004 USD: settle == import", settled == imported == Decimal("0.000001") * n,
              f"ledger_exact={exact} settle_used={settled} import_used={imported}")
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    await append(APP, t, turn, THIS, Decimal("0.0000004"))
    await age(turn)
    await cleanup(APP, t)
    dead = await used(t)
    await import_month(APP, t, THIS)
    check("dead turn with 0.0000004 spent: used = amount, import same", dead == await used(t) == Decimal("0.015"),
          f"ledger={await ledger(turn)} dead={dead} import={await used(t)}")


async def s_timeout():
    t = await tenant()
    turn = uuid.uuid4()
    await reserve(APP, t, turn)
    for label, hold, p in (("month row lock", LOCK_MONTH, {"t": t, "m": THIS}),
                           ("turn advisory lock", LOCK_TURN, {"key": str(turn)})):
        async with tx(ADMIN, t) as s:
            await s.execute(hold, p)
            started = time.perf_counter()
            try:
                await close(SHORT, t, turn)
                got = "no error"
            except Exception as exc:
                got = state_of(exc)
            took = time.perf_counter() - started
        check(f"statement_timeout=1000 cuts a wait on the {label}", got == "57014", f"{got} after {took:.2f}s")


async def s_stress():
    deadlocks: dict[str, int] = {}
    peak = Decimal(0)
    stop = asyncio.Event()
    for round_ in range(5):
        t = await tenant("0.6")

        async def life():
            turn, m = uuid.uuid4(), random.choice([THIS, THIS, LAST])
            await asyncio.sleep(random.random() * 0.5)
            if await reserve(APP, t, turn, month=m) is None:
                return
            for _ in range(random.randint(0, 2)):
                await append(APP, t, turn, m, Decimal(random.randint(1, 30_000_000)) / Decimal(10**10))
                await asyncio.sleep(random.random() * 0.02)
            if random.random() < 0.4:
                await top_up(APP, t, turn, Decimal("0.004"))
            r = random.random()
            if r < 0.15:
                await age(turn)
                if r < 0.05:
                    await asyncio.gather(cleanup(APP, t), top_up(APP, t, turn, Decimal("0.001")))
            elif r < 0.35:
                await asyncio.gather(close(APP, t, turn), close(APP, t, turn))
            else:
                await close(APP, t, turn)

        async def importer():
            for _ in range(15):
                await asyncio.sleep(random.random() * 0.08)
                await import_month(APP, t, random.choice([THIS, LAST]))

        async def sampler():
            nonlocal peak
            while not stop.is_set():
                v = await q1("SELECT max(used_usd) FROM tenant_budget WHERE tenant_id=:t", t=t)
                peak = max(peak, v or Decimal(0))
                await asyncio.sleep(0.005)

        stop.clear()
        watch = asyncio.create_task(sampler())
        for r in await asyncio.gather(*(life() for _ in range(150)), importer(), importer(), return_exceptions=True):
            if isinstance(r, BaseException):
                deadlocks[state_of(r)] = deadlocks.get(state_of(r), 0) + 1
        stop.set()
        await watch
        await cleanup(APP, t)
        for m in (THIS, LAST):
            expect = await q1(
                """SELECT coalesce((SELECT sum(ceil(c * 1000000)) * 0.000001 FROM (
                     SELECT sum(cost_usd) c FROM llm_ledger l WHERE tenant_id=:t AND month=:m
                       AND NOT EXISTS (SELECT 1 FROM budget_reservation r WHERE r.turn_id=l.turn_id)
                     GROUP BY turn_id) g), 0)
                   + coalesce((SELECT sum(amount_usd) FROM budget_reservation WHERE tenant_id=:t AND month=:m), 0)""",
                t=t, m=m)
            got = await used(t, m)
            turns = await q1("SELECT count(DISTINCT turn_id) FROM llm_ledger WHERE tenant_id=:t AND month=:m", t=t, m=m)
            check(f"stress round {round_} month {m}: used_usd == ledger per turn + open", got == expect,
                  f"used={got} expected={expect} turns_with_rows={turns} open={await nres(t)}")
    check("stress: no error (40P01 or other) in 750 turn lives + 150 imports", not deadlocks, str(deadlocks))
    check("stress: used_usd never above the limit 0.6", peak <= Decimal("0.6"), f"peak={peak}")


async def main():
    global ADMIN, APP, WORKER, RR, HARD, SOFT, SHORT
    logging.basicConfig(level=logging.ERROR, format="LOG %(name)s %(message).200s")
    ADMIN = make("demo_user", "demo-db-password")
    APP = make("fa_app", "demo-app-password")
    WORKER = make("fa_worker", "demo-worker-password")
    RR = make("fa_app", "demo-app-password", isolation_level="REPEATABLE READ")
    HARD = make("fa_app", "demo-app-password", extra={"probe.sleep": "1.2", "probe.hard": "1"})
    SOFT = make("fa_app", "demo-app-password", extra={"probe.sleep": "1.2", "probe.hard": "0"})
    SHORT = make("fa_app", "demo-app-password", timeout_ms=1000)
    for statement in DDL:
        await q(statement)
    print("indexes on llm_ledger before:", await q("SELECT indexname, indexdef FROM pg_indexes WHERE tablename='llm_ledger'"))
    for scenario in (s_index, s_env):
        await run(scenario)
    for statement in SLOW:
        async with ADMIN.kw["bind"].connect() as c:
            await c.exec_driver_sql(statement)
            await c.commit()
    for scenario in (s_on_conflict, s_fk_rls, s_parallel, s_reserve_vs_settle, s_topup, s_double,
                     s_settle_cancel, s_import, s_months_and_second, s_rounding, s_timeout, s_stress):
        await run(scenario)
    failed = [name for name, ok in RESULTS if not ok]
    print(f"SUMMARY checks={len(RESULTS)} failed={len(failed)} {failed}")
    for engine in ENGINES:
        await engine.dispose()


async def run(scenario):
    print(f"=== {scenario.__name__}", flush=True)
    try:
        await asyncio.wait_for(scenario(), 150)
    except Exception as exc:
        check(f"{scenario.__name__} crashed", False, f"{type(exc).__name__}: {exc}"[:600])


asyncio.run(main())
