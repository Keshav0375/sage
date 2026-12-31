"""Round 2: real transport, budget, ledger and ledger_export; Postgres; moto S3; mock upstream."""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import sys
import uuid
from decimal import Decimal

import asyncpg
import boto3
import httpx
import structlog
from moto import mock_aws

from src.config import Settings
from src.db.session import build_engine, dispose_engine
from src.llm_gateway import ledger_export
from src.llm_gateway.budget import TenantBudget, this_month
from src.llm_gateway.meter import Ledger
from src.llm_gateway.transport import KongTransport

MAX = 2_147_483_647
USAGE: dict[str, str] = {}  # request_id -> raw JSON text of `usage`
ADMIN = dict(host="127.0.0.1", port=28461, user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"])


def quiet(**_: object) -> None:
    structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL))


ledger_export.configure_logging = quiet
quiet()


def upstream(request: httpx.Request) -> httpx.Response:
    usage = USAGE[request.headers["x-fa-request-id"]]
    if b'"stream":true' in request.content:
        body = f'data: {{"choices":[],"usage":{usage}}}\n\ndata: [DONE]\n\n'
        return httpx.Response(200, content=body.encode())
    return httpx.Response(200, content=f'{{"usage":{usage}}}'.encode())


def use(**counts: object) -> str:
    """usage JSON text from raw JSON fragments."""
    nested = ("cached_tokens", "cache_write_tokens")
    top = [f'"{k}":{v}' for k, v in counts.items() if k not in (*nested, "details")]
    det = ",".join(f'"{k}":{v}' for k, v in counts.items() if k in nested)
    details = counts.get("details", "{" + det + "}")
    return "{" + ",".join([*top, f'"prompt_tokens_details":{details}']) + "}"


def app_env(database: str) -> None:
    os.environ.update(DB_NAME=database, DB_USER="fa_app", DB_PASSWORD=os.environ["FA_APP_PASSWORD"])


class Env:
    async def open(self, name: str) -> None:
        root = await asyncpg.connect(database="finadvisor_integration", **ADMIN)
        await root.execute(f"CREATE DATABASE {name}")
        await root.close()
        os.environ.update(DB_NAME=name, DB_USER=ADMIN["user"], DB_PASSWORD=ADMIN["password"])
        done = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], capture_output=True, text=True)
        assert done.returncode == 0, done.stderr[-2000:]
        self.db = await asyncpg.connect(database=name, **ADMIN)
        app_env(name)
        self.settings = Settings()
        self.sessions = build_engine(self.settings)
        self.http = httpx.AsyncClient(transport=httpx.MockTransport(upstream))
        self.transport = KongTransport(self.settings, self.http, Ledger(self.sessions))
        self.budget = TenantBudget(self.sessions, self.transport)

    async def close(self) -> None:
        await self.db.close()
        await self.http.aclose()
        await dispose_engine(self.sessions)

    async def tenant(self, limit: str) -> uuid.UUID:
        t = uuid.uuid4()
        await self.db.execute("INSERT INTO tenants (id, slug, kind) VALUES ($1,$2,'firm')", t, t.hex)
        await self.limit(t, limit)
        return t

    async def limit(self, t: uuid.UUID, value: str) -> None:
        await self.db.execute("UPDATE tenants SET monthly_budget_usd=$2 WHERE id=$1", t, Decimal(value))

    async def reserve(self, t: uuid.UUID, turn: uuid.UUID) -> str:
        held = await self.budget.reserve(t, turn, Decimal("0.015"))
        return "ok" if held else "None"

    async def call(self, t, turn, usage, role="aux", model=None, stream=False) -> None:
        rid = str(uuid.uuid4())
        USAGE[rid] = usage
        default = self.settings.aux_model if role == "aux" else self.settings.answer_model
        body = {"model": model or default, "max_completion_tokens": 1200}
        ids = dict(request_id=rid, tenant_id=t, turn_id=turn, month=this_month())
        if stream:
            body["stream"] = True
            async with self.transport.stream(role, body, **ids) as response:
                async for _ in response.aiter_bytes():
                    pass
        else:
            await self.transport.post_json(role, body, 5, **ids)
        await self.transport.drain(limit_s=5)

    async def row(self, turn: uuid.UUID) -> str:
        rows = await self.db.fetch(
            "SELECT model,tokens_in,tokens_out,cost_usd,estimated FROM llm_ledger WHERE turn_id=$1 ORDER BY ts", turn)
        return "; ".join(f"{r['model']} in={r['tokens_in']} out={r['tokens_out']} cost={r['cost_usd']} est={r['estimated']}"
                         for r in rows) or "no row"

    async def used(self, t: uuid.UUID) -> object:
        return await self.db.fetchval("SELECT used_usd FROM tenant_budget WHERE tenant_id=$1", t)

    async def open_res(self, t: uuid.UUID) -> int:
        return await self.db.fetchval("SELECT count(*) FROM budget_reservation WHERE tenant_id=$1", t)

    async def settle(self, t: uuid.UUID, turn: uuid.UUID) -> str:
        try:
            await self.budget.settle(t, turn)
            return "ok"
        except Exception as exc:
            return type(exc).__name__

    async def age(self) -> None:
        await self.db.execute("UPDATE budget_reservation SET created_at = now() - interval '6 minutes'")

    async def cli(self, key: str, *commands: str) -> str:
        app_env(os.environ["DB_NAME"]) if os.environ["DB_USER"] != "fa_app" else None
        out = [f"{c}={await asyncio.to_thread(ledger_export.main, [c, '--key', key])}" for c in commands]
        return " ".join(out)


