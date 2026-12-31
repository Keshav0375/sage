"""Second pass: the orders probe.py never produced (the other side always won the lock first)."""

from __future__ import annotations

from pathlib import Path

exec(Path(__file__).with_name("probe.py").read_text().rsplit("asyncio.run(main())", 1)[0])


async def holding(coro_close, other):
    """Run `coro_close` (which sleeps before COMMIT, holding its locks), then `other`."""
    first = asyncio.create_task(coro_close)
    await asyncio.sleep(0.4)
    second = asyncio.create_task(other)
    await asyncio.sleep(0.3)
    blocked = not second.done()
    return await first, await second, blocked


async def open_turn(cost=None):
    t, turn = await tenant(), uuid.uuid4()
    await reserve(APP, t, turn)
    if cost:
        await append(APP, t, turn, THIS, Decimal(cost))
    return t, turn


async def s_orders():
    t, turn = await open_turn("0.002")
    _, got, blocked = await holding(
        close(APP, t, turn, pause_before_commit=1.0), top_up(APP, t, turn, Decimal("0.01"))
    )
    check("settle FIRST, then top_up", blocked and not got and await used(t) == Decimal("0.002"),
          f"blocked={blocked} top_up={got} used={await used(t)} res={await nres(t)}")
    t, turn = await open_turn()
    await age(turn)
    _, got, blocked = await holding(
        close(APP, t, turn, None, pause_before_commit=1.0), top_up(APP, t, turn, Decimal("0.01"))
    )
    check("dead-turn clean-up FIRST, then top_up", blocked and not got and await used(t) == Decimal("0.015"),
          f"blocked={blocked} top_up={got} used={await used(t)} res={await nres(t)}")
    t, turn = await open_turn()
    row = (uuid.uuid4(), turn, Decimal("0.003"))
    await append_row(t, row)
    _, _, blocked = await holding(
        close(APP, t, turn, pause_before_commit=1.0),
        import_month(APP, t, THIS, [(turn, Decimal("0.012"))], [row]),
    )
    check("settle FIRST, then import", blocked and await used(t) == Decimal("0.003") and (await ledger(turn))[0] == 1,
          f"blocked={blocked} used={await used(t)} ledger={await ledger(turn)}")
    t, turn = await open_turn()
    await close(APP, t, turn)
    await import_month(APP, t, THIS, [(turn, Decimal("0.015"))])
    print(f"LIMIT same-db import of an old open row after a settle that wrote no ledger row: used={await used(t)} (true spend 0)")


async def s_late_append():
    t, turn = await open_turn("0.002")
    task = asyncio.create_task(close(APP, t, turn, pause_before_commit=1.0))
    await asyncio.sleep(0.4)
    started = time.perf_counter()
    await append(APP, t, turn, THIS, Decimal("0.005"))
    took = time.perf_counter() - started
    await task
    check("a ledger append is not blocked by the budget lock and misses used_usd",
          took < 0.3 and await used(t) == Decimal("0.002") and (await ledger(turn))[1] == Decimal("0.007"),
          f"append took {took:.3f}s used={await used(t)} ledger={await ledger(turn)}")


async def s_one_statement_trap():
    """Lock and read in ONE statement: the snapshot is older than the lock, so the row is missed."""
    one = text(
        "WITH l AS MATERIALIZED (SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))) "
        "SELECT r.month FROM l, budget_reservation r WHERE r.turn_id = :turn"
    )
    t, turn = await tenant(), uuid.uuid4()
    task = asyncio.create_task(reserve(HARD, t, turn))
    await asyncio.sleep(0.4)
    started = time.perf_counter()
    async with tx(APP, t) as s:
        row = (await s.execute(one, {"key": str(turn), "turn": turn})).first()
    waited = time.perf_counter() - started
    await task
    print(f"TRAP one-statement lock+read: row={row} waited={waited:.2f}s reservations_after={await nres(t)}")


async def main2():
    global ADMIN, APP, HARD
    logging.basicConfig(level=logging.ERROR)
    ADMIN = make("demo_user", "demo-db-password")
    APP = make("fa_app", "demo-app-password")
    HARD = make("fa_app", "demo-app-password", extra={"probe.sleep": "1.2", "probe.hard": "1"})
    for statement in DDL:
        await q(statement)
    await q("CREATE INDEX llm_ledger_turn_idx ON llm_ledger (turn_id)")
    for statement in SLOW:
        async with ADMIN.kw["bind"].connect() as c:
            await c.exec_driver_sql(statement)
            await c.commit()
    for scenario in (s_orders, s_late_append, s_one_statement_trap):
        await run(scenario)
    print(f"SUMMARY checks={len(RESULTS)} failed={sum(not ok for _, ok in RESULTS)}")
    for engine in ENGINES:
        await engine.dispose()


asyncio.run(main2())
