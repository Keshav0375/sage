"""Review probe E2-T13 (lens: AI). Real pipeline, gateway, transport, budget and ledger on the
reviewer's Postgres; Kong is an httpx.MockTransport. Run: python probe.py [scenario...]"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import sys
import uuid
from decimal import Decimal

import asyncpg
import httpx
import structlog
from pydantic import SecretStr

from src.chat_pipeline import pipeline
from src.config import Settings
from src.db.session import build_engine, dispose_engine
from src.llm_gateway.budget import TenantBudget, turn_amount_usd
from src.llm_gateway.gateway import LLMGateway
from src.llm_gateway.meter import Ledger, cost_usd, worst_case_usd
from src.llm_gateway.transport import KongTransport
from src.pii.fallback import RegexRedactor
from src.retrieval.embeddings import EmbedClient, InMemoryEmbeddingCache
from src.retrieval.interfaces import EmbedUnavailable, RetrievalResult
from src.retrieval.rerank import LunaRerankClient
from tests.chat_pipeline.fakes import FakeValkey
from tests.chat_pipeline.support import FakeDb, FakeStore, make_passage
from tests.integration.rls_support import password
from tests.llm_gateway.support import chunk, line, reply, sse_reply

structlog.configure(wrapper_class=structlog.make_filtering_bound_logger(logging.CRITICAL))

D6 = Decimal("0.000001")
ANS = json.dumps(
    {"sufficient": True, "sentences": [{"text": "Alpha.", "citations": [{"source": "S1", "quote": "q one"}]}]},
    separators=(",", ":"),
)
USAGE = {"prompt_tokens": 1000, "completion_tokens": 100}


def passages(n=6, size=30):
    out = []
    for i in range(n):
        text = f"Rule {i}: q one applies. " + "é" * max(size - 24, 0)
        out.append(make_passage(uuid.uuid4(), uuid.uuid4(), f"{i}.1", text))
    return out


class Stub:
    def __init__(self, plan):
        self.plan = {k: list(v) for k, v in plan.items()}
        self.seen = []  # (role, bytes, content)

    async def __call__(self, request):
        role = request.url.path.rsplit("/", 1)[-1]
        self.seen.append((role, len(request.content), request.content))
        steps = self.plan.get(role) or ["ok"]
        step = steps.pop(0) if len(steps) > 1 else steps[0]
        body = json.loads(request.content)
        if step == "hang":
            await asyncio.sleep(600)
        if step == "429":
            return httpx.Response(429)
        if step == "429ra":
            return httpx.Response(429, headers={"retry-after": "0"})
        if step == "500kong":
            return httpx.Response(500, headers={"x-kong-response-latency": "1"})
        if step == "500":
            return httpx.Response(500, headers={"x-kong-upstream-latency": "1"})
        if step == "502elb":
            return httpx.Response(502, headers={"server": "awselb/2.0"})
        if step == "connect":
            raise httpx.ConnectError("x", request=request)
        if step == "readtimeout":
            raise httpx.ReadTimeout("x", request=request)
        usage = None if step == "nousage" else USAGE
        if role == "embeddings":
            data = [{"index": 0, "embedding": [0.0] * 1024}]
            return httpx.Response(200, json={"data": data} | ({"usage": usage} if usage else {}))
        if role == "aux":
            n = len(json.loads(body["messages"][1]["content"])["candidates"])
            scores = [{"id": i, "score": max(95 - 15 * i, 0)} for i in range(n)]
            choice = {"finish_reason": "stop", "message": {"content": json.dumps({"scores": scores})}}
            return httpx.Response(200, json={"choices": [choice]} | ({"usage": usage} if usage else {}))
        if step == "timeout_first":
            return reply([], raises=httpx.ReadTimeout("x"))
        if step == "timeout_after":
            return reply([chunk({"content": ANS[:-2]})], raises=httpx.ReadTimeout("x"))
        if step == "cut":
            return reply([chunk({"content": ANS[:-2]})])
        if step == "hang_after":

            async def gen():
                yield chunk({"content": ANS[:-2]})
                await asyncio.sleep(600)

            return httpx.Response(200, content=gen())
        return sse_reply([ANS], usage=usage)


class Spy:
    """The real budget, recording what the pipeline asked and what settle saw."""

    def __init__(self, real, transport, refuse=()):
        self.real, self.transport = real, transport
        self.log = []
        self.missing = "settle not reached"

    async def reserve(self, tenant, turn, amount):
        got = await self.real.reserve(tenant, turn, amount)
        self.log.append(("reserve", amount, got is not None))
        return got

    async def top_up(self, tenant, turn, amount):
        ok = await self.real.top_up(tenant, turn, amount)
        self.log.append(("top_up", amount, ok))
        return ok

    async def settle(self, tenant, turn):
        await self.transport.drain(turn, limit_s=1.0)
        self.missing = self.transport.missing_usd(turn)
        await self.real.settle(tenant, turn)
        self.log.append(("settle", None, True))


class Env:
    async def __aenter__(self):
        self.admin = await asyncpg.connect(
            host="127.0.0.1", port=28435, user="demo_user", password="demo-db-password",
            database="finadvisor_integration",
        )
        self.base = Settings(_env_file=None).model_copy(
            update={"db_user": "fa_app", "db_password": SecretStr(password("fa_app")),
                    "db_host": "127.0.0.1", "db_port": 28435}
        )
        self.sessions = build_engine(self.base)
        self.ledger = Ledger(self.sessions)
        return self

    async def __aexit__(self, *exc):
        await dispose_engine(self.sessions)
        await self.admin.close()

    async def tenant(self, limit):
        t = uuid.uuid4()
        await self.admin.execute(
            "INSERT INTO tenants (id, slug, kind, monthly_budget_usd) VALUES ($1,$2,'firm',$3)",
            t, t.hex, Decimal(limit),
        )
        return t


async def turn(env, name, plan=None, *, limit="100", question="What is alpha?", history=(),
               docs=None, action=None, update=None, valkey=None, tenant=None, key=None, quiet=False):
    settings = env.base.model_copy(update=update or {})
    stub = Stub(plan or {})
    docs = passages() if docs is None else docs
    tenant = tenant or await env.tenant(limit)
    principal = pipeline.Principal(tenant, uuid.uuid4(), "s", "adviser", 1, ("CA",), "ca-1")
    async with httpx.AsyncClient(transport=httpx.MockTransport(stub)) as http:
        transport = KongTransport(settings, http, env.ledger)
        budget = Spy(TenantBudget(env.sessions, transport), transport)
        embedder = EmbedClient(settings, transport, InMemoryEmbeddingCache())

        class Retr:
            def __init__(self, e):
                self.e = e

            async def retrieve(self, principal, query, as_of):
                degraded, sim = False, 0.9
                try:
                    await self.e.embed([query])
                except EmbedUnavailable:
                    degraded, sim = True, None
                return RetrievalResult(passages=docs, degraded=degraded, embed_gen=2, top_similarity=sim)

        deps = pipeline.ChatDeps(
            settings=settings, db=FakeDb(), store=FakeStore(history=history, passages=docs),
            redactor=RegexRedactor(), budget=budget, gateway=LLMGateway(transport, settings, budget),
            embedder=embedder, make_retriever=lambda s, e: Retr(e),
            reranker=LunaRerankClient(transport, settings), valkey=valkey or FakeValkey(),
            valkey_stream=FakeValkey(), turns=set(),
        )
        events = []
        req = pipeline.ChatRequest(message=question)
        stream = await pipeline.answer(deps, principal, req, key or str(uuid.uuid4()))
        if action == "disconnect":
            events.append(await anext(stream))
            await stream.aclose()
        elif action == "shutdown":
            while not stub.seen or stub.seen[-1][0] != "answer":
                await asyncio.sleep(0.01)
            await asyncio.sleep(0.05)
            for t in list(deps.turns):
                t.cancel()
            await asyncio.wait({asyncio.gather(*list(deps.turns), return_exceptions=True)}, timeout=9)
        else:
            async for ev in stream:
                events.append(ev)
        while deps.turns:
            await asyncio.wait(set(deps.turns))
        await transport.drain(limit_s=1.0)
        turn_id = uuid.uuid5(pipeline._TURN_NS, f"{tenant}:{principal.user_id}:") if False else None
    saved = deps.store.saved[-1]
    rows = await env.admin.fetch(
        "SELECT model, tokens_in, tokens_out, cost_usd, estimated FROM llm_ledger WHERE turn_id=$1 ORDER BY ts",
        saved.turn_id,
    )
    used = await env.admin.fetchval("SELECT used_usd FROM tenant_budget WHERE tenant_id=$1", tenant)
    left = await env.admin.fetchval("SELECT count(*) FROM budget_reservation WHERE turn_id=$1", saved.turn_id)
    shown = []
    for e in saved.events:
        d = e.data
        if e.event == "status":
            continue
        if e.event == "delta":
            src = "passage" if d["text"] in [p.text for p in docs] else repr(d["text"])
            shown.append(f"delta:{src}")
        elif e.event in ("citation", "meta"):
            continue
        else:
            shown.append(f"{e.event}:{d.get('reason') or d.get('code') or d.get('finish_reason')}")
    if len(shown) > 8:
        shown = shown[:3] + [f"...x{len(shown) - 5}"] + shown[-2:]
    if not quiet:
        print(f"\n## {name}")
        print(" sent :", [(r, n) for r, n, _ in stub.seen])
        print(" events:", shown, "status", saved.status)
        print(" budget:", [(a, None if b is None else str(b.quantize(D6)), c) for a, b, c in budget.log])
        print(" rows :", [(r["model"][:9], r["tokens_in"], r["tokens_out"], str(r["cost_usd"].normalize()), r["estimated"]) for r in rows])
        print(" missing_usd at settle:", budget.missing, "| used_usd:", used, "| open reservations:", left)
    return stub, budget, rows, used


def sid(n):
    return f"{n}"


async def main(names):
    async with Env() as env:
        ans = lambda *s: {"answer": list(s)}
        await turn(env, "ok")
        await turn(env, "429 with retry-after then ok", ans("429ra", "ok"))
        await turn(env, "429 without retry-after", ans("429"))
        await turn(env, "500 proxied then ok", ans("500", "ok"))
        await turn(env, "500 proxied twice", ans("500"))
        await turn(env, "500 with x-kong-response-latency", ans("500kong"))
        await turn(env, "502 awselb", ans("502elb"))
        await turn(env, "connect error twice", ans("connect"))
        await turn(env, "read timeout before headers, twice", ans("readtimeout"))
        await turn(env, "200 then read timeout before first token, then ok", ans("timeout_first", "ok"))
        await turn(env, "read timeout after first token", ans("timeout_after"))
        await turn(env, "cut stream", ans("cut"))
        await turn(env, "200 no usage (all three)", {"answer": ["nousage"], "aux": ["nousage"], "embeddings": ["nousage"]})
        await turn(env, "embed 500 x3", {"embeddings": ["500"]})
        await turn(env, "embed read timeout x3", {"embeddings": ["readtimeout"]})
        await turn(env, "embed hang past 350ms", {"embeddings": ["hang"]})
        vk = FakeValkey()
        tenant = await env.tenant("100")
        docs = passages()
        await turn(env, "cache fill", valkey=vk, tenant=tenant, docs=docs)
        # the answer cache is per user-independent key; same tenant, same question
        await turn(env, "cache hit cancels the embed", {"embeddings": ["hang"]}, valkey=vk, tenant=tenant, docs=docs)
        await turn(env, "rerank timeout", {"aux": ["hang"]}, update={"rerank_timeout_ms": 200})
        await turn(env, "client disconnect", action="disconnect")
        await turn(env, "turn deadline while answering", ans("hang_after"), update={"turn_deadline_s": 1})
        await turn(env, "turn deadline before answer headers", ans("hang"), update={"turn_deadline_s": 1})
        await turn(env, "shutdown while answering", ans("hang_after"), action="shutdown")
        await turn(env, "reserve refused (limit 0)", limit="0")
        _, b, _, _ = await turn(env, "answer top_up refused (limit 0.015)", limit="0.015")
        ctrl = "\x01" * 16000
        await turn(env, "rerank excess top_up refused (limit 0.015)", limit="0.015", question=ctrl, docs=passages(15, 200))
        await turn(env, "rerank refused but answer allowed, floor set", limit="0.05", question=ctrl,
                   docs=passages(15, 8000), update={"similarity_floor": 0.5})
        w = next(a for k, a, _ in (await turn(env, "dry", quiet=True))[1].log if k == "top_up")
        _, b, _, _ = await turn(env, "dry2", quiet=True, plan=ans("500", "ok"))
        w = next(a for k, a, _ in b.log if k == "top_up")
        lim = Decimal("0.015") + w.quantize(D6, rounding="ROUND_CEILING") + Decimal("0.00005")
        await turn(env, f"retry top_up refused (limit {lim})", ans("500", "ok"), limit=str(lim))


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1:]))
