"""Probe of migration 0010: the statements each role will run, and up, down, up with rows."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import date

import asyncpg
import pytest

from src.db.rls import EVAL_TENANT_ID
from tests.integration.rls_support import World, denied, principal, session, violates_rls
from tests.integration.test_rls_roles import ACL_SQL
from tests.test_migrations import _alembic, _dump, _execute, _run_async, _scalars_sync

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("postgres_available")]

MONTH = date(2026, 12, 1)
INIT = (
    "INSERT INTO tenant_budget (tenant_id, month, used_usd) VALUES ($1, $2, 0) "
    "ON CONFLICT DO NOTHING"
)
LOCK = "SELECT used_usd FROM tenant_budget WHERE tenant_id = $1 AND month = $2 FOR UPDATE"
HOLD = (
    "INSERT INTO budget_reservation (turn_id, tenant_id, month, amount_usd) "
    "VALUES ($1, $2, $3, 0.015)"
)
LEDGER = (
    "INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, tenant_id, "
    "turn_id, month) VALUES (gen_random_uuid(), 'p', 'm', 1, 1, 0.000000025, $1, $2, "
    "'2026-12-01')"
)


async def test_probe_roles(world: World, conn: asyncpg.Connection) -> None:
    a, ev = world.a["tenant"], world.eval["tenant"]
    assert ev == EVAL_TENANT_ID
    await conn.execute("UPDATE tenants SET monthly_budget_usd = 4")
    for role, tenant in (
        ("fa_app", a),
        ("fa_worker", a),
        ("fa_eval", ev),
        ("fa_app", world.public["tenant"]),
    ):
        async with session(world.database, role) as db, principal(db, tenant):
            turn = uuid.uuid4()
            await db.execute(INIT, tenant, MONTH)
            await db.execute(INIT, tenant, MONTH)
            await db.fetchval(LOCK, tenant, MONTH)
            limit = "SELECT monthly_budget_usd FROM tenants WHERE id = $1"
            assert await db.fetchval(limit, tenant) == 4, role
            await db.execute(HOLD, turn, tenant, MONTH)
            await db.execute(LEDGER, tenant, turn)
            total = "SELECT coalesce(sum(cost_usd), 0) FROM llm_ledger WHERE turn_id = $1"
            assert await db.fetchval(total, turn) > 0, role
            added = (
                "UPDATE tenant_budget SET used_usd = used_usd + $3 WHERE tenant_id = $1 AND "
                "month = $2 RETURNING used_usd::text"
            )
            print(role, "used", await db.fetchval(added, tenant, MONTH, 0))
            gone = "DELETE FROM budget_reservation WHERE turn_id = $1 RETURNING amount_usd::text"
            assert await db.fetchval(gone, turn) == "0.015000", role
            await denied(db, "DELETE FROM tenant_budget")
            await denied(db, "UPDATE tenants SET monthly_budget_usd = 100")
            if role == "fa_worker":
                await denied(db, "SELECT * FROM tenants")

    # fa_eval with another tenant in app.tenant_id: nothing to see, change or add.
    async with session(world.database, "fa_eval") as db, principal(db, a):
        await violates_rls(db, INIT, a, date(2027, 1, 1))
        await violates_rls(db, HOLD, uuid.uuid4(), a, MONTH)
        assert await db.fetchval("SELECT count(*) FROM tenant_budget") == 0
        assert await db.execute("UPDATE tenant_budget SET used_usd = 9") == "UPDATE 0"
        assert await db.execute("DELETE FROM budget_reservation") == "DELETE 0"
        await violates_rls(db, LEDGER, a, uuid.uuid4())
        await violates_rls(db, LEDGER, None, uuid.uuid4())

    # `Ledger.append` sets no app.* setting.
    async with session(world.database, "fa_eval") as db:
        await db.execute(LEDGER, ev, uuid.uuid4())
        await violates_rls(db, LEDGER, a, uuid.uuid4())
    async with session(world.database, "fa_worker") as db:
        await db.execute(LEDGER, a, uuid.uuid4())
        await db.execute(LEDGER, None, None)
        with pytest.raises(asyncpg.UndefinedObjectError):
            await db.fetch("SELECT 1 FROM tenant_budget")

    # FORCE RLS binds fa_owner: no policy lets it see a tenant.
    async with session(world.database, "fa_owner") as db:
        print("fa_owner update", await db.execute("UPDATE tenants SET monthly_budget_usd = 9"))


def test_probe_down(new_database: Callable[[], str]) -> None:
    database = new_database()
    _alembic(database, "upgrade", "0009")
    policies = "SELECT tablename || '.' || policyname FROM pg_policies ORDER BY 1"

    def shape() -> tuple[str, list[str], list[str]]:
        return (
            _dump(database),
            sorted(_scalars_sync(database, ACL_SQL)),
            _scalars_sync(database, policies),
        )

    before = shape()
    _alembic(database, "upgrade", "head")
    tenant = uuid.uuid4()
    for statement in (
        "INSERT INTO tenants (id, slug, kind, monthly_budget_usd) "
        f"VALUES ('{tenant}', 't', 'firm', 4)",
        f"INSERT INTO tenant_budget VALUES ('{tenant}', '2026-12-01', 0.015)",
        "INSERT INTO budget_reservation (turn_id, tenant_id, month, amount_usd) "
        f"VALUES ('{uuid.uuid4()}', '{tenant}', '2026-12-01', 0.015)",
        "INSERT INTO llm_ledger (id, provider, model, tokens_in, tokens_out, cost_usd, month) "
        "VALUES (gen_random_uuid(), 'p', 'm', 1, 1, 0.5, '2026-12-01')",
    ):
        _run_async(_execute(database, statement))

    _alembic(database, "downgrade", "0009")
    after = shape()
    assert after[0] == before[0]
    assert after[1] == before[1]
    assert after[2] == before[2]
    assert _scalars_sync(database, "SELECT count(*) FROM llm_ledger") == [1]
    assert (
        _scalars_sync(
            database,
            "SELECT count(*) FROM pg_attribute WHERE attisdropped AND attacl IS NOT NULL",
        )
        == [0]
    )

    _alembic(database, "upgrade", "head")
    assert _scalars_sync(database, "SELECT monthly_budget_usd::text FROM tenants") == ["0.000000"]
    assert _scalars_sync(database, "SELECT count(*) FROM tenant_budget") == [0]
