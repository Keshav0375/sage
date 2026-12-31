"""`: ping` reaches the client through the full app before a silent stream ends."""

from __future__ import annotations

import asyncio

import pytest
from starlette.types import Message

from src.api.rate_limit import limit_chat
from src.auth.principal import get_principal
from src.main import create_app
from tests.chat_pipeline.support import PRINCIPAL, FakeGateway, build_deps, finish, spin
from tests.helpers.fake_clock import FakeClock


async def test_ping_arrives(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = FakeClock(monkeypatch)
    gateway = FakeGateway(pause_at=0)
    app = create_app()
    app.state.chat = build_deps(gateway=gateway)
    app.state.settings = app.state.chat.settings
    app.dependency_overrides[get_principal] = lambda: PRINCIPAL
    app.dependency_overrides[limit_chat] = lambda: None
    scope = {"type": "http", "method": "POST", "path": "/v1/chat", "query_string": b""}
    scope["headers"] = [(b"content-type", b"application/json"), (b"idempotency-key", b"k1")]
    body = b'{"message":"What is alpha?"}'
    requests: list[Message] = [{"type": "http.request", "body": body, "more_body": False}]
    sent: list[Message] = []

    async def receive() -> Message:
        if not requests:
            await asyncio.Event().wait()  # the client stays connected
        return requests.pop()

    async def send(message: Message) -> None:
        sent.append(message)

    def received() -> bytes:
        return b"".join(message.get("body", b"") for message in sent)

    task = asyncio.create_task(app(scope, receive, send))
    try:
        await gateway.paused.wait()
        await spin()
        assert b": ping" not in received()
        await clock.advance(16)
        assert b": ping\n\n" in received()
        assert not task.done()
        assert b"event: done" not in received()
    finally:
        gateway.resume.set()
        await task
        await finish(app.state.chat)
    assert sent[0]["status"] == 200
    assert b"x-request-id" in dict(sent[0]["headers"])
    assert b"event: done" in received()
