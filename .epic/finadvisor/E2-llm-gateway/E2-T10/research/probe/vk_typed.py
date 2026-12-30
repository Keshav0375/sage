from __future__ import annotations

from valkey.asyncio import Valkey
from valkey.asyncio.retry import Retry
from valkey.backoff import NoBackoff
from valkey.exceptions import ValkeyError


def build_direct(url: str) -> Valkey:
    return Valkey.from_url(url, socket_timeout=0.05, retry=Retry(NoBackoff(), 0))


def build_annotated(url: str) -> Valkey:
    client: Valkey = Valkey.from_url(url, socket_timeout=0.05, retry=Retry(NoBackoff(), 0))
    return client


async def get_direct(client: Valkey, key: str) -> bytes | None:
    return await client.get(key)


async def get_annotated(client: Valkey, key: str) -> bytes | None:
    try:
        raw: bytes | None = await client.get(key)
    except ValkeyError:
        return None
    return raw


async def put(client: Valkey, key: str, value: str) -> None:
    await client.set(key, value, ex=10)


async def close(client: Valkey) -> None:
    await client.aclose()


async def counters(client: Valkey, key: str) -> int:
    n: int = await client.incr(key)
    await client.expire(key, 120)
    reveal_type(client)
    reveal_type(Valkey.from_url)
    reveal_type(client.get(key))
    reveal_type(await client.set(key, "v"))
    reveal_type(client.aclose)
    async with client.pipeline(transaction=False) as pipe:
        pipe.incr(key)
        reveal_type(await pipe.execute())
    return n


def generic(c: Valkey[bytes]) -> None:
    return None
