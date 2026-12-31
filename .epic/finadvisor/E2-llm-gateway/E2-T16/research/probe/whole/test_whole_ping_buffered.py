"""Falsification: the ping test must FAIL with a middleware that holds the response back."""

from __future__ import annotations

import pytest
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from tests.unit import test_whole_ping as ping


class Buffering:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        held: list[Message] = []

        async def hold(message: Message) -> None:
            held.append(message)

        await self.app(scope, receive, hold)
        for message in held:
            await send(message)


async def test_ping_fails_when_buffered(monkeypatch: pytest.MonkeyPatch) -> None:
    real = ping.create_app

    def buffered():  # type: ignore[no-untyped-def]
        app = real()
        app.add_middleware(Buffering)  # added last: outermost, in front of the edge
        return app

    monkeypatch.setattr(ping, "create_app", buffered)
    await ping.test_ping_arrives(monkeypatch)