async def flow(name: str, usage: str, **kw: object) -> None:
    env = Env()
    await env.open(name)
    t = await env.tenant("5")
    one = uuid.uuid4()
    assert await env.reserve(t, one) == "ok"
    await env.call(t, one, usage, **kw)
    settled = await env.settle(t, one)
    print(f"[{name}] limit=5 row: {await env.row(one)}")
    print(f"  settle={settled} used_usd={await env.used(t)} open={await env.open_res(t)}")
    # a second turn that gets the same reply and dies before settle
    dead = uuid.uuid4()
    if await env.reserve(t, dead) != "ok":
        print("  second reserve: refused at limit 5; limit raised to 999999 for the dead-turn path")
        await env.limit(t, "999999")
        assert await env.reserve(t, dead) == "ok"
    await env.call(t, dead, usage, **kw)
    print(f"  with the reservation open: {await env.cli('k/open.jsonl', 'export', 'export', 'mtd')}")
    await env.age()
    after = await env.reserve(t, uuid.uuid4())
    print(f"  reserve after 6 min: {after} used_usd={await env.used(t)} open={await env.open_res(t)} dead: {await env.row(dead)}")
    await env.limit(t, "999999")
    print(f"  reserve with limit 999999: {await env.reserve(t, uuid.uuid4())}")
    print(f"  export, export, mtd: {await env.cli('k/a.jsonl', 'export', 'export', 'mtd')}")
    await env.close()


async def odd() -> None:
    env = Env()
    await env.open("odd")
    p, c = {"prompt_tokens": 100}, {"completion_tokens": 20}
    ok = {**p, **c}
    cases = {
        "prompt int32+1": {**c, "prompt_tokens": MAX + 1},
        "completion int32+1": {**p, "completion_tokens": MAX + 1},
        "prompt+cached+written 1e15": {**c, "prompt_tokens": 10**15, "cached_tokens": 10**15, "cache_write_tokens": 10**15},
        "prompt 4000 digits": {**c, "prompt_tokens": "9" * 4000},
        "prompt 5000 digits": {**c, "prompt_tokens": "9" * 5000},
        "cached 5000 digits": {**ok, "cached_tokens": "9" * 5000},
        "cached int32+1": {**ok, "cached_tokens": MAX + 1},
    }
    for label, value in (("float", "1e15"), ("bool", "true"), ("string", '"1000000000000000"'), ("null", "null")):
        cases[f"prompt {label}"] = {**c, "prompt_tokens": value}
        cases[f"completion {label}"] = {**p, "completion_tokens": value}
        cases[f"cached {label}"] = {**ok, "cached_tokens": value}
        cases[f"written {label}"] = {**ok, "cache_write_tokens": value}
    for label, value in (("list", "[1000000000000000]"), ("int", "1000000000000000"), ("string", '"x"'), ("null", "null")):
        cases[f"details {label}"] = {**ok, "details": value}
    for label, counts in cases.items():
        for stream in (False, True):
            t = await env.tenant("5")
            turn = uuid.uuid4()
            assert await env.reserve(t, turn) == "ok"
            try:
                await env.call(t, turn, use(**counts), stream=stream)
                raised = ""
            except Exception as exc:
                raised = f" call raised {type(exc).__name__};"
                await env.transport.drain(limit_s=5)
            settled = await env.settle(t, turn)
            print(f"[{label} {'stream' if stream else 'json'}]{raised} settle={settled} used={await env.used(t)} "
                  f"open={await env.open_res(t)} | {await env.row(turn)}")
    print("odd export, export, mtd:", await env.cli("k/odd.jsonl", "export", "export", "mtd"))
    await env.close()


async def many(n: int) -> None:
    """n turns of one tenant (limit 5) open together, each gets the largest accepted reply."""
    env = Env()
    await env.open(f"many{n}")
    t = await env.tenant("5")
    turns = [uuid.uuid4() for _ in range(n)]
    for turn in turns:
        assert await env.reserve(t, turn) == "ok"
    top = use(prompt_tokens=MAX, completion_tokens=MAX, cached_tokens=MAX, cache_write_tokens=MAX)
    for turn in turns:
        await env.call(t, turn, top, role="answer")
    results = [await env.settle(t, turn) for turn in turns]
    print(f"[{n} open turns] settle ok={results.count('ok')} failed={n - results.count('ok')} {sorted(set(results))} "
          f"used_usd={await env.used(t)} open={await env.open_res(t)}")
    await env.age()
    after = await env.reserve(t, uuid.uuid4())
    await env.limit(t, "999999.999999")
    print(f"  reserve after 6 min: {after}; with the largest limit: {await env.reserve(t, uuid.uuid4())}; open={await env.open_res(t)}")
    print(f"  export, export, mtd: {await env.cli('k/many.jsonl', 'export', 'export', 'mtd')}")
    await env.close()


async def main() -> None:
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket="probe-bucket")
        small = dict(prompt_tokens=100, completion_tokens=20)
        await flow("cached1e15", use(**small, cached_tokens=10**15))
        await flow("written1e15", use(**small, cache_write_tokens=10**15))
        await flow("stream1e15", use(**small, cached_tokens=10**15, cache_write_tokens=10**15), stream=True, role="answer")
        top = use(prompt_tokens=MAX, completion_tokens=MAX, cached_tokens=MAX, cache_write_tokens=MAX)
        await flow("maxterra", top, role="answer")
        await flow("maxsol", top, role="answer", model="gpt-6.2-sol")
        await odd()
        await many(63)
        await many(70)


asyncio.run(main())
